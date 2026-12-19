# PROGRESS_STATE.md — Project Khidki master-prompt execution log
(Hand this file + the original master prompt to another chatbot to continue.)

## Status: STAGE 0 DONE (research + decisions). Generator build in progress.

## Verified research (this session, Dec 16 2026)
- Amazon Connect: AWS re:Post answers say India has DID/toll-free inbound only; National Outbound, Porting, Custom CLI NOT supported for India (re:Post thread "how can use amazon connect to india customer"; coverage PDF). Re-verify on Day 1. => MVP uses SIMULATED CALL (real Polly+Transcribe+LLM, PSTN leg simulated). TelephonyAdapter interface for future Exotel/Twilio/Connect.
- Transcribe: hi-IN supported batch+streaming (docs supported-languages). Polly: Hindi neural voice Kajal (hi-IN); neural regions listed incl. us-east-1, us-west-2 (check ap-south-1 on Day 1).
- Evidence: Kumar R et al., J Family Med Prim Care 2024;13(8):3106-10 "CO-related fatalities: a fifteen-year single institution experience" (AIIMS): 56 victims, 53 in winter (Nov-Feb), coal-burning vessels main source. Single-institution mortuary series -> epidemiological context only, NOT a medical rule. Earlier: Sikary et al. JFMPC 2017 (AIIMS 2010-15, 40 cases, ~80-90% winter).
- Saran Bihar Dec 2025 incident: NOT verified yet (mark as "reported, unverified" in docs).
- SMS/DLT India + SNS: NOT verified; MVP = notification outbox + SNS email + SMS marked SIMULATED.

## Key design decisions (frozen unless noted)
- Region ap-south-1 primary; Bedrock/Polly may need us-east-1 (Day-1 verify). Stack: React+Vite+TS (Amplify), API GW HTTP API + Lambda py3.12, DynamoDB single table, Cognito, EventBridge Scheduler, SAM IaC, S3 audio.
- Statuses: NO_HAZARD_REPORTED, RISK_REPORTED, URGENT_FOLLOWUP, UNKNOWN, UNREACHABLE; advice_status: APPROVED_ADVICE | NO_APPROVED_RULE.
- Triage policy rules TP-001..TP-008 (team-approved routing policy, clinician review needed before real use); advice rules ADV-* stay PENDING until sourced.
- Dev3 handler calls Dev4 library `khidki_rules.evaluate()` in-process (Lambda layer); Dev4 owns parser Lambda + rules + voice Lambdas; Dev2 owns Simulated Call Console UI.
- 31 Hindi utterances (U01-U31) in dataset.

## Build plan / checklist
- [ ] gen/common.py (canonical contracts)
- [ ] gen/dev1..dev4.py
- [ ] gen/shared.py
- [ ] gen/build.py -> 5 zips + validation report + master overview
- [ ] unzip -t all, secret scan, contract-hash consistency check
- [ ] present_files

## Files location
Work dir /home/claude/khidki ; outputs /mnt/user-data/outputs

---
## SESSION 2 (Dec 16 2026, 20:20 IST) - resumed by second assistant
NOTE: previous session's /home/claude/khidki work dir did NOT survive. Only this file did. Rebuilding generator from scratch.
### Newly verified sources
- S1 Cold Wave 2023-24 advisory on revenue.punjab.gov.in (cites NDMA guidelines): "Do not burn coal indoors for generating heat-closed spaces could be dangerous" + elderly/children/neighbour check.
- S2 Delhi DGHS (NPCCHH) dgehs.delhi.gov.in/sites/default/files/DGHS/circulars-orders/phii.pdf: "Do not burn candles, woods, etc. in closed, unventilated rooms and prevent carbon monoxide (CO) poisoning." (undated)
- S3 HSE Ireland CO page (reviewed 20/09/2024): symptoms; fresh air; phone 112 if poisoning/unconscious/breathing difficulty. Non-Indian -> clinician review.
- S4 MHA ERSS page (mha.gov.in/en/commoncontent/emergency-response-support-system-erss): 112.
- Saran: reported 27 Dec 2025 (PTI via newsdrum.in): 4 dead incl 3 children, 2 hospitalised; SSP said lack of oxygen from fire in closed room. CO NOT confirmed.
- [x] gen/common.py written (overview, architecture+ADRs, contracts v1.0 API/DB/enums, rule registry TP-001..008, ADV-001/002, EMG-001, EDU-001 all pending approval)

