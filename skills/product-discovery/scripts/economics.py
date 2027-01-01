#!/usr/bin/env python3
"""Work out whether AI drafts that a person checks save more than they cost.

  python3 scripts/economics.py economics-inputs.json --out run/economics.json

The input holds `as_of` and six `inputs`, each with a value and either a `source` or `"assumption": true`:
volume_per_month, minutes_saved (on each accepted result), check_minutes (on every result), hourly_cost,
acceptance_percent and ai_cost_per_attempt.

  cost per attempt           AI cost + checking minutes at the hourly cost
  cost per accepted result   cost per attempt / share accepted
  net minutes per item       share accepted x minutes saved - checking minutes
  money per item             share accepted x minutes saved at the hourly cost - cost per attempt
  break-even acceptance      cost per attempt / minutes saved at the hourly cost

These are estimates made before a build. Measured cost per task belongs to cost-budget-check. Time saved is not money
saved until someone decides what the time is for. Standard library only.
"""

from __future__ import annotations

import argparse
import math
from pathlib import Path
from typing import Any

import core

UNITS = {
    "volume_per_month": "items a month",
    "minutes_saved": "minutes",
    "check_minutes": "minutes",
    "hourly_cost": "$ an hour",
    "acceptance_percent": "%",
    "ai_cost_per_attempt": "$",
}
MAY_BE_ZERO = ("check_minutes", "ai_cost_per_attempt")
SWING = 0.10


def formulas(v: dict[str, float]) -> dict[str, float]:
    minute = v["hourly_cost"] / 60
    share = v["acceptance_percent"] / 100
    attempt = v["ai_cost_per_attempt"] + v["check_minutes"] * minute
    saved = v["minutes_saved"] * minute
    net = share * v["minutes_saved"] - v["check_minutes"]
    money = share * saved - attempt
    return {
        "cost_per_attempt": attempt,
        "cost_per_accepted_result": attempt / share,
        "net_minutes_per_item": net,
        "money_per_item": money,
        "hours_per_month": net * v["volume_per_month"] / 60,
        "money_per_month": money * v["volume_per_month"],
        "break_even_acceptance": 100 * attempt / saved,
    }


RESULTS = {
    "cost_per_attempt": ("$", 2),
    "cost_per_accepted_result": ("$", 2),
    "net_minutes_per_item": ("minutes", 1),
    "money_per_item": ("$", 2),
    "hours_per_month": ("hours", 0),
    "money_per_month": ("$", 0),
    "break_even_acceptance": ("%", 1),
}
USES = {
    "cost_per_attempt": {"check_minutes", "hourly_cost", "ai_cost_per_attempt"},
    "cost_per_accepted_result": {"check_minutes", "hourly_cost", "ai_cost_per_attempt", "acceptance_percent"},
    "net_minutes_per_item": {"check_minutes", "minutes_saved", "acceptance_percent"},
    "money_per_item": {"check_minutes", "minutes_saved", "acceptance_percent", "hourly_cost", "ai_cost_per_attempt"},
    "hours_per_month": {"check_minutes", "minutes_saved", "acceptance_percent", "volume_per_month"},
    "money_per_month": set(UNITS),
    "break_even_acceptance": {"check_minutes", "minutes_saved", "hourly_cost", "ai_cost_per_attempt"},
}


def work_out(data: dict[str, Any]) -> dict[str, Any]:
    as_of = core.iso(data.get("as_of"), "as_of")
    given = data.get("inputs")
    if not isinstance(given, dict):
        raise core.DiscoveryError("`inputs` must be an object with the six inputs.")
    unknown = set(given) - set(UNITS)
    if unknown:
        raise core.DiscoveryError(f"{', '.join(sorted(unknown))} is not one of the inputs.")
    v: dict[str, float] = {}
    assumed: list[str] = []
    figures: dict[str, Any] = {}
    for name, unit in UNITS.items():
        item = given.get(name)
        if not isinstance(item, dict):
            raise core.DiscoveryError(f"{name} is missing. Ask for it, or give it as an assumption.")
        value = core.number(item.get("value"), name)
        if value < 0 or (value == 0 and name not in MAY_BE_ZERO):
            raise core.DiscoveryError(f"{name} is {value:g}. It must be above 0.")
        if name == "acceptance_percent" and value > 100:
            raise core.DiscoveryError(f"{name} is {value:g}. It can't be over 100.")
        source, guess = item.get("source"), item.get("assumption") is True
        if bool(source) == guess:
            raise core.DiscoveryError(f"{name} needs a source, or `assumption: true`, and not both.")
        if guess:
            assumed.append(name)
        v[name] = value
        figures[name] = core.figure(value, unit, str(source) if source else "assumption, nobody has checked it", as_of, as_of, as_of, assumption=guess)
    assumed.sort()

    try:
        raw = formulas(v)
        # How far the monthly money moves when each input falls by 10%. The sum is linear in each one, so a rise moves it as far.
        moves = {name: abs(formulas({**v, name: v[name] * (1 - SWING)})["money_per_month"] - raw["money_per_month"]) for name in UNITS}
    except OverflowError:
        raw, moves = {}, {}
    if not raw or not all(math.isfinite(x) for x in (*raw.values(), *moves.values())):
        raise core.DiscoveryError("the inputs are too large to work out. Check each value and its unit.")
    for name, (unit, places) in RESULTS.items():
        rests = [a for a in assumed if a in USES[name]]
        figures[name] = core.figure(core.tidy(raw[name], places), unit, f"worked out by {core.TOOL} from the inputs", as_of, as_of, as_of, assumption=bool(rests), rests_on=rests)

    top = max(moves.values())
    most = [n for n, m in moves.items() if top > 0 and m >= top - 1e-9 * max(1.0, top)]
    if raw["break_even_acceptance"] > 100:
        verdict = "cannot pay at any acceptance share"
    elif raw["money_per_item"] <= 0:
        verdict = "costs more than it saves"
    else:
        verdict = "saves more than it costs"
    return {"tool": core.TOOL, "kind": "economics", "verdict": verdict, "most_sensitive": most, "assumptions": assumed, "figures": figures}


def main() -> int:
    ap = argparse.ArgumentParser(description="Estimate the cost and return of AI drafts a person checks.")
    ap.add_argument("inputs", type=Path)
    ap.add_argument("--out", type=Path)
    a = ap.parse_args()
    data = core.read_json(a.inputs)
    r = work_out(data)
    if data.get("illustrative") is True:
        r["illustrative"] = True
    f = {k: x["value"] for k, x in r["figures"].items()}
    if a.out:
        a.out.parent.mkdir(parents=True, exist_ok=True)
        a.out.write_text(core.dump(r), encoding="utf-8")
    print(f"It {r['verdict']}.")
    print(f"Cost per accepted result, estimate: ${f['cost_per_accepted_result']:,.2f}, people's checking time included.")
    print(f"Net time per item: {f['net_minutes_per_item']} minutes. A month: {f['hours_per_month']:,} hours, ${f['money_per_month']:,}.")
    print(f"It breaks even when {f['break_even_acceptance']}% of results are accepted.")
    print(f"Changes the answer most: {', '.join(r['most_sensitive']).replace('_', ' ')}.")
    print(f"Assumed, not checked: {', '.join(r['assumptions']).replace('_', ' ') or 'nothing'}.")
    return 0


if __name__ == "__main__":
    core.run(main)
