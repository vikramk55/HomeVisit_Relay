"""Validated, bounded model call with explicit fallback and safe diagnostics."""

import logging
from threading import BoundedSemaphore
from time import monotonic

from ..errors import AppError
from ..schemas import Advice
from .contracts import ModelContext, Provider
from .providers import MockProvider

LOGGER = logging.getLogger("homevisit.agents")
ROUTES = {
    "DELIVERY_NOT_READY": (
        "CHECK_DELIVERY",
        "Review the simulated shipment status with fulfillment.",
    ),
    "TEMPERATURE_EXCEPTION": (
        "CHECK_TEMPERATURE_SIGNAL",
        "Request a verified source disposition for the temperature signal.",
    ),
    "QUALITY_NOT_RELEASED": (
        "REQUEST_QUALITY_RELEASE",
        "Ask fulfillment to verify the recorded quality disposition.",
    ),
    "AUTHORIZATION_PENDING": (
        "VERIFY_AUTHORIZATION",
        "Request verification of service authorization.",
    ),
    "NO_ELIGIBLE_NURSE": ("ESCALATE_STAFFING", "Escalate the roster exception to the coordinator."),
    "COORDINATOR_REJECTED": (
        "REVIEW_REJECTION",
        "Review the coordinator decision before replanning.",
    ),
}
READY = ("REQUEST_COORDINATOR_REVIEW", "Request human review of the eligible proposal.")
RATIONALES = {action: text for action, text in [*ROUTES.values(), READY]}


def context_for(blockers: list[str]) -> ModelContext:
    if any(blocker not in ROUTES for blocker in blockers):
        raise AppError(409, "Unsupported operational evidence.")
    return ModelContext(
        blockers=blockers,
        allowed_actions=[ROUTES[blocker][0] for blocker in blockers] or [READY[0]],
    )


def validate_output(result: object, context: ModelContext) -> str:
    if not isinstance(result, dict) or set(result) != {"action"}:
        raise ValueError("Unexpected model response structure.")
    action = result["action"]
    if not isinstance(action, str) or action not in context.allowed_actions:
        raise ValueError("Action outside allowlist.")
    return action


class AgentRuntime:
    def __init__(self, provider: Provider) -> None:
        self._provider = provider
        self._slots = BoundedSemaphore(2)

    def run(self, context: ModelContext, version: int) -> Advice:
        if not self._slots.acquire(blocking=False):
            raise AppError(429, "Assistant busy. Retry later.")
        start = monotonic()
        fallback, reason = False, None
        provider = self._provider.name
        try:
            action = validate_output(self._provider.advise(context), context)
        except Exception:
            # No provider exception payload or model text is logged or displayed.
            action = validate_output(MockProvider().advise(context), context)
            provider, fallback, reason = "mock", True, "MODEL_UNAVAILABLE_OR_INVALID"
        finally:
            self._slots.release()
        duration = round((monotonic() - start) * 1000)
        LOGGER.info(
            "assistant_result provider=%s fallback=%s duration_ms=%d", provider, fallback, duration
        )
        return Advice(
            action=action,
            rationale=RATIONALES[action],
            provider=provider,
            fallback=fallback,
            duration_ms=duration,
            version=version,
            reason=reason,
        )
