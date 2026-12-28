"""Capture verified synthetic workflows as a sequential screenshot walkthrough."""

import argparse
import json
import traceback
from contextlib import suppress
from dataclasses import dataclass
from html import escape
from pathlib import Path

from playwright.sync_api import Locator, Page, expect, sync_playwright

URL = "http://127.0.0.1:5173"
TIMEOUT = 30_000

# Stable business-stage identifiers; report links use the actual filenames.
EVIDENCE_FILES = {
    "Eligible proposal": "01_hv101_coordinator_eligible_nurse_proposal.png",
    "Human-approved visit": "02_hv101_patient_approved_visit_awaiting_confirmation.png",
    "Patient confirmation": "03_hv101_patient_confirmed_visit_scheduled.png",
    "Completed field visit": "04_hv101_field_nurse_visit_completed.png",
    "Coordinator audit evidence": "05_hv101_coordinator_completion_audit.png",
    "Delivery gate blocks planning": "06_hv102_shipment_delay_blocked.png",
    "Verified delivery triggers re-plan": "07_hv102_delivery_verified_replanning.png",
    "Two independent blockers": "08_hv103_temperature_and_quality_blockers.png",
    "Advisory cannot clear safety gates": "09_hv103_ai_advisory_safety_gates_preserved.png",
    "One blocker resolved": "10_hv103_temperature_resolved_quality_hold.png",
    "Both verified source flags restored": "11_hv103_quality_released_eligible_proposal.png",
    "Candidate exclusions and no override": "12_hv104_nurse_eligibility_exclusion_evidence.png",
    "Authorization gate blocks visit": "13_hv105_authorization_pending_blocked.png",
    "Verified authorization restores eligibility": "14_hv105_authorization_verified_eligible_proposal.png",
    "First draft": "15_hv103_double_booking_first_maya_draft.png",
    "Second draft uses same nurse and window": "16_hv105_double_booking_second_maya_draft.png",
    "First approval reserves the nurse": "17_hv103_approval_maya_window_reserved.png",
    "Stale second approval rejected": "18_hv105_stale_proposal_rejected_http_409.png",
    "Safe alternative selected": "19_hv105_replanned_sam_rivera_conflict_evidence.png",
    "Second visit approved safely": "20_hv105_sam_rivera_approved_awaiting_patient.png",
}


@dataclass(frozen=True)
class Evidence:
    scenario: str
    title: str
    action: str
    outcome: str
    image: str


