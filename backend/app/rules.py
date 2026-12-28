"""Single authority for deterministic operational readiness and assignment rules."""

from .schemas import Candidate, Nurse, Proposal, VisitCase
from .seed import NURSES, SLOTS

RESERVED = {"awaiting_patient", "scheduled", "completed"}


def blockers(case: VisitCase) -> list[str]:
    conditions = [
        (case.delivery != "delivered", "DELIVERY_NOT_READY"),
        (case.temperature != "within_policy", "TEMPERATURE_EXCEPTION"),
        (case.quality != "clear", "QUALITY_NOT_RELEASED"),
        (case.authorization != "verified", "AUTHORIZATION_PENDING"),
    ]
    return [reason for failed, reason in conditions if failed]


def conflicts(nurse: Nurse, case: VisitCase, cases: list[VisitCase]) -> list[str]:
    start, end = SLOTS[case.slot]
    result = []
    for other in cases:
        proposal = other.proposal
        if other.id == case.id or other.state not in RESERVED or not proposal:
            continue
        if proposal.nurse_id != nurse.id:
            continue
        a, b = SLOTS[proposal.slot]
        if start < b and a < end:
            result.append(f"Conflicts with {other.id}")
    return result


def candidates(case: VisitCase, cases: list[VisitCase]) -> list[Candidate]:
    result = []
    for nurse in NURSES:
        checks = [
            (not nurse.verified, "Credential verification missing"),
            (nurse.region != case.region, "Outside service region"),
            (case.slot not in nurse.slots, "Requested window unavailable"),
        ]
        reasons = [reason for failed, reason in checks if failed] + conflicts(nurse, case, cases)
        result.append(
            Candidate(
                nurse_id=nurse.id,
                name=nurse.name,
                eligible=not reasons,
                reasons=reasons,
            )
        )
    return result


def proposal_valid(case: VisitCase, cases: list[VisitCase]) -> bool:
    if blockers(case) or not case.proposal or case.proposal.slot != case.slot:
        return False
    return any(
        candidate.eligible and candidate.nurse_id == case.proposal.nurse_id
        for candidate in candidates(case, cases)
    )


def choose(case: VisitCase, evidence: list[Candidate]) -> Proposal | None:
    selected = next((candidate for candidate in evidence if candidate.eligible), None)
    if not selected:
        return None
    return Proposal(nurse_id=selected.nurse_id, nurse_name=selected.name, slot=case.slot)
