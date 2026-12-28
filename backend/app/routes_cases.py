"""Protected case, command, roster and audit operations."""

from typing import Annotated

from fastapi import APIRouter, Path, Request

from .errors import require
from .schemas import Advice, AdviceRequest, Command
from .security import LoggedIn
from .seed import NURSES

router = APIRouter(prefix="/api")
CaseId = Annotated[str, Path(pattern=r"^HV-[0-9]{3}$")]


@router.get("/cases")
def cases(request: Request, principal: LoggedIn) -> list[dict]:
    return request.app.state.cases.list_cases(principal)


@router.post("/cases/{case_id}/commands")
def command(request: Request, principal: LoggedIn, case_id: CaseId, payload: Command) -> dict:
    return request.app.state.cases.command(principal, case_id, payload)


@router.get("/cases/{case_id}/audit")
def audit(request: Request, principal: LoggedIn, case_id: CaseId) -> list[dict]:
    return request.app.state.cases.audit(principal, case_id)


@router.post("/cases/{case_id}/advice", response_model=Advice)
def advice(
    request: Request, principal: LoggedIn, case_id: CaseId, payload: AdviceRequest
) -> Advice:
    return request.app.state.advice.get(principal, case_id, payload.expected_version)


@router.get("/roster")
def roster(principal: LoggedIn) -> list[dict]:
    require(principal.role == "coordinator", "Roster unavailable.", 403)
    return [nurse.model_dump(mode="json") for nurse in NURSES]


@router.post("/reset")
def reset(request: Request, principal: LoggedIn) -> dict:
    require(
        request.app.state.settings.local and principal.role == "coordinator",
        "Demo reset unavailable.",
        403,
    )
    request.app.state.store.reset_demo()
    return {"status": "reset"}
