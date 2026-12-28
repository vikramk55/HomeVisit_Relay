"""Production token verification with operator-managed public signing keys."""

import json
from pathlib import Path
from typing import Protocol

import jwt
from pydantic import BaseModel, ConfigDict, Field, TypeAdapter, ValidationError

from .config import Settings
from .errors import AppError
from .schemas import Principal


class Authenticator(Protocol):
    def resolve(self, token: str) -> Principal | None: ...


class Assignment(BaseModel):
    model_config = ConfigDict(extra="forbid")
    subject: str = Field(min_length=1, max_length=255)
    principal: Principal


class OidcAuthenticator:
    """Validate signature, issuer, audience, expiry, authorized client and API scope."""

    def __init__(self, settings: Settings) -> None:
        self._settings = settings

    def resolve(self, token: str) -> Principal | None:
        try:
            header = jwt.get_unverified_header(token)
            if header.get("alg") != "RS256" or not header.get("kid"):
                return None
            jwks = json.loads(Path(self._settings.oidc_jwks_file).read_text(encoding="utf-8"))
            keys = [
                key
                for key in jwks["keys"]
                if key.get("kid") == header["kid"] and key.get("kty") == "RSA"
            ]
            if len(keys) != 1:
                return None
            key = jwt.PyJWK.from_dict(keys[0], algorithm="RS256").key
            claims = jwt.decode(
                token,
                key,
                algorithms=["RS256"],
                issuer=self._settings.oidc_issuer,
                audience=self._settings.oidc_audience,
                options={"require": ["exp", "iat", "sub", "iss", "aud"]},
            )
            client = claims.get("azp") or claims.get("client_id")
            scopes = claims.get("scp") or claims.get("scope") or ""
            if client != self._settings.oidc_client_id or not isinstance(scopes, str):
                return None
            if self._settings.oidc_scope not in scopes.split():
                return None
            records = TypeAdapter(list[Assignment]).validate_json(
                Path(self._settings.identity_file).read_bytes()
            )
            if len({record.subject for record in records}) != len(records) or len(
                {record.principal.id for record in records}
            ) != len(records):
                return None
            matches = [record.principal for record in records if record.subject == claims["sub"]]
            if len(matches) != 1:
                return None
            principal = matches[0]
            if principal.role in {"patient", "nurse"} and not principal.scope:
                return None
            return principal
        except (jwt.PyJWTError, ValueError, KeyError, TypeError, ValidationError):
            return None
        except OSError:
            raise AppError(503, "Identity verification configuration unavailable.") from None