class Walkthrough:
    """Capture only after assertions, with a human-readable explanation per screenshot."""

    def __init__(self, directory: Path, provider: str) -> None:
        self.directory = directory
        self.provider = provider
        self.entries: list[Evidence] = []

    def capture(self, page: Page, scenario: str, title: str, action: str, outcome: str) -> None:
        number = len(self.entries) + 1
        image = EVIDENCE_FILES[title]
        expected = list(EVIDENCE_FILES.values())
        if number > len(expected) or image != expected[number - 1]:
            raise AssertionError(f"Unexpected capture order: {image}")
        page.evaluate("window.scrollTo(0, 0)")
        page.screenshot(path=self.directory / image, full_page=True, animations="disabled")
        self.entries.append(Evidence(scenario, title, action, outcome, image))
        print(f"{number:02d} | {scenario} | {image}", flush=True)

    def verify_complete(self) -> None:
        expected = list(EVIDENCE_FILES.values())
        captured = [item.image for item in self.entries]
        if captured != expected or any(not (self.directory / name).is_file() for name in expected):
            raise AssertionError("Walkthrough is incomplete: expected all 20 verified images.")

    def write(self, complete: bool) -> None:
        expected = list(EVIDENCE_FILES.values())
        captured = [item.image for item in self.entries]
        missing = [
            name
            for name in expected
            if name not in captured or not (self.directory / name).is_file()
        ]
        is_complete = complete and not missing and captured == expected
        status = "Capture completed" if is_complete else "PARTIAL CAPTURE — a check failed"
        count = f"{len(captured)}/{len(expected)}"
        (self.directory / "capture_manifest.json").write_text(
            json.dumps(
                {
                    "status": "complete" if is_complete else "partial",
                    "configured_provider": self.provider,
                    "expected_count": len(expected),
                    "captured_count": len(captured),
                    "captured": captured,
                    "missing": missing,
                },
                indent=2,
            )
            + "\n",
            encoding="utf-8",
        )
        markdown = [
            "# HomeVisit Relay — Workflow walkthrough",
            "",
            f"**{status}** · {count} screenshots · Configured provider: `{self.provider}`.",
            "",
            "Actual screenshots from a local synthetic application. "
            "No clinical clearance, live customer deployment or production metrics.",
            "",
        ]
        if missing:
            markdown.extend(["**Missing evidence:** " + ", ".join(missing), ""])
        sections = []
        current = ""
        for number, item in enumerate(self.entries, 1):
            if item.scenario != current:
                current = item.scenario
                markdown.extend([f"## {current}", ""])
                sections.append(f"<h2>{escape(current)}</h2>")
            markdown.extend(
                [
                    f"### {number}. {item.title}",
                    "",
                    f"**Action:** {item.action}",
                    "",
                    f"**Observed:** {item.outcome}",
                    "",
                    f"![{item.title}]({item.image})",
                    "",
                ]
            )
            sections.append(
                f"<article><h3>{number}. {escape(item.title)}</h3>"
                f"<p><b>Action:</b> {escape(item.action)}</p>"
                f"<p><b>Observed:</b> {escape(item.outcome)}</p>"
                f'<a href="{item.image}"><img loading="lazy" src="{item.image}" '
                f'alt="{escape(item.title, quote=True)}"></a></article>'
            )
        (self.directory / "WORKFLOW_WALKTHROUGH.md").write_text(
            "\n".join(markdown), encoding="utf-8"
        )
        html = (
            '<!doctype html><html lang="en"><meta charset="utf-8">'
            '<meta name="viewport" content="width=device-width,initial-scale=1">'
            "<title>HomeVisit Relay — Workflow walkthrough</title>"
            "<style>body{font:16px/1.55 system-ui,sans-serif;margin:0;"
            "background:#f3f7f5;color:#17363c}main{max-width:1100px;margin:auto;"
            "padding:28px 20px}h1{font-size:clamp(28px,4vw,42px);line-height:1.15}"
            "h2{margin-top:40px;border-bottom:1px solid #c9dbd7;padding-bottom:10px}"
            "article{background:white;border:1px solid #dce6e4;border-radius:12px;"
            "padding:18px;margin:18px 0}h3{margin-top:0}p{margin:8px 0}"
            "img{width:100%;display:block;border:1px solid #dce6e4;border-radius:6px}"
            "a{color:#086f68}small{color:#526e70}</style><main>"
            "<h1>HomeVisit Relay — Workflow walkthrough</h1>"
            f"<p><b>{escape(status)}</b> · {count} screenshots · Configured provider: {escape(self.provider)}</p>"
            "<p><small>Synthetic operational demonstration. The images show actual "
            "local application states. Click any screenshot to inspect it at full size.</small></p>"
            '<p><a href="WORKFLOW_WALKTHROUGH.md">Markdown evidence report</a> · '
            '<a href="capture_manifest.json">Capture manifest</a></p>'
            + "".join(sections)
            + "</main></html>"
        )
        (self.directory / "index.html").write_text(html, encoding="utf-8")


