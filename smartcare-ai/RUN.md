# SmartCare AI — How to Run

## What you need

- **Python 3.10+** (on Windows, use the `py` command)
- **pip** (comes with Python)
- An **Anthropic API key** — only for the AI Assistant page. Everything else works without it.

---

## Setup (do once)

Run these from the project folder:

```powershell
# 1. Create and activate a virtual environment
py -m venv .venv
.venv\Scripts\Activate.ps1        # macOS/Linux: source .venv/bin/activate

# 2. Install dependencies
pip install -r requirements.txt

# 3. Create your .env file
Copy-Item .env.example .env       # macOS/Linux: cp .env.example .env
```

Open `.env` and paste your key on one line:

```
ANTHROPIC_API_KEY=sk-ant-your-key-here
```

---

## Run

```powershell
streamlit run app.py
```

Then open **http://localhost:8501** and log in:

- **Username:** `jsmith`
- **Password:** `Health@123`

Press **Ctrl+C** in the terminal to stop the app.

---

## Try it out

- **Home** — dashboard with your key info
- **Coverage Checker** — type `MRI` or a CPT code like `73721`
- **Appointments** — book, reschedule, or cancel a visit
- **Billing** — view balance and payment plan
- **AI Assistant** — ask "What does my plan cover for an MRI?"

Other demo logins (same password `Health@123`): `awilliams` (has a balance),
`admin.karen` (admin).

---

## Run the tests (optional, no API key needed)

```powershell
pip install -r requirements-dev.txt
pytest -q
```

Expected: **32 passed**.

---

## Troubleshooting

**"Missing ANTHROPIC_API_KEY" error**
Your `.env` was added after the app started. Stop the app (Ctrl+C) and run
`streamlit run app.py` again — a browser refresh is not enough.

**My changes / key don't show up**
An old app may still be using port 8501. Kill it and restart:
```powershell
Get-Process python,streamlit -ErrorAction SilentlyContinue | Stop-Process -Force
streamlit run app.py
```

**Only the Home page appears (no menu)**
Make sure `.streamlit/config.toml` has `showSidebarNavigation = true`, then restart.

**`python` not found (Windows)**
Use `py` instead (e.g. `py -m venv .venv`).

**Port already in use**
Run on another port: `streamlit run app.py --server.port 8502`.

---

More docs: [README.md](README.md) · [DEMO.md](DEMO.md) · [DEPLOYMENT.md](DEPLOYMENT.md)
