"""Typed domain records and API contracts. All demo data is synthetic."""

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

Role = Literal["coordinator", "fulfillment", "nurse", "patient"]
Slot = Literal["morning", "afternoon", "late"]
State = Literal["new", "blocked", "review_required", "awaiting_patient", "scheduled", "completed"]
Delivery = Literal["delivered", "delayed", "in_transit"]
Temperature = Literal["within_policy", "excursion", "unknown"]
Quality = Literal["clear", "hold", "unknown"]
Authorization = Literal["verified", "pending"]
Action = Literal[
    "plan",
    "approve",
    "reject",
    "delivery",
    "temperature",
    "quality",
    "authorization",
    "confirm",
    "reschedule",
    "complete",
    "flag",
]


class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Principal(StrictModel):
    id: str = Field(min_length=1, max_length=100)
    role: Role
    scope: str | None = Field(default=None, max_length=100)
    display_name: str = Field(min_length=1, max_length=100)


class Nurse(StrictModel):
    id: str
    name: str
    region: str
    verified: bool
    slots: list[Slot]


class Candidate(StrictModel):
    nurse_id: str
    name: str
    eligible: bool
    reasons: list[str]


class Proposal(StrictModel):
    nurse_id: str
    nurse_name: str
    slot: Slot


class Trace(StrictModel):
    agent: str
    tool: str
    outcome: Literal["pass", "hold", "waiting"]
    evidence: dict[str, object]


class Notice(StrictModel):
    audience: Role
    message: str


class VisitCase(StrictModel):
    id: str
    patient: str
    region: str
    title: str
    delivery: Delivery
    temperature: Temperature
    quality: Quality
    authorization: Authorization
    slot: Slot
    state: State = "new"
    version: int = 0
    proposal: Proposal | None = None
    approved: bool = False
    patient_confirmed: bool = False
    blockers: list[str] = Field(default_factory=list)
    trace: list[Trace] = Field(default_factory=list)
    messages: list[Notice] = Field(default_factory=list)


class Command(StrictModel):
    action: Action
    value: str | None = Field(default=None, max_length=250)
    expected_version: int = Field(ge=0)
    idempotency_key: str = Field(min_length=8, max_length=100, pattern=r"^[a-zA-Z0-9_-]+$")


class AdviceRequest(StrictModel):
    expected_version: int = Field(ge=0)


class LoginRequest(StrictModel):
    role: Role


class Advice(StrictModel):
    action: str
    rationale: str
    provider: Literal["mock", "ollama"]
    fallback: bool
    duration_ms: int
    version: int
    reason: str | None = None