class Demo:
    """Synchronize persona switches and assert case state after each real UI action."""

    def __init__(self, page: Page, report: Walkthrough) -> None:
        self.page = page
        self.report = report
        self.panel = page.locator(".detail-panel")
        self.heading = self.panel.locator(".panel-heading")
        self.refresh = page.get_by_role("button", name="Refresh", exact=False)

    def button(self, name: str):
        return self.page.get_by_role("button", name=name, exact=True)

    def ready(self) -> None:
        expect(self.refresh).to_be_enabled(timeout=TIMEOUT)

    def login(self, role: str) -> None:
        expect(self.page.get_by_role("heading", name="Choose a workspace")).to_be_visible(
            timeout=TIMEOUT
        )
        persona = self.page.locator("button.persona").filter(
            has=self.page.get_by_text(role, exact=True)
        )
        persona.click()
        expect(self.page.locator(".role-pill")).to_have_text(role, timeout=TIMEOUT)
        self.ready()

    def switch(self, role: str) -> None:
        self.button("Switch persona").click()
        self.login(role)

    def select(self, case_id: str) -> None:
        self.page.locator("button.case-select").filter(
            has=self.page.get_by_text(case_id, exact=True)
        ).click()
        expect(self.heading).to_contain_text(case_id, timeout=TIMEOUT)
        self.ready()

    def state(self, label: str) -> None:
        expect(self.heading.locator(".status")).to_have_text(label, timeout=TIMEOUT)
        self.ready()

    def assignment(self, nurse: str) -> None:
        expect(self.panel.locator(".assignment")).to_contain_text(nurse, timeout=TIMEOUT)

    def blocker(self, label: str) -> None:
        expect(self.panel.get_by_text(label, exact=True)).to_be_visible(timeout=TIMEOUT)

    def expand_scheduling(self) -> Locator:
        trace = self.panel.locator(".trace-row").filter(
            has=self.page.get_by_text("Nurse scheduling", exact=True)
        )
        expect(trace).to_be_visible(timeout=TIMEOUT)
        if trace.get_attribute("open") is None:
            trace.locator("summary").click()
        expect(trace.locator("tbody tr")).to_have_count(5, timeout=TIMEOUT)
        return trace

    def command(self, button, status: int = 200) -> None:
        """Wait for the command response and actual UI revision, not arbitrary sleep."""
        previous = self.heading.locator("p").inner_text()
        with self.page.expect_response(
            lambda response: (
                response.url.endswith("/commands") and response.request.method == "POST"
            ),
            timeout=TIMEOUT,
        ) as result:
            button.click()
        if result.value.status != status:
            raise AssertionError(f"Command HTTP {result.value.status}; expected {status}")
        if status == 200:
            expect(self.heading.locator("p")).not_to_have_text(previous, timeout=TIMEOUT)
        self.ready()

    def event(self, field: str, value: str) -> None:
        control = self.page.locator("#" + field)
        control.select_option(value)
        apply = (
            self.page.locator(".event-field")
            .filter(has=control)
            .get_by_role("button", name="Apply", exact=True)
        )
        self.command(apply)

    def reset(self) -> None:
        self.button("Reset demo").click()
        with self.page.expect_response(
            lambda response: (
                response.url.endswith("/api/reset") and response.request.method == "POST"
            ),
            timeout=TIMEOUT,
        ) as result:
            self.button("Reset data").click()
        if not result.value.ok:
            raise AssertionError("Demo reset failed")
        expect(self.page.locator(".queue-panel tbody .status")).to_have_text(
            ["To triage"] * 5, timeout=TIMEOUT
        )
        self.ready()

    def capture(self, scenario: str, title: str, action: str, outcome: str) -> None:
        self.report.capture(self.page, scenario, title, action, outcome)


def happy_path(demo: Demo) -> None:
    scenario = "1. HV-101 — Happy path"
    demo.select("HV-101")
    demo.command(demo.button("Run agent workflow"))
    demo.state("Needs review")
    demo.assignment("Maya Chen")
    demo.expand_scheduling()
    demo.capture(
        scenario,
        "Eligible proposal",
        "Coordinator runs planning.",
        "Maya Chen proposed; nurse eligibility evidence is expanded.",
    )
    demo.command(demo.button("Approve proposal"))
    demo.state("Awaiting patient")
    demo.switch("Patient")
    demo.select("HV-101")
    demo.state("Awaiting patient")
    expect(demo.button("Confirm visit")).to_be_visible()
    demo.capture(
        scenario,
        "Human-approved visit",
        "Coordinator approves; patient signs in.",
        "Patient sees the approved assignment and confirmation action.",
    )
    demo.command(demo.button("Confirm visit"))
    demo.state("Scheduled")
    demo.capture(
        scenario,
        "Patient confirmation",
        "Patient confirms the proposed visit.",
        "Visit is Scheduled, not merely proposed.",
    )
    demo.switch("Field nurse")
    demo.select("HV-101")
    demo.command(demo.button("Mark visit complete"))
    demo.state("Completed")
    demo.capture(
        scenario,
        "Completed field visit",
        "Assigned nurse marks visit complete.",
        "Visit is Completed.",
    )
    demo.switch("Care coordinator")
    demo.select("HV-101")
    demo.state("Completed")
    expect(demo.panel.get_by_text("visit completed", exact=True)).to_be_visible(timeout=TIMEOUT)
    demo.capture(
        scenario,
        "Coordinator audit evidence",
        "Coordinator opens completed case.",
        "Completed status and recent workflow audit are visible.",
    )


def shipment_delay(demo: Demo) -> None:
    scenario = "2. HV-102 — Shipment delay"
    demo.select("HV-102")
    demo.command(demo.button("Run agent workflow"))
    demo.state("Blocked")
    demo.blocker("Delivery not ready")
    demo.capture(
        scenario,
        "Delivery gate blocks planning",
        "Coordinator evaluates delayed shipment.",
        "Delivery not ready; no assignment can be approved.",
    )
    demo.switch("Fulfillment manager")
    demo.select("HV-102")
    demo.event("delivery", "delivered")
    demo.state("Needs review")
    demo.assignment("Avery Brooks")
    demo.capture(
        scenario,
        "Verified delivery triggers re-plan",
        "Fulfillment applies Delivered.",
        "Avery Brooks is proposed; human approval is still required.",
    )
    demo.switch("Care coordinator")


