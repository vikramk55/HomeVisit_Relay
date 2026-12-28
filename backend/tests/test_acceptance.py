"""Executable acceptance criteria for the new enterprise boundary."""

from concurrent.futures import ThreadPoolExecutor
from uuid import uuid4

import pytest
from app.config import Settings
from app.main import create_app
from fastapi.testclient import TestClient


@pytest.fixture
def client(tmp_path):
    settings = Settings(database_path=str(tmp_path / "relay.db"))
    with TestClient(create_app(settings)) as api:
        yield api


def login(client, role):
    response = client.post("/api/auth/dev/login", json={"role": role})
    assert response.status_code == 200, response.text
    return {"Authorization": "Bearer " + response.json()["access_token"]}


def cases(client, token):
    return client.get("/api/cases", headers=token).json()


def case(client, token, case_id="HV-101"):
    return next(item for item in cases(client, token) if item["id"] == case_id)


def command(client, token, action, version, case_id="HV-101", value=None, key=None):
    return client.post(
        f"/api/cases/{case_id}/commands",
        headers=token,
        json={
            "action": action,
            "value": value,
            "expected_version": version,
            "idempotency_key": key or str(uuid4()),
        },
    )


def test_spoofed_role_header_cannot_authenticate(client):
    assert client.get("/api/cases", headers={"X-Demo-Role": "coordinator"}).status_code == 401


def test_logout_revokes_session(client):
    token = login(client, "coordinator")
    assert client.get("/api/cases", headers=token).status_code == 200
    assert client.post("/api/auth/logout", headers=token).status_code == 204
    assert client.get("/api/cases", headers=token).status_code == 401


def test_success_and_delivery_recovery(client):
    coordinator = login(client, "coordinator")
    patient = login(client, "patient")
    nurse = login(client, "nurse")
    fulfillment = login(client, "fulfillment")
    assert command(client, coordinator, "plan", 0).status_code == 200
    assert command(client, coordinator, "approve", 1).status_code == 200
    assert command(client, patient, "confirm", 2).status_code == 200
    assert case(client, coordinator)["state"] == "scheduled"
    assert command(client, fulfillment, "delivery", 3, value="delayed").status_code == 200
    current = case(client, coordinator)
    assert current["state"] == "blocked"
    assert not current["approved"] and current["proposal"] is None
    assert cases(client, nurse) == []
    assert command(client, patient, "confirm", 4).status_code == 409
    assert command(client, fulfillment, "delivery", 4, value="delivered").status_code == 200
    assert case(client, coordinator)["state"] == "review_required"
    assert command(client, coordinator, "approve", 5).status_code == 200
    assert command(client, patient, "confirm", 6).status_code == 200
    assert command(client, nurse, "complete", 7).status_code == 200
    assert case(client, coordinator)["state"] == "completed"


def test_access_scope_and_action_permissions(client):
    patient = login(client, "patient")
    assert [c["id"] for c in cases(client, patient)] == ["HV-101"]
    assert "trace" not in case(client, patient)
    assert command(client, patient, "plan", 0).status_code == 403
    assert command(client, patient, "confirm", 0, "HV-102").status_code == 404
    assert client.get("/api/cases/HV-101/audit", headers=patient).status_code == 403


def test_cold_chain_signal_and_quality_are_independent_gates(client):
    coordinator = login(client, "coordinator")
    fulfillment = login(client, "fulfillment")
    assert command(client, coordinator, "plan", 0, "HV-103").status_code == 200
    blocked = case(client, coordinator, "HV-103")
    assert set(blocked["blockers"]) == {"TEMPERATURE_EXCEPTION", "QUALITY_NOT_RELEASED"}
    assert command(client, fulfillment, "quality", 1, "HV-103", "clear").status_code == 200
    assert case(client, coordinator, "HV-103")["state"] == "blocked"
    assert (
        command(client, fulfillment, "temperature", 2, "HV-103", "within_policy").status_code == 200
    )
    assert case(client, coordinator, "HV-103")["state"] == "review_required"


def test_concurrent_approvals_are_serialized(client):
    coordinator = login(client, "coordinator")
    fulfillment = login(client, "fulfillment")
    command(client, fulfillment, "temperature", 0, "HV-103", "within_policy")
    command(client, fulfillment, "quality", 1, "HV-103", "clear")
    command(client, fulfillment, "authorization", 0, "HV-105", "verified")
    with ThreadPoolExecutor(max_workers=2) as executor:
        a = executor.submit(command, client, coordinator, "approve", 2, "HV-103")
        b = executor.submit(command, client, coordinator, "approve", 1, "HV-105")
    assert sorted([a.result().status_code, b.result().status_code]) == [200, 409]


