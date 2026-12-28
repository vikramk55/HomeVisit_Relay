"""Use-case service; depends on a focused store contract."""

from .access import STAFF, authorize, view, visible
from .errors import require
from .schemas import Command, Principal, VisitCase
from .store_contract import CaseStore
from .store_helpers import find_case
from .workflow import ACTIONS, apply


class CaseService:
    def __init__(self, store: CaseStore) -> None:
        self._store = store

    def list_cases(self, principal: Principal) -> list[dict]:
        return [
            view(principal, case) for case in self._store.list_cases() if visible(principal, case)
        ]

    def get(self, principal: Principal, case_id: str) -> VisitCase:
        case = find_case(self._store.list_cases(), case_id)
        authorize(principal, case)
        return case

    def command(self, principal: Principal, case_id: str, command: Command) -> dict:
        require(
            command.action in ACTIONS[principal.role], "Persona cannot perform this action.", 403
        )
        return self._store.command(
            principal,
            case_id,
            command,
            lambda case, cases: apply(principal.role, case, cases, command),
        )

    def audit(self, principal: Principal, case_id: str) -> list[dict]:
        require(principal.role in STAFF, "Audit unavailable for this role.", 403)
        self.get(principal, case_id)
        return self._store.audit(case_id)
