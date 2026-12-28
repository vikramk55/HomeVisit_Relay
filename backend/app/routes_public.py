"""Public health and minimal identity configuration endpoints."""

from fastapi import APIRouter, Request

from .migrations import verify_schema

router = APIRouter(prefix="/api")


@router.get("/health")
def health(request: Request) -> dict:
    verify_schema(request.app.state.database)
    return {"status": "ok"}


@router.get("/config")
def config(request: Request) -> dict:
    settings = request.app.state.settings
    return {
        "auth_mode": "demo" if settings.local else "oidc",
        "agent_provider": settings.agent_provider,
        "oidc": None
        if settings.local
        else {
            "authority": settings.oidc_issuer,
            "client_id": settings.oidc_client_id,
            "scope": "openid profile " + (settings.oidc_request_scope or settings.oidc_scope),
        },
    }