def test_idempotency_and_stale_revision(client):
    coordinator = login(client, "coordinator")
    key = str(uuid4())
    assert command(client, coordinator, "plan", 0, key=key).status_code == 200
    assert command(client, coordinator, "plan", 0, key=key).json()["replayed"]
    assert command(client, coordinator, "approve", 0, key=key).status_code == 409
    assert command(client, coordinator, "approve", 0).status_code == 409
    assert case(client, coordinator)["version"] == 1


def test_ai_advice_never_approves_and_has_revision(client):
    coordinator = login(client, "coordinator")
    command(client, coordinator, "plan", 0, "HV-103")
    response = client.post(
        "/api/cases/HV-103/advice", headers=coordinator, json={"expected_version": 1}
    )
    assert response.status_code == 200, response.text
    assert response.json()["action"] in {"CHECK_TEMPERATURE_SIGNAL", "REQUEST_QUALITY_RELEASE"}
    assert response.json()["version"] == 1
    assert case(client, coordinator, "HV-103")["state"] == "blocked"


def test_agent_budget_and_no_store(tmp_path):
    settings = Settings(database_path=str(tmp_path / "limit.db"), agent_daily_limit=1)
    with TestClient(create_app(settings)) as client:
        coordinator = login(client, "coordinator")
        command(client, coordinator, "plan", 0)
        first = client.post(
            "/api/cases/HV-101/advice", headers=coordinator, json={"expected_version": 1}
        )
        assert first.status_code == 200
        assert first.headers["Cache-Control"] == "no-store"
        assert (
            client.post(
                "/api/cases/HV-101/advice", headers=coordinator, json={"expected_version": 1}
            ).status_code
            == 429
        )


def test_nurse_exception_replay_has_no_case(client):
    coordinator = login(client, "coordinator")
    patient = login(client, "patient")
    nurse = login(client, "nurse")
    command(client, coordinator, "plan", 0)
    command(client, coordinator, "approve", 1)
    command(client, patient, "confirm", 2)
    key = str(uuid4())
    response = command(client, nurse, "flag", 3, key=key)
    assert response.status_code == 200
    assert response.json()["case"] is None
    replay = command(client, nurse, "flag", 3, key=key)
    assert replay.json()["replayed"] and replay.json()["case"] is None


def test_patient_reschedule_requires_new_approval(client):
    coordinator = login(client, "coordinator")
    patient = login(client, "patient")
    command(client, coordinator, "plan", 0)
    command(client, coordinator, "approve", 1)
    command(client, patient, "confirm", 2)
    assert command(client, patient, "reschedule", 3, value="afternoon").status_code == 200
    current = case(client, coordinator)
    assert current["state"] == "review_required" and not current["approved"]
    assert current["proposal"]["slot"] == "afternoon"


def test_all_five_scenarios_and_audit(client):
    coordinator = login(client, "coordinator")
    expected = {
        "HV-101": [],
        "HV-102": ["DELIVERY_NOT_READY"],
        "HV-103": ["TEMPERATURE_EXCEPTION", "QUALITY_NOT_RELEASED"],
        "HV-104": ["NO_ELIGIBLE_NURSE"],
        "HV-105": ["AUTHORIZATION_PENDING"],
    }
    for case_id, reasons in expected.items():
        assert command(client, coordinator, "plan", 0, case_id).status_code == 200
        state = case(client, coordinator, case_id)
        assert state["blockers"] == reasons
        assert len(state["trace"]) == 5
        audit = client.get(f"/api/cases/{case_id}/audit", headers=coordinator).json()
        assert len(audit) == 1
        assert audit[0]["version"] == 1


def test_bad_payload_and_reject(client):
    coordinator = login(client, "coordinator")
    assert command(client, coordinator, "plan", 0).status_code == 200
    assert command(client, coordinator, "reject", 1, value="").status_code == 422
    assert command(client, coordinator, "reject", 1, value="Review requested").status_code == 200
    assert case(client, coordinator)["state"] == "blocked"


def test_persistence_and_immutable_completed(tmp_path):
    settings = Settings(database_path=str(tmp_path / "persist.db"))
    with TestClient(create_app(settings)) as client:
        coordinator = login(client, "coordinator")
        patient = login(client, "patient")
        nurse = login(client, "nurse")
        command(client, coordinator, "plan", 0)
        command(client, coordinator, "approve", 1)
        command(client, patient, "confirm", 2)
        command(client, nurse, "complete", 3)
    with TestClient(create_app(settings)) as client:
        coordinator = login(client, "coordinator")
        assert case(client, coordinator)["state"] == "completed"
        assert command(client, coordinator, "plan", 4).status_code == 409
        assert client.post("/api/reset", headers=coordinator).status_code == 200
        assert case(client, coordinator)["state"] == "new"
