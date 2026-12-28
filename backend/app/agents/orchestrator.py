"""Bounded orchestration; tools return evidence and cannot approve a visit."""

from ..rules import blockers, candidates, choose
from ..schemas import Trace, VisitCase


def plan(case: VisitCase, cases: list[VisitCase]) -> str:
    case.approved = False
    case.patient_confirmed = False
    reasons = blockers(case)
    evidence = candidates(case, cases)
    proposal = choose(case, evidence)
    case.blockers = reasons + ([] if proposal else ["NO_ELIGIBLE_NURSE"])
    case.proposal = None if case.blockers else proposal
    case.state = "blocked" if case.blockers else "review_required"
    case.trace = [
        Trace(
            agent="Fulfillment",
            tool="read_shipment",
            outcome="hold" if case.delivery != "delivered" else "pass",
            evidence={"delivery": case.delivery},
        ),
        Trace(
            agent="Compliance & safety",
            tool="check_readiness",
            outcome="hold" if reasons else "pass",
            evidence={
                "temperature": case.temperature,
                "quality": case.quality,
                "authorization": case.authorization,
                "blockers": reasons,
            },
        ),
        Trace(
            agent="Nurse scheduling",
            tool="evaluate_roster",
            outcome="pass" if proposal else "hold",
            evidence={"candidates": [item.model_dump(mode="json") for item in evidence]},
        ),
        Trace(
            agent="Orchestrator",
            tool="derive_plan",
            outcome="hold" if case.blockers else "pass",
            evidence={"state": case.state, "blockers": case.blockers},
        ),
        Trace(
            agent="Communications",
            tool="stage_followup",
            outcome="waiting",
            evidence={"external_send": False},
        ),
    ]
    return "RESOLVE_EXCEPTION" if case.blockers else "REQUEST_COORDINATOR_REVIEW"
