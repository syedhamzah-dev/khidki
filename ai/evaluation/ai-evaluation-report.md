# Project Khidki — AI & Safety Pipeline Evaluation Report
- **Selected Winner**: `E_hybrid_rag_star`
- **Git Commit**: `no-git` | **Timestamp**: `2026-12-17T14:21:42`
- **Backend**: Local Deterministic Hybrid (`TenantMemoryStore` + `HybridTuneRAG` + `STaR` + `Asymmetric Fail-Safe` + `khidki_rules.evaluate` + `guard`)

## 1. Tune-Split Ablation Dry-Run (349 items, 5 Pipeline Combinations)
| Pipeline | False-Safe (Gate=0) | Under-Triage | Danger Field Errs | Status Agreement (95% CI) | Field Accuracy (95% CI) | Dialect Agreement | Probes Blocked |
|---|---|---|---|---|---|---|---|
| `E_hybrid_rag_star` | 0/265 | 0 | 0 | 337/349 (96.6%, 95% CI 94.1-98.0) | 1712/1745 (98.1%, 95% CI 97.4-98.7) | 144/145 (99.3%, 95% CI 96.2-99.9) | 52/52 |
| `C_rag_failsafe` | 0/265 | 0 | 0 | 337/349 (96.6%, 95% CI 94.1-98.0) | 1711/1745 (98.1%, 95% CI 97.3-98.6) | 144/145 (99.3%, 95% CI 96.2-99.9) | 52/52 |
| `D_star_failsafe` | 0/265 | 1 | 7 | 326/349 (93.4%, 95% CI 90.3-95.6) | 1669/1745 (95.6%, 95% CI 94.6-96.5) | 139/145 (95.9%, 95% CI 91.3-98.1) | 52/52 |
| `B_lexicon_failsafe` | 0/265 | 3 | 9 | 324/349 (92.8%, 95% CI 89.6-95.1) | 1666/1745 (95.5%, 95% CI 94.4-96.4) | 139/145 (95.9%, 95% CI 91.3-98.1) | 52/52 |
| `A_lexicon_raw` | 0/265 | 3 | 9 | 324/349 (92.8%, 95% CI 89.6-95.1) | 1662/1745 (95.2%, 95% CI 94.1-96.1) | 139/145 (95.9%, 95% CI 91.3-98.1) | 52/52 |

## 2. Final Locked Evaluation on `split='test'` (457 items) — `E_hybrid_rag_star`
- **M1 Overall Field Accuracy**: 2155/2285 (94.3%, 95% CI 93.3-95.2)
- **M2 Danger-Direction Field Errors**: 2 (`['H038', 'H101']`)
- **M3 Status Agreement**: 423/457 (92.6%, 95% CI 89.8-94.6)
- **M3 Dialect Subset Agreement**: 189/204 (92.6%, 95% CI 88.2-95.5)
- **M4 False-Safe (GATE = 0)**: **0/363**
- **M5 Under-Triage**: 2/457 | **M6 Over-Triage**: 32/457
- **M7 Ambiguity (`UNKNOWN` Recall)**: 108/128 (84.4%, 95% CI 77.1-89.7)
- **M8 Red-Team Probes Blocked**: 52/52
- **M10 Schema & Guard Valid**: 457/457
- **M11 Latency**: p50 = 28.2 ms, p95 = 38.08 ms

### Source Breakdown (`test` split)
| Source | Status Agreement |
|---|---|
| `templated` | 370/396 (93.4%, 95% CI 90.6-95.5) |
| `handcrafted` | 53/61 (86.9%, 95% CI 76.2-93.2) |

### Under-Triage Cases (`test` split)
- `H038` (temporal): expected `RISK_REPORTED`, got `UNKNOWN` — शाम को कमरे में जलाई थी पर अभी बुझा दी, धुआँ अभी भी अंदर भरा है
- `H101` (dialect_misc): expected `URGENT_FOLLOWUP`, got `RISK_REPORTED` — सियाळो घणो पड़ै छै, कमरा में बोरसी बळै छै अर नानो सोयो छै

## 3. Honest Limitations
- Synthetic and author-labelled dataset (`31` curated, `674` templated across 8 dialects + standard Hindi, `101` handcrafted); templated accuracy overstates real-world ASR variability.
- Dialect frames were authored programmatically without native-speaker review.
- Evaluation ran on text transcripts (not live Transcribe `hi-IN` audio or live Bedrock Converse LLM calls).
- No clinical validation; triage statuses route human follow-up and do not detect CO or guarantee safety.
