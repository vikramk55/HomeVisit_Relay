# Business use case — HomeVisit Relay

[Main project README](../README.md) · [Live walkthrough](WALKTHROUGH.md) · [Technical guide](TECHNICAL_GUIDE.md)

## 1. Customer situation and product hypothesis

A home-care visit depends on a supply chain, a recorded quality decision, service authorization, a qualified nurse and the patient's confirmation. A pharmacy or shipping source may know a delivery changed before the scheduler knows. There can be several manual calls between operational owners before a coordinator can safely proceed. The customer problem is not a shortage of conversational AI; it is disconnected facts, unclear ownership and stale commitments.

Example: a North-region afternoon visit is suggested. A temperature excursion is recorded and the quality team has not released it. Even if the nurse is qualified and free, the case must remain blocked. Relay makes the two separate operational conditions visible. It records the human decisions and prevents a visit being treated as eligible until both verified source flags pass. The model may suggest what to follow up first, never decide if a drug is safe.

**Hypothesis:** a shared case queue, deterministic operational gates, constraint-based assignment and reviewed exception recovery can reduce manual coordination and incorrect commitments. Validate with an approved pilot, not a synthetic benchmark alone.

## 2. Discovery and stakeholder ownership

The following outlines proposed requirements-discovery activities and stakeholder responsibilities to be validated before operational deployment.

| Person | Job-to-be-done | Questions to confirm | Demo decision |
|---|---|---|---|
| Care coordinator | Know what can be scheduled or needs action | What constitutes a ready case? When is a slot reserved? Who approves exceptions? | Review proposal, no safety override; reservation at approval |
| Pharmacy/fulfillment/quality owner | Ensure source status is correct | Which systems/people own delivery, temperature and disposition? How is missing evidence handled? | Fulfillment persona simulates authoritative independent status updates |
| Staffing manager / home-care nurse | Avoid unqualified/incorrectly timed assignment | What qualifications, regions, calendars, travel and availability apply? | Fixed roster, verified flag, region, window, conflicts; assigned nurse can complete/flag |
| Patient/caregiver | Understand and confirm appointment | How is patient identity, consent, delegated contact and accessibility handled? | Patient A can confirm/reschedule only HV-101; no outbound messages |
| IT, security and privacy | Integrate and govern data | Source contracts, identity, handling rules, tenancy, retention, deployment/support? | Local synthetic simulation and protected staging templates |
| Business sponsor | Know whether workflow improves operations | Baseline volume, coordination time, delays, exception cost, adoption? | Six acceptance scenarios; actual business measurement pending |

Align on an as-is process map, owner for each decision, fixed vocabulary for external statuses, agreed exceptions and success measures before implementation. Validate mockups and edge cases with operators. Document change requests (e.g. nurse travel buffers) as scoped backlog; estimate, obtain sign-off, implement/test and hand over.

## 3. Scope and vocabulary

