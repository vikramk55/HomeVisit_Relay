# Operational workflow runbook — HomeVisit Relay

[README](../README.md) · [Captured HTML gallery](workflow-demo/index.html) · [Generated evidence report](workflow-demo/WORKFLOW_WALKTHROUGH.md) · [Manifest](workflow-demo/capture_manifest.json)

## Prerequisites for workflow validation

Run backend at 127.0.0.1:8000 and frontend at 127.0.0.1:5173; confirm health/config. Mock is reliable without model; for actual advisory run Ollama on loopback 11434 and configure backend model, verify actual result card. Keep a separate synthetic capture/test DB. Only reset synthetic data. Review 20-image evidence bundle and screenshot 09 provider; if model unavailable, honestly show explicit mock fallback. Open README, rules.py, workflow.py, case_store.py, agents/providers.py and test_acceptance.py. Use [setup](../README.md#quick-start--windows) and [Ollama](../README.md#free-model-integration-optional-no-api-keys).

Operational scope: “This is a fictional operational coordination MVP. Source dispositions, staffing rules and human review control appointments. The model can prioritize one follow-up but cannot approve or release a case.”

## Six scenarios in capture order

Reset demo as coordinator -> Reset data; all five To triage. Switch persona revokes local session; after every switch select intended case. For the collision scenario leave HV-103 and HV-105 unapproved until both drafts exist. See the generated screenshot report for image links and observed outcomes.

| # | Actions | Expected outcome |
|---|---|---|
| 1 | HV-101 coordinator Run agent workflow -> expand Nurse scheduling -> Approve proposal -> Patient Confirm visit -> Field nurse Mark visit complete -> coordinator audit | Needs review (Maya morning), Awaiting patient, Scheduled, Completed. Human controls and audit. Captures 01–05. |
| 2 | HV-102 plan -> Fulfillment manager Delivery Delivered Apply | Blocked delivery; Needs review Avery afternoon on verified fictional update, no automatic approval. 06–07. |
| 3 | HV-103 plan -> Generate AI priority -> fulfillment Temperature Within policy Apply -> Quality Released Apply | Two holds; advisory preserves both; after temp still quality block; both resolved yields Maya afternoon draft. 08–11. |
| 4 | Coordinator HV-104 plan -> expand Nurse scheduling | West late (15:00–17:00) nurse Jordan unverified; other nurses wrong region, other exclusions visible. No approve. 12. |
| 5 | HV-105 plan -> fulfillment Authorization Verified Apply | Pending block then Maya afternoon draft. 13–14. |
| 6 | Inspect HV-103 Maya draft and HV-105 Maya draft -> approve HV-103 -> attempt HV-105 stale approval WITHOUT replan -> Re-evaluate HV-105 -> expand scheduling -> approve Sam | First reserved, second 409; Maya Conflicts with HV-103, Sam eligible, second approval Awaiting patient. 15–20. |

[Captured workflow evidence](workflow-demo/WORKFLOW_WALKTHROUGH.md). Patient A account only owns HV-101; cannot confirm other cases. Maya demo nurse only sees own assignments. Do not invent patient/final completion for HV-102/3/5. For HV-104 no real credential update exists.

## Exception recovery and regression validation

Reset fresh -> HV-101 plan -> approve -> confirm (not complete). Fulfillment changes delivery Delayed, Apply. Show withdrawal and Blocked, nurse loses assignment, patient cannot confirm. Delivered Apply -> Needs review, reapprove, reconfirm, nurse complete. This is browser smoke exception recovery, not another screenshot in the 20-capture set. Other cases: reject with reason, patient different window reschedule, nurse flag (quality unknown), unauthorized persona, invalid/replayed requests, stale rev, model unavailable. See [acceptance and negative tests](VERIFICATION.md#3-acceptance-and-negative-tests).

## Operational incident and corrective actions

- Situation: browser smoke hit Confirm visit timeout after role switch.
- Task: make repeatable workflow test and ensure correct patient identity/state.
- Action: synchronize actual workspace/persona and expected state, scope selectors, rerun against running servers. Exact asynchronous cause not instrumented.
- Result: Windows smoke reported PASS. This is a test reliability result, not business savings.

Alternative: native Ollama error 0xc0000005; use CPU-only configuration, verify standalone generation and actual UI Provider ollama at 8,359 ms. Exact driver cause unproven. Dependency findings corrected in build by pinned version upgrades and rescans. Earlier partial capture corrected by candidate-row scoping; final operator reports all 20, verify manifest. Record observed results and distinguish them from proposed deployment outcomes.

## Handover

Show the static gallery and current app separately. The HTML gallery contains captured real UI screenshots, not a live booking engine. If a demo fails, admit the failing layer and use evidence to discuss recovery. Explain proposed upstream data contract, shadow pilot and success metrics. Do not claim clinical clearance, deployed production, customer savings or cloud validation. Record known limitations and remaining validation requirements.
