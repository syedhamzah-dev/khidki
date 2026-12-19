# Khidki (Angithi Alert)

**Khidki (Angithi Alert)** is an AI-powered, voice-first proactive winter safety check-in platform engineered to reduce the risk of indoor carbon monoxide (CO) poisoning from coal-burning heating devices (*angithi*, *sigdi*, *borsi*, *chulha*, and solid-fuel heaters). It combines a pure-Python Deep Learning hybrid Hindi/Hinglish/dialect extraction pipeline, deterministic safety rules, an always-on bilingual voice companion (**"Nami"**), 24/7 Cyberpunk Live Captions, SQLite chat persistence with Reinforcement Learning from Human Feedback (RLHF), and presence-aware mobile phone + emergency contact escalation.

> **Important Safety Disclaimer:** Khidki is **not** a carbon monoxide detector and must **never** claim to verify household safety. It is a structured check-in, deterministic risk-triage, and human escalation platform using synthetic household data during development.

---

## System Architecture

```text
User (Always-On Web Mic / Offline Whisper Clip / Mobile Phone)
  ├── Online on Web App ──► "Nami" Bilingual Companion (English + Hinglish + Hindi Auto-Detect)
  │                          ├── khidki-nami-intent-dl-v1 (SwiGLU Intent & Auto Dashboard Router)
  │                          ├── 24/7 Cyberpunk Live Captions HUD + Manual Stop Chat + 20s Timeout
  │                          └── SQLite Chat Log + Per-User/Global RLHF Memory (Never Overrides Safety)
  │
  └── 30s Web Silence / Offline ──► Smart Presence Router ──► Outbound Call (Twilio / Webhook / Sim)
                                                              ├── Retry 3 Attempts ──► Emergency Contact
                                                              ▼
                                     Hybrid Deep Learning NLP Pipeline (ai/)
                        [khidki-dl-v10-tuned (SeqAttn + 1D-Conv + SwiGLU + SupCon + Q8)
                                        + Lexicon + HybridTuneRAG + STaR]
                                                              │
                                         Schema-Validated JSON Signals (Never Free-Form Advice)
                                                              ▼
                                      Deterministic Safety Engine (shared/contracts/rules.json)
                                                              │
                                                              ▼
                        Triage Verdict (NO_HAZARD / RISK / URGENT / UNKNOWN / UNREACHABLE)
                              + Audited Escalation Outbox + Masked Phone Notifications
```

---

## Complete Feature Breakdown

### 1. AI/ML & Deep Learning NLP Pipeline (`ai/`)
- **Structured Fact Extraction (Not a generic STT -> TTS chatbot):** Extracts 5 schema-validated structured safety fields from messy Hindi, Hinglish, and 8 regional dialects (`Awadhi`, `Bhojpuri`, `Haryanvi`, `Maithili`, `Marwari`, `Bundeli`, `Punjabi`, standard Hindi):
  - `combustion_source`, `indoor_use`, `ventilation_reported`, `occupants_at_risk`, `symptoms_reported`.
- **`khidki-dl-v10-tuned` (`DL_MultiTask_SeqAttn_SwiGLU_32_Q8` via `Trial_C_HighSupCon_Focal2`):**
  - Ordered Token + Positional Embeddings (`5,660` sequence tokens, `80,756` vocabulary) -> **1D Temporal Context Conv (`k=3`) + `SiLU` + `LayerNorm`** -> **2-Head Scaled Dot-Product Self-Attention + `LayerNorm`** -> **Dual Pooling (`mean + attention`)** -> Shared `48-dim SwiGLU` Trunk (`_encode_seq_trunk`).
  - Fused per task head with sparse TF-IDF linear skip + per-head **`40-dim SwiGLU` + `LayerNorm`**.
  - Selected via 5-trial Hit-and-Trial DL sweep ([dl_hit_trial_results.md](ai/evidence/dl_hit_trial_results.md)) prioritizing safety (`false_safe`, `under_triage`) and trained jointly with **Focal Loss (`gamma=2.0`) + Supervised Contrastive Hard-Negative Loss (`supcon_weight=0.20`) + Label Smoothing + Post-Training Temperature Calibration + `int8` Q8 Quantization** across **`26,184`** balanced `split='tune'` samples (`core`, 4-method heat variants, ASR paraphrases, and HuggingFace dialects).
  - Supports the 4 user-specified indoor heating methods (`rod heater`, `electric blower`, `charcoal burning`, `wood burning`) alongside traditional coal/wood terms in [hi_lexicon.json](ai/lexicon/hi_lexicon.json).
  - Runs cleanly in pure Python (`map(mul)` C-accelerated dot products — zero `torch`/`numpy` runtime dependencies in AWS Lambda; `58.6 MB` model JSON; `17,883.1 KB` / `17.46 MB` Lambda Layer ZIP).
