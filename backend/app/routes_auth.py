"""Local simulation login and verified identity endpoints."""

from typing import Annotated

from fastapi import APIRouter, Depends, Request, Response
from fastapi.security import HTTPAuthorizationCredentials

from .errors import require
from .schemas import LoginRequest
from .security import BEARER, LoggedIn
from .seed import PERSONAS

router = APIRouter(prefix="/api/auth")


@router.post("/dev/login")
def dev_login(payload: LoginRequest, request: Request) -> dict:
    settings = request.app.state.settings
    require(settings.local, "Local simulation disabled.", 404)
    token = request.app.state.sessions.issue(PERSONAS[payload.role], settings.session_seconds)
    return {"access_token": token, "user": PERSONAS[payload.role]}


@router.get("/me")
def me(principal: LoggedIn) -> dict:
    return principal.model_dump()


@router.post("/logout", status_code=204)
def logout(
    request: Request,
    principal: LoggedIn,
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(BEARER)],
) -> Response:
    if request.app.state.settings.local and credentials:
        request.app.state.sessions.revoke(credentials.credentials)
    return Response(status_code=204)
