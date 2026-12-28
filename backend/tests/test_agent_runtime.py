"""Provider contract, privacy boundary and HTTP adapter tests."""

import json

import httpx
import pytest
from app.agents.providers import OllamaProvider
from app.agents.runtime import AgentRuntime, context_for, validate_output


def test_local_provider_payload_and_schema():
    def handler(request):
        assert str(request.url) == "http://127.0.0.1:11434/api/chat"
        payload = json.loads(request.content)
        assert payload["stream"] is False
        assert "tools" not in payload
        assert payload["model"] == "qwen2.5:1.5b-instruct"
        context = json.loads(payload["messages"][1]["content"])
        assert set(context) == {"blockers", "allowed_actions"}
        assert "Authorization" not in request.headers
        assert payload["options"]["num_predict"] == 64
        return httpx.Response(
            200, json={"message": {"content": '{"action":"REQUEST_QUALITY_RELEASE"}'}}
        )

    provider = OllamaProvider("qwen2.5:1.5b-instruct", 1, httpx.MockTransport(handler))
    context = context_for(["TEMPERATURE_EXCEPTION", "QUALITY_NOT_RELEASED"])
    result = AgentRuntime(provider).run(context, 2)
    assert result.action == "REQUEST_QUALITY_RELEASE"
    assert result.provider == "ollama"
    assert not result.fallback


@pytest.mark.parametrize(
    "result",
    [
        {"action": "APPROVE"},
        {"action": "CHECK_DELIVERY", "rationale": "extra"},
        {"action": []},
        "invalid",
    ],
)
def test_output_rejects_unapproved_actions(result):
    with pytest.raises(ValueError):
        validate_output(result, context_for(["DELIVERY_NOT_READY"]))


def test_model_timeout_explicit_fallback():
    def handler(request):
        raise httpx.ReadTimeout("provider diagnostic must not leak", request=request)

    provider = OllamaProvider("qwen2.5:1.5b-instruct", 1, httpx.MockTransport(handler))
    result = AgentRuntime(provider).run(context_for(["DELIVERY_NOT_READY"]), 5)
    assert result.provider == "mock"
    assert result.fallback
    assert result.reason == "MODEL_UNAVAILABLE_OR_INVALID"
    assert result.action == "CHECK_DELIVERY"


def test_model_response_size_bound():
    def handler(_):
        return httpx.Response(200, content=b"x" * 33000)

    provider = OllamaProvider("qwen2.5:1.5b-instruct", 1, httpx.MockTransport(handler))
    result = AgentRuntime(provider).run(context_for(["QUALITY_NOT_RELEASED"]), 0)
    assert result.fallback


def test_unknown_provider_model_denied():
    with pytest.raises(ValueError):
        OllamaProvider("unapproved-cloud-model", 1)


def test_unrecognized_blocker_denied():
    from app.errors import AppError

    with pytest.raises(AppError):
        context_for(["UNKNOWN_INPUT"])


def test_late_advice_rejected_without_changing_case(tmp_path):
    from uuid import uuid4

    from app.agents.service import AdviceService
    from app.case_store import SqlCaseStore
    from app.database import Database
    from app.errors import AppError
    from app.migrations import initialize
    from app.schemas import Command
    from app.seed import PERSONAS
    from app.service import CaseService

    database = Database(str(tmp_path / "advice.db"))
    initialize(database)
    store = SqlCaseStore(database)
    store.seed_if_empty()
    service = CaseService(store)
    coordinator = PERSONAS["coordinator"]
    fulfillment = PERSONAS["fulfillment"]
    service.command(
        coordinator,
        "HV-101",
        Command(action="plan", expected_version=0, idempotency_key=str(uuid4())),
    )

    class VersionChangingProvider:
        name = "ollama"

        def advise(self, context):
            # A source event during inference must be able to commit without waiting on the model.
            service.command(
                fulfillment,
                "HV-101",
                Command(
                    action="delivery",
                    value="delayed",
                    expected_version=1,
                    idempotency_key=str(uuid4()),
                ),
            )
            return {"action": context.allowed_actions[0]}

    assistant = AdviceService(service, store, AgentRuntime(VersionChangingProvider()), 10)
    with pytest.raises(AppError) as error:
        assistant.get(coordinator, "HV-101", 1)
    assert error.value.status == 409
    current = service.get(coordinator, "HV-101")
    assert current.state == "blocked" and current.version == 2
    assert all(row["action"] != "advice" for row in store.audit("HV-101"))