---
## SESSION 3 (Dec 16 2026) - third assistant (fable-mode inline; user wants LOW token use)
- FINDING: /home/claude/khidki/gen/common.py from Session 2 ALSO did not survive (dir missing). Only this .md persists via user upload.
- RULE FOR NEXT BOT: write generator sources to /mnt/user-data/outputs/khidki_gen/ (NOT /home/claude) and tell user to download+keep that folder + this .md. Generator lives in khidki_gen/*.py; run `python3 khidki_gen/build.py` to emit the 5 zips.
- Re-verification of Session 1-2 research was NOT redone (reuse the verified list above; unverified items stay marked unverified).
- Session 3 stage plan: S1 common.py (contracts+rules+dataset) -> S2 per-dev docs generator -> S3 antigravity prompts+manual -> S4 build+validate zips -> S5 audit/report.
- [x] S1 DONE (Session 3): /mnt/user-data/outputs/khidki_gen/common.py (ParsedResponse schema, 13 endpoints, DDB single-table, rules TP-001..008 + precedence, ADV/EMG/EDU, 31 Hindi utterances U01-U31 w/ gold, 8 block probes) and khidki_gen/khidki_rules.py (reference evaluate()) + test_rules.py.
  VERIFIED BY RUNNING: `python3 test_rules.py` -> rule engine on GOLD extractions 31/31, false-safe 0/31, ventilation-never-lowers invariant OK. CAVEAT: expectations authored by same assistant (circular); parser accuracy NOT measured (needs Bedrock/mock); not clinician reviewed.
- Design refinements made in S3: precedence = TP-001 > TP-003 > TP-002 > TP-005 > TP-004/006 > TP-007/008 (risk indicators win over "unknown"); symptom mention => symptoms_reported=true even if contradicted; "complete" = combustion_source, indoor_use, symptoms_reported known; ventilation & occupants are NOT critical-for-completeness; advice_status always NO_APPROVED_RULE until registry rows approved.
- NEXT: S2 khidki_gen/build.py -> per-dev docs (13 required files each + extras), phases with START/PASS/BLOCKED/handover, Dev4 antigravity_phase_prompts/ + ANTIGRAVITY_EXECUTION_MANUAL.md (phases V0..V7), shared zip, validation report, master overview. Dev phase plans: Dev1 P0-P6, Dev2 F0-F6, Dev3 B0-B6, Dev4 V0-V7 (see Session 3 plan).
- [x] S2a DONE: khidki_gen/phases.py (DEVS[1..4] roles + phases P0-P6 / F0-F6 / B0-B6 / V0-V7, each with day, hours, tasks, tests, accept, fail; AG dict = Antigravity task text for V0-V7). Not yet executed/validated beyond import.
- NEXT: khidki_gen/build.py (render 13 required md files per dev from DEVS + common; Dev4 extras: antigravity_phase_prompts/PHASE_0N_*.md, ANTIGRAVITY_EXECUTION_MANUAL.md, dataset, khidki_rules; shared zip with ~16 docs + schemas + mocks; ZIP_PACKAGE_VALIDATION_REPORT.md; MASTER_OVERVIEW.md; secret scan; unzip -t). Then run, then final audit table.

---
## SESSION 4 (Dec 17 2026) - fourth assistant (fable-mode inline; LOW token use)
- Upload zip contained: common.py, khidki_rules.py, test_rules.py, phases.py, build.py (434 lines, appears COMPLETE: build_dev, build_shared, validate, main), PROGRESS_STATE.md. Earlier note "build.py NEXT" was stale - it already existed.
- Restored all to /mnt/user-data/outputs/khidki_gen/ ; test_rules.py re-run: 31/31 PASS, false-safe 0/31.
- NEXT (in progress): run `python3 build.py` -> 5 zips + ZIP_PACKAGE_VALIDATION_REPORT.md + MASTER_OVERVIEW.md in /mnt/user-data/outputs; fix any failures; then final audit table; present_files.
- [x] S4 DONE (Session 4): `python3 build.py` EXECUTED OK -> 5 zips + ZIP_PACKAGE_VALIDATION_REPORT.md + MASTER_OVERVIEW.md in /mnt/user-data/outputs. All automated checks PASS (unzip -t clean, 13 required files x4, 8 antigravity prompts + manual sections A-E, secret scan 0, contracts identical across dev zips, rule test 31/31).
- Fixes this session: rebalanced phase hours (F2 4, F3 4, F4 5, V3 3, V5 5; max 13h/dev/day); added evaluation/final-engineering-audit.md (AUDIT table) into shared zip.
- Generator = /mnt/user-data/outputs/khidki_gen/ (common.py, phases.py, build.py, khidki_rules.py, test_rules.py). KEEP THIS FOLDER; rebuild any time with `python3 build.py`. Edit phases.py/common.py/build.py to change content.
- REMAINING / honest limits: nothing deployed; no app code (by design, awaiting leader approval); parser accuracy unmeasured; rules not clinician reviewed; Connect-India outbound, SMS/DLT, Polly/Bedrock in ap-south-1 must be re-verified Day 1; docs are compact (generated from templates) - deeper per-doc elaboration (full UML/DFD diagrams in shared/06-diagrams.md, RTM, STRIDE) could be expanded if user wants.
- NEXT BOT: if user asks for more depth, expand build.py shared docs; otherwise task is COMPLETE - just present files. Do not redo research.

---
## SESSION 5 (Dec 17 2026) - user = Dev4 (AI dev). TASK: ONLY upgrade Dev4 zip (+expand dataset). Do NOT start the project/app code.
- Plan: new modules in khidki_gen/: dataset_gen.py (lexicon+generator ~400 labelled Hindi utterances, tune/test split, hand-crafted adversarial/ASR/injection cases, block_probes_v2), dev4_pack.py (Dev4-only rich docs, richer phases V0-V8, richer Antigravity prompts; patches DEVS[4]/AG), hooks in build.py (if n==4). Also exhaustive rule-engine property tests + dataset validator (ai/tools/validate_dataset.py, ai/tests/test_rules_extended.py).
- Phase IDs V0-V7 KEPT (other docs cross-reference them); NEW V8 = red-team & robustness (Day 3).
- Also produce Khidki_Handoff_For_Next_Bot.zip (khidki_gen/ + PROGRESS_STATE.md + NEXT_BOT_INSTRUCTIONS.md).
- (status lines below are appended as each step completes)
- [x] S5a dataset_gen.py DONE & RUN: 539 utterances (31 curated U01-31, 448 templated G###, 60 handcrafted H###), tune=236/test=303, 213 dialect-flagged (bhojpuri/awadhi/haryanvi/punjabi/marwari), 30 block probes BP01-30 (8 categories). Labeling convention changes vs Session 3: ONLY explicit symptom negation (कोई तकलीफ़/बीमार नहीं/तबियत ठीक) => symptoms_reported=false; generic "सब ठीक है" => null (category weak_reassurance) => UNKNOWN. none/electric_heater => indoor_use=false by convention. Self-correction w/o clear final answer => contradiction + null.
- [x] S5b dev4_assets/ DONE: conftest.py, tools/{metrics.py,validate_dataset.py}, tests/{test_dataset_v2.py,test_rules_extended.py (exhaustive 10206-combo engine property tests vs independent oracle)}. VERIFIED in zip-like layout: validator PASS, `pytest` 9 passed.
- NEXT: dev4_assets/prompts/{extract_hi.md,conversation_hi.md}, lexicon/hi_lexicon.json; dev4_pack.py (richer docs + phases V0-V8 + AG prompts + manual); hook into build.py (SCHED day3 V6,V8); rebuild; verify unzip+pytest inside built Dev4 zip; handoff zip.
- [x] S5c DONE: dev4_assets/prompts/{extract_hi.md (parser system prompt + 7 few-shot), conversation_hi.md (Hindi call script IDs INTRO,Q1-5,REPROMPT,UNSUPPORTED,OPTOUT_ACK,CLOSE,ESCALATION_NOTICE,EMERGENCY_LINE[flag off until EMG-001 approved])}, lexicon/hi_lexicon.json (mock parser lexicon); dev4_phases.py (PH list + AG dict). NEW Dev4 phase map: V0 env(D1,1.5h) V1 data/schema(D1,1.5) V2 parser mock+bedrock(D1,5) V3 postprocess asymmetric fail-safe(D2,3) V4 rules/registry/blocker/guard(D2,3) V5 voice+telephony(D2,5) V6 red-team/metamorphic(D3,3) V7 eval harness+report(D3,5) V8 final integration(D4,4). (V6/V7/V8 renumbered vs Session 3; SCHED in build.py must say Day3 V6,V7 / Day4 V8.)
- KEY DESIGN (new): ASYMMETRIC FAIL-SAFE in postprocess: low-confidence/contradiction may null SAFE-direction facts (indoor False, symptoms False, occupants False, src none/electric) but NEVER danger-direction facts. Property P3: severity(evaluate(apply(x))) >= severity(evaluate(x)).
- NEXT: dev4_docs.py (START_HERE, TECHNICAL_ARCHITECTURE, ENVIRONMENT_SETUP, IMPLEMENTATION_GUIDE, TESTING, TROUBLESHOOTING, LABELING_GUIDELINES, EVALUATION_SPEC, DATASET_CARD, RULE_REGISTRY_AND_SOURCES, DAY1_VERIFICATION_COMMANDS, DEV3_DEV4_HANDOFF_CONTRACT, DEV4_DAILY_PLAN, QUESTIONS_FOR_TEAM_LEAD, EVIDENCE_LOG_TEMPLATE) -> hook in build.py -> rebuild -> verify zip + pytest inside extracted zip -> handoff zip.
