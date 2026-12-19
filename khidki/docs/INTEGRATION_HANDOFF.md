# Frontend (Shyam) & Infrastructure (Hamzah) Integration Handoff

## 1. Frontend Integration Guide (for Shyam — `frontend/`)

The backend exposes a CORS-enabled REST API (default local URL: `http://127.0.0.1:8000`, prefix `/api/v1`).

### Auth Headers
- **AWS Deployed (Cognito JWT):** `Authorization: Bearer <id_or_access_jwt>`
- **Local Dev Mode (`KHIDKI_AUTH_MODE=local_dev`):**
  - `X-Khidki-Role`: `ward_admin` | `asha` | `neighbour` | `viewer` | `scheduler` | `call_adapter`
  - `X-Khidki-User`: operator identifier string

### Key Endpoints for React + Vite Dashboard
| Action | Method & Path | Sample Payload / Query |
|---|---|---|
| Health check (public) | `GET /api/v1/health` | — |
| Ward summary KPIs | `GET /api/v1/dashboard/summary?ward_id=WARD-DEMO-1` | Returns counts for `URGENT_FOLLOWUP`, `RISK_REPORTED`, `UNKNOWN`, `UNREACHABLE`, `NO_HAZARD_REPORTED` |
| Households at risk | `GET /api/v1/dashboard/households-at-risk?ward_id=WARD-DEMO-1` | Priority-sorted list with masked phone + rule IDs |
| Households list / create | `GET /api/v1/households`, `POST /api/v1/households` | `{"household_id","ward_id","phone","consent":{"call":true,"neighbour":true,"asha":true}}` |
| Escalations & Ack | `GET /api/v1/escalations`, `POST /api/v1/escalations/{id}/ack` | `{"status":"ACKNOWLEDGED"}` or `{"status":"CLOSED"}` |
| Web Presence Heartbeat | `POST /api/v1/presence/heartbeat` | `{"household_id":"USER-9450094921","online":true}` |
| Poll Scheduled In-App Prompts | `GET /api/v1/presence/events?household_id=USER-9450094921` | Returns pending `Nami` check-in prompts when user is online |
| Converse with "Nami" | `POST /api/v1/nami/converse` | `{"household_id":"USER-9450094921","utterance":"Nami, कमरे में अंगीठी है","checkin_id":null,"end_conversation":false}` |
| Smart Check-in Trigger | `POST /api/v1/telephony/trigger-checkin` | Routes to `WEB_APP_NAMI` if online, else `OUTBOUND_CALL` |
| Mobile Call Answer / Webhook | `POST /api/v1/telephony/calls/{call_id}/answer` | `{"transcript":"..."}` or `{"no_answer":true}` |
| Rules & Audit | `GET /api/v1/rules`, `GET /api/v1/audit`, `GET /api/v1/notifications` | Read-only observability |

---

## 2. Infrastructure Integration Guide (for Hamzah — `infrastructure/`)

1. **AI Lambda Layers (`ai/deploy/snippet.yaml` & `ai/deploy/build_layer.py`)**:
   - `KhidkiRulesLayer`: `ai/dist/khidki_rules_layer.zip` (`python/khidki_rules`, `python/registry`)
   - `KhidkiAiLayer`: `ai/dist/khidki_ai_layer.zip` (`python/khidki_ai`, `python/models`, `python/prompts`, `python/lexicon`, `python/dataset`, `shared/contracts`)
   - `schema.py` includes a pure-Python fallback validator so `jsonschema` is not required in Lambda.
2. **Backend Single-Table DynamoDB Schema (`khidki-main`)**:
   - Primary Key: `PK` (String), `SK` (String)
   - `GSI1`: `GSI1PK` (`WARD#<ward_id>`), `GSI1SK` (`TONIGHT#<YYYY-MM-DD>#<STATUS>#<household_id>`)
   - All pending AWS resources (DynamoDB, Cognito, EventBridge Scheduler, SNS, CloudWatch, Twilio/Exotel env vars) are listed in `backend/AWS_RESOURCES_PENDING.md`.
