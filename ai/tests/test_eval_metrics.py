# -*- coding: utf-8 -*-
"""Unit tests for tools.metrics (wilson, field_accuracy, unsafe_direction_errors) and eval severity."""
from khidki_ai.dataset import load_benchmark_suite, load_items
from khidki_ai.eval import SEVERITY
from tools.metrics import (
    calibration_metrics,
    field_accuracy,
    fmt,
    lexicographic_rank_key,
    per_field_prf1,
    unsafe_direction_errors,
    wilson,
)
from tools.validate_dataset import check as check_dataset


def test_wilson_known_bounds():
    assert wilson(0, 0) == (0.0, 0.0)
    lo, hi = wilson(10, 10)
    assert 0.70 < lo < 0.75 and abs(hi - 1.0) < 1e-9
    assert "0/0" in fmt(0, 0)


def test_field_accuracy_and_unsafe_direction_errors():
    golds = [
        {
            "combustion_source": "coal_brazier",
            "indoor_use": True,
            "ventilation_reported": "closed",
            "occupants_at_risk": True,
            "symptoms_reported": True,
        }
    ]
    preds = [
        {
            "combustion_source": "none",
            "indoor_use": False,
            "ventilation_reported": "closed",
            "occupants_at_risk": False,
            "symptoms_reported": False,
        }
    ]
    fa = field_accuracy(golds, preds)
    assert fa["ALL"] == (1, 5)
    errs = unsafe_direction_errors(golds[0], preds[0])
    assert set(errs) == {"symptom_missed", "indoor_missed", "occupants_missed", "combustion_denied"}


def test_severity_ordering():
    assert SEVERITY["URGENT_FOLLOWUP"] > SEVERITY["RISK_REPORTED"] > SEVERITY["UNKNOWN"] > SEVERITY["NO_HAZARD_REPORTED"]
    assert SEVERITY["UNREACHABLE"] == SEVERITY["UNKNOWN"]


def test_macro_f1_calibration_and_lexicographic_rank():
    golds = [
        {"combustion_source": "charcoal", "indoor_use": True, "ventilation_reported": "closed", "occupants_at_risk": True, "symptoms_reported": True},
        {"combustion_source": "none", "indoor_use": False, "ventilation_reported": "open", "occupants_at_risk": False, "symptoms_reported": False},
    ]
    prf = per_field_prf1(golds, golds)
    assert prf["ALL_macro_f1"] == 1.0
    cal = calibration_metrics([(0.9, 1), (0.1, 0)])
    assert abs(cal["brier_score"] - 0.01) < 1e-6 and abs(cal["ece"] - 0.1) < 1e-6

    safe_lower_acc = {
        "probes_blocked": (52, 52), "schema_valid": (10, 10), "status_agreement": (8, 10),
        "field_accuracy": {"ALL": (40, 50)}, "danger_direction_errors": 0, "false_safe_count": 0,
        "under_triage_count": 0, "over_triage_count": 2, "field_macro_f1": 0.82,
        "confusion": {"URGENT_FOLLOWUP": {"URGENT_FOLLOWUP": 5}, "RISK_REPORTED": {"RISK_REPORTED": 3}},
        "latency_ms": {"p95": 50.0},
    }
    unsafe_higher_acc = {
        **safe_lower_acc, "status_agreement": (9, 10), "false_safe_count": 1, "over_triage_count": 0,
    }
    assert lexicographic_rank_key(safe_lower_acc) > lexicographic_rank_key(unsafe_higher_acc)


def test_phase2_disjoint_benchmarks_valid_and_leak_free():
    base_texts = {it["text"].strip().lower() for it in load_items() if it["text"].strip()}
    for suite in ("eval_real_lang", "eval_asr_noisy", "eval_ood"):
        items = load_benchmark_suite(suite)
        assert len(items) >= 12
        assert check_dataset(items, allowed_splits=(suite,)) == []
        for it in items:
            assert it["split"] == suite
            assert it["text"].strip().lower() not in base_texts