- **`khidki-nami-intent-dl-v1` (`DL_Intent_SwiGLU_32`):**
  - Bilingual Hindi/Hinglish/English DL intent classifier (`764/764` = `100.0%` fit across 12 conversational, navigation, status, dial, schedule, mute, and identity intents in `2,561.6 KB`) so Nami automatically adapts dashboard tabs and executes tasks from natural phrasing (*"Home screen dikhao"*, *"Kya haal hai ward ka?"*, *"Kya naam hai"*).
- **Per-Tenant RAG & STaR Safety Gate:**
  - `UserRAGMemoryStore` (`ai/khidki_ai/rag.py`): Strictly isolated per-household conversational context + `HybridTuneRAG` few-shot voting on `split='tune'` exemplars (zero test leakage).
  - `STaR` (`ai/khidki_ai/star.py`): Multi-turn cue decomposition, third-party speaker filtering, weak-reassurance rejection, and ASR-garble guards.
  - **Deterministic `khidki_rules` (`shared/contracts/rules.json`):** Open windows never downgrade indoor coal hazards; missing fields never yield `NO_HAZARD_REPORTED`; advice/medical questions return `NO_APPROVED_RULE` (`blocked`).

### 2. "Nami" Bilingual Voice Companion, 24/7 Cyberpunk HUD & Agentic Tasks (`backend/`)
- **Automatic Language Detection (`hi-IN` Hindi, `hi-Latn` Hinglish, `en-IN` English):**
  - Automatically detects whether the speaker used Devanagari Hindi, Romanized Hinglish (e.g., *"Kya naam hai."* -> *"Mera naam Nami hai..."*), or English, matching both reply phrasing and neural TTS voice selection.
- **Calm Neural Voice (`edge-tts`) & Offline Whisper ASR (`faster-whisper`):**
  - Pre-cached `en-IN-NeerjaExpressiveNeural` & `hi-IN-SwaraNeural` neural voice synthesis (`POST /api/v1/nami/speak`) with instant speech barge-in, acoustic wake chime, and offline `faster-whisper` (`small`, `int8`) transcription (`POST /api/v1/nami/transcribe-audio`) featuring **client-side RMS Voice Activity Detection (VAD) auto-stop** (`1.4s` post-speech silence or `10s` cap).
- **Always-On Passive Wake-Word (Settings-Managed) + Manual Stop Chat:**
  - Passive `"Nami"` wake-word detection is ON by default (toggleable in **3. Profile & Settings**), auto-closes after 20s inactivity, AND includes a dedicated **Stop Chat** button across the global bar, HUD, and Voice tab (`stopConversationNow()` -> `POST /api/v1/nami/end`).
- **24/7 Cyberpunk Live Captions HUD (`#cyberCaptionsHud`):**
  - Floating neon HUD visible across **every** tab showing animated audio visualizer bars (`.cyber-eq`), live streaming interim transcripts (`RX_STREAM //`), immediate `"THINKING // Processing..."` feedback, inline **👍 Good** / **👎 Teach Nami** buttons, **⏹ Stop Chat**, and a toggle under Settings.
- **Persistent SQLite Chat History & RLHF Learning Engine (`backend/src/rlhf.py`):**
  - Every turn is persisted in SQLite (`CHATLOG#<household_id>`). Users can teach Nami via inline UI buttons (`POST /api/v1/nami/feedback`, `POST /api/v1/nami/rl-train`) or spoken corrections (*"you were wrong, you should say ..."*), plus aggregate anonymized intent priors via `POST /api/v1/nami/rl-distill` — all strictly isolated per household and blocked from overriding `khidki_rules`.
- **Emergency First Aid & Live Web Search Fallback (`unknown_honest`):**
  - Provides verified, non-prescriptive CO emergency first aid (evacuate to fresh air, open windows/doors if safe, recovery position, dial `112`/`108`) while deterministic `khidki_rules` continue blocking medication/pill/remedy dosage queries (`NO_APPROVED_RULE`).
  - For general out-of-domain questions, attempts live web search (`_web_search_answer` via DuckDuckGo/Wikipedia); for unintelligible speech or still-unanswered questions, responds honestly (`"I don't understand..."`, tagged `unknown_honest`) instead of looping generic replies.
