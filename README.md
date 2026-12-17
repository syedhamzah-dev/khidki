# Khidki (Angithi Alert)

Khidki (Angithi Alert) is a proactive winter safety check-in platform designed to reduce the risk of carbon monoxide (CO) poisoning associated with indoor coal-burning heating devices (*angithi* and similar solid-fuel heaters).

> **Important Safety Disclaimer:** Khidki is **not** a carbon monoxide detector and must **never** claim to verify household safety. It is a structured check-in, deterministic risk-triage, and escalation support platform.

## Purpose & Core Capabilities

- **Hindi Voice or Text Check-ins:** Collects structured household check-in inputs in Hindi via voice or text.
- **Structured Extraction:** Uses an LLM strictly to extract structured fields from user responses—never to independently invent safety advice.
- **Deterministic Safety Assessment:** Evaluates extracted signals using officially sourced, deterministic rules (missing responses or open-window claims never automatically classify indoor coal burning as safe; suspected CO exposure triggers an emergency response pathway).
- **Verified Safety Messages & Escalations:** Delivers pre-verified safety guidance and escalation notifications using synthetic test households during development (SNS publication is treated as a dispatch attempt, not guaranteed delivery).
- **Ward-Level Dashboard:** Aggregates anonymized/synthetic check-in status and risk indicators for monitoring.

## Team & Responsibilities

Hackathon window: **17–20 December 2026** (AWS Winter Hackathon).

| Member | Role & Responsibilities |
|---|---|
| **Hamzah** | Architecture, AWS infrastructure, API contracts, integration, version control, CI/CD, QA, and deployment |
| **Aditya Main** | AI/ML, Hindi voice processing, structured response extraction, deterministic safety engine, and rule verification |
| **Aditya Singh** | Backend development |
| **Shyam** | Frontend development and backend assistance |

## Engineering & Development Strategy

- **Primary Implementer:** Antigravity
- **Independent Reviewer:** Codex
- **Final Approver:** Hamzah (architecture, commits, merges, PRs, and deployments)
- **Docker-Free Testing & Packaging:** Local Python unit tests (`pytest`), AWS cloud integration testing, and ZIP-based Lambda deployment via AWS SAM with Lambda-compatible dependencies. Docker and WSL are **not** mandatory local workflow requirements.
- **Windows-to-Linux Dependency Packaging:** AWS Lambda runs on Amazon Linux (`x86_64` / `arm64`). Pure-Python packages and AWS-provided `boto3`/`botocore` package cleanly via ZIP on Windows, whereas dependencies with compiled native extensions (for example `pydantic-core`, `cryptography`, or audio/ML binaries) must be packaged using Linux `manylinux` wheels or built in Linux CI (`ubuntu-latest`) rather than native Windows (`win_amd64`) wheels.
- **Git & GitHub Workflow:**
  - **Tooling:** Standard **Git CLI** (HTTPS with Git Credential Manager / browser-based authentication) is our version-control interface, and the **GitHub website** is used for pull requests and repository administration. GitHub CLI (`gh`) is **not** a mandatory dependency.
  - **Branches:** `main` (stable release), `demo` (integration and testing), `hamzah` (Hamzah's development branch), plus future teammate branches `aditya-main` (AI/ML), `aditya-singh` (backend), and `shyam` (frontend). *(Only `main`, `demo`, and `hamzah` are created during Module 1C.)*
  - **Lifecycle:** Antigravity implements on `hamzah` -> Codex independently reviews -> Hamzah approves changes -> reviewed changes are committed and pushed to `hamzah` -> completed modules are integrated into `demo` via Pull Request -> final tested releases are merged from `demo` into `main`. Individual commits/pushes and initial repository bootstrapping do not require Pull Requests. See [AGENTS.md](AGENTS.md) and [CONTRIBUTING.md](CONTRIBUTING.md).

## Repository Structure

```text
khidki/
├── frontend/             # Frontend web dashboard
├── backend/              # API handlers and backend services
├── ai/                   # Hindi voice/text processing and structured extraction
├── risk_engine/          # Deterministic safety rules and triage engine
├── shared/               # Shared schemas, contracts, and utilities
├── infrastructure/       # AWS SAM templates and deployment configs
├── tests/                # Unit and integration tests
├── data/
│   └── synthetic/        # Synthetic household and test datasets only
├── docs/
│   ├── architecture/     # Architecture diagrams and system design docs
│   ├── api/              # API contracts and payload schemas
│   ├── decisions/        # Architecture Decision Records (ADRs)
│   └── reports/          # Module verification and QA reports
├── scripts/              # Local helper and validation scripts
├── .env.example          # Environment variable template (no real secrets)
├── .gitattributes        # Cross-platform line-ending consistency
├── .gitignore            # Ignored secrets, venvs, caches, and build artifacts
├── AGENTS.md             # AI agent rules, safety constraints, and workflow
├── CONTRIBUTING.md       # Branching, review, and commit conventions
└── README.md             # Project overview
```

## Development Status

- **Module 1A (Local Repository & Engineering Foundation):** Implemented and audited in Module 1B.
- **Module 1C (Repository Finalisation & GitHub Migration):** Finalizing governance and preparing GitHub migration (`main`, `demo`, `hamzah`).
- Application features, API contracts, and AWS infrastructure deployments have **not** started yet.
