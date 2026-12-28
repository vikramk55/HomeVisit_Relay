# HomeVisit Relay — Workflow walkthrough

**Capture completed** · 20/20 screenshots · Configured provider: `ollama`.

Actual screenshots from a local synthetic application. No clinical clearance, live customer deployment or production metrics.

## 1. HV-101 — Happy path

### 1. Eligible proposal

**Action:** Coordinator runs planning.

**Observed:** Maya Chen proposed; nurse eligibility evidence is expanded.

![Eligible proposal](01_hv101_coordinator_eligible_nurse_proposal.png)

### 2. Human-approved visit

**Action:** Coordinator approves; patient signs in.

**Observed:** Patient sees the approved assignment and confirmation action.

![Human-approved visit](02_hv101_patient_approved_visit_awaiting_confirmation.png)

### 3. Patient confirmation

**Action:** Patient confirms the proposed visit.

**Observed:** Visit is Scheduled, not merely proposed.

![Patient confirmation](03_hv101_patient_confirmed_visit_scheduled.png)

### 4. Completed field visit

**Action:** Assigned nurse marks visit complete.

**Observed:** Visit is Completed.

![Completed field visit](04_hv101_field_nurse_visit_completed.png)

### 5. Coordinator audit evidence

**Action:** Coordinator opens completed case.

**Observed:** Completed status and recent workflow audit are visible.

![Coordinator audit evidence](05_hv101_coordinator_completion_audit.png)

## 2. HV-102 — Shipment delay

### 6. Delivery gate blocks planning

**Action:** Coordinator evaluates delayed shipment.

**Observed:** Delivery not ready; no assignment can be approved.

![Delivery gate blocks planning](06_hv102_shipment_delay_blocked.png)

### 7. Verified delivery triggers re-plan

**Action:** Fulfillment applies Delivered.

**Observed:** Avery Brooks is proposed; human approval is still required.

![Verified delivery triggers re-plan](07_hv102_delivery_verified_replanning.png)

## 3. HV-103 — Independent readiness gates and AI advisory

### 8. Two independent blockers

**Action:** Coordinator runs planning.

**Observed:** Temperature and quality blockers both prevent approval.

![Two independent blockers](08_hv103_temperature_and_quality_blockers.png)

### 9. Advisory cannot clear safety gates

**Action:** Coordinator requests bounded model advice.

**Observed:** Provider: ollama · 9000 ms. Both blockers remain; advice cannot approve the visit.

![Advisory cannot clear safety gates](09_hv103_ai_advisory_safety_gates_preserved.png)

### 10. One blocker resolved

**Action:** Fulfillment applies Within policy.

**Observed:** Quality remains on hold; visit is still Blocked.

![One blocker resolved](10_hv103_temperature_resolved_quality_hold.png)

### 11. Both verified source flags restored

**Action:** Fulfillment applies Released.

**Observed:** Maya Chen proposed; case returns to Needs review, not Scheduled.

![Both verified source flags restored](11_hv103_quality_released_eligible_proposal.png)

## 4. HV-104 — Nurse eligibility failure

### 12. Candidate exclusions and no override

**Action:** Coordinator expands Nurse scheduling evidence.

**Observed:** No eligible nurse; candidate exclusion reasons are visible; no Approve button.

![Candidate exclusions and no override](12_hv104_nurse_eligibility_exclusion_evidence.png)

## 5. HV-105 — Authorization pending

### 13. Authorization gate blocks visit

**Action:** Coordinator runs planning.

**Observed:** Pending authorization prevents approval.

![Authorization gate blocks visit](13_hv105_authorization_pending_blocked.png)

### 14. Verified authorization restores eligibility

**Action:** Fulfillment applies Verified.

**Observed:** Eligible draft requires coordinator review.

![Verified authorization restores eligibility](14_hv105_authorization_verified_eligible_proposal.png)

## 6. HV-103 + HV-105 — Stale proposal and double-booking prevention

### 15. First draft

**Action:** Coordinator reviews HV-103.

**Observed:** Maya Chen proposed for the 13:00–15:00 window.

![First draft](15_hv103_double_booking_first_maya_draft.png)

### 16. Second draft uses same nurse and window

**Action:** Coordinator reviews HV-105.

**Observed:** Both drafts can coexist because a draft does not reserve a nurse.

![Second draft uses same nurse and window](16_hv105_double_booking_second_maya_draft.png)

### 17. First approval reserves the nurse

**Action:** Coordinator approves HV-103.

**Observed:** Maya Chen's afternoon window is now reserved.

![First approval reserves the nurse](17_hv103_approval_maya_window_reserved.png)

### 18. Stale second approval rejected

**Action:** Coordinator attempts to approve the old HV-105 draft.

**Observed:** HTTP 409; stale proposal rejected without double-booking.

![Stale second approval rejected](18_hv105_stale_proposal_rejected_http_409.png)

### 19. Safe alternative selected

**Action:** Coordinator re-evaluates HV-105.

**Observed:** Maya is excluded by the HV-103 conflict; Sam Rivera is proposed.

![Safe alternative selected](19_hv105_replanned_sam_rivera_conflict_evidence.png)

### 20. Second visit approved safely

**Action:** Coordinator approves new proposal.

**Observed:** HV-105 awaits patient confirmation with Sam Rivera, not Maya Chen.

![Second visit approved safely](20_hv105_sam_rivera_approved_awaiting_patient.png)