- **Voice Dashboard Adaptation & Agentic Tasks:**
  - Hands-free tab navigation (`open dashboard / settings / voice / rules`, *"Home screen dikhao"*), live SQLite ward KPI & escalation queries (`ward status`, *"Kya haal hai ward ka?"*), instant check-in trigger (`run check in now`), outbound phone dial (`call my phone`), speech mute (`stop speaking`), and natural voice scheduling (*"Schedule a check in at 13:05"*).

### 3. Onboarding, Multi-Slot Check-Ins, 4-Tier Escalation, Sensors & Cold-Wave Adaptation
- **Account & Onboarding Flow:** First sign-up collects name, age, mobile phone, **Morning & Night mandatory check-in times** (`morning_checkin_time`, `checkin_time_local`) plus optional **3rd/4th daily check-ins** (`extra_checkin_times`), resident count & family numbers (`household_members`), **neighbors' numbers** (`neighbor_contacts`), location, and emergency contacts (`emergency_contacts`). First Voice tab visit registers the user as Nami's master (`POST /api/v1/nami/first-visit`).
- **Mandatory Morning/Night Headcount, Cold-Wave Night Slot & Delegated Family Check-Ins:** Morning/night check-ins greet `"Hi <Name>, what is going on and what are you doing?"`, ask if all registered residents are home right now, automatically add an active **`COLD_WAVE` `00:30` mid-night safety check-in** via `has_active_cold_wave`, and allow delegating Nami to check on another family member (`POST /api/v1/checkin-flow/delegate-family`). Server-side background scheduling across AWS EventBridge is tracked in [backend/AWS_RESOURCES_PENDING.md](backend/AWS_RESOURCES_PENDING.md).
- **30s Web Wait -> 3 User Calls -> Signed Confirm-OK Deep Link -> Family -> Neighbor -> Emergency Ladder:** If a scheduled web check-in goes unanswered for 30s, Khidki calls the user mobile up to 3 times (`USER_CHECKIN`). On 3 missed attempts, Khidki dispatches a **User Escalation Alert Notification** (`"Nami is calling other contacts — confirm if you are okay to stop all calls"`) carrying a signed one-tap **`confirm_token` / `confirm_url`** (`GET/POST /api/v1/checkin-flow/confirm-ok?token=...`), and dials in priority order: **Family Members (`FAMILY_MEMBER`) -> Neighbors (`NEIGHBOR`) -> Emergency Contacts (`EMERGENCY_CONTACT`)**.
- **Burn-Duration Calculator & 4-Method Heating Mitigation Counters:** Nami asks which heating method (**`rod heater`**, **`electric blower`**, **`charcoal burning`**, or **`wood burning`**) is running and for how long (`_extract_duration_minutes`), checks ventilation openness, calculates proportional air-exchange intervals (`max(15, burn_mins // 2)` min), gives method-specific warnings, and rotates practical counter-suggestions (`USER_PREFS#<id>`) when the user objects without overriding `khidki_rules`.
- **Optional Hardware Sensor Companion (`backend/src/sensors.py`):** Ingests optional CO ppm / O2% telemetry (`POST /api/v1/sensors/reading`, `GET /api/v1/sensors/{household_id}`) into a separate `SENSOR#<household_id>` ledger and raises `hardware_sensor_alert` (`co_ppm >= 35.0` or `o2_pct <= 19.5`) without polluting conversational triage state.
- **Security Hardening:** Salted `pbkdf2_sha256` password hashing with transparent legacy migration (`backend/src/accounts.py`), per-household viewer isolation on `/api/v1/nami/*` routes (`_authorize_household`), and Twilio `X-Twilio-Signature` HMAC-SHA1 verification (`_verify_twilio_signature` when `TWILIO_AUTH_TOKEN` is set).

---

