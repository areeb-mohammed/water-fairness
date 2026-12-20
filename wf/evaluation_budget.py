"""Count hydraulic evaluations across discovery and Codex processes."""

import os
import sqlite3
from contextlib import closing
from pathlib import Path

LEDGER_ENV = "WF_EVALUATION_LEDGER"


class BudgetExhausted(RuntimeError):
    """The run used all allowed hydraulic evaluations."""


def start_budget(path: Path, limit: int) -> None:
    """Create a new evaluation budget with a hard limit."""
    if path.exists() or limit < 1:
        raise ValueError(
            "Create the evaluation budget on a new path with a positive limit"
        )
    with closing(sqlite3.connect(path)) as ledger, ledger:
        ledger.execute("CREATE TABLE budget (used INTEGER, maximum INTEGER)")
        ledger.execute("INSERT INTO budget VALUES (?, ?)", (0, limit))
        ledger.execute(
            "CREATE TABLE candidate_checks (id INTEGER PRIMARY KEY, candidate TEXT, accepted INTEGER)"
        )


def remaining(path: Path) -> int:
    """Return the number of unused evaluations."""
    with closing(sqlite3.connect(path)) as ledger:
        row = ledger.execute("SELECT maximum - used FROM budget").fetchone()
        if row is None:
            raise ValueError("Missing evaluation budget")
        return int(row[0])


def count_evaluation() -> None:
    """Reserve one evaluation atomically when a discovery ledger is active."""
    if path := os.getenv(LEDGER_ENV):
        with closing(sqlite3.connect(path)) as ledger, ledger:
            cursor = ledger.execute(
                "UPDATE budget SET used = used + 1 WHERE used < maximum"
            )
            if cursor.rowcount != 1:
                raise BudgetExhausted("The hydraulic evaluation budget is exhausted")


def record_candidate_check(candidate: Path, accepted: bool) -> None:
    """Record a model-side CLI check when discovery is active."""
    if path := os.getenv(LEDGER_ENV):
        with closing(sqlite3.connect(path)) as ledger, ledger:
            ledger.execute(
                "INSERT INTO candidate_checks (candidate, accepted) VALUES (?, ?)",
                (str(candidate.resolve()), int(accepted)),
            )


def first_check(path: Path, candidate: Path) -> bool | None:
    """Return the earliest CLI result for this candidate, if recorded."""
    with closing(sqlite3.connect(path)) as ledger:
        row = ledger.execute(
            "SELECT accepted FROM candidate_checks WHERE candidate = ? ORDER BY id LIMIT 1",
            (str(candidate.resolve()),),
        ).fetchone()
    return None if row is None else bool(row[0])
