"""FastAPI composition root: settings, adapters, middleware, route groups."""

import logging
from contextlib import asynccontextmanager
from time import monotonic
from uuid import uuid4

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from .agents.providers import MockProvider, OllamaProvider
from .agents.runtime import AgentRuntime
from .agents.service import AdviceService
from .case_store import SqlCaseStore
from .config import Settings
from .database import Database
from .errors import AppError
from .migrations import initialize, verify_schema
from .oidc_auth import OidcAuthenticator
from .routes_auth import router as auth_router
from .routes_cases import router as case_router
from .routes_public import router as public_router
from .service import CaseService
from .session_store import SqlSessionStore

LOGGER = logging.getLogger("homevisit.api")


def create_app(settings: Settings | None = None) -> FastAPI:
    config = settings or Settings.from_env()
    config.validate()
    database = Database(config.database_path, config.database_url)
    store = SqlCaseStore(database)
    sessions = SqlSessionStore(database)
    provider = (
        OllamaProvider(config.ollama_model, config.agent_timeout)
        if config.agent_provider == "ollama"
        else MockProvider()
    )

    @asynccontextmanager
    async def lifespan(_: FastAPI):
        logging.basicConfig(
            level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s"
        )
        if config.local:
            initialize(database)
            store.seed_if_empty()
        else:
            verify_schema(database)
        yield

    app = FastAPI(
        title="HomeVisit Relay API",
        version="2.0.0",
        lifespan=lifespan,
        docs_url="/docs" if config.local else None,
        redoc_url=None,
        openapi_url="/openapi.json" if config.local else None,
    )
    app.state.settings = config
    app.state.database = database
    app.state.store = store
    app.state.sessions = sessions
    app.state.authenticator = sessions if config.local else OidcAuthenticator(config)
    app.state.cases = CaseService(store)
    app.state.advice = AdviceService(
        app.state.cases, store, AgentRuntime(provider), config.agent_daily_limit
    )
    app.add_middleware(
        CORSMiddleware,
        allow_origins=[config.frontend_origin],
        allow_credentials=False,
        allow_methods=["GET", "POST"],
        allow_headers=["Authorization", "Content-Type"],
    )
    install_handlers(app)
    app.include_router(public_router)
    app.include_router(auth_router)
    app.include_router(case_router)
    return app


def install_handlers(app: FastAPI) -> None:
    @app.exception_handler(AppError)
    async def application_error(_: Request, exc: AppError):
        return JSONResponse(status_code=exc.status, content={"detail": str(exc)})

    @app.exception_handler(RequestValidationError)
    async def invalid_request(_: Request, __: RequestValidationError):
        return JSONResponse(
            status_code=422, content={"detail": "Invalid request fields or values."}
        )

    @app.middleware("http")
    async def response_policy(request: Request, call_next):
        start, request_id = monotonic(), str(uuid4())
        try:
            response = await call_next(request)
        except Exception:
            LOGGER.error("request_failed request_id=%s", request_id)
            response = JSONResponse(
                status_code=503, content={"detail": "Service temporarily unavailable."}
            )
        response.headers["Cache-Control"] = "no-store"
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Referrer-Policy"] = "no-referrer"
        response.headers["X-Request-ID"] = request_id
        LOGGER.info(
            "request_complete request_id=%s status=%d duration_ms=%d",
            request_id,
            response.status_code,
            round((monotonic() - start) * 1000),
        )
        return response


app = create_app()
