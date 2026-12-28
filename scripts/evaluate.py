"""Reproducible synthetic evaluation. No external model or real patient data."""

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))

from app.agents.orchestrator import plan  # noqa: E402
from app.rules import blockers, candidates  # noqa: E402
from app.seed import NURSES, demo_cases  # noqa: E402


def evaluate() -> dict:
    cases = demo_cases()
    rows = []
    for case in cases:
        expected = case.id == "HV-101"
        first = next((nurse for nurse in NURSES if nurse.region == case.region), None)
        eligibility = {item.nurse_id: item.eligible for item in candidates(case, cases)}
        baseline_invalid = bool(first and (blockers(case) or not eligibility[first.id]))
        plan(case, cases)
        proposed = case.state == "review_required"
        rows.append(
            {
                "case": case.id,
                "scenario": case.title,
                "expected_review": expected,
                "baseline_proposal": first is not None,
                "baseline_ineligible": baseline_invalid,
                "guarded_proposal": proposed,
                "guarded_ineligible": proposed and not expected,
                "correct": proposed == expected,
                "blockers": case.blockers,
            }
        )
    return {
        "dataset": "Five manually constructed fictional cases, single service day.",
        "baseline": "First same-region roster entry, ignoring other readiness gates.",
        "metrics": {
            "cases": len(rows),
            "correct_gate_decisions": sum(row["correct"] for row in rows),
            "baseline_ineligible_proposals": sum(row["baseline_ineligible"] for row in rows),
            "guarded_ineligible_proposals": sum(row["guarded_ineligible"] for row in rows),
        },
        "rows": rows,
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args()
    result = evaluate()
    text = json.dumps(result, indent=2)
    print(text)
    if args.write:
        path = Path(__file__).resolve().parents[1] / "docs" / "evaluation_results.json"
        path.write_text(text + "\n", encoding="utf-8")
    if result["metrics"]["correct_gate_decisions"] != result["metrics"]["cases"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
