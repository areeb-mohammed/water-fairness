"""Check generated report figures against the run evidence."""

import re
from decimal import ROUND_HALF_UP, Decimal

NUMBER = re.compile(r"(?<![\d.])[-+]?\d(?:[\d,]*\d)?(?:\.\d+)?%?")


def unsupported_numbers(message: str, allowed: tuple[float, ...]) -> list[str]:
    """Return report figures that do not match available values or their rounding."""
    values = [Decimal(str(value)) for value in allowed]
    unsupported = []
    for match in NUMBER.finditer(message):
        raw = match.group()
        percentage = raw.endswith("%")
        number = Decimal(raw.rstrip("%").replace(",", ""))
        quantum = Decimal(1).scaleb(-len(raw.rstrip("%").partition(".")[2]))
        if not any(
            (value * 100 if percentage else value).quantize(
                quantum, rounding=ROUND_HALF_UP
            )
            == number
            for value in values
        ):
            unsupported.append(raw)
    return unsupported