def cold_chain(demo: Demo) -> None:
    scenario = "3. HV-103 — Independent readiness gates and AI advisory"
    demo.select("HV-103")
    demo.command(demo.button("Run agent workflow"))
    demo.state("Blocked")
    temperature = "Temperature signal outside policy or unknown"
    quality = "Quality disposition not released"
    demo.blocker(temperature)
    demo.blocker(quality)
    demo.capture(
        scenario,
        "Two independent blockers",
        "Coordinator runs planning.",
        "Temperature and quality blockers both prevent approval.",
    )
    demo.button("Generate AI priority").click()
    meta = demo.page.locator(".advice-meta")
    expect(meta).to_be_visible(timeout=90_000)
    advisory = meta.inner_text().strip()
    demo.state("Blocked")
    demo.blocker(temperature)
    demo.blocker(quality)
    demo.capture(
        scenario,
        "Advisory cannot clear safety gates",
        "Coordinator requests bounded model advice.",
        f"{advisory}. Both blockers remain; advice cannot approve the visit.",
    )
    if "local fallback" in advisory:
        print("NOTE: the advisory used fallback; this run is not real Ollama evidence.")
    demo.switch("Fulfillment manager")
    demo.select("HV-103")
    demo.event("temperature", "within_policy")
    demo.state("Blocked")
    demo.blocker(quality)
    expect(demo.panel.get_by_text(temperature, exact=True)).to_have_count(0)
    demo.capture(
        scenario,
        "One blocker resolved",
        "Fulfillment applies Within policy.",
        "Quality remains on hold; visit is still Blocked.",
    )
    demo.event("quality", "clear")
    demo.state("Needs review")
    demo.assignment("Maya Chen")
    demo.capture(
        scenario,
        "Both verified source flags restored",
        "Fulfillment applies Released.",
        "Maya Chen proposed; case returns to Needs review, not Scheduled.",
    )
    demo.switch("Care coordinator")


def eligibility(demo: Demo) -> None:
    scenario = "4. HV-104 — Nurse eligibility failure"
    demo.select("HV-104")
    demo.command(demo.button("Run agent workflow"))
    demo.state("Blocked")
    demo.blocker("No eligible nurse for this window")
    scheduling = demo.expand_scheduling()
    jordan = scheduling.locator("tbody tr").filter(has_text="Jordan Ellis")
    expect(
        jordan.get_by_role("cell", name="Credential verification missing", exact=True)
    ).to_be_visible(timeout=TIMEOUT)
    expect(demo.button("Approve proposal")).to_have_count(0)
    demo.capture(
        scenario,
        "Candidate exclusions and no override",
        "Coordinator expands Nurse scheduling evidence.",
        "No eligible nurse; candidate exclusion reasons are visible; no Approve button.",
    )


def authorization(demo: Demo) -> None:
    scenario = "5. HV-105 — Authorization pending"
    demo.select("HV-105")
    demo.command(demo.button("Run agent workflow"))
    demo.state("Blocked")
    demo.blocker("Service authorization pending")
    demo.capture(
        scenario,
        "Authorization gate blocks visit",
        "Coordinator runs planning.",
        "Pending authorization prevents approval.",
    )
    demo.switch("Fulfillment manager")
    demo.select("HV-105")
    demo.event("authorization", "verified")
    demo.state("Needs review")
    demo.assignment("Maya Chen")
    demo.capture(
        scenario,
        "Verified authorization restores eligibility",
        "Fulfillment applies Verified.",
        "Eligible draft requires coordinator review.",
    )
    demo.switch("Care coordinator")


