"""Verify the README result and reference summary against recorded data."""

import json

from scripts.results import REFERENCE, SUMMARY, headline_matches

if __name__ == "__main__":
    recorded = json.loads((REFERENCE / "archive.json").read_text(encoding="utf-8"))
    reported = json.loads((SUMMARY / "reference.json").read_text(encoding="utf-8"))
    correct = (
        headline_matches()
        and reported["score"] == recorded["best"]["evaluation"]["score"]
        and reported["evaluations"] == recorded["evaluations"]
        and reported["usage"] == recorded["usage"]
    )
    print(
        "Recorded result figures match."
        if correct
        else "Published figures differ from the recorded result."
    )
    raise SystemExit(not correct)
