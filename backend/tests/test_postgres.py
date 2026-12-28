"""Optional PostgreSQL acceptance path, run by CI with a disposable DB only."""

import os
from concurrent.futures import ThreadPoolExecutor
from uuid import uuid4

import pytest
from app.case_store import SqlCaseStore
from app.database import Database
from app.errors import AppError
from app.migrations import initialize
from app.schemas import Command
from app.seed import PERSONAS
from app.service import CaseService

URL = os.getenv("TEST_DATABASE_URL", "")


@pytest.mark.skipif(not URL, reason="Disposable PostgreSQL TEST_DATABASE_URL not configured")
def test_postgres_cross_case_reservation():
    database = Database("", URL)
    initialize(database)
    store = SqlCaseStore(database)
    store.reset_demo()
    service = CaseService(store)
    coordinator = PERSONAS["coordinator"]
    fulfillment = PERSONAS["fulfillment"]

    def cmd(principal, case_id, version, action, value=None):
        return service.command(
            principal,
            case_id,
            Command(
                action=action, value=value, expected_version=version, idempotency_key=str(uuid4())
            ),
        )

    cmd(fulfillment, "HV-103", 0, "temperature", "within_policy")
    cmd(fulfillment, "HV-103", 1, "quality", "clear")
    cmd(fulfillment, "HV-105", 0, "authorization", "verified")

    def approve(case_id, version):
        try:
            cmd(coordinator, case_id, version, "approve")
            return 200
        except AppError as exc:
            return exc.status

    with ThreadPoolExecutor(max_workers=2) as pool:
        a = pool.submit(approve, "HV-103", 2)
        b = pool.submit(approve, "HV-105", 1)
    assert sorted([a.result(), b.result()]) == [200, 409]