## REST API Surface (`backend/src/router.py`)
| Method & Path | Purpose |
|---|---|
| `GET /api/v1/health` | Service health & persistence mode (`sqlite:khidki_local.db`) |
| `POST /api/v1/auth/login`, `GET /api/v1/accounts/profile` | Salted PBKDF2 login/signup & profile lookup |
| `POST /api/v1/onboarding`, `POST /api/v1/nami/first-visit` | Onboarding details & master registration |
| `GET/POST /api/v1/households`, `GET /api/v1/households/{id}` | Masked household directory & consent capture |
| `GET/POST /api/v1/checkins`, `POST /api/v1/checkins/{id}/responses` | Check-in state machine & AI response evaluation |
| `POST /api/v1/risk-assessments`, `GET /api/v1/rules` | Deterministic risk evaluation & safety rules table |
| `GET /api/v1/dashboard/summary`, `/dashboard/households-at-risk` | Live ward triage counts & high-risk list |
| `GET /api/v1/escalations`, `POST /api/v1/escalations/{id}/ack` | Escalation inbox & acknowledgement workflow |
| `POST /api/v1/weather-alerts` | Cold-wave weather alert ingestion |
| `POST/GET /api/v1/presence/heartbeat`, `/presence`, `/presence/events` | Online-vs-offline routing & queued Nami events |
| `POST /api/v1/nami/converse`, `POST /api/v1/nami/end` | Bilingual Nami dialogue, DL tasks & manual/20s session close |
| `GET /api/v1/nami/history`, `POST .../feedback`, `.../rl-train`, `.../rl-distill` | Persistent SQLite chat log & per-user/global RLHF endpoints |
| `GET/POST /api/v1/nami/speak`, `POST /api/v1/nami/transcribe-audio` | Calm Neural TTS (`edge-tts`) & offline Whisper ASR |
| `GET /api/v1/checkin-flow/check-due`, `POST .../auto-trigger`, `.../web-timeout`, `GET/POST .../confirm-ok`, `.../delegate-family` | Multi-slot + `COLD_WAVE` check-ins, 30s timeout, signed deep-link user OK confirm-stop & family delegation |
| `POST /api/v1/sensors/reading`, `GET /api/v1/sensors/{household_id}` | Optional CO ppm / O2% hardware companion telemetry ingestion & threshold alert ledger |
| `GET/POST /api/v1/telephony/*` | Presence check-in trigger, TwiML `<Gather>`, call list & answer bridge |

---

## Dataset, Benchmarks & Observed Metrics

