# Project Khidki — Phase 8 AI Integration Contract Guide (`v2.0`)

This document defines the boundary between the **AI/ML Intelligence Stack (`ai/`)** and the **Backend & Frontend (`backend/`, `frontend/`)**.

## 1. Architectural Ownership Boundary
- **AI Layer (`AiInferenceAdapter`):** Produces structured field extractions (`ParsedResponse v1.0`), verbatim `evidence_spans`, confidence & uncertainty, processing latency, error/fallback telemetry, and optional dual-lane Nami conversational text.
- **Backend Layer (`backend/src/responses.py` & `router.py`):** Owns user auth, household storage/DynamoDB/SQLite persistence, scheduling, telephony calls, `validate_parsed_response`, and authoritative final triage via `khidki_rules.evaluate` (`evaluate_and_persist`).
- **Frontend Layer (`frontend/`):** Owns UI rendering and displays backend-returned triage + AI evidence spans; must **never** load model JSON files directly or compute hazard verdicts in the browser.

---

## 2. Standard Inference Envelope (`AiInferenceAdapter.infer`)

```json
{
  "contract_version": "2.0",
  "model_version": "khidki-dl-v11-contextual",
  "request_id": "REQ-...",
  "tenant_id": "HH-001",
  "structured_extraction": {
    "household_id": "HH-001",
    "combustion_source": "charcoal",
    "indoor_use": true,
    "ventilation_reported": "closed",
    "occupants_at_risk": true,
    "symptoms_reported": null,
    "confidence": 0.9,
    "uncertain_fields": ["symptoms_reported"],
    "extraction_status": "partial",
    "flags": [],
    "transcript": "..."
  },
  "confidence": 0.9,
  "uncertain_fields": ["symptoms_reported"],
  "extraction_status": "partial",
  "evidence_spans": [
    {"field": "combustion_source", "value": "charcoal", "evidence": "कोयला", "start": 11, "end": 16, "confidence": 0.9}
  ],
  "processing_latency_ms": 24.5,
  "model_error_status": "ok",
  "conversational_response": null,
  "dashboard_modules": {}
}
```

### Error & Fallback Guarantees (`model_error_status`)
- `ok`: Full pipeline succeeded cleanly.
- `corrupted_model_fallback`: Model JSON missing or malformed; adapter falls back deterministically to `E_hybrid_rag_star` rules+RAG+STaR without throwing.
- `timeout_fallback`: Extractor exceeded `timeout_ms`; fails safe to `extraction_status="failed"` (`UNKNOWN` via `khidki_rules`).
- `malformed_response_fallback`: Extractor returned invalid types, invalid enum values, or forbidden triage/advice keys; stripped/rejected safely to `failed`.
- `failed_input`: Empty or silent transcript (`flags=["no_response"]`).

---

## 3. Mapping to Dashboard Workflows

| Dashboard Area | Consumed Adapter Fields | Backend / UI Responsibility |
|---|---|---|
| **Household Monitoring** | `dashboard_modules.household_monitoring` + `structured_extraction` | Backend joins with household profile & renders monitoring table. |
| **Risk Assessment** | `structured_extraction` (passed to `evaluate_and_persist`) + `evidence_spans` | Backend executes `khidki_rules.evaluate` and persists verdict. |
| **Reports & Analytics** | `analytics_telemetry` (`model_version`, `confidence`, `latency_ms`, `model_error_status`) | Backend aggregates cohort distributions and audit metrics. |
| **Voice Check-ins (Nami)** | `conversational_response` (`DialogueManager`) + `structured_extraction` | Backend handles WebAudio/Whisper/Polly/Twilio transport. |
| **ASHA Field Follow-up** | `dashboard_modules.asha_followup_hint` (`human_review_recommended`, `uncertain_count`) | Backend assigns ASHA visits and queues escalations. |
| **Winter Weather Monitoring** | `dashboard_modules.weather_context_hint` (`priority_boost`, `invented_sensor_readings=false`) | Backend ingests weather alerts & schedules cold-wave check-ins. |
