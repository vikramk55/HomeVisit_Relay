"""Actor-specific state transitions, independent of HTTP and database details."""

from typing import cast

from .agents.communications import notify, withdraw
from .agents.orchestrator import plan
from .errors import require
from .rules import proposal_valid
from .schemas import Authorization, Command, Delivery, Quality, Role, Slot, Temperature, VisitCase
from .seed import SLOTS

ACTIONS = {
    "coordinator": {"plan", "approve", "reject"},
    "fulfillment": {"delivery", "temperature", "quality", "authorization"},
    "patient": {"confirm", "reschedule"},
    "nurse": {"complete", "flag"},
}


def coordinate(case: VisitCase, cases: list[VisitCase], cmd: Command) -> str:
    if cmd.action == "plan":
        require(
            case.state in {"new", "blocked", "review_required"},
            "Active or completed visits cannot be re-planned directly.",
        )
        return plan(case, cases)
    require(case.state == "review_required", "No proposal awaits review.")
    if cmd.action == "approve":
        require(proposal_valid(case, cases), "Proposal is stale. Re-run planning.")
        case.approved = True
        case.state = "awaiting_patient"
        notify(case, "patient", "A proposed visit is ready for confirmation.")
        return "APPROVED_AWAITING_PATIENT"
    require(bool(cmd.value and cmd.value.strip()), "A review reason is required.", 422)
    case.state = "blocked"
    case.proposal = None
    case.blockers = ["COORDINATOR_REJECTED"]
    notify(case, "coordinator", "Proposal rejected: " + (cmd.value or "").strip())
    return "PROPOSAL_REJECTED"


def fulfillment(case: VisitCase, cases: list[VisitCase], cmd: Command) -> str:
    require(case.state != "completed", "Completed visits are immutable.")
    allowed = {
        "delivery": {"delivered", "delayed", "in_transit"},
        "temperature": {"within_policy", "excursion", "unknown"},
        "quality": {"clear", "hold", "unknown"},
        "authorization": {"verified", "pending"},
    }
    require(cmd.value in allowed[cmd.action], "Invalid upstream status.", 422)
    if getattr(case, cmd.action) == cmd.value:
        return "UPSTREAM_NO_CHANGE"
    if case.state in {"awaiting_patient", "scheduled"}:
        withdraw(case)
    if cmd.action == "delivery":
        case.delivery = cast(Delivery, cmd.value)
    elif cmd.action == "temperature":
        case.temperature = cast(Temperature, cmd.value)
    elif cmd.action == "quality":
        case.quality = cast(Quality, cmd.value)
    else:
        case.authorization = cast(Authorization, cmd.value)
    return "UPSTREAM_REPLAN:" + plan(case, cases)


def patient(case: VisitCase, cases: list[VisitCase], cmd: Command) -> str:
    if cmd.action == "confirm":
        require(
            case.state == "awaiting_patient" and case.approved,
            "No approved visit awaits confirmation.",
        )
        require(proposal_valid(case, cases), "Visit no longer meets readiness gates.")
        case.patient_confirmed = True
        case.state = "scheduled"
        notify(case, "nurse", "A visit has been confirmed.")
        notify(case, "patient", "Your visit is confirmed.")
        return "VISIT_SCHEDULED"
    require(case.state in {"awaiting_patient", "scheduled"}, "No active visit to reschedule.")
    require(cmd.value in SLOTS and cmd.value != case.slot, "Choose a different valid window.", 422)
    withdraw(case)
    case.slot = cast(Slot, cmd.value)
    return "RESCHEDULE:" + plan(case, cases)


def nurse(case: VisitCase, cases: list[VisitCase], cmd: Command) -> str:
    require(
        case.state == "scheduled" and case.approved and case.patient_confirmed,
        "Only confirmed visits can be completed or flagged.",
    )
    require(proposal_valid(case, cases), "Visit no longer meets readiness gates.")
    if cmd.action == "complete":
        case.state = "completed"
        notify(case, "coordinator", "Field visit marked complete.")
        return "VISIT_COMPLETED"
    withdraw(case)
    case.quality = "unknown"
    return "FIELD_EXCEPTION:" + plan(case, cases)


def apply(role: Role, case: VisitCase, cases: list[VisitCase], command: Command) -> str:
    require(command.action in ACTIONS[role], "Persona cannot perform this action.", 403)
    handlers = {
        "coordinator": coordinate,
        "fulfillment": fulfillment,
        "patient": patient,
        "nurse": nurse,
    }
    return handlers[role](case, cases, command)