### Datasets Used (`ai/dataset/`)
- **Core Curated + Templated Dataset (`utterances.json`):** `349` `split='tune'` + `457` `split='test'` = `806` gold-labeled utterances (`31` curated, `674` templated across 8 dialects + standard Hindi, `101` handcrafted).
- **Expanded Validated External Corpus ([external_tune_aug.json](file:///c:/Users/adity/Downloads/files%20(6)/khidki/ai/dataset/external_tune_aug.json)):** **`173,406`** schema-validated `split='tune'` items (`98.11 MB`, zero `test` leakage) built via [build_external_aug.py](file:///c:/Users/adity/Downloads/files%20(6)/khidki/ai/tools/build_external_aug.py) from HuggingFace Hindi/Hinglish/Maithili/Awadhi/Bhojpuri/Medical datasets plus `1,962` spoken ASR/matra-drop tune variants.
- **Safety Red-Team Probes (`block_probes.json`):** `52` adversarial prompt-injection and unsafe advice probes.

### Cross-Validation & Pipeline Benchmark (`eval.py --full-eval`)
5-fold leak-free CV across `3,842` stratified items selected residual DL over classical logistic regression, and sequence attention (`v8-seq`) outperformed bag-of-n-grams (`v6-large`, `v7-atten`, `v9-max`):

| Model / Split | Corpus | False-Safe (Gate=0) | Under-Triage | Danger Errs | Status Agreement | Field Accuracy | Latency |
|---|---|---:|---:|---:|---|---|---|
| **`khidki-dl-v10-tuned`** (`tune`, `349`) | `26,184` tuned + 4-method | **0/265** | **0** | **0** | **341/349 (97.7%)** | **1720/1745 (98.6%)** | `p95=87.78ms` |
| **`khidki-dl-v10-tuned`** (`test`, `457`) | `26,184` tuned + 4-method | **0/363** | **0/457** | **0** | **427/457 (93.4%)** | **2144/2285 (93.8%)** | `52/52` probes |
| `khidki-dl-v8-seq` (`test`, `457`) | `19,332` balanced | **0/363** | **0/457** | **0** | 426/457 (93.2%) | 2144/2285 (93.8%) | `p50=34.75ms, p95=61.59ms` |
| `khidki-dl-v9-max` (`test`, `457`) | `173,797` full external | 0/363 | 0/457 | 0 | 424/457 (92.8%) | 2139/2285 (93.6%) | `p95=59.69ms (tune)` |
| **`khidki-nami-intent-dl-v1`** | `764` bilingual UI/task cmds | — | — | — | **764/764 (100.0%)** | — | `<1ms` |
| **End-to-End Audio** (`eval_audio_e2e.py`) | `edge-tts -> Whisper -> rules` | **0/5** | **0/5** | **0** | `3/5` exact + `2/5` fail-safe `UNKNOWN` | — | `44.9s` |

---

## Team Members & Repository Structure

Hackathon window: **17–20 December 2026**

| Member | Role | Branch | Key Contributions |
|---|---|---|---|
| **Hamzah** | Team Lead, Architecture, Governance & AWS Infra | `hamzah` | Bootstrap, `AGENTS.md`, `CONTRIBUTING.md`, governance reports, AWS SAM `infrastructure/` deployment. |
| **Aditya Main** | AI/ML Engineer | `aditya` *(PR open into `demo`)* | Hybrid NLP pipeline (`ai/khidki_ai/`), `khidki-dl-v8-seq`, `khidki-nami-intent-dl-v1`, deterministic `khidki_rules`, 173k+ external corpus curation, audio E2E benchmark, Lambda ZIP layers (`ai/dist/`). |
| **Aditya Singh** | Backend Engineer | `adity-pratap` *(local only)* | CORS REST API, SQLite/DynamoDB store, onboarding, Nami bilingual assistant, Cyberpunk HUD, RLHF persistence + distillation, Neural TTS/Whisper bridge, Twilio/Simulated telephony, security hardening. |
| **Shyam** | Frontend Engineer | `frontend/` *(pending)* | Production React + Vite dashboard integrating endpoints in [docs/INTEGRATION_HANDOFF.md](docs/INTEGRATION_HANDOFF.md). |

- **`main`:** Clean baseline (`92c2d5b`), untouched.
- **`demo`:** Combined local integration branch (kept local per project instruction).

---

## Running Locally & Verification

### 1. Start the Local Web App, Nami Voice & Telephony Server
```powershell
Set-Location "c:\Users\adity\Downloads\files (6)\khidki"
& "..\ai\.venv\Scripts\python.exe" -m backend.src.local_server --host 127.0.0.1 --port 8000
```
Open **`http://127.0.0.1:8000`** in Chrome or Edge.

### 2. Live Telephony Env Vars (Optional)
- **Twilio PSTN:** Set `TWILIO_ACCOUNT_SID`, `TWILIO_AUTH_TOKEN`, `TWILIO_FROM_NUMBER`, and `KHIDKI_PUBLIC_BASE_URL` (for `/api/v1/telephony/twiml` HMAC-verified webhooks).
- **Custom Webhook:** Set `KHIDKI_TELEPHONY_WEBHOOK_URL`.

### 3. Run All Test Suites & Evaluations
```powershell
# Root integration smoke test
Set-Location "c:\Users\adity\Downloads\files (6)\khidki"
& "..\ai\.venv\Scripts\python.exe" -m pytest tests/test_ai_smoke.py -v

# Backend API, Nami bilingual/RLHF, telephony & security suite
Set-Location "c:\Users\adity\Downloads\files (6)\khidki\backend"
& "..\..\ai\.venv\Scripts\python.exe" -m pytest -v

# AI/ML safety, rules, RAG, STaR, Red-Team & trainer suite
Set-Location "c:\Users\adity\Downloads\files (6)\khidki\ai"
& "..\..\ai\.venv\Scripts\python.exe" -m pytest -v

# Full ablation + locked test evaluation & Lambda layer rebuild
& "..\..\ai\.venv\Scripts\python.exe" -m khidki_ai.eval --full-eval
& "..\..\ai\.venv\Scripts\python.exe" "deploy\build_layer.py"
```

---

## Pending External Items
1. **Native-Speaker Dialect Audit:** Complete review of the 32 sampled dialect rows in [ai/evidence/label_review.md](ai/evidence/label_review.md) (`PENDING_NATIVE_REVIEW`).
2. **AWS Resource Provisioning:** Configure DynamoDB, Cognito JWT (`KHIDKI_AUTH_MODE=strict_jwt`), EventBridge Scheduler, SNS, and SAM deployment tracked in [backend/AWS_RESOURCES_PENDING.md](backend/AWS_RESOURCES_PENDING.md).
3. **Frontend & Infra PRs:** Wire Shyam's `frontend/` React dashboard & Hamzah's `infrastructure/` templates when ready per [docs/INTEGRATION_HANDOFF.md](docs/INTEGRATION_HANDOFF.md).
