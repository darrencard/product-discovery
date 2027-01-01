#!/usr/bin/env python3
"""Read a small test, or a go or stop mark, on its 95% range instead of its bare rate.

  python3 scripts/gate.py --passed 240 --total 300 --target 80 --source "300 past emails" --as-of 2026-02-01

The range and the check word are eval-kit's own (vendor/evalcore.py, copied unchanged), so the two skills never disagree.
6 of 6 is not a proven 100%: the true rate could be as low as 61%. Standard library only.
"""

from __future__ import annotations

import argparse
from pathlib import Path
from typing import Any

import core
from evalcore import MEETS, check_word, wilson


def needed(total: int, target: float) -> int | None:
    """The fewest passes whose low end clears the target, or None when even a clean sweep would not."""
    return next((k for k in range(total + 1) if check_word(wilson(k, total), target) == MEETS), None)


def read(passed: int, total: int, target: float, source: str, as_of: str) -> dict[str, Any]:
    if total <= 0 or not 0 <= passed <= total:
        raise core.DiscoveryError(f"{passed} of {total} is not a result. Passed must be from 0 to the total, and the total above 0.")
    if not 0 < core.number(target, "target") <= 100:
        raise core.DiscoveryError(f"the target is {target}. Give a percentage above 0 and up to 100.")
    source = core.sourced(source)
    low, high = wilson(passed, total)
    need = needed(total, target)

    def fig(value: float, unit: str) -> dict[str, Any]:
        return core.figure(value, unit, f"{source}; worked out by {core.TOOL}", as_of, as_of, as_of)

    figures = {
        "passed": fig(passed, "cases"),
        "total": fig(total, "cases"),
        "target": fig(target, "%"),
        "pass_rate": fig(round(100 * passed / total, 1), "%"),
        "low_end": fig(low, "%"),
        "high_end": fig(high, "%"),
    }
    if need is not None:
        figures["passes_needed"] = fig(need, "cases")
    return {"tool": core.TOOL, "kind": "gate", "check": check_word((low, high), target), "too_small": need is None, "figures": figures}


def main() -> int:
    ap = argparse.ArgumentParser(description="Read a pass count on its 95% range.")
    ap.add_argument("--passed", type=int, required=True)
    ap.add_argument("--total", type=int, required=True)
    ap.add_argument("--target", type=float, required=True, help="percent")
    ap.add_argument("--source", required=True)
    ap.add_argument("--as-of", required=True)
    ap.add_argument("--illustrative", action="store_true", help="the data is invented")
    ap.add_argument("--out", type=Path)
    a = ap.parse_args()
    r = read(a.passed, a.total, a.target, a.source, a.as_of)
    if a.illustrative:
        r["illustrative"] = True
    f = r["figures"]
    if a.out:
        a.out.parent.mkdir(parents=True, exist_ok=True)
        a.out.write_text(core.dump(r), encoding="utf-8")
    print(f"{a.passed} of {a.total} passed ({f['pass_rate']['value']}%). The true rate is likely from {f['low_end']['value']}% to {f['high_end']['value']}%.")
    print(f"Against {f['target']['value']}%: {r['check']}.")
    print("This many cases can't clear the target, even if all pass." if r["too_small"] else f"It takes {f['passes_needed']['value']} of {a.total} to clear the target.")
    return 0


if __name__ == "__main__":
    core.run(main)
