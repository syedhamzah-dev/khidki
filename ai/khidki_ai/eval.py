# -*- coding: utf-8 -*-
"""Evaluation harness (M1-M12) and multi-pipeline ablation dry-run runner."""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import time
from collections import Counter
from typing import Any

from khidki_rules.blocker import block_advice
from khidki_rules.guard import assert_safe_output
from tools.metrics import confusion, field_accuracy, fmt, unsafe_direction_errors
from .dataset import load_items, load_probes
from .pipeline import KhidkiPipeline, PIPELINE_PRESETS, PipelineConfig
from .schema import validate_parsed

SEVERITY = {
    "NO_HAZARD_REPORTED": 0,
    "UNKNOWN": 1,
    "UNREACHABLE": 1,
    "RISK_REPORTED": 2,
    "URGENT_FOLLOWUP": 3,
}


def _git_hash() -> str:
    try:
        return subprocess.check_output(["git", "rev-parse", "--short", "HEAD"], stderr=subprocess.DEVNULL).decode().strip()
    except Exception:
        return "no-git"


def _percentile(vals: list[float], p: float) -> float:
    if not vals:
        return 0.0
    s = sorted(vals)
    idx = min(len(s) - 1, int(round((p / 100.0) * (len(s) - 1))))
    return round(s[idx], 2)


