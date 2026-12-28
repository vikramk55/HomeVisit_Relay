# Verification report — HomeVisit Relay

[README](../README.md) · [Live walkthrough](WALKTHROUGH.md) · [Evaluation JSON](evaluation_results.json)

## 1. Observed results and provenance

Build verification 26 December 2026 used Python 3.12, Node 24 and pinned dependencies in the build environment. Windows local use was subsequently exercised by the project operator. Distinguish those runs from the present documentation-only update.

| Check | Observed result / scope |
|---|---|
| Backend pytest | 34 passed, 1 PostgreSQL-only test skipped |
| Full pytest, disposable actual local PostgreSQL TCP DB | 35 passed; cross-case reservation serialized |
| Ruff format/lint and compileall | Passed on then-current Python source |
| Frontend npm ci | Successful from lockfile |
| Frontend utility tests and strict TypeScript build | 4 passed; build successful |
| Real Chromium smoke on dev and compiled SPA preview | Passed core lifecycle, recovery, role isolation, mobile width, no JS errors |
| Visual inspection | Desktop 1440x920 and mobile 390x844 checked in build |
| Runtime/dev pip-audit and npm audit | Zero known findings returned after remediation, at scan time only |
| Synthetic evaluation | 5/5 expected gate decisions; ineligible weak baseline 4/5, guarded 0/5 |
| Ollama adapter tests | Synthetic HTTP transport, schema/invalid action, timeout, cap, fallback, stale version |
| Real Ollama inference (Windows) | Subsequently observed; see section 2 |
| OIDC | Synthetic signed RSA token checks, not live tenant |
| Docker, Terraform, cloud / remote CI | Prepared templates; original build environment did not exercise actual Docker, plan/apply or remote deployment/CI |

Dependency remediation: initial Vite 6.4.5 and PyJWT 2.13.0 findings; updated to Vite 6.4.6 and PyJWT 2.15.0 and rescanned. No guarantee against new vulnerabilities. Starlette TestClient emitted one future HTTPX migration warning; tests passed.

## 2. Windows integration evidence

| Observation | Value |
|---|---|
| Ollama version reported | 0.40.26 |
| Local model | qwen2.5:1.5b-instruct |
| Download | 986 MB |
| Actual run processor | CPU (100% CPU observed) |
| Standalone generation | 18.65 tokens/second in one run |
| Real Chromium browser_smoke.py | Passed after corrected persona/workspace synchronization |
| HV-103 advisory actual provider | ollama |
| UI advisory duration | 8,359 ms in a successful observation |
| Action | Check temperature signal |
| Guardrail | Both blockers retained; no automatic approval |

