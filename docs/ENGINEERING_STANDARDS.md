# Engineering quality and standards

This document describes the engineering practices implemented in HomeVisit Relay, the evidence available for them and the remaining work before an approved production deployment. It is a project-specific quality record, not a certification or a claim of compliance with an external organization's policies.

[Project overview](../README.md) · [Technical guide](TECHNICAL_GUIDE.md) · [Verification](VERIFICATION.md) · [Deployment](DEPLOYMENT.md)

## 1. Design principles

| Practice | Application in HomeVisit Relay | Evidence / limitation |
|---|---|---|
| Single responsibility (SRP) | API routes, application services, domain rules, persistence and provider adapters are separate responsibilities. | `backend/app/routes_cases.py`, `service.py`, `rules.py`, `case_store.py`, `agents/providers.py`. Independent review remains appropriate. |
| Dependency inversion | CaseService depends on the CaseStore protocol; AgentRuntime depends on the Provider protocol. | `store_contract.py`, `agents/contracts.py`, injectable providers and transport tests. |
| DRY (Don't Repeat Yourself) | One readiness and eligibility policy is reused for planning and protected transitions. Shared UI primitives and API client avoid repeated code. | `rules.py`, `workflow.py`, `frontend/src/ui/`, `api.ts`. |
| KISS (Keep It Simple) | Modular monolith, five deterministic stages and one optional advisory model rather than a distributed service per tool. | Small synthetic service day, explicit state transitions; coarse shared write lock is a deliberate MVP trade-off. |
| YAGNI (You Aren't Gonna Need It) | No unneeded vector database, autonomous model tools, routing engine or paid model infrastructure. | Closed action set and optional local inference; expand only when requirements justify it. |
| Typed contracts | Pydantic validates backend requests and domain data; TypeScript types guide UI integration. | `schemas.py`, `frontend/src/models.ts`, strict build and invalid payload tests. |
| Maintainability | Focused functions, explicit configuration, centralized error handling, readable naming and reusable components. | Ruff lint/format and strict TypeScript build passed in recorded build verification. |

## 2. Reliability and data integrity

| Control | Implementation | Evidence / status |
|---|---|---|
| State transition guards | The backend, not the UI, controls allowed actions and checks current readiness. | `workflow.py`; acceptance tests for happy path, rejection, reschedule, completion and exception recovery. |
| Transactional integrity | Case state, accepted-command audit and idempotency receipt commit together. | `case_store.py`, `database.py`; SQLite and disposable PostgreSQL transaction paths exercised. |
| Double-booking prevention | Revalidate proposed nurse against current reservations within serialized write transaction. | HV-103/HV-105 stale approval and recovery; concurrent approval tests. |
| Optimistic revision checks | Client sends the current case version; stale writes fail with conflict. | Acceptance tests for stale case revisions and proposal validity. |
| Idempotency | Identical scoped command retries replay the original outcome without duplicate writes. | Receipt fingerprint and replay tests. |
| Failure handling | Typed errors and refresh/re-evaluation rather than blind retries. Changed source facts withdraw stale plans. | Delivery-delay recovery, browser smoke and audit. |

## 3. Security and responsible AI

| Control | Implementation | Evidence / status |
|---|---|---|
| Authentication | Revocable, expiring local demo sessions; protected OIDC token verification with explicit configuration. | Local session and synthetic signed-token tests; real IdP deployment not verified. |
| Authorization | Role-based action checks plus per-case resource scope and field projection. | Patient and nurse isolation tests; UI buttons are not the security boundary. |
| Input safety | Strict schemas, enums, parameterized SQL and React text rendering. | Invalid requests and access tests; independent security testing still needed. |
| Secrets and privacy | Synthetic records only; no model API key required; secret-file configuration support for protected database. | `config.py`, `.env.example`, `.gitignore`; deployment credentials must be managed separately. |
| Limited model authority | Model receives blocker/action labels only, returns one allowlisted follow-up; cannot approve, schedule or release quality holds. | `agents/contracts.py`, `runtime.py`, `providers.py`; schema/fallback and advisory guard tests. |
| Bounded model execution | Fixed loopback endpoint, allowed model tags, bounded requests, daily budget and concurrent slots; explicit fallback. | Real local inference observed separately from deterministic mock tests. Not a distributed quota or production latency guarantee. |
| Human review | Coordinator approval, patient confirmation and nurse completion remain separate protected transitions. | HV-101 and HV-103 walkthrough; no clinical decision authority. |

## 4. Quality assurance and delivery

| Practice | Evidence | Remaining work |
|---|---|---|
| Acceptance-first development and regression testing | pytest workflow, API, role and provider tests; synthetic five-case gate evaluation. | Expand boundary/property tests and representative datasets. |
| Browser integration verification | Chromium smoke checks lifecycle, recovery, persona isolation, responsive width and JS errors. | Formal accessibility, broader browser/device and usability testing. |
| Dependency management | Python and npm pinned locks; vulnerability scans and recorded dependency remediation. | Recurring scans, container SBOM/signing and security review. |
| Continuous integration | GitHub Actions test/lint/build/scan pipeline with disposable PostgreSQL. | Confirm actual remote workflow results and branch/release policies. |
| Environment separation | Loopback demo versus explicitly configured protected mode; Docker/Nginx and private PostgreSQL infrastructure templates. | Validate actual container, infrastructure, TLS, identity and network deployment. |
| Observability | Request IDs, status/duration, provider/fallback timing, case trace and persistent audit. | Central monitoring, alerting, incident drills and controlled audit retention. |
| Reproducible handover | README, technical guide, verification report, captured scenarios, deployment and static documentation site. | Approved customer source contracts, operator feedback and support ownership. |

The [verification report](VERIFICATION.md) records specific observed test counts, environment, model evidence and untested paths. The [evaluation results](evaluation_results.json) are based on five designed synthetic cases; they do not establish clinical safety, real-world operational outcomes or model accuracy.

## 5. Definition of done

For the current application baseline:

- The six documented workflows can be reproduced using fictional data.
- Valid transitions are auditable and inappropriate actions are denied.
- A stale overlapping nurse proposal is rejected and a fresh plan can select an eligible alternative.
- Model failures are explicit and cannot bypass readiness rules or human approvals.
- Test and build results, known limitations and reproduction instructions are documented.
- The static documentation site presents operational verification evidence without exposing the application backend.

Before an approved real-world pilot or deployment: confirm customer requirements and authoritative source systems, independently review security, privacy, domain safety and data handling, validate identity/TLS/infrastructure, measure representative load/failure recovery, test backup/restore and monitoring, and agree operational acceptance and support. No live patient-data use or healthcare compliance certification is claimed.

See [security boundaries](../SECURITY.md) and [deployment guide](DEPLOYMENT.md).
