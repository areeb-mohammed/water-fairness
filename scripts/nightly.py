"""Check the reference run and open a regression issue when a check fails."""

import argparse
import json
import shutil
import subprocess
from pathlib import Path
from tempfile import NamedTemporaryFile

from wf.discover import replay


def check() -> str | None:
    """Return a regression description for a failed command or changed score."""
    make = shutil.which("make") or shutil.which("mingw32-make") or "make"
    benchmark = subprocess.run(
        [make, "bench"], capture_output=True, text=True, check=False
    )
    if benchmark.returncode:
        return f"Command make bench exited {benchmark.returncode}.\n\n{benchmark.stdout}\n{benchmark.stderr}"
    try:
        result = replay(Path("runs/summary/reference"), relative_tolerance=0.005)
    except ValueError as error:
        return f"Command python -m wf.discover --replay runs/summary/reference failed.\n\n{error}"
    expected = json.loads(
        Path("runs/summary/reference.json").read_text(encoding="utf-8")
    )
    score = result["score"]
    if not isinstance(score, dict):
        return "Reference replay returned an invalid score"
    for field, value in expected["score"].items():
        current = float(score[field])
        if abs(current - value) > 0.005 * abs(value):
            return f"Net1 {field} changed from {value} to {current}.\n\nCommand python -m wf.discover --replay runs/summary/reference"
    return None


def open_issue(description: str) -> None:
    """Create an issue if there is no open issue for the same check."""
    title = "Nightly regression: Water Fairness reference check"
    existing = subprocess.run(
        [
            "gh",
            "issue",
            "list",
            "--state",
            "open",
            "--search",
            f"{title} in:title",
            "--json",
            "title",
        ],
        capture_output=True,
        text=True,
        check=True,
    )
    if any(item["title"] == title for item in json.loads(existing.stdout)):
        return
    with NamedTemporaryFile(
        mode="w", encoding="utf-8", suffix=".md", delete=False
    ) as file:
        file.write(description)
    path = Path(file.name)
    try:
        subprocess.run(
            ["gh", "issue", "create", "--title", title, "--body-file", str(path)],
            check=True,
        )
    finally:
        path.unlink(missing_ok=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--open-issue", action="store_true")
    args = parser.parse_args()
    failure = check()
    if failure:
        print(failure)
        if args.open_issue:
            open_issue(failure)
    raise SystemExit(bool(failure))
