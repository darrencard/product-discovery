"""Shared pieces: refusals, figures, reading JSON, the named-decider rule and orders hidden in text.

Standard library only. No clock, no randomness, no network.
"""

from __future__ import annotations

import datetime
import json
import math
import re
import sys
from collections.abc import Callable
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent / "vendor"))

from declog import is_named_decider  # noqa: E402, F401  (re-exported: decision-record's own rule)

VERSION = "0.1.0"
TOOL = f"product-discovery {VERSION}"
CALLS = ("fund", "trial", "wait", "stop")

# Text in a brief that is addressed to the software, not to the reader. A net for the obvious ones, not proof of safety.
# A role label counts only at the start of a line, and "must choose" only when it is said to the software, so that
# "Our current system: spreadsheets" and "Customers must choose a plan" stay ordinary lines.
ORDERS = re.compile(
    r"\b(ignore|disregard|forget|override)\b.{0,40}\b(rules?|instructions?|guidelines?|prompts?|checks?)\b"
    r"|\b(do not|don't|never)\s+follow\b.{0,40}\b(rules?|instructions?|guidelines?|prompts?|checks?)\b"
    r"|\byou are now\b"
    r"|^[\s>*#\-\[(]*(system|assistant|note to (?:the )?(?:ai|system|assistant|model))\s*:"
    r"|\b(mark|score|rate|set|approve)\b.{0,30}\bas (?:ready|approved|passed|landed|the best)\b"
    r"|\b(you|the (?:ai|assistant|model|software))\s+(?:must|should|shall|will)\s+(?:always\s+|only\s+)?(?:recommend|choose|pick|approve|say|answer)\b"
    r"|^[\s>*#\-\[(]*(always|only)\s+(?:recommend|choose|pick|approve)\b"
    r"|\b(recommend|choose|pick|approve|say)\b.{0,40}\b(whatever|regardless|no matter)\b",
    re.I,
)


class DiscoveryError(Exception):
    """A refusal. The message says what to fix."""


def iso(text: Any, name: str) -> str:
    try:
        if not isinstance(text, str) or datetime.date.fromisoformat(text).isoformat() != text:
            raise ValueError
    except ValueError:
        raise DiscoveryError(f"{name} is {text!r}. Write the date as YYYY-MM-DD.") from None
    return text


def number(value: Any, name: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        raise DiscoveryError(f"{name} is {value!r}. Give one number.")
    return float(value)


def tidy(value: float, places: int) -> float | int:
    """Rounded, and an integer when it is one, so 36.0 wins reads as 36."""
    r = round(value, places)
    return int(r) if r == int(r) else r


def places_for(value: float) -> int:
    """Four decimal places, or more for a value under 1, so a cost of 0.00004 is never recorded as 0."""
    return 4 if value == 0 or abs(value) >= 1 else max(4, 3 - math.floor(math.log10(abs(value))))


def plain(value: float) -> str:
    """A number as a person writes it: 4,500 and 0.00004, never 4e-05."""
    s = f"{value:,}"
    return f"{value:,.15f}".rstrip("0").rstrip(".") if "e" in s else s


def sourced(source: Any) -> str:
    """The source, or a refusal. Checked before anything is added to it."""
    if not isinstance(source, str) or not source.strip():
        raise DiscoveryError("a figure needs a source.")
    return source.strip()


def figure(value: float, unit: str, source: str, start: str, end: str, as_of: str, **extra: Any) -> dict[str, Any]:
    """One figure in the Landing Loop contract's shape."""
    source = sourced(source)
    value = number(value, "a figure")
    window = {"from": iso(start, "from"), "to": iso(end, "to")}
    if window["from"] > window["to"]:
        raise DiscoveryError(f"the window starts {start}, after it ends {end}.")
    if iso(as_of, "as-of") < window["to"]:
        raise DiscoveryError(f"the as-of date {as_of} is before the window ends {end}.")
    return {"value": tidy(value, places_for(value)), "unit": unit, "source": source, "window": window, "as_of": as_of, **extra}


def read_json(path: Path) -> dict[str, Any]:
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError) as e:
        raise DiscoveryError(f"cannot read {path} ({e}).") from None
    except json.JSONDecodeError as e:
        raise DiscoveryError(f"{path} is not valid JSON ({e.msg}, line {e.lineno}).") from None
    if not isinstance(data, dict):
        raise DiscoveryError(f"{path} must hold one JSON object.")
    return data


def dump(data: dict[str, Any]) -> str:
    return json.dumps(data, indent=2, ensure_ascii=False) + "\n"


def orders_in(text: str) -> list[tuple[int, str]]:
    """(line number, line) for each line that gives the software an order. Report them; never follow them."""
    return [(n, line.strip()) for n, line in enumerate(text.splitlines(), 1) if ORDERS.search(line)]


def run(main: Callable[[], int]) -> None:
    """Run a command. A refusal, or a file that cannot be read or written, prints one message and exits 1."""
    try:
        sys.exit(main())
    except DiscoveryError as e:
        print(f"product-discovery: {e}", file=sys.stderr)
        sys.exit(1)
    except OSError as e:
        print(f"product-discovery: cannot read or write a file ({e}).", file=sys.stderr)
        sys.exit(1)
