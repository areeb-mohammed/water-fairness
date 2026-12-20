"""Route Codex tasks and estimate their usage at API list rates."""

import logging
import tomllib
from dataclasses import dataclass
from pathlib import Path
from typing import Literal

from wf.limits import BUDGETS_PATH

TaskKind = Literal["mutate", "new_family", "diagnose", "report"]
MODEL_PATH = Path(__file__).resolve().parents[1] / "data" / "models.toml"
EFFORTS = ("low", "medium", "high", "xhigh", "max")
log = logging.getLogger(__name__)


@dataclass(frozen=True)
class Usage:
    input_tokens: int = 0
    cached_tokens: int = 0
    output_tokens: int = 0
    cost_usd: float = 0.0


@dataclass(frozen=True)
class Route:
    kind: TaskKind
    model: str
    effort: str
    profile: str


def route(
    kind: TaskKind, failures: int = 0, effort_override: str | None = None
) -> Route:
    """Select a role and escalate once after two consecutive failures."""
    data = tomllib.loads(MODEL_PATH.read_text(encoding="utf-8"))[kind]
    effort = effort_override or data["effort"]
    if failures >= 2 and effort_override is None:
        effort = EFFORTS[min(EFFORTS.index(effort) + 1, len(EFFORTS) - 1)]
        log.info("Escalated %s to %s after two failed attempts", kind, effort)
    return Route(kind, data["model"], effort, data["profile"])


def price(
    model: str, input_tokens: int, cached_tokens: int, output_tokens: int
) -> Usage:
    """Estimate USD for reported tokens using current configured list prices."""
    rates = tomllib.loads(MODEL_PATH.read_text(encoding="utf-8"))["pricing"][model]
    if not 0 <= cached_tokens <= input_tokens or output_tokens < 0:
        raise ValueError("Invalid usage counters")
    input_scale, output_scale = (2, 1.5) if input_tokens > 272000 else (1, 1)
    cost = (
        (input_tokens - cached_tokens) * rates["input"] * input_scale
        + cached_tokens * rates["cached"] * input_scale
        + output_tokens * rates["output"] * output_scale
    ) / 1_000_000
    return Usage(input_tokens, cached_tokens, output_tokens, cost)


def within_budget(model: str, used: Usage, cost_cap: float | None = None) -> bool:
    """Stop before a call whose configured allowance would exceed either budget."""
    budget = tomllib.loads(BUDGETS_PATH.read_text(encoding="utf-8"))["search"]
    allowance = price(
        model,
        budget["reserve_input_tokens"],
        budget["reserve_cached_tokens"],
        budget["reserve_output_tokens"],
    )
    allowed_cost = float(budget["max_cost_usd"])
    if cost_cap is not None:
        allowed_cost = min(allowed_cost, cost_cap)
    return (
        used.input_tokens
        + used.output_tokens
        + allowance.input_tokens
        + allowance.output_tokens
        <= int(budget["max_tokens"])
        and used.cost_usd + allowance.cost_usd <= allowed_cost
    )


def exceeded_budget(usage: Usage, cost_cap: float | None = None) -> bool:
    """Identify a reported token or estimated cost overrun after a turn."""
    budget = tomllib.loads(BUDGETS_PATH.read_text(encoding="utf-8"))["search"]
    allowed_cost = float(budget["max_cost_usd"])
    if cost_cap is not None:
        allowed_cost = min(allowed_cost, cost_cap)
    return (
        usage.input_tokens + usage.output_tokens > int(budget["max_tokens"])
        or usage.cost_usd > allowed_cost
    )
