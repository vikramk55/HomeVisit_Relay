"""Runtime configuration; no reference project credentials or cloud defaults."""

from dataclasses import dataclass, field
from os import getenv
from pathlib import Path
from urllib.parse import urlsplit

from psycopg.conninfo import conninfo_to_dict


def secret_value(name: str) -> str:
    """Prefer an injected secret file; never embed secret material in code."""
    path = getenv(name + "_FILE", "")
    if path:
        try:
            return Path(path).read_text(encoding="utf-8").strip()
        except OSError:
            raise ValueError("Database secret configuration unavailable.") from None
    return getenv(name, "")


def https_origin(value: str) -> bool:
    parsed = urlsplit(value)
    return bool(
        parsed.scheme == "https"
        and parsed.hostname
        and not parsed.username
        and not parsed.password
        and not parsed.path
        and not parsed.query
        and not parsed.fragment
        and "*" not in value
    )


@dataclass(frozen=True)
class Settings:
    app_env: str = "local"
    database_path: str = "backend/data/homevisit.db"
    database_url: str = field(default="", repr=False)
    frontend_origin: str = "http://127.0.0.1:5173"
    oidc_issuer: str = ""
    oidc_audience: str = ""
    oidc_client_id: str = ""
    oidc_scope: str = ""
    oidc_request_scope: str = ""
    oidc_jwks_file: str = ""
    identity_file: str = ""
    agent_provider: str = "mock"
    ollama_model: str = "qwen2.5:1.5b-instruct"
    agent_timeout: float = 15.0
    agent_daily_limit: int = 20
    session_seconds: int = 3600

    @classmethod
    def from_env(cls) -> "Settings":
        return cls(
            app_env=getenv("APP_ENV", "local"),
            database_path=getenv("LOCAL_DATA_FILE", "backend/data/homevisit.db"),
            database_url=secret_value("DATABASE_URL"),
            frontend_origin=getenv("FRONTEND_ORIGIN", "http://127.0.0.1:5173"),
            oidc_issuer=getenv("OIDC_ISSUER", ""),
            oidc_audience=getenv("OIDC_AUDIENCE", ""),
            oidc_client_id=getenv("OIDC_CLIENT_ID", ""),
            oidc_scope=getenv("OIDC_SCOPE", ""),
            oidc_request_scope=getenv("OIDC_REQUEST_SCOPE", ""),
            oidc_jwks_file=getenv("OIDC_JWKS_FILE", ""),
            identity_file=getenv("IDENTITY_FILE", ""),
            agent_provider=getenv("AGENT_PROVIDER", "mock"),
            ollama_model=getenv("OLLAMA_MODEL", "qwen2.5:1.5b-instruct"),
            agent_timeout=float(getenv("AGENT_TIMEOUT_SECONDS", "15")),
            agent_daily_limit=int(getenv("AGENT_DAILY_LIMIT", "20")),
        )

    @property
    def local(self) -> bool:
        return self.app_env == "local"

    def validate(self) -> None:
        if self.app_env not in {"local", "production"}:
            raise ValueError("APP_ENV must be local or production.")
        if self.agent_provider not in {"mock", "ollama"}:
            raise ValueError("AGENT_PROVIDER must be mock or ollama.")
        if not 1 <= self.agent_timeout <= 60 or not 1 <= self.agent_daily_limit <= 100:
            raise ValueError("Invalid bounded agent settings.")
        if self.local:
            if self.frontend_origin not in {"http://127.0.0.1:5173", "http://localhost:5173"}:
                raise ValueError("Local mode is loopback-only.")
            return
        if not https_origin(self.frontend_origin):
            raise ValueError("Production requires an exact HTTPS frontend origin.")
        issuer = urlsplit(self.oidc_issuer)
        if (
            issuer.scheme != "https"
            or not issuer.hostname
            or issuer.username
            or issuer.password
            or issuer.query
            or issuer.fragment
            or not all([self.oidc_audience, self.oidc_client_id, self.oidc_scope])
        ):
            raise ValueError("Production requires explicit HTTPS OIDC configuration.")
        if not all(Path(p).is_file() for p in (self.oidc_jwks_file, self.identity_file)):
            raise ValueError("Production requires operator-managed JWKS and identity files.")
        if not self.database_url:
            raise ValueError("Production requires PostgreSQL.")
        # TLS and trusted CA verification must be explicit, not an optional default.
        try:
            options = conninfo_to_dict(self.database_url)
        except Exception:
            raise ValueError("Database connection configuration is invalid.") from None
        if options.get("sslmode") != "verify-full":
            raise ValueError("Production database must use sslmode=verify-full.")
