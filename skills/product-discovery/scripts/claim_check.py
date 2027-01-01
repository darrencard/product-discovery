#!/usr/bin/env python3
"""Check a client's headline comparison against the groups inside it.

  python3 scripts/claim_check.py groups.csv --better "within a day" --source "client quote log" \
      --from 2026-01-01 --to 2026-01-31 --as-of 2026-02-01 --out run/claim.json

The CSV has one row per group: segment, condition, count, rate (0 to 100). There are exactly two conditions, and every
segment has both. --better names the condition the client says does better.

  headline gap        the better side's overall rate minus the other's
  like-for-like gap   the gap inside each segment, weighted by the other side's own mix of segments
  extra               wins gained if the other side matched the better side: once by headline, once like for like

  holds     like for like, at least three quarters of the headline gap is left
  shrinks   less than that is left
  reverses  like for like, the gap points the other way
  hidden    the headline rates are the same, but like for like there is a gap
  no gap    the headline rates are the same, and like for like too

The verdict is about the gap. `claim` says which way it points: "as stated" when the side named in --better does
better, "backwards" when it does worse, "no gap" when the headline rates are the same.

It compares groups. It does not show what caused the difference. Standard library only.
"""

from __future__ import annotations

import argparse
import csv
import math
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import core

HOLDS_AT = 0.75
NOTE = "This compares groups. It does not show that one thing caused another: the gap that is left may have other causes."


@dataclass(frozen=True)
class Row:
    segment: str
    condition: str
    count: int
    rate: float


def read(path: Path) -> list[Row]:
    out = []
    try:
        with Path(path).open(encoding="utf-8-sig", newline="") as f:
            reader = csv.DictReader(f)
            missing = {"segment", "condition", "count", "rate"} - set(reader.fieldnames or [])
            if missing:
                raise core.DiscoveryError(f"{path} has no column {', '.join(sorted(missing))}.")
            for n, r in enumerate(reader, 2):
                try:
                    count = int((r["count"] or "").replace(",", ""))
                    rate = float((r["rate"] or "").strip().rstrip("%"))
                    if not math.isfinite(rate):
                        raise ValueError
                except ValueError:
                    raise core.DiscoveryError(f"{path}, line {n}: count must be a whole number and rate a number from 0 to 100.") from None
                out.append(Row((r["segment"] or "").strip(), (r["condition"] or "").strip(), count, rate))
    except (OSError, UnicodeDecodeError, csv.Error) as e:
        raise core.DiscoveryError(f"cannot read {path} ({e}).") from None
    return out


