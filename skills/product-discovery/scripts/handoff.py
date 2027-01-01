#!/usr/bin/env python3
"""Write the landing brief a fund or trial call leads to, in the Landing Loop's own format.

  python3 scripts/handoff.py discovery.json --out briefs/quote-drafting.md

The brief is checked with the Landing Loop's own parser (vendor/landing_brief.py, copied unchanged) before it is written.
Any missing part, a part left "to confirm", or a decider who is not one named person or one role in one team, and nothing
is written. The brief's decider must be the one the decision names. A wait or stop call writes no brief: that is a finished discovery, not a failure. Standard library only.
"""

from __future__ import annotations

import argparse
from pathlib import Path
from typing import Any

import core
import landing_brief

PARTS = {
    "problem": "Problem",
    "metric": "Metric",
    "bar": "Bar",
    "better": "Better",
    "by": "By",
    "non_goals": "Non-goals",
    "tokens_per_task": "Tokens per task",
    "price_per_token": "Price per token",
    "line": "The line",
    "decides": "Decides the next step",
}
# The calls that go ahead, and so lead to a landing brief.
GO = ("fund", "trial")


def call_of(data: dict[str, Any]) -> str:
    decision = data.get("decision")
    call = decision.get("call") if isinstance(decision, dict) else None
    if call not in core.CALLS:
        raise core.DiscoveryError(f"the decision's call is {call!r}. It must be {', '.join(core.CALLS)}.")
    return call


def same(who: str) -> str:
    """A name with case and spacing set aside, so one decider is not read as two."""
    return " ".join(who.split()).casefold()


def render(data: dict[str, Any]) -> str | None:
    """The brief's text, or None when the call is to wait or stop."""
    if call_of(data) not in GO:
        return None
    brief = data.get("brief")
    if not isinstance(brief, dict):
        raise core.DiscoveryError("there is no `brief`. Ask for each of its parts: " + ", ".join(PARTS.values()) + ".")
    values = {k: str(brief.get(k) or "").strip() for k in PARTS}
    gaps = [PARTS[k] for k, v in values.items() if not v or "to confirm" in v.lower()]
    if gaps:
        raise core.DiscoveryError("the landing brief is not ready. Ask for: " + ", ".join(gaps) + ".")
    head = [str(brief.get(k) or "").strip() for k in ("title", "intro")]
    if not head[0] or any("to confirm" in h.lower() for h in head):
        raise core.DiscoveryError("the landing brief needs a title, and nothing in the title or intro left to confirm.")
    broken = [PARTS[k] for k, v in values.items() if len(v.splitlines()) > 1] + (["title or intro"] if any(len(h.splitlines()) > 1 for h in head) else [])
    if broken:
        raise core.DiscoveryError(f"{', '.join(broken)} must fit on one line.")
    if not core.is_named_decider(values["decides"]):
        raise core.DiscoveryError(f'{values["decides"]!r} can\'t decide the next step. Name one named person, or one role in one team, such as "Head of Product, Quoting squad".')
    made_by = data["decision"].get("decided_by") if isinstance(data.get("decision"), dict) else None
    if not isinstance(made_by, str) or not made_by.strip():
        raise core.DiscoveryError("the decision needs `decided_by`, so the landing brief can name the same decider.")
    if same(made_by) != same(values["decides"]):
        raise core.DiscoveryError(
            f"the landing brief says {values['decides']!r} decides the next step, and the decision says {made_by.strip()!r} made the call. They must be the same."
        )
    text = "\n".join([f"# {head[0]}", "", *([head[1], ""] if head[1] else []), "## Landing brief", "", *(f"- **{PARTS[k]}:** {v}" for k, v in values.items())]) + "\n"
    try:
        landing_brief.parse(text)
    except landing_brief.BriefError as e:
        raise core.DiscoveryError(str(e)) from None
    return text


def write(data: dict[str, Any], out: Path) -> bool:
    text = render(data)
    if text is None:
        return False
    if out.exists() and out.read_text(encoding="utf-8") != text:
        raise core.DiscoveryError(f"{out} already holds a different brief. Nothing was changed. Choose another file, or ask who owns that one.")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(text, encoding="utf-8")
    return True


def main() -> int:
    ap = argparse.ArgumentParser(description="Write the landing brief from an agreed discovery.")
    ap.add_argument("discovery", type=Path)
    ap.add_argument("--out", type=Path, required=True)
    a = ap.parse_args()
    data = core.read_json(a.discovery)
    if write(data, a.out):
        print(f"Wrote {a.out}. Next in the Landing Loop: 01 Decide, with bet-portfolio-review or decision-record.")
    else:
        print(f"No landing brief written: the call is to {call_of(data)}.")
    return 0


if __name__ == "__main__":
    core.run(main)