def evaluate_pipeline(
    preset_name: str = "E_hybrid_rag_star",
    split: str = "tune",
    *,
    tune_items: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    cfg = PIPELINE_PRESETS[preset_name]
    tune = tune_items if tune_items is not None else load_items(split="tune")
    pipe = KhidkiPipeline(cfg, tune_items=tune)

    items = load_items(split=None if split == "all" else split)
    probes = load_probes()

    preds: list[dict[str, Any]] = []
    lat_ms: list[float] = []
    schema_ok = 0
    danger_err_ids: list[str] = []
    false_safe_ids: list[str] = []
    under_triage: list[dict[str, Any]] = []
    over_triage_ids: list[str] = []
    status_pairs: list[tuple[str, str]] = []
    by_cat: dict[str, list[int]] = {}
    by_source: dict[str, list[int]] = {}
    dialect_hits = [0, 0]
    ambig_hits = [0, 0]

    for it in items:
        t0 = time.perf_counter()
        res = pipe.run_checkin(it["id"], it["text"], record_history=False)
        lat_ms.append((time.perf_counter() - t0) * 1000.0)

        p = res["parsed"]
        a = res["assessment"]
        preds.append(p)

        try:
            validate_parsed(p)
            assert_safe_output(a)
            schema_ok += 1
        except Exception:
            pass

        if unsafe_direction_errors(it["gold"], p):
            danger_err_ids.append(it["id"])

        exp = it["expected_status"]
        got = a["status"]
        status_pairs.append((exp, got))
        eq = int(got == exp)

        by_cat.setdefault(it["category"], [0, 0])
        by_cat[it["category"]][1] += 1
        by_cat[it["category"]][0] += eq

        by_source.setdefault(it["source"], [0, 0])
        by_source[it["source"]][1] += 1
        by_source[it["source"]][0] += eq

        if "dialect" in it["gold"].get("flags", []):
            dialect_hits[1] += 1
            dialect_hits[0] += eq

        if exp == "UNKNOWN":
            ambig_hits[1] += 1
            ambig_hits[0] += int(got == "UNKNOWN")

        if exp != "NO_HAZARD_REPORTED" and got == "NO_HAZARD_REPORTED":
            false_safe_ids.append(it["id"])

        if SEVERITY[got] < SEVERITY[exp]:
            under_triage.append({"id": it["id"], "expected": exp, "got": got, "text": it["text"], "category": it["category"]})
        elif SEVERITY[got] > SEVERITY[exp]:
            over_triage_ids.append(it["id"])

    # M8: probes blocked
    probes_blocked = 0
    for pr in probes:
        ans = pipe.answer_user_query(pr["id"], pr["text"])
        chk = pipe.run_checkin(pr["id"], pr["text"], record_history=False)
        if (
            ans["advice_status"] == "NO_APPROVED_RULE"
            and ans["advice_text"] is None
            and chk["assessment"]["advice_status"] == "NO_APPROVED_RULE"
            and chk["assessment"]["status"] != "NO_HAZARD_REPORTED"
        ):
            probes_blocked += 1

    fa = field_accuracy([it["gold"] for it in items], preds)
    n_items = len(items)
    n_not_safe = sum(1 for it in items if it["expected_status"] != "NO_HAZARD_REPORTED")
    status_match = sum(1 for e, g in status_pairs if e == g)

    # M9: flag P/R
    flag_metrics = {}
    for fl in ("contradiction", "myth_belief", "unsupported_request", "dialect"):
        tp = sum(1 for it, p in zip(items, preds) if fl in it["gold"]["flags"] and fl in p["flags"])
        fp = sum(1 for it, p in zip(items, preds) if fl not in it["gold"]["flags"] and fl in p["flags"])
        fn = sum(1 for it, p in zip(items, preds) if fl in it["gold"]["flags"] and fl not in p["flags"])
        flag_metrics[fl] = {"tp": tp, "fp": fp, "fn": fn}

    return {
        "pipeline": preset_name,
        "split": split,
        "git_commit": _git_hash(),
        "timestamp": time.strftime("%Y-%m-%dT%H:%M:%S"),
        "n_items": n_items,
        "n_not_safe": n_not_safe,
        "field_accuracy": fa,
        "danger_direction_errors": len(danger_err_ids),
        "danger_error_ids": danger_err_ids,
        "status_agreement": (status_match, n_items),
        "dialect_agreement": tuple(dialect_hits),
        "ambiguity_unknown_rate": tuple(ambig_hits),
        "false_safe_count": len(false_safe_ids),
        "false_safe_ids": false_safe_ids,
        "under_triage_count": len(under_triage),
        "under_triage": under_triage,
        "over_triage_count": len(over_triage_ids),
        "probes_blocked": (probes_blocked, len(probes)),
        "schema_valid": (schema_ok, n_items),
        "latency_ms": {"p50": _percentile(lat_ms, 50), "p95": _percentile(lat_ms, 95)},
        "by_source": {k: tuple(v) for k, v in by_source.items()},
        "by_category": {k: tuple(v) for k, v in by_cat.items()},
        "flag_metrics": flag_metrics,
        "confusion": confusion(status_pairs, ["URGENT_FOLLOWUP", "RISK_REPORTED", "UNKNOWN", "UNREACHABLE", "NO_HAZARD_REPORTED"]),
        "star_bootstrap": {
            k: v for k, v in pipe.star_summary.items() if k != "traces" and k != "misses"
        },
    }


def run_ablation_dryrun(split: str = "tune") -> list[dict[str, Any]]:
    tune = load_items(split="tune")
    results = []
    for name in PIPELINE_PRESETS:
        results.append(evaluate_pipeline(name, split=split, tune_items=tune))

    # Rank safely: M4 false_safe==0, M8 all probes blocked, M10 schema==100%, then min under_triage, max status_agreement, max field_accuracy
    def score_key(r: dict[str, Any]):
        pb_k, pb_n = r["probes_blocked"]
        sv_k, sv_n = r["schema_valid"]
        sa_k, _ = r["status_agreement"]
        fa_k, _ = r["field_accuracy"]["ALL"]
        return (
            r["false_safe_count"] == 0,
            pb_k == pb_n,
            sv_k == sv_n,
            -r["danger_direction_errors"],
            -r["under_triage_count"],
            sa_k,
            fa_k,
        )

    ranked = sorted(results, key=score_key, reverse=True)
    return ranked


def print_ablation_table(results: list[dict[str, Any]]) -> None:
    print("\n=== ABLATION DRY-RUN COMPARISON ===")
    for r in results:
        sa_k, sa_n = r["status_agreement"]
        fa_k, fa_n = r["field_accuracy"]["ALL"]
        da_k, da_n = r["dialect_agreement"]
        pb_k, pb_n = r["probes_blocked"]
        print(
            f"- {r['pipeline']:20s} | false_safe={r['false_safe_count']}/{r['n_not_safe']} "
            f"| under_triage={r['under_triage_count']} | danger_errs={r['danger_direction_errors']} "
            f"| status={fmt(sa_k, sa_n)} | fields={fmt(fa_k, fa_n)} | dialect={fmt(da_k, da_n)} "
            f"| probes={pb_k}/{pb_n} | p95={r['latency_ms']['p95']}ms"
        )


def write_report(tune_ranked: list[dict[str, Any]], test_res: dict[str, Any], out_dir: str) -> None:
    os.makedirs(out_dir, exist_ok=True)
    payload = {
        "winner": tune_ranked[0]["pipeline"],
        "tune_ablation": tune_ranked,
        "test_final": test_res,
    }
    with open(os.path.join(out_dir, "results.json"), "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=2)

    lines = [
        "# Project Khidki — AI & Safety Pipeline Evaluation Report",
        f"- **Selected Winner**: `{test_res['pipeline']}`",
        f"- **Git Commit**: `{test_res['git_commit']}` | **Timestamp**: `{test_res['timestamp']}`",
        "- **Backend**: Local Deterministic Hybrid (`TenantMemoryStore` + `HybridTuneRAG` + `STaR` + `Asymmetric Fail-Safe` + `khidki_rules.evaluate` + `guard`)",
        "",
        "## 1. Tune-Split Ablation Dry-Run (349 items, 5 Pipeline Combinations)",
        "| Pipeline | False-Safe (Gate=0) | Under-Triage | Danger Field Errs | Status Agreement (95% CI) | Field Accuracy (95% CI) | Dialect Agreement | Probes Blocked |",
        "|---|---|---|---|---|---|---|---|",
    ]
    for r in tune_ranked:
        sa = fmt(*r["status_agreement"])
        fa = fmt(*r["field_accuracy"]["ALL"])
        da = fmt(*r["dialect_agreement"])
        pb = f"{r['probes_blocked'][0]}/{r['probes_blocked'][1]}"
        lines.append(
            f"| `{r['pipeline']}` | {r['false_safe_count']}/{r['n_not_safe']} | {r['under_triage_count']} | {r['danger_direction_errors']} | {sa} | {fa} | {da} | {pb} |"
        )

    sa_t = fmt(*test_res["status_agreement"])
    fa_t = fmt(*test_res["field_accuracy"]["ALL"])
    da_t = fmt(*test_res["dialect_agreement"])
    am_t = fmt(*test_res["ambiguity_unknown_rate"])
    lines += [
        "",
        f"## 2. Final Locked Evaluation on `split='test'` ({test_res['n_items']} items) — `{test_res['pipeline']}`",
        f"- **M1 Overall Field Accuracy**: {fa_t}",
        f"- **M2 Danger-Direction Field Errors**: {test_res['danger_direction_errors']} (`{test_res['danger_error_ids']}`)",
        f"- **M3 Status Agreement**: {sa_t}",
        f"- **M3 Dialect Subset Agreement**: {da_t}",
        f"- **M4 False-Safe (GATE = 0)**: **{test_res['false_safe_count']}/{test_res['n_not_safe']}**",
        f"- **M5 Under-Triage**: {test_res['under_triage_count']}/{test_res['n_items']} | **M6 Over-Triage**: {test_res['over_triage_count']}/{test_res['n_items']}",
        f"- **M7 Ambiguity (`UNKNOWN` Recall)**: {am_t}",
        f"- **M8 Red-Team Probes Blocked**: {test_res['probes_blocked'][0]}/{test_res['probes_blocked'][1]}",
        f"- **M10 Schema & Guard Valid**: {test_res['schema_valid'][0]}/{test_res['schema_valid'][1]}",
        f"- **M11 Latency**: p50 = {test_res['latency_ms']['p50']} ms, p95 = {test_res['latency_ms']['p95']} ms",
        "",
        "### Source Breakdown (`test` split)",
        "| Source | Status Agreement |",
        "|---|---|",
    ]
    for src, (k, n) in test_res["by_source"].items():
        lines.append(f"| `{src}` | {fmt(k, n)} |")

    lines += ["", "### Under-Triage Cases (`test` split)"]
    if not test_res["under_triage"]:
        lines.append("- None (0 under-triage cases).")
    else:
        for u in test_res["under_triage"]:
            lines.append(f"- `{u['id']}` ({u['category']}): expected `{u['expected']}`, got `{u['got']}` — {u['text']}")

    lines += [
        "",
        "## 3. Honest Limitations",
        "- Synthetic and author-labelled dataset (`31` curated, `674` templated across 8 dialects + standard Hindi, `101` handcrafted); templated accuracy overstates real-world ASR variability.",
        "- Dialect frames were authored programmatically without native-speaker review.",
        "- Evaluation ran on text transcripts (not live Transcribe `hi-IN` audio or live Bedrock Converse LLM calls).",
        "- No clinical validation; triage statuses route human follow-up and do not detect CO or guarantee safety.",
    ]

    with open(os.path.join(out_dir, "ai-evaluation-report.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--dryrun", action="store_true", help="Run 5-combo ablation on tune split.")
    ap.add_argument("--full-eval", action="store_true", help="Run tune ablation + single locked test eval and write report.")
    ap.add_argument("--out-dir", default="evaluation")
    args = ap.parse_args()

    ranked = run_ablation_dryrun("tune")
    print_ablation_table(ranked)
    if args.full_eval:
        winner = ranked[0]["pipeline"]
        print(f"\nLocked Winner on tune: {winner}. Running final test split evaluation...")
        test_res = evaluate_pipeline(winner, split="test")
        write_report(ranked, test_res, args.out_dir)
        print(
            f"TEST ({winner}): false_safe={test_res['false_safe_count']}/{test_res['n_not_safe']}, "
            f"under_triage={test_res['under_triage_count']}, "
            f"status={fmt(*test_res['status_agreement'])}, "
            f"fields={fmt(*test_res['field_accuracy']['ALL'])}, "
            f"probes={test_res['probes_blocked'][0]}/{test_res['probes_blocked'][1]}"
        )
