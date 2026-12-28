"""Deterministic internal notices; no model-directed outbound sends."""

from ..schemas import Notice, Role, VisitCase


def notify(case: VisitCase, audience: Role, message: str) -> None:
    case.messages.append(Notice(audience=audience, message=message))


def withdraw(case: VisitCase) -> None:
    notify(
        case,
        "patient",
        "Your visit confirmation was withdrawn. Coordination is reviewing the update.",
    )
    notify(case, "nurse", "The previous assignment is no longer valid.")
