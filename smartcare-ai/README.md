# 🏥 SmartCare AI

A production-quality **Streamlit** healthcare portal with a **multi-agent AI
assistant** powered by the Anthropic **Claude** API. Members can review their
insurance, check coverage, find providers, manage appointments, view billing,
read care instructions, upload documents, and chat with an AI assistant that
answers using **only their own scoped data**.

> 📋 **Judges:** see **[SUBMISSION.md](SUBMISSION.md)** (criteria mapping) and
> **[DEMO.md](DEMO.md)** (5-minute demo script). Run `pytest -q` for 32 passing
> tests — **no API key required**.

## Features

- **Auth & session management** — login gated, per-member session state.
- **Insurance** — plan, cost-sharing, policy details.
- **Coverage Checker** — search a procedure/CPT and see coverage + estimates.
- **Provider Search** — filter by specialty, hospital, city, or plan.
- **Appointments** — view / book / reschedule / cancel (persisted to CSV).
- **Billing** — invoices, balances, payment-plan recommendations.
- **Care Instructions** — structured, per-visit clinical plans.
- **Documents** — upload & manage records (bills, discharge summaries, etc.).
- **AI Assistant** — intent classification → specialist agent, grounded in a
  **patient-scoped context**.

## Architecture

Clean, layered, and framework-agnostic where it matters:

```
smartcare-ai/
├── app.py                      # Entry: logging, theme, auth gate, navigation
├── requirements.txt
├── README.md
├── DEPLOYMENT.md               # Streamlit Cloud guide
├── .env.example / .gitignore
├── .streamlit/config.toml      # Theme + navigation settings
│
├── backend/                    # Pure Python (NO Streamlit imports)
│   ├── config.py               # Paths, env-driven settings, validation
│   ├── models.py               # Domain models (User)
│   ├── repositories/           # Data access (users, members, healthcare,
│   │                           #   appointments, documents)
│   └── services/               # Business logic
│       ├── auth_service.py
│       ├── billing_service.py
│       └── context_builder.py  # ⭐ patient-scoped context for the LLM
│
├── agents/                     # Multi-agent AI system (OOP + SOLID)
│   ├── intents.py              # Intent enum + descriptions
│   ├── base_agent.py           # Abstract agent (DI'd Claude responder)
│   ├── *_agent.py              # 7 specialist agents (one per file)
│   ├── intent_classifier.py    # Detects intent via Claude
│   ├── intent_router.py        # Intent → agent registry (+ fallback)
│   └── agent_manager.py        # Composition root: classify → route → reply
│
├── utils/                      # Streamlit-layer + cross-cutting helpers
│   ├── auth.py                 # Session state, login/logout, route guard
│   ├── ui.py                   # Theme CSS + reusable components
│   ├── claude_client.py        # Reusable Anthropic client (singleton)
│   ├── logging_config.py       # Centralized logging
│   └── validation.py           # Input validators
│
├── pages/                      # Streamlit screens (via st.navigation)
└── data/                       # Sample CSV datasets (shipped with the app)
```

### Design principles

- **SOLID** — each agent/service/repository has one responsibility; the
  router/manager depend on the `BaseAgent` abstraction (LSP/DIP); new agents
  are added by subclassing + one route entry (OCP).
- **Separation of concerns** — `backend/` is UI-agnostic; `utils/` bridges to
  Streamlit; `pages/` is presentation only.
- **Dependency injection** — Claude access is injected into agents and the
  classifier as a `responder`; repositories are injected into services. This
  keeps everything testable offline (no live API needed for unit tests).
- **The Anthropic client is initialized once** ([utils/claude_client.py](utils/claude_client.py))
  and reused everywhere — agents never construct it.

## Patient Context Builder (data isolation + token efficiency)

Before any assistant request, [backend/services/context_builder.py](backend/services/context_builder.py)
assembles a **compact block containing only the logged-in patient's** records:

- Insurance details · Coverage information · Provider information
- Upcoming appointments · Billing details · Care instructions

Only this scoped context is embedded in the prompt (inside a
`<patient_context>` block on the specialist agent, **not** the classifier).
Accounts with no member record (e.g. admins) send **no** patient data. Lists
are capped, so prompts stay small.

## Setup

```bash
python -m venv .venv
.venv\Scripts\activate           # Windows (PowerShell: .venv\Scripts\Activate.ps1)
# source .venv/bin/activate      # macOS / Linux

pip install -r requirements.txt
cp .env.example .env             # then set ANTHROPIC_API_KEY
```

## Running

```bash
streamlit run app.py
```

Open the app, then log in with a demo account.

## Authentication & demo data

Login is backed by `data/users.csv` (SHA-256 password hashes). Protected pages
call `utils.auth.require_member()`.

**Demo credentials** — all sample users share the password `Health@123`:

| Username      | Role     | Notes                          |
|---------------|----------|--------------------------------|
| `jsmith`      | member   | Full member data               |
| `awilliams`   | member   | Has an outstanding balance     |
| `dr.chen`     | provider | Non-member account             |
| `admin.karen` | admin    | No patient data sent to the AI |

On login, `st.session_state` holds: `logged_in`, `patient_id`, `member_id`,
`member_name`, `username`, `role`.

## Testing

The full suite runs **offline** (LLM calls are faked; no API key needed):

```bash
pip install -r requirements-dev.txt
pytest -q            # 32 tests: auth, repositories, context isolation, agent routing
```

Coverage includes authentication, member-scoped data access, appointment/document
persistence, **patient-context data-isolation (no cross-patient leakage)**, and
the intent-classification → routing pipeline.

## Business value

- **Payers** — self-service coverage checks, benefit explanations, and payment-plan
  guidance that deflect routine call-center volume.
- **Providers** — appointment self-management and care-instruction reinforcement to
  cut no-shows and post-visit confusion.
- The repository layer is the seam to swap sample CSVs for a real claims/EHR backend
  without changing the UI or agents.

## Deployment

See [DEPLOYMENT.md](DEPLOYMENT.md) for a step-by-step Streamlit Community Cloud
guide (push to GitHub → set `ANTHROPIC_API_KEY` in Secrets → deploy `app.py`).

## Configuration

All runtime configuration is environment-driven (loaded from `.env` via
`python-dotenv` in [backend/config.py](backend/config.py)):

| Variable            | Default            | Purpose                         |
|---------------------|--------------------|---------------------------------|
| `ANTHROPIC_API_KEY` | *(required for AI)*| Claude API key                  |
| `MODEL_NAME`        | `claude-opus-4-8`  | Model for the assistant         |
| `MAX_TOKENS`        | `2048`             | Max tokens per reply            |
| `LOG_LEVEL`         | `INFO`             | Logging verbosity               |

## Security notes

- The API key is **never** hardcoded — it is read from the environment.
- Password hashing is unsalted SHA-256 for demo purposes only; use a salted
  KDF (bcrypt / scrypt / Argon2) for real deployments.
- Sample data is fictional. Do not store real PHI without a proper datastore,
  encryption, and access controls.
