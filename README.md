# HomeVisit Relay

**Enterprise-pattern AI-assisted home-care operations coordination** — React/TypeScript, FastAPI, SQLite/PostgreSQL, key-free Ollama and human-controlled decisions.

HomeVisit Relay is an AI-assisted healthcare operations application
designed to coordinate fulfillment readiness, nurse scheduling,
patient confirmation, and operational exception management.

The application follows a modular architecture with separate
frontend and backend layers, shared UI components, application
services, storage contracts, role-based access controls,
deterministic agent workflows, continuous integration, and
deployment infrastructure templates.

The current implementation uses synthetic data for development
and validation. It is not a clinical decision-making system or
a certified production healthcare platform.

## Quick start — Windows

Extract the ZIP so the HomeVisit_Relay directory contains this README. Open PowerShell there. Python 3.12 and Node 22+ are recommended.

~~~powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.lock
~~~

Terminal 1 (repository root):

~~~powershell
$env:PYTHONPATH = "backend"
$env:APP_ENV = "local"
$env:AGENT_PROVIDER = "mock"
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --no-access-log
~~~

Terminal 2 (repository root initially):

~~~powershell
Set-Location frontend
npm ci
npm run dev
~~~

Open **http://127.0.0.1:5173**. API Swagger: **http://127.0.0.1:8000/docs**. Choose one of four fictional personas and use Switch persona to sign out and select another. The mock provider is deterministic and uses no network. SQLite is created in backend/data on first startup. Reset demo is coordinator-only and deletes synthetic case history. Stop both servers using Ctrl+C.

On Linux/macOS use python3 -m venv .venv, .venv/bin/python, and export PYTHONPATH=backend; otherwise same commands. Do not expose the local demo to a network.

## Free model integration (optional, no API keys)

Install Ollama independently from https://ollama.com/download. The allowed Qwen model tags are 1.5B and 7B instruction variants. Start with the smaller local model.

~~~powershell
ollama pull qwen2.5:1.5b-instruct
ollama list
~~~

Keep Ollama running locally (the desktop service normally starts it; if not already running, use ollama serve in a separate terminal). Stop the backend before changing provider settings. Restart Terminal 1:

~~~powershell
$env:PYTHONPATH = "backend"
$env:APP_ENV = "local"
$env:AGENT_PROVIDER = "ollama"
$env:OLLAMA_MODEL = "qwen2.5:1.5b-instruct"
$env:AGENT_TIMEOUT_SECONDS = "30"
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --no-access-log
~~~

Sign in coordinator, select HV-103, run planning, and click **Generate AI priority**. The UI reports provider, latency, result and any fallback. The API adapter calls only local http://127.0.0.1:11434/api/chat, receives exact constrained JSON action, and cannot alter official state. The local model path does not require a hosted model API key. The first model download needs internet; hardware performance varies. The 7B option is allowed if your hardware supports it: ollama pull qwen2.5:7b-instruct and set OLLAMA_MODEL accordingly. Review model license and approved use before redistribution/deployment. The Ollama HTTP adapter was initially verified using synthetic responses.
Actual local inference was subsequently verified on Windows using
Qwen2.5 1.5B Instruct in CPU-only mode, with no paid API or API key.

To return to mock mode, restart the backend with AGENT_PROVIDER=mock. Use mock for deterministic regression testing and operational workflow validation.

## Five cases

| Case | Scenario | Gate outcome |
|---|---|---|
| HV-101 | Standard visit | Needs review |
| HV-102 | Shipment delay | Blocked |
| HV-103 | Cold-chain exception and quality hold | Blocked by two independent gates |
| HV-104 | No credential-verified eligible staff | Blocked |
| HV-105 | Authorization pending | Blocked |

Happy path: Coordinator run workflow and approve > Patient confirm > Nurse complete. Unhappy path: after patient confirmation, fulfillment injects Delivery Delayed > blocked/withdrawn > Delivered > fresh review and patient confirmation. Other detailed demonstrations in [Operational workflow walkthrough](docs/WALKTHROUGH.md).

## Verify

From the root in PowerShell:

~~~powershell
$env:PYTHONPATH = "backend"
$env:APP_ENV = "local"
$env:AGENT_PROVIDER = "mock"
.\.venv\Scripts\python.exe -m pytest -q backend/tests
.\.venv\Scripts\ruff.exe check backend/app backend/tests scripts
.\.venv\Scripts\ruff.exe format --check backend/app backend/tests scripts
.\.venv\Scripts\python.exe scripts/evaluate.py
.\.venv\Scripts\python.exe -m pip_audit -r backend/requirements.lock
.\.venv\Scripts\python.exe -m pip_audit -r requirements-dev.lock
Set-Location frontend
npm test
npm run build
npm audit --audit-level=high
~~~

The default test run skips the PostgreSQL-only test unless TEST_DATABASE_URL points to an isolated disposable PostgreSQL database. NEVER point test DB URL at real data; the PostgreSQL test resets its tables. See [Verification report](docs/VERIFICATION.md) for actual results, optional real-browser smoke and known limits.

## Repository layout

~~~text
HomeVisit_Relay/
  backend/
    app/
      main.py             composition root
      config.py, database.py, migrations.py
      schemas.py, rules.py, workflow.py
      access.py, security.py, oidc_auth.py, session_store.py
      store_contract.py, case_store.py, service.py
      routes_public.py, routes_auth.py, routes_cases.py
      agents/             bounded tool pipeline, local model and provider contract
      admin_cli.py
    tests/                pytest and PostgreSQL acceptance test
    requirements.txt
    requirements.lock
  frontend/
    src/
      ui/                 shared primitives and tokens
      App.tsx, Login.tsx, Shell.tsx
      api.ts, models.ts, identity.ts, useAuth.ts, useWorkspace.ts
      CasesPanel.tsx, CaseDetails.tsx, CaseActions.tsx
      AgentTracePanel.tsx, RosterPanel.tsx, AuditPanel.tsx
    tests/
    package.json, package-lock.json, vite.config.ts, tsconfig.json
  docker/                 reverse proxy configuration
  infra/terraform/        private RDS foundation
  docs/                   technical, operational and deployment documentation
  scripts/                evaluation/browser tests
  .github/workflows/      verification pipeline
  AGENTS.md, SECURITY.md, .env.example
  Dockerfile, docker-compose.yml, docker-compose.production.yml
  requirements.txt, requirements-dev.txt, requirements-dev.lock, ruff.toml
~~~

## Architecture and documentation

- [Business use case](docs/BUSINESS_USE_CASE.md)
- [Technical guide](docs/TECHNICAL_GUIDE.md)
- [Engineering standards traceability](docs/ENGINEERING_STANDARDS.md)
- [Security](SECURITY.md)
- [Deployment](docs/DEPLOYMENT.md)
- [Verification report](docs/VERIFICATION.md)
- [Operational workflow walkthrough](docs/WALKTHROUGH.md)
- [GitHub and Pages setup](docs/GITHUB_SETUP.md)
- [Static walkthrough](docs/index.html)
- [Evaluation results](docs/evaluation_results.json)

Protected deployment mode is an enterprise foundation with independent OIDC credentials, PostgreSQL TLS, least-privilege configuration and non-root containers; no company credentials are needed. It requires operator provisioning and validation. No production deployment, clinical validation or compliance certification is claimed. See SECURITY.md and docs/DEPLOYMENT.md.
