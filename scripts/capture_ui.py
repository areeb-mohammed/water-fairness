"""Capture desktop and mobile evidence and run axe against the local app."""

import argparse
import json
from pathlib import Path

from playwright.sync_api import Page, expect, sync_playwright


def check_review_flow(page: Page, base_url: str, run: str) -> None:
    """Exercise filters, demand-node controls, tabs and the print action."""
    page.goto(base_url)
    page.get_by_role("button", name="Finding").click()
    expect(page.locator(".story")).to_contain_text("shared closing time")
    page.get_by_role("button", name="Withdrawals").click()
    expect(page.locator(".bars:visible")).to_contain_text("4,336.6")
    page.get_by_label("Benchmark network").select_option("Net1")
    expect(page.locator(".bars:visible")).to_contain_text("6,695.6")
    action = page.get_by_role("link", name="Compare schedules")
    expect(action).to_have_count(1)
    assert "/runs/net1-codex-" in (action.get_attribute("href") or "")
    page.get_by_label("Benchmark network").select_option("Ky8")
    expect(page.locator(".bars:visible")).to_contain_text("Rejected")
    page.get_by_role("button", name="Pause motion").click()
    page.get_by_role("button", name="Resume motion").click()
    slider = page.locator("#cutoff")
    slider.focus()
    slider.press("Home")
    expect(page.locator("#close-time")).to_have_text("00:30")
    slider.press("End")
    expect(page.locator("#close-time")).to_have_text("24:00")
    page.locator("[data-town=Net1] button").click()
    slider.press("ArrowLeft")
    expect(page.locator("#preview-map h3").first).to_have_text(
        "Net1 · 00:00–23:30", timeout=20000
    )
    page.locator("#reset-time").click()
    expect(page.locator("#close-time")).to_have_text("19:00")
    expect(page.locator("[data-town=Ky6] [data-score]")).to_have_text("97.9")
    page.get_by_role("link", name="Run library", exact=True).click()
    page.get_by_text("Worst-served 10%", exact=True).click()
    expect(
        page.get_by_text("The demand-weighted average supply ratio", exact=False)
    ).to_be_visible()
    page.get_by_label("Network", exact=True).select_option("Ky1")
    page.get_by_label("Outcome", exact=True).select_option("rejected")
    page.get_by_role("button", name="Apply filters").click()
    matching = page.locator("tbody a").evaluate_all(
        "links => links.map(link => link.getAttribute('href'))"
    )
    assert matching and all(path.startswith("/runs/ky1-") for path in matching)
    page.get_by_role("link", name="Reset").click()
    assert "?" not in page.url

    page.goto(base_url + run)
    expect(page.locator(".run-tabs [aria-current=page]")).to_have_text("Overview")
    picker = page.locator("[data-node-picker]")
    point = page.locator("[data-node][data-worst=false]").first
    other = point.get_attribute("data-node")
    assert other is not None
    picker.select_option(other)
    expect(page.locator("[data-node-value=name]")).to_have_text(other)
    page.locator("[data-worst-only]").check()
    assert page.locator("[data-node][data-worst=false]:visible").count() == 0
    assert page.locator("[data-node].current-node").get_attribute("data-node") != other
    page.locator("[data-worst-only]").uncheck()
    point.click()
    expect(page.locator("[data-node-value=name]")).to_have_text(other)

    page.get_by_role("link", name="Compare with rotation").click()
    expect(page.locator(".run-tabs [aria-current=page]")).to_have_text("Compare")
    page.locator("[data-node-picker]").first.select_option(other)
    expect(page.locator("[data-node-value=name]").last).to_have_text(other)
    page.get_by_role("link", name="Review schedule").click()
    expect(page.locator(".run-tabs [aria-current=page]")).to_have_text("Schedule")
    page.evaluate("window.print = () => { window.didPrint = true; }")
    page.get_by_role("button", name="Print A4 schedule").click()
    assert page.evaluate("window.didPrint")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base-url", default="http://127.0.0.1:8765")
    parser.add_argument("--axe", type=Path, required=True)
    parser.add_argument("--channel")
    args = parser.parse_args()
    screens = Path("docs/screens")
    screens.mkdir(parents=True, exist_ok=True)
    run = "/runs/net1-bayes-opt-1"
    pages = {
        "runs": "/",
        "slider": "/?town=L-Town#schedule-lab",
        "run": run,
        "compare": run + "/compare",
        "schedule": run + "/schedule",
        "report": run + "/report",
        "fixed": "/runs/net1-codex-fixed",
        "scenario": "/runs/net1-codex-fixed/scenarios?draw=200",
    }
    summary = {}
    failed = False
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(channel=args.channel)
        for device, width, height in (("desktop", 1440, 900), ("mobile", 390, 844)):
            page = browser.new_page(viewport={"width": width, "height": height})
            page.set_default_timeout(10000)
            for name, route in pages.items():
                response = page.goto(args.base_url + route)
                if response is None or not response.ok:
                    raise RuntimeError(f"HTTP failure on {route}")
                page.evaluate("document.fonts.ready")
                if name == "slider":
                    expect(page.locator("#preview-map svg")).to_be_visible(
                        timeout=30000
                    )
                    assert page.evaluate("document.body.scrollWidth <= innerWidth")
                if name == "runs":
                    page.wait_for_function(
                        "() => document.getAnimations().every(a => "
                        "a.effect.getTiming().iterations === Infinity)"
                    )
                page.screenshot(path=screens / f"{name}-{device}.png")
                page.add_script_tag(path=args.axe)
                violations = page.evaluate("async () => (await axe.run()).violations")
                summary[f"{name}-{device}"] = [
                    {"id": item["id"], "impact": item["impact"]} for item in violations
                ]
                if any(
                    item["impact"] in {"serious", "critical"} for item in violations
                ):
                    failed = True
                if name == "schedule" and device == "desktop":
                    page.pdf(
                        path=screens / "schedule-a4.pdf", prefer_css_page_size=True
                    )
            check_review_flow(page, args.base_url, run)
            page.close()
        browser.close()
    (screens / "axe.json").write_text(
        json.dumps(summary, indent=2) + "\n", encoding="utf-8"
    )
    raise SystemExit(failed)
