"""Model advice uses only versioned evidence; no database lock during inference."""

from ..access import STAFF
from ..errors import require
from ..schemas import Advice, Principal
from ..service import CaseService
from ..store_contract import CaseStore
from .runtime import AgentRuntime, context_for


class AdviceService:
    def __init__(
        self, cases: CaseService, store: CaseStore, runtime: AgentRuntime, daily_limit: int
    ) -> None:
        self._cases = cases
        self._store = store
        self._runtime = runtime
        self._limit = daily_limit

    def get(self, principal: Principal, case_id: str, version: int) -> Advice:
        require(principal.role in STAFF, "Assistant unavailable for this role.", 403)
        case = self._cases.get(principal, case_id)
        require(case.version == version, "Stale case revision.")
        require(
            case.state in {"blocked", "review_required"}, "Run planning before requesting advisory."
        )
        context = context_for(case.blockers)
        self._store.reserve_advice(principal.id, self._limit)
        advice = self._runtime.run(context, version)
        self._store.audit_advice(principal, case_id, version, advice.model_dump(mode="json"))
        return advice
