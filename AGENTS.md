# HomeVisit Relay contributor guide

Before changing code, read SECURITY.md and docs/ENGINEERING_STANDARDS.md and inspect relevant tests.
Use synthetic records only. Work in a small testable slice; write the failing acceptance test first.
Preserve React/TypeScript/Vite, FastAPI, SQLite/PostgreSQL, and the key-free local model workflow unless a justified requirement changes it.
Use shared frontend UI primitives; avoid duplicating CSS or API request logic. Keep routes thin; inject focused repository and model contracts. Never bypass server-side authorization, revisions, transaction locks or human approval.
Model input is exclusively enumerated blocker and candidate-action labels. Model output must be an allowlisted action; no arbitrary tools, network targets, clinical guidance, attachments, identity data or credentials.
Never read or commit private company source, real data, access tokens, API keys, .env, private certificates or runtime databases. Do not use live healthcare data or models in tests.
Run Ruff, pytest, scenario evaluation, npm test/build and audits. Record actual outcomes and unverified deployment/provider paths.
