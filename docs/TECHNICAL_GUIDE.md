# Technical guide — architecture, APIs, data and integration

[Main README](../README.md) · [File-by-file map](../README.md#repository-layout) · [Verification](VERIFICATION.md)

## 1. Architecture and engineering rationale

Modular monolith: frontend React/TypeScript, FastAPI/Python application, deterministic domain policy, storage protocol, SQLite/PostgreSQL adapter and separate optional local-model provider. Vite proxies same-origin API in development, Nginx serves static frontend and API proxy in container profiles. Typed UI contracts mirror Pydantic schemas, backend remains the source of truth. The five agent stages are ordinary structured tools, not five LLMs. The AI advisory path has no write authority. See [architecture](TECHNICAL_GUIDE.md#1-architecture-and-engineering-rationale) and [technology rationale](TECHNICAL_GUIDE.md#1-architecture-and-engineering-rationale).

| Layer | Main code | Why |
|---|---|---|
| HTTP / composition | backend/app/main.py, routes_*.py, security.py | Transport/auth/errors separate from rules |
| Application | service.py, agents/service.py | Use-case access, store and model lifecycle |
| Domain | schemas.py, rules.py, workflow.py, agents/orchestrator.py | Testable operational rules and actor transitions |
| Persistence | store_contract.py, database.py, case_store.py, migrations.py | Repository abstraction, atomic transaction and evidence |
| AI adapter | agents/contracts.py, runtime.py, providers.py | Closed context, output validation, fallback |
| UI | frontend/src/App.tsx, useAuth/useWorkspace, panels, ui/ | Composition and consistent compact workspaces |

## 2. HTTP contracts (local Swagger at /docs)

All listed case paths start with /api. Bearer authentication required except health/config/demo login. Protected production mode disables local demo path, reset and Swagger.

| Method and URL | Role / contract | Result |
|---|---|---|
| GET /api/health | public | status ok if schema accessible |
| GET /api/config | public | auth_mode, agent_provider, minimal OIDC bootstrap when enabled |
| POST /api/auth/dev/login | local only; body role = coordinator/fulfillment/nurse/patient | access_token and principal |
| GET /api/auth/me | authenticated | verified principal |
| POST /api/auth/logout | authenticated | 204; local token revoked |
| GET /api/cases | authenticated | visible projected case list |
| POST /api/cases/{case_id}/commands | allowed role, scope, typed action, expected_version, idempotency_key, optional value | case (or null if no longer visible), outcome, replayed |
| GET /api/cases/{case_id}/audit | staff scoped | audit entries |
| POST /api/cases/{case_id}/advice | staff, blocked/review-required; expected_version | action, rationale, provider, fallback, duration_ms, version, reason |
| GET /api/roster | coordinator | fixed seeded roster |
| POST /api/reset | local coordinator only | status reset; destructive synthetic case/audit/receipt reset |

Case ID pattern HV- plus three digits. Command action literal and field value checked; expected_version nonnegative; idempotency key 8–100 chars alphanumeric/underscore/hyphen; value up to 250 chars. Strict input schemas disallow extra fields. Domain guards use AppError; unhandled failures mapped to safe 503; invalid request 422. Responses no-store, request ID and safe logging.

| Role | Commands / values |
|---|---|
| coordinator | plan; approve; reject with reason |
| fulfillment | delivery: delivered,delayed,in_transit; temperature: within_policy,excursion,unknown; quality: clear,hold,unknown; authorization: verified,pending |
| patient | confirm; reschedule: morning,afternoon,late (different valid window) |
| nurse | complete; flag |

HTTP 200 successful command/replay; 204 logout; 401 invalid/missing identity; 403 forbidden role; 404 not visible/nonexistent or disabled local login; 409 stale version/proposal, illegal state or key reuse with different body; 422 invalid payload/domain value; 429 busy/daily budget; 503 unavailable service. Rejected transition must never be treated as an accepted booking.

### Reproduce a command from PowerShell (disposable local DB)

Do not expose tokens in screenshots or GitHub. Invoke from local shell while backend runs mock. This changes HV-101; use an isolated demo DB and reset before the visual walkthrough.

~~~powershell
$base = "http://127.0.0.1:8000/api"
$login = Invoke-RestMethod -Method Post -Uri "$base/auth/dev/login" -ContentType "application/json" -Body (@{role="coordinator"} | ConvertTo-Json)
$headers = @{Authorization = "Bearer $($login.access_token)"}
$case = Invoke-RestMethod "$base/cases" -Headers $headers | Where-Object id -eq "HV-101"
$payload = @{
    action = "plan"
    value = $null
    expected_version = $case.version
    idempotency_key = [guid]::NewGuid().ToString()
} | ConvertTo-Json
$result = Invoke-RestMethod -Uri "$base/cases/HV-101/commands" -Method Post -Headers $headers -ContentType "application/json" -Body $payload
$result | Select-Object outcome,replayed
$result.case | Select-Object id,state,version,proposal
# Replay exact payload; replayed true without extra revision/audit:
Invoke-RestMethod -Uri "$base/cases/HV-101/commands" -Method Post -Headers $headers -ContentType "application/json" -Body $payload | Select-Object outcome,replayed
Invoke-RestMethod "$base/cases/HV-101/audit" -Headers $headers | Select-Object action,outcome,version,occurred_at
Invoke-RestMethod -Uri "$base/auth/logout" -Method Post -Headers $headers
Remove-Variable login,headers
~~~

Expected clean case plan -> REQUEST_COORDINATOR_REVIEW, review_required, Maya and incremented revision; exact replay true. If case already active/completed, plan returns conflict; use fresh synthetic data. Do not retry 409 blindly: reload latest version, inspect operation type and replan. Commands use client keys, source events in a future adapter would need durable source event identity.

## 3. Data model, SQL and transaction

| Table | Stored data | Use |
|---|---|---|
| cases | id PK, body JSON text validated as VisitCase | Snapshot including state, revision, facts, proposal, blockers, traces, local notices |
| audit | id PK, case_id, occurred_at UTC text, actor_role, action, outcome, version, detail JSON text; case/time index | Accepted command/advisory evidence |
| commands | scope PK, fingerprint, outcome | Idempotency receipts scoped to principal/role/case/key |
| sessions | digest PK, principal text, expires_at bigint; expiry index | Revocable local session, not raw token |
| agent_budget | principal_id, day, calls; composite PK | Durable UTC daily call count |

Schema SQL is parameterized; adapter maps ? placeholders to PostgreSQL driver placeholders. SQLite BEGIN IMMEDIATE; PG advisory transaction lock serializes shared write path. Command loads cases in ID order and validates current scope/version, then applies domain function and persists atomically. Coarse lock is correct for small fixed single-organization day; revision alone cannot see another case reservation. At scale use normalized relational nurse/calendar/reservations with tenant/day, indexes and database-enforced exclusion, validate load and multi-writer correctness. Current JSON design favors portability and minimal schema, not analytics indexing.

Example read-only investigation queries against **synthetic data only**; use authorized read connection. Audit time is ISO UTC text. Failed commands do not produce accepted audit records; inspect safe API logs for rejected requests.

~~~sql
SELECT occurred_at, actor_role, action, outcome, version
FROM audit
WHERE case_id = 'HV-101'
ORDER BY occurred_at, id;

SELECT action, outcome, COUNT(*) AS event_count
FROM audit
GROUP BY action, outcome
ORDER BY event_count DESC;

SELECT case_id, MAX(version) AS last_recorded_revision
FROM audit
GROUP BY case_id;

SELECT principal_id, day, calls
FROM agent_budget
ORDER BY day DESC;
~~~

No patient/identity dumps. For local inspection you can use Python's sqlite3 module with a read-only URI (change filename to the actual synthetic DB). Never edit raw case JSON to bypass rules.

~~~powershell
@'
import sqlite3
with sqlite3.connect("file:backend/data/homevisit.db?mode=ro", uri=True) as db:
    for row in db.execute("SELECT action, outcome, COUNT(*) FROM audit GROUP BY action, outcome"):
        print(row)
'@ | .\.venv\Scripts\python.exe -
~~~

### Integrity sequence

Approval A locks and reads both drafts, validates current facts and reserves Maya. Commit A. Approval B locks and reads latest cases; expected B version may still match, but proposal_valid now returns false because A occupies the same interval. Transaction B rolls back 409. Replan B chooses Sam. Advice uses separate budget transaction, no case lock during inference, version guard again on advisory recording. Exact replay does not execute transition twice.

## 4. AI contract and safeguards

ModelContext includes only blocker codes and allowed action codes, max five; one action required. Providers mock and local Ollama (Qwen2.5 1.5B/7B allowlist). Local endpoint fixed, no redirects or proxy inherited, no external model tools. JSON schema enum, response size, timeout, tokens/context bounded. Validate strict exact action output, derive rationale from application mapping; explicit mock fallback on model failure, 429 slot/budget exhaustion. Staff only, valid states; stale result rejected. Audit provider, fallback and duration, not raw prompts/responses. See [AI design](TECHNICAL_GUIDE.md#4-ai-contract-and-safeguards). Model generation temperature = 0 differs from the supply temperature signal. No raw clinical data, RAG, retrieval or training in this design.

## 5. Integration design (proposed, not implemented)

Example *proposed* adapter input, not an existing route. Real source owner defines exact allowed statuses and authentication, sequence/ID format.

~~~json
{
  "source": "approved-fulfillment-sandbox",
  "event_id": "evt-fictional-001",
  "external_case_ref": "demo-order-102",
  "occurred_at": "2026-12-28T08:00:00Z",
  "sequence": 7,
  "type": "delivery_status",
  "status": "DELIVERED"
}
~~~

Mapping: approved event source + external reference -> HV-102, DELIVERED -> delivered, action delivery, author approved service principal. Verify signature/credentials, schema, ownership, freshness/order and mapping, deduplicate source+event ID, apply transaction through existing validated command path and acknowledge only after commit. Future persistent event mapping, idempotency, retries, dead-letter/reconciliation, outbox for external notices; no direct DB writes. If quality/temperature signal is unknown, retain conservative hold; do not guess or silently map unknown external codes to pass. ETL transforms authorized facts into validated commands; analytics ELT separate and governed. No live integrations or generic intake webhook in current project.

Suggested phased integration: sandbox one delivery feed; negative tests duplicate/out-of-order/bad mapping/unavailable; shadow versus human workflow; reconcile; review clinical/security/privacy and pilot acceptance; then evaluate approved write-back and add other sources. Maintain API contract/version, owner per event and operator escalation.

## 6. Configuration, failure modes and security

| Env | Local value / meaning |
|---|---|
| PYTHONPATH | backend |
| APP_ENV | local; production protected requires explicit config |
| LOCAL_DATA_FILE | backend/data/homevisit.db (use unique smoke/capture DB) |
| FRONTEND_ORIGIN | http://127.0.0.1:5173 |
| AGENT_PROVIDER | mock or ollama |
| OLLAMA_MODEL | qwen2.5:1.5b-instruct default; 7b-instruct allowed |
| AGENT_TIMEOUT_SECONDS | 15 default, 1–60 |
| AGENT_DAILY_LIMIT | 20 default, 1–100 |
| DATABASE_URL / DATABASE_URL_FILE | Optional DB DSN; required with verified TLS in protected mode; secret file preferred |
| OIDC_ISSUER, OIDC_AUDIENCE, OIDC_CLIENT_ID, OIDC_SCOPE, OIDC_REQUEST_SCOPE, OIDC_JWKS_FILE, IDENTITY_FILE | Protected identity settings, operator-managed files; approved actual values only |

Local no secret keys; protected OIDC verified claims and role mapping, exact HTTPS origin, no persona simulator, no reset/local docs; database sslmode=verify-full; container profile mock and restricted mounts. See DEPLOYMENT.md and SECURITY.md; no live IdP/managed TLS deployment verified. HTTP logs request ID/status/duration, model logs provider/fallback/duration. Audit supports accepted transitions; privileged DB users can mutate it. Add alerting, scaling, retention, tenancy, provenance, backup/restore and independent assessment before real healthcare use.

## 7. Reproducible engineering review

Start seed/rules, then tests/test_acceptance.py, test_agent_runtime.py, test_security.py and test_postgres.py. Use frontend API client + useWorkspace to trace state sync; inspect role-aware controls, not just visual design. Compare expected outcome in [verification](VERIFICATION.md) and actual proof in [walkthrough](WALKTHROUGH.md). CI includes full lockfile dependencies, tests, runtime/dev and npm scans; no remote result assumed. Use protected staging templates only after actual configuration review. Do not claim production readiness from a successful local run.
