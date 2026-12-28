"""Small model interface; only closed operational route labels cross boundary."""

from typing import Protocol

from pydantic import BaseModel, ConfigDict, Field


class ModelContext(BaseModel):
    model_config = ConfigDict(extra="forbid")
    blockers: list[str] = Field(max_length=5)
    allowed_actions: list[str] = Field(min_length=1, max_length=5)


class Provider(Protocol):
    name: str

    def advise(self, context: ModelContext) -> dict: ...
