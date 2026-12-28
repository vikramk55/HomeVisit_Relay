"""Atomic case persistence, idempotent commands and auditable revisions."""

import hashlib
import json
from datetime import UTC, datetime

from .access import authorize, view, visible
from .database import Database
from .errors import require
from .schemas import Command, Principal, VisitCase
from .seed import demo_cases
from .store_contract import Transition
from .store_helpers import all_cases, encode, find_case, record_audit


class SqlCaseStore:
    def __init__(self, database: Database) -> None:
        self._database = database

    def list_cases(self) -> list[VisitCase]:
        with self._database.transaction() as conn:
            return all_cases(conn)

    def seed_if_empty(self) -> None:
        with self._database.transaction(write=True) as conn:
            if not conn.execute("SELECT 1 FROM cases LIMIT 1").fetchone():
                for case in demo_cases():
                    conn.execute(
                        "INSERT INTO cases VALUES (?,?)", (case.id, case.model_dump_json())
                    )

    def reset_demo(self) -> None:
        with self._database.transaction(write=True) as conn:
            conn.execute("DELETE FROM commands")
            conn.execute("DELETE FROM audit")
            conn.execute("DELETE FROM cases")
            for case in demo_cases():
                conn.execute("INSERT INTO cases VALUES (?,?)", (case.id, case.model_dump_json()))

    def command(
        self, principal: Principal, case_id: str, command: Command, transition: Transition
    ) -> dict:
        scope = encode([principal.id, principal.role, case_id, command.idempotency_key])
        fingerprint = hashlib.sha256(encode(command.model_dump()).encode()).hexdigest()
        with self._database.transaction(write=True) as conn:
            cases = all_cases(conn)
            case = find_case(cases, case_id)
            prior = conn.execute(
                "SELECT fingerprint, outcome FROM commands WHERE scope=?", (scope,)
            ).fetchone()
            if prior:
                require(
                    prior["fingerprint"] == fingerprint,
                    "Idempotency key reused with a different request.",
                )
                return {
                    "case": view(principal, case) if visible(principal, case) else None,
                    "outcome": prior["outcome"],
                    "replayed": True,
                }
            authorize(principal, case)
            require(
                case.version == command.expected_version, "Stale case revision. Refresh and retry."
            )
            outcome = transition(case, cases)
            case.version += 1
            conn.execute("UPDATE cases SET body=? WHERE id=?", (case.model_dump_json(), case.id))
            detail = {
                "state": case.state,
                "blockers": case.blockers,
                "proposal": case.proposal.model_dump() if case.proposal else None,
            }
            if command.action in {"plan", "reschedule", "flag"} or outcome.startswith(
                "UPSTREAM_REPLAN"
            ):
                detail["trace"] = [trace.model_dump(mode="json") for trace in case.trace]
            record_audit(
                conn, case.id, principal.role, command.action, outcome, case.version, detail
            )
            conn.execute("INSERT INTO commands VALUES (?,?,?)", (scope, fingerprint, outcome))
            return {
                "case": view(principal, case) if visible(principal, case) else None,
                "outcome": outcome,
                "replayed": False,
            }

    def audit(self, case_id: str) -> list[dict]:
        with self._database.transaction() as conn:
            rows = conn.execute(
                "SELECT * FROM audit WHERE case_id=? ORDER BY occurred_at DESC,id DESC", (case_id,)
            )
            return [{**dict(row), "detail": json.loads(row["detail"])} for row in rows]

    def reserve_advice(self, principal_id: str, limit: int) -> None:
        day = datetime.now(UTC).date().isoformat()
        with self._database.transaction(write=True) as conn:
            row = conn.execute(
                "SELECT calls FROM agent_budget WHERE principal_id=? AND day=?", (principal_id, day)
            ).fetchone()
            require(not row or row["calls"] < limit, "Daily assistant budget reached.", 429)
            conn.execute(
                """INSERT INTO agent_budget (principal_id, day, calls) VALUES (?,?,1)
                   ON CONFLICT (principal_id, day) DO UPDATE SET calls=agent_budget.calls+1""",
                (principal_id, day),
            )

    def audit_advice(self, principal: Principal, case_id: str, version: int, detail: dict) -> None:
        with self._database.transaction(write=True) as conn:
            case = find_case(all_cases(conn), case_id)
            authorize(principal, case)
            require(
                case.version == version, "Case changed during model execution. Refresh and retry."
            )
            record_audit(conn, case.id, principal.role, "advice", "ADVISORY_ONLY", version, detail)
