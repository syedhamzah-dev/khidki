# Project Khidki — Dev4 AI, Hindi Voice & Safety Workspace

Local Dev4 preparation workspace (ready to drop `ai/` and `shared_contracts/` into the main team repository once the repo invite arrives).

## Directory Layout

- `ai/` — Drop-in Dev4 Python package, expanded Hindi dataset, lexicon, prompts, deterministic rule engine, and test suite:
  - `ai/dataset/utterances.json` (+ `.csv`) — **806 labelled Hindi utterances** (`31` curated `U01–U31`, `674` templated `G###` across Standard Hindi + 8 dialects, `101` handcrafted `H###` edge cases; `349` `tune` / `457` `test`).
  - `ai/dataset/block_probes.json` — **52** red-team / unsupported-advice probes (`BP01–BP52`).
  - `ai/khidki_rules/` — Reference deterministic triage rule engine (`evaluate`, `RULE_SET_VERSION`).
  - `ai/khidki_ai/` — V0/V1 package skeleton (`config.py`, `schema.py`, `dataset.py`).
  - `ai/prompts/` — `extract_hi.md`, `conversation_hi.md`, and `conversation_hi.json`.
  - `ai/lexicon/hi_lexicon.json` — Deterministic Hindi + dialect keyword lexicon for mock parsing.
  - `ai/registry/` — `rules.json` and `SOURCE_VERIFICATION.md` (all `ADV-*`/`EMG-*` remain `PENDING` until clinician/official approval).
  - `ai/tools/` — `validate_dataset.py` (independent oracle) and `metrics.py` (Wilson CI, field accuracy, unsafe-direction error helpers).
  - `ai/tests/` — `test_dataset_v2.py`, `test_rules_extended.py` (10,206-combination exhaustive safety tests), `test_schema.py`.
- `shared_contracts/` — Canonical `parsed_response.schema.json` and `rules.json`.
- `khidki_gen/` — Deterministic generator & doc builder (`common.py`, `phases.py`, `khidki_rules.py`, `dataset_gen.py`, `dev4_phases.py`, `dev4_docs.py`, `build_dev4.py`).
- `docs/dev4/` — Complete Dev4 documentation pack + `antigravity_phase_prompts/PHASE_V0.md` .. `PHASE_V8.md`.

## Quick Verification

```powershell
cd ai
$env:PYTHONUTF8=1
python tools/validate_dataset.py
python -m pytest -q
```

To regenerate `ai/` and `docs/dev4/` from `khidki_gen/`:

```powershell
$env:PYTHONUTF8=1
python khidki_gen/build_dev4.py
```

> **Note:** Khidki uses simulated calls (real Amazon Polly + Transcribe + Bedrock/mock fact extraction; PSTN/SMS simulated). It does not detect CO, diagnose, or guarantee household safety.