This confirms one actual local inference and observed timing, not p95, benchmark, model accuracy or service-level guarantee. Configured header alone is insufficient. Initial native runner 0xc0000005 resolved in the reported CPU-only run; exact cause unproven. A prior browser timeout at Confirm visit motivated synchronization correction. Closed servers caused connection refused. See [troubleshooting](TECHNICAL_GUIDE.md#6-configuration-failure-modes-and-security).

## 3. Acceptance and negative tests

| Area | Key test(s) in backend/tests |
|---|---|
| End-to-end/supply recovery | test_success_and_delivery_recovery, test_all_five_scenarios_and_audit |
| Scope / auth | test_spoofed_role_header_cannot_authenticate, test_logout_revokes_session, test_access_scope_and_action_permissions |
| Independent safety | test_cold_chain_signal_and_quality_are_independent_gates |
| Concurrent booking | test_concurrent_approvals_are_serialized; test_postgres_cross_case_reservation |
| Replay/revision | test_idempotency_and_stale_revision |
| No AI mutation and budget | test_ai_advice_never_approves_and_has_revision, test_agent_budget_and_no_store |
| Nurse flag and patient reschedule | test_nurse_exception_replay_has_no_case; test_patient_reschedule_requires_new_approval |
| Input/reject/persistence | test_bad_payload_and_reject, test_persistence_and_immutable_completed |
| Model HTTP/schema/failure | test_local_provider_payload_and_schema, test_output_rejects_unapproved_actions, test_model_timeout_explicit_fallback, test_model_response_size_bound, test_unknown_provider_model_denied, test_unrecognized_blocker_denied, test_late_advice_rejected_without_changing_case |
| Protected identity | test_verified_oidc_identity, test_invalid_oidc_claims_denied, test_wrong_signing_key_denied, test_production_no_insecure_defaults, test_production_non_tls_database_rejected |

The PostgreSQL case requires TEST_DATABASE_URL pointing at a disposable isolated DB; it resets tables. Do not use actual shared/customer DB. The local PG test verifies transactions, not production TLS/auth. CI service is ephemeral. No new functional changes in this documentation update; rerun on your repository before publication.

## 4. Reproduce checks

From root in PowerShell (initial install in README):

~~~powershell
$env:PYTHONPATH = "backend"
$env:APP_ENV = "local"
$env:AGENT_PROVIDER = "mock"
.\.venv\Scripts\ruff.exe check backend/app backend/tests scripts
.\.venv\Scripts\ruff.exe format --check backend/app backend/tests scripts
.\.venv\Scripts\python.exe -m compileall -q backend/app
.\.venv\Scripts\python.exe -m pytest -q backend/tests
.\.venv\Scripts\python.exe scripts/evaluate.py
.\.venv\Scripts\python.exe -m pip_audit -r backend/requirements.lock
.\.venv\Scripts\python.exe -m pip_audit -r requirements-dev.lock
Push-Location frontend
npm.cmd test
npm.cmd run build
npm.cmd audit --audit-level=high
Pop-Location
~~~

Browser test: both servers running against disposable DB with mock; install Playwright/Chromium if needed, run .venv\Scripts\python.exe scripts/browser_smoke.py (see README [capture and smoke](../README.md#verify)). Optional diagnostics local only. It checks real UI interactions and mobile width, not accessibility certification.

## 5. Evidence from full six-scenario walkthrough

[Gallery](workflow-demo/index.html) · [Generated Markdown](workflow-demo/WORKFLOW_WALKTHROUGH.md) · [Manifest](workflow-demo/capture_manifest.json)

| Capture range | Evidence |
|---|---|
| 01–05 | HV-101 eligible draft -> approved -> confirmed -> completed -> audit |
| 06–07 | HV-102 shipment delay and delivered replan |
| 08–11 | HV-103 temperature + quality blockers, bounded AI advisory, independent source resolution |
| 12 | HV-104 no eligible nurse / exclusions |
| 13–14 | HV-105 authorization pending -> verified |
| 15–20 | Two Maya drafts, HV-103 reservation, stale HV-105 409, Sam conflict evidence and approved alternative |

Earlier partial screenshot bundle showed progress through conflict but lacked 19/20; corrected capture script used thereafter. Final local operator reported 20 images and index generated. The latest PNGs and manifest were not provided for this documentation revision, so verify complete status, 20 expected/captured, no missing/failure, precise filenames and screenshots 09,18,19,20 on your machine. Do not treat the earlier partial bundle as full proof. Validate browser result/provider and final Sam approval. No duplicates required in artifacts/ and docs/.

## 6. Evaluation rationale

Five handcrafted synthetic cases, one service day; baseline first same-region roster entry regardless of other readiness gates. Expected only HV-101 review. Guarded planner returns one valid draft and four blocked; 5/5 expected decisions. Baseline 4 invalid drafts, guarded 0. This intentionally small engineered comparison demonstrates deterministic logic, not clinical outcomes, real-world failure reduction, LLM accuracy, external system reliability or business ROI.

Future measurement: representative approved fixtures, near-boundary time overlaps, source disorder/unknowns, property-based tests, realistic concurrency and load, provider response validation/fallback rates, latency distribution, security/privacy/identity reviews, live pilot success metrics. No real patient data or deployment is authorized by this report.
