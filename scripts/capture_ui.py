"""Capture desktop and mobile evidence and run axe against the local app."""

import argparse
import json
from pathlib import Path

from playwright.sync_api import sync_playwright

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
        "runs": "/", "run": run, "compare": run + "/compare",
        "schedule": run + "/schedule", "report": run + "/report",
    }
    summary = {}
    failed = False
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(channel=args.channel)
        for device, width, height in (("desktop", 1440, 900), ("mobile", 390, 844)):
            page = browser.new_page(viewport={"width": width, "height": height})
            for name, route in pages.items():
                response = page.goto(args.base_url + route)
                if response is None or not response.ok:
                    raise RuntimeError(f"HTTP failure on {route}")
                page.evaluate("document.fonts.ready")
                page.screenshot(path=screens / f"{name}-{device}.png")
                page.add_script_tag(path=args.axe)
                violations = page.evaluate("async () => (await axe.run()).violations")
                summary[f"{name}-{device}"] = [
                    {"id": item["id"], "impact": item["impact"]} for item in violations
                ]
                if any(item["impact"] in {"serious", "critical"} for item in violations):
                    failed = True
                if name == "schedule" and device == "desktop":
                    page.pdf(path=screens / "schedule-a4.pdf", prefer_css_page_size=True)
            page.close()
        browser.close()
    (screens / "axe.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    raise SystemExit(failed)
