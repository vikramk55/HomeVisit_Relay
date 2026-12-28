"""Server-side resource authorization and minimum field projections."""

from .errors import require
from .schemas import Principal, VisitCase

STAFF = {"coordinator", "fulfillment"}


def visible(principal: Principal, case: VisitCase) -> bool:
    if principal.role in STAFF:
        return True
    if principal.role == "patient":
        return principal.scope == case.id
    return bool(
        case.state in {"awaiting_patient", "scheduled", "completed"}
        and case.proposal
        and case.proposal.nurse_id == principal.scope
    )


def authorize(principal: Principal, case: VisitCase) -> None:
    require(visible(principal, case), "Case not found for this identity.", 404)


def view(principal: Principal, case: VisitCase) -> dict:
    body = case.model_dump(mode="json")
    if principal.role in STAFF:
        return body
    fields = {
        "id",
        "patient",
        "title",
        "region",
        "slot",
        "state",
        "version",
        "delivery",
        "proposal",
        "patient_confirmed",
    }
    projected = {key: body[key] for key in fields}
    if principal.role == "patient" and case.state not in {
        "scheduled",
        "awaiting_patient",
        "completed",
    }:
        projected["proposal"] = None
    projected["messages"] = [
        item.model_dump(mode="json") for item in case.messages if item.audience == principal.role
    ]
    return projected