The MVP uses one fictional service day, five cases, five roster nurses and four personas. It models delivery as delivered/in transit/delayed; temperature as within policy/excursion/unknown (recorded deviation or missing status, not a numeric threshold); independent quality as released/on hold/unknown; authorization as verified/pending. A persona is a representative user role; a proposal is not a commitment; a reservation starts at human approval. See the [scope and vocabulary](BUSINESS_USE_CASE.md#3-scope-and-vocabulary).

In scope: work queue, deterministic gates, explainable candidate constraints, proposal and human decisions, withdrawal/replanning, local notices, audit, safe optional advisory, regression evidence. Out of scope: clinical treatment, numeric cold-chain thresholds, live telemetry, prior-authorization submission, live EHR/ERP/pharmacy/payer/credential registry, route optimization, real contact delivery, production clinical certification or business data. Unknown flags block; only authorized upstream facts can resolve real exceptions.

## 4. Current-to-target flow

~~~text
As-is (illustrative):
multiple source systems --> manual status chasing --> nurse schedule --> patient calls
         changes may not reach coordinator before the appointment

MVP target:
validated synthetic source facts + roster --> readiness/eligibility
   --> draft --> coordinator approval --> patient confirmation --> nurse outcome
   --> audit; changed fact --> withdraw --> replan --> fresh human decisions
~~~

No agent directly updates clinical/source state. Communications are recorded notices, not SMS/email. Staff see operational evidence; nurse/patient receive scoped information.

## 5. Acceptance matrix

| Requirement | Given / when | Then | Verification |
|---|---|---|---|
| Ready visit | HV-101 all gates pass; run planning | Maya morning draft, human approve, patient confirm, nurse complete | Scenario 1 |
| Shipment delay | HV-102 delayed; plan, then simulate delivered | Block, then Avery afternoon draft; no automatic approval | Scenario 2 |
| Independent holds | HV-103 excursion + hold; advise, resolve temperature then quality | Both block; advisory cannot alter status; single flag resolution insufficient; draft after both | Scenario 3 |
| Staffing | HV-104 all source facts clear but West nurse unverified | No proposal, each candidate excluded with evidence, no override | Scenario 4 |
| Authorization | HV-105 pending; simulate verified | Block until verification, then draft | Scenario 5 |
| Concurrent commitment | HV-103/HV-105 Maya afternoon drafts; approve first then second stale | Second 409; replan Sam; approve alternative | Scenario 6 |
| Changed commitment | HV-101 scheduled; inject delay; restore delivered | Withdraw, blocked, fresh review/confirmation, complete | Browser smoke |
| Human control / access | Wrong persona/state or invalid request | Deny mutation, no bypass | Acceptance/security tests |
| Robust persistence | Retry identical command, stale version, concurrent approvals | Replay/409/atomic state and audit | Acceptance/PostgreSQL tests |
| Safe model | Invalid/timeout response or stale revision | Explicit fallback or rejection; no unsafe mutation | Agent tests |
| Operational readiness | Review evidence, runbook, support assumptions | Clear scope and limitations; readiness gate for future pilot | Documentation |

Detailed [traceability](BUSINESS_USE_CASE.md#5-acceptance-matrix) and [all workflow steps](workflow-demo/WORKFLOW_WALKTHROUGH.md).

## 6. Proposed pilot success and prioritization

Prioritize hard readiness, human authority, access, integrity and recovery before LLM expansion. Next: one approved source adapter and identity integration, then sandbox and shadow pilot. Defer travel optimization, multi-day calendar and external communications until actual need and constraints are known.

| Metric to collect | Definition | Interpretation |
|---|---|---|
| Invalid commitments | Invalid / audited commitments | Hard quality guard; target zero, investigate any |
| Coordination time | Median minutes from complete evidence to approved appointment | Compare baseline and scoped pilot |
| Exception resolution | Time from detection to verified resolution | Operational handoff efficiency |
| Failed visits | Failed / scheduled visits, cause breakdown | Validate whether coordination helps |
| Adoption | Active coordinators / pilot cohort; human approval of eligible proposals | Avoid automation without real operator value |
| Model reliability | Valid allowed responses, fallback and prioritization agreement | Separate from deterministic gate accuracy |
| Cost | Staff time, model/infra/support, integration effort | Measured savings minus costs, not invented percentages |

Use customer-approved baselines, representative data, denominators, time windows and review owners. The 5/5 synthetic gate evaluation and 4-to-0 baseline comparison prove intended logic on designed cases, not realized benefits.

## 7. Real-world delivery / handoff

Proposed stages: discovery and data ownership -> synthetic prototype -> authenticated source sandbox -> shadow mode with no real write-back -> limited governed pilot -> monitored handover. Require independent privacy/security/domain approval and data processing/retention policy before real use. Agree escalation, incident ownership and rollback. Teach staff what “Needs review”, “Blocked” and “Awaiting patient” mean. Keep a support runbook and versioned integration contracts.

Plain-language customer update example (hypothetical): “This case remains blocked because the source quality disposition is not released. The temperature event has been recorded, but it does not replace the quality decision. The coordinator can review staffing options, but no appointment can be approved until the source owner resolves the outstanding requirement.”

[Real-world handoff](BUSINESS_USE_CASE.md#7-real-world-delivery--handoff) · [Deployment](DEPLOYMENT.md) · [Security](../SECURITY.md)