def check(rows: list[Row], better: str, *, source: str, start: str, end: str, as_of: str) -> dict[str, Any]:
    if not rows:
        raise core.DiscoveryError("there are no groups to compare.")
    source = core.sourced(source)
    cells: dict[tuple[str, str], Row] = {}
    for r in rows:
        if not r.segment or not r.condition:
            raise core.DiscoveryError("every row needs a segment and a condition.")
        if (r.segment, r.condition) in cells:
            raise core.DiscoveryError(f"{r.segment}, {r.condition} is given twice.")
        if r.count <= 0:
            raise core.DiscoveryError(f"{r.segment}, {r.condition} has a count of {r.count}. It must be above 0.")
        if not 0 <= r.rate <= 100:
            raise core.DiscoveryError(f"{r.segment}, {r.condition} has a rate of {r.rate}. It must be from 0 to 100.")
        cells[r.segment, r.condition] = r
    sides = list(dict.fromkeys(r.condition for r in rows))
    if len(sides) != 2 or better not in sides:
        raise core.DiscoveryError(f"there must be exactly two conditions, one of them {better!r}. Found: {', '.join(sides)}.")
    other = next(s for s in sides if s != better)
    segments = list(dict.fromkeys(r.segment for r in rows))
    for s in segments:
        for side in sides:
            if (s, side) not in cells:
                raise core.DiscoveryError(f"{s} has no row for {side}, so it cannot be compared like for like.")

    totals = {side: sum(cells[s, side].count for s in segments) for side in sides}
    rates = {side: sum(cells[s, side].count * cells[s, side].rate for s in segments) / totals[side] for side in sides}
    gap = rates[better] - rates[other]
    extra = sum(cells[s, other].count * (cells[s, better].rate - cells[s, other].rate) for s in segments) / 100
    like = 100 * extra / totals[other]
    if abs(gap) < 1e-9:
        verdict = "no gap" if abs(like) < 1e-9 else "hidden"
    elif like * gap < 0 and abs(like) > 1e-9:
        verdict = "reverses"
    else:
        verdict = "holds" if abs(like) >= HOLDS_AT * abs(gap) - 1e-9 else "shrinks"
    claim = "no gap" if abs(gap) < 1e-9 else "as stated" if gap > 0 else "backwards"

    def fig(value: float, unit: str) -> dict[str, Any]:
        return core.figure(core.tidy(value, 1), unit, f"{source}; worked out by {core.TOOL}", start, end, as_of)

    figures = {
        f"headline_rate_{better}": fig(rates[better], "%"),
        f"headline_rate_{other}": fig(rates[other], "%"),
        "headline_gap": fig(gap, "points"),
        "gap_like_for_like": fig(like, "points"),
        "extra_headline": fig(totals[other] * gap / 100, "wins"),
        "extra_like_for_like": fig(extra, "wins"),
    }

    def add(key: str, value: float, unit: str) -> None:
        if key in figures:
            raise core.DiscoveryError(f"two groups would share the figure name {key!r}. Rename a segment or a condition.")
        figures[key] = fig(value, unit)

    for s in segments:
        for side in sides:
            add(f"rate_{s}_{side}", cells[s, side].rate, "%")
            add(f"count_{s}_{side}", cells[s, side].count, "count")
        add(f"gap_{s}", cells[s, better].rate - cells[s, other].rate, "points")
    return {"tool": core.TOOL, "kind": "claim", "better": better, "other": other, "segments": segments, "verdict": verdict, "claim": claim, "note": NOTE, "figures": figures}


def say(r: dict[str, Any]) -> list[str]:
    """The result in plain lines. A claim that points the wrong way is said first, never as "holds"."""
    f = r["figures"]
    gap, like = f["headline_gap"]["value"], f["gap_like_for_like"]["value"]
    if r["claim"] == "backwards":
        first = [f"The claim is backwards: {r['better']} does worse than {r['other']}, by {core.plain(abs(gap))} points.", f"Like for like, that gap {r['verdict']}."]
    elif r["verdict"] == "hidden":
        first = [f"The headline gap is zero, but like for like there is a gap of {core.plain(like)} points."]
    else:
        first = [f"The headline gap {r['verdict'] if r['verdict'] != 'no gap' else 'is zero'}."]
    return [
        *first,
        f"Headline: {core.plain(gap)} points, {core.plain(f['extra_headline']['value'])} extra wins.",
        f"Like for like: {core.plain(like)} points, {core.plain(f['extra_like_for_like']['value'])} extra wins.",
        NOTE,
    ]


def main() -> int:
    ap = argparse.ArgumentParser(description="Check a headline comparison against the groups inside it.")
    ap.add_argument("csv", type=Path)
    ap.add_argument("--better", required=True, help="the condition the client says does better")
    ap.add_argument("--source", required=True)
    ap.add_argument("--from", dest="start", required=True)
    ap.add_argument("--to", dest="end", required=True)
    ap.add_argument("--as-of", required=True)
    ap.add_argument("--illustrative", action="store_true", help="the data is invented")
    ap.add_argument("--out", type=Path)
    a = ap.parse_args()
    r = check(read(a.csv), a.better, source=a.source, start=a.start, end=a.end, as_of=a.as_of)
    if a.illustrative:
        r["illustrative"] = True
    if a.out:
        a.out.parent.mkdir(parents=True, exist_ok=True)
        a.out.write_text(core.dump(r), encoding="utf-8")
    print("\n".join(say(r)))
    return 0


if __name__ == "__main__":
    core.run(main)
