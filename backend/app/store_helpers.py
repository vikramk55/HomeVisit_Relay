"""Repository serialization and audit helpers."""

import json
from datetime import UTC, datetime
from uuid import uuid4

from .database import Connection
from .errors import AppError
from .schemas import VisitCase


def encode(value: object) -> str:
    return json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(",", ":"))


def all_cases(conn: Connection) -> list[VisitCase]:
    return [
        VisitCase.model_validate_json(row["body"])
        for row in conn.execute("SELECT body FROM cases ORDER BY id")
    ]


def find_case(cases: list[VisitCase], case_id: str) -> VisitCase:
    result = next((case for case in cases if case.id == case_id), None)
    if result is None:
        raise AppError(404, "Case not found.")
    return result


def record_audit(
    conn: Connection,
    case_id: str,
    role: str,
    action: str,
    outcome: str,
    version: int,
    detail: dict,
) -> None:
    conn.execute(
        "INSERT INTO audit VALUES (?,?,?,?,?,?,?,?)",
        (
            str(uuid4()),
            case_id,
            datetime.now(UTC).isoformat(),
            role,
            action,
            outcome,
            version,
            encode(detail),
        ),
    )
