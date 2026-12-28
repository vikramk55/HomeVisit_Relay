"""Real-browser acceptance test using the local backend and Vite frontend."""

import argparse
from pathlib import Path

from playwright.sync_api import expect, sync_playwright


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--url", default="http://127.0.0.1:5173")
    parser.add_argument("--chromium", help="Optional installed Chromium executable")
    parser.add_argument("--screenshots", type=Path, help="Optional local verification folder")
    args = parser.parse_args()

    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(
            headless=True,
            executable_path=args.chromium,
            args=["--disable-dev-shm-usage", "--no-sandbox"],
        )
        page = browser.new_page(viewport={"width": 1440, "height": 920})
        errors = []
        page.on("pageerror", lambda error: errors.append(str(error)))
        page.goto(args.url)
        detail = page.locator(".detail-panel .panel-heading")

        def login(role):
            expect(page.get_by_role("heading", name="Choose a workspace")).to_be_visible(
                timeout=30_000
            )
            persona = page.locator("button.persona").filter(has=page.get_by_text(role, exact=True))
            expect(persona).to_be_visible(timeout=30_000)
            persona.click()
            expect(page.locator(".role-pill")).to_have_text(role, timeout=30_000)
            expect(detail).to_contain_text("HV-101", timeout=30_000)

        def switch(role):
            page.get_by_role("button", name="Switch persona").click()
            login(role)

        def state(label):
            expect(detail.locator(".status")).to_have_text(label, timeout=30_000)

        def screenshot(name):
            if args.screenshots:
                args.screenshots.mkdir(parents=True, exist_ok=True)
                page.screenshot(path=args.screenshots / name, full_page=False)

        login("Care coordinator")
        expect(detail).to_contain_text("HV-101")
        page.get_by_role("button", name="Reset demo", exact=True).click()
        page.get_by_role("button", name="Reset data", exact=True).click()
        state("To triage")
        page.get_by_role("button", name="Run agent workflow").click()
        state("Needs review")
        page.locator(".trace-row summary").filter(has_text="Nurse scheduling").click()
        expect(
            page.get_by_text("Credential verification missing", exact=False).first
        ).to_be_visible()
        page.get_by_role("button", name="Generate AI priority").click()
        expect(page.get_by_text("Provider: mock", exact=False)).to_be_visible()
        screenshot("coordinator-review.png")
        page.get_by_role("button", name="Approve proposal").click()
        state("Awaiting patient")
        switch("Patient")
        state("Awaiting patient")
        page.get_by_role("button", name="Confirm visit").click()
        state("Scheduled")
        switch("Fulfillment manager")
        page.locator("#delivery").select_option("delayed")
        page.locator(".event-field").filter(has=page.locator("#delivery")).get_by_role(
            "button", name="Apply"
        ).click()
        state("Blocked")
        expect(page.get_by_text("Delivery not ready", exact=True)).to_be_visible()
        screenshot("fulfillment-exception.png")
        page.locator("#delivery").select_option("delivered")
        page.locator(".event-field").filter(has=page.locator("#delivery")).get_by_role(
            "button", name="Apply"
        ).click()
        state("Needs review")
        switch("Care coordinator")
        page.get_by_role("button", name="Approve proposal").click()
        state("Awaiting patient")
        switch("Patient")
        state("Awaiting patient")
        page.get_by_role("button", name="Confirm visit").click()
        state("Scheduled")
        switch("Field nurse")
        page.get_by_role("button", name="Mark visit complete").click()
        state("Completed")
        screenshot("nurse-complete.png")
        page.set_viewport_size({"width": 390, "height": 844})
        expect(detail).to_contain_text("HV-101")
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"), (
            "mobile overflow"
        )
        screenshot("mobile.png")
        assert not errors, errors
        browser.close()
        print(
            "PASS: real Chromium workflow, exception recovery, persona isolation, mobile width, no JS errors."
        )


if __name__ == "__main__":
    main()
