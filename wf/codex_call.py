"""Run Codex with a selected profile and record reported usage."""

import csv
import json
import os
import subprocess
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path

from wf.router import Route, Usage, price

FIELDS = (
    "time",
    "run_id",
    "task_kind",
    "model",
    "effort",
    "input_tokens",
    "cached_tokens",
    "output_tokens",
    "cost_estimate",
    "score_before",
    "score_after",
)


@dataclass(frozen=True)
class CodexResult:
    message: str
    usage: Usage
    returncode: int


def parse_usage(events: str, model: str) -> Usage:
    """Sum token counts across completed JSONL turns."""
    counts = []
    for line in events.splitlines():
        if line.strip():
            event = json.loads(line)
            if event.get("type") == "turn.completed":
                counts.append(event["usage"])
    return price(
        model,
        sum(usage["input_tokens"] for usage in counts),
        sum(usage.get("cached_input_tokens", 0) for usage in counts),
        sum(usage["output_tokens"] for usage in counts),
    )


def call(
    selected: Route,
    prompt: str,
    output: Path,
    *,
    timeout_s: int = 300,
    read_only: bool = False,
    executable: tuple[str, ...] = ("codex",),
) -> CodexResult:
    """Call the configured Codex CLI without a shell."""
    if (
        Path(executable[0]).stem.lower() == "codex"
        and os.getenv("WF_ALLOW_MODEL_CALLS") != "1"
    ):
        raise RuntimeError("Live model calls are disabled. Use the offline candidate.")
    output.parent.mkdir(parents=True, exist_ok=True)
    command = [
        *executable,
        "exec",
        "--sandbox",
        "read-only" if read_only else "workspace-write",
        "--profile",
        selected.profile,
        "--model",
        selected.model,
        "-c",
        f'model_reasoning_effort="{selected.effort}"',
        "--json",
        "-o",
        str(output),
        "-",
    ]
    process = subprocess.run(
        command,
        input=prompt,
        capture_output=True,
        encoding="utf-8",
        timeout=timeout_s,
        check=False,
        env=os.environ.copy(),
    )
    output.with_suffix(".jsonl").write_text(process.stdout, encoding="utf-8")
    if process.stderr:
        output.with_suffix(".stderr").write_text(process.stderr, encoding="utf-8")
    message = output.read_text(encoding="utf-8") if output.exists() else ""
    return CodexResult(
        message, parse_usage(process.stdout, selected.model), process.returncode
    )


def log_usage(
    path: Path,
    run_id: str,
    selected: Route,
    usage: Usage,
    before: float | None,
    after: float | None,
) -> None:
    """Append reported token counts and score context to the run ledger."""
    path.parent.mkdir(parents=True, exist_ok=True)
    header = not path.exists() or path.stat().st_size == 0
    with path.open("a", newline="", encoding="utf-8") as output:
        writer = csv.writer(output)
        if header:
            writer.writerow(FIELDS)
        writer.writerow(
            [
                datetime.now(UTC).isoformat(),
                run_id,
                selected.kind,
                selected.model,
                selected.effort,
                usage.input_tokens,
                usage.cached_tokens,
                usage.output_tokens,
                usage.cost_usd,
                before,
                after,
            ]
        )
