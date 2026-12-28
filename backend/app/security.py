"""HTTP bearer authentication and fixed security event logging."""

import logging
from typing import Annotated

from fastapi import Depends, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from .errors import AppError
from .schemas import Principal

LOGGER = logging.getLogger("homevisit.security")
BEARER = HTTPBearer(auto_error=False)


def require_principal(
    request: Request,
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(BEARER)],
) -> Principal:
    if not credentials or len(credentials.credentials) > 8192:
        LOGGER.warning("authentication_rejected")
        raise AppError(401, "Authentication required.")
    principal = request.app.state.authenticator.resolve(credentials.credentials)
    if not principal:
        LOGGER.warning("authentication_rejected")
        raise AppError(401, "Session expired or access denied.")
    return principal


LoggedIn = Annotated[Principal, Depends(require_principal)]
