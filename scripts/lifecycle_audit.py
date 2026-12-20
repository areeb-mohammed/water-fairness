"""Count task-labelled commits touching each lifecycle stage."""

import csv
import subprocess
from pathlib import Path

STAGE_PATHS = {
    "spec": ("AGENTS.md", "docs/spec.md", "docs/metrics.md"),
    "design": ("docs/architecture.md", "docs/assumptions.md", "data/zones"),
    "data": ("data/networks.toml", "wf/networks.py"),
    "core build": ("wf/sim.py", "wf/score.py", "wf/limits.py"),
    "discovery": ("wf/discover.py", "wf/router.py", "wf/candidate.py"),
    "testing": ("tests",),
    "review": ("docs/reviews",),
    "CI": (".github/workflows/ci.yml",),
    "deploy": ("Dockerfile", "scripts/demo.py"),
    "operate": (".github/workflows/nightly.yml", "scripts/nightly.py"),
    "maintain": ("CHANGELOG.md", "scripts/check_numbers.py", "docs/postmortems"),
}


def git(*args: str) -> str:
    """Read Git evidence from the current checkout."""
    return subprocess.check_output(["git", *args], text=True, encoding="utf-8")


if __name__ == "__main__":
    revision = git("rev-parse", "HEAD").strip()
    with Path("runs/summary/lifecycle.csv").open(
        "w", newline="", encoding="utf-8"
    ) as output:
        writer = csv.writer(output)
        writer.writerow(("revision", "stage", "labelled", "commits", "share"))
        for stage, paths in STAGE_PATHS.items():
            commits = git("log", "--format=%H", revision, "--", *paths).splitlines()
            labelled = sum(
                "Codex-Task:" in git("show", "-s", "--format=%b", commit)
                for commit in commits
            )
            writer.writerow(
                (
                    revision,
                    stage,
                    labelled,
                    len(commits),
                    labelled / len(commits) if commits else "",
                )
            )