def collision(demo: Demo) -> None:
    scenario = "6. HV-103 + HV-105 — Stale proposal and double-booking prevention"
    # Previous case demos left the two afternoon drafts unapproved. Reuse that state.
    demo.select("HV-103")
    demo.state("Needs review")
    demo.assignment("Maya Chen")
    expect(demo.panel.locator(".assignment")).to_contain_text("13:00–15:00")
    demo.capture(
        scenario,
        "First draft",
        "Coordinator reviews HV-103.",
        "Maya Chen proposed for the 13:00–15:00 window.",
    )
    demo.select("HV-105")
    demo.state("Needs review")
    demo.assignment("Maya Chen")
    expect(demo.panel.locator(".assignment")).to_contain_text("13:00–15:00")
    demo.capture(
        scenario,
        "Second draft uses same nurse and window",
        "Coordinator reviews HV-105.",
        "Both drafts can coexist because a draft does not reserve a nurse.",
    )
    demo.select("HV-103")
    demo.command(demo.button("Approve proposal"))
    demo.state("Awaiting patient")
    demo.capture(
        scenario,
        "First approval reserves the nurse",
        "Coordinator approves HV-103.",
        "Maya Chen's afternoon window is now reserved.",
    )
    demo.select("HV-105")
    demo.command(demo.button("Approve proposal"), status=409)
    expect(demo.page.get_by_role("alert")).to_contain_text(
        "Proposal is stale. Re-run planning.", timeout=TIMEOUT
    )
    demo.state("Needs review")
    demo.capture(
        scenario,
        "Stale second approval rejected",
        "Coordinator attempts to approve the old HV-105 draft.",
        "HTTP 409; stale proposal rejected without double-booking.",
    )
    demo.command(demo.button("Re-evaluate plan"))
    demo.state("Needs review")
    demo.assignment("Sam Rivera")
    # Check the visible candidate rows, not a substring search over hidden audit JSON.
    scheduling = demo.expand_scheduling()
    maya = scheduling.locator("tbody tr").filter(has_text="Maya Chen")
    sam = scheduling.locator("tbody tr").filter(has_text="Sam Rivera")
    expect(maya.get_by_role("cell", name="Conflicts with HV-103", exact=True)).to_be_visible(
        timeout=TIMEOUT
    )
    expect(maya.get_by_role("cell", name="On hold", exact=True)).to_be_visible(timeout=TIMEOUT)
    expect(sam.get_by_role("cell", name="All constraints satisfied", exact=True)).to_be_visible(
        timeout=TIMEOUT
    )
    expect(sam.get_by_role("cell", name="Pass", exact=True)).to_be_visible(timeout=TIMEOUT)
    demo.capture(
        scenario,
        "Safe alternative selected",
        "Coordinator re-evaluates HV-105.",
        "Maya is excluded by the HV-103 conflict; Sam Rivera is proposed.",
    )
    demo.command(demo.button("Approve proposal"))
    demo.state("Awaiting patient")
    demo.assignment("Sam Rivera")
    demo.capture(
        scenario,
        "Second visit approved safely",
        "Coordinator approves new proposal.",
        "HV-105 awaits patient confirmation with Sam Rivera, not Maya Chen.",
    )


def capture_all(page: Page, report: Walkthrough) -> None:
    config = page.request.get(URL + "/api/config", timeout=TIMEOUT)
    if not config.ok or config.json().get("auth_mode") != "demo":
        raise RuntimeError("Capture is allowed only on the local synthetic demo.")
    if config.json().get("agent_provider") != report.provider:
        raise RuntimeError("Backend provider does not match --provider.")
    page.goto(URL, timeout=TIMEOUT)
    demo = Demo(page, report)
    demo.login("Care coordinator")
    demo.reset()
    happy_path(demo)
    shipment_delay(demo)
    cold_chain(demo)
    eligibility(demo)
    authorization(demo)
    collision(demo)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=Path("artifacts/workflow-demo"))
    parser.add_argument("--provider", choices=["mock", "ollama"], default="ollama")
    parser.add_argument(
        "--allow-reset",
        action="store_true",
        help="Required: replace existing synthetic cases and audit history.",
    )
    parser.add_argument("--headed", action="store_true")
    parser.add_argument("--chromium", help="Optional installed Chromium executable")
    args = parser.parse_args()
    if not args.allow_reset:
        parser.error("Capture resets the synthetic workspace; pass --allow-reset to consent.")
    if args.output.exists() and any(args.output.iterdir()):
        parser.error("Choose a new or empty --output directory to preserve past captures.")
    args.output.mkdir(parents=True, exist_ok=True)
    report = Walkthrough(args.output, args.provider)
    complete = False
    try:
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch(
                headless=not args.headed, executable_path=args.chromium
            )
            page = browser.new_page(viewport={"width": 1440, "height": 1050})
            try:
                capture_all(page, report)
                report.verify_complete()
                complete = True
            except Exception:
                with suppress(Exception):
                    page.screenshot(path=args.output / "failure.png", full_page=True)
                raise
            finally:
                browser.close()
    except Exception:
        (args.output / "capture_error.txt").write_text(traceback.format_exc(), encoding="utf-8")
        raise
    finally:
        report.write(complete)
    print(
        f"Capture complete: {len(report.entries)}/{len(EVIDENCE_FILES)} screenshots "
        f"in {args.output.resolve()}"
    )
    print("Open index.html for the annotated walkthrough.")


if __name__ == "__main__":
    main()
