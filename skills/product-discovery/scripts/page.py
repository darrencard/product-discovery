#!/usr/bin/env python3
"""Render the proposal as one self-contained HTML page and its Markdown twin.

  python3 scripts/page.py discovery.json --figures run/claim.json run/gate.json run/economics.json --brief client-brief.md --out run

Short by default: the title holds 16 words at most, a line of the six 30, any other field 50. Every fact, every piece
of evidence and the baseline says how it is known: measured, seen or heard. An assumption was heard or guessed.

Every number in the text must come from a figures file, from `facts` (each with a source) or from `assumptions` (each with
a note). A number from nowhere is refused and named. So is "$40" when the only 40 is a percentage, and "5 million" when
the only 5 is 5. Real dates written as 2026-06-30 or June 2026 are left alone.

What it cannot see: a number is matched by its value and its $ or % sign, not by what it counts, so "6 weeks" passes
when any figure is 6. Numbers spelled out in words, and labels such as Q3 or v2, are not checked. Write figures as
digits. Styled with the Leader Report's own template, copied unchanged.
"""

from __future__ import annotations

import argparse
import datetime
import hashlib
import math
import re
from html import escape
from pathlib import Path
from typing import Any

import core
import handoff

TEMPLATE = Path(__file__).resolve().parent.parent / "assets" / "vendor" / "template.html"
SIX = {"do_this": "Do this", "costs": "It costs", "pilot": "Pilot", "works_if": "It works if", "stop_if": "Stop if", "next": "Next"}
SAFETY = {
    "person_checks": "A person checks",
    "never_sees": "AI never sees",
    "never_does": "AI never does",
    "fairness": "Who could get worse results",
    "counsel": "For counsel to confirm",
    "data": "Data it needs, and what never leaves",
}
# How a thing is known. A fact was measured, seen or heard. An assumption was heard or guessed.
FACT_GRADES = ("measured", "seen", "heard")
GUESS_GRADES = ("heard", "guessed")
WORKFLOW = {"step": "Step", "who": "Who", "check": "Handoff or check"}
MOST_STEPS = 6
# Short by default. The most words a field may hold: the title, a line of the six, anything else.
MOST_WORDS = {"title": 16, "recommendation": 30}
MOST_WORDS_ELSE = 50
HARM = ("low", "medium", "high")
DIGITS = r"\d(?:[\d,]*\d)?(?:\.\d+)?|\.\d+"
# $ sign, digits, then a % sign, a scale word, or a short scale (k, m, bn) written straight after the digits.
NUMBER = re.compile(rf"(?<![\w.])(\$)?({DIGITS})(?:\s?(%|percent\b)|\s?(thousand|million|billion|trillion)\b|(k|m|bn)\b)?", re.I)
TIMES = re.compile(rf"(?<![\w.])[x\u00d7]({DIGITS})\b", re.I)
SCALE = {"thousand": 1e3, "k": 1e3, "million": 1e6, "m": 1e6, "billion": 1e9, "bn": 1e9, "trillion": 1e12}
MONTHS = "January|February|March|April|May|June|July|August|September|October|November|December"
ISO_DATE = re.compile(r"\b\d{4}-\d{2}-\d{2}\b")
MONTH_YEAR = re.compile(rf"\b(?:{MONTHS}) (?:19|20)\d{{2}}\b")
# Keys whose numbers are data, not prose.
NOT_PROSE = {"facts", "assumptions", "brief", "as_of"}

CSS = """
body{font-size:16px}main{margin:0 auto;max-width:1080px;padding:40px 24px 64px}
h1{font-size:clamp(32px,5vw,52px);line-height:1.05;letter-spacing:-.035em;margin:12px 0 20px}
h2{font-size:26px;margin:0 0 16px;padding:0}h3{margin:20px 0 8px}
table+p{margin-top:20px}section{border-top:1px solid var(--line2);padding:32px 0}p,li{color:var(--t2);margin:0 0 10px;text-wrap:pretty}
ul{padding-left:20px;margin:0}.top{display:flex;flex-wrap:wrap;gap:8px 20px;align-items:center;font:400 12px/18px var(--mono);color:var(--t3)}
.six,.pair{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,290px),1fr));gap:20px 32px;margin:0}
.six dt{font:400 12px/18px var(--mono);color:var(--t3)}.six dd{margin:4px 0 0;color:var(--t1)}
.by{color:var(--brass)}td,th{white-space:normal;font-size:14px;padding:12px 16px 12px 0}table{font-size:14px}
.src{color:var(--t3);font-size:13px}details summary{cursor:pointer;color:var(--t2)}td{overflow-wrap:anywhere}
.call{margin:16px 0 0;color:var(--t2)}.call b{font:600 22px/28px var(--display);color:var(--brass);margin-right:12px}
.fig{margin:0 0 20px;max-width:640px}table+.fig{margin-top:20px}.fig figcaption{color:var(--t2);font-size:14px;margin-top:8px}
.fr{display:grid;grid-template-columns:120px 1fr 110px;gap:12px;align-items:center;padding:4px 0;font-size:14px;color:var(--t2)}
.ft{position:relative;height:12px;background:var(--line);border-radius:2px}.ft i{position:absolute;top:0;bottom:0;background:var(--t2);border-radius:2px}
.ft b{position:absolute;top:-4px;bottom:-4px;width:2px;background:var(--brass)}.fv{color:var(--t1);text-align:right}
@media(max-width:640px){.fr{grid-template-columns:88px 1fr 96px;gap:8px}.two td::before{content:none}.two td:first-child{color:var(--t1);font-weight:500}thead{display:none}tr{display:block;padding:10px 0;border-bottom:1px solid var(--line)}td{display:block;border:0;padding:3px 0}td::before{content:attr(data-l) ": ";color:var(--t3)}}
"""


def need(d: Any, key: str, kind: type, where: str = "the discovery") -> Any:
    value = d.get(key) if isinstance(d, dict) else None
    if not isinstance(value, kind) or not value:
        raise core.DiscoveryError(f"{where} needs `{key}`.")
    return value


def text(d: Any, key: str, where: str) -> str:
    return need(d, key, str, where).strip() or need({}, key, str, where)


def items(d: dict[str, Any], key: str) -> list[dict[str, Any]]:
    out = need(d, key, list)
    if not all(isinstance(x, dict) for x in out):
        raise core.DiscoveryError(f"each of `{key}` must be an object.")
    return out


def strings(value: Any, path: str = "") -> list[tuple[str, str]]:
    if isinstance(value, str):
        return [(path, value)]
    if isinstance(value, dict):
        return [s for k, v in value.items() if path or k not in NOT_PROSE for s in strings(v, f"{path}.{k}".lstrip("."))]
    if isinstance(value, list):
        return [s for n, v in enumerate(value) for s in strings(v, f"{path}[{n + 1}]")]
    return []


def graded(row: Any, grades: tuple[str, ...], what: str) -> str:
    grade = row.get("grade") if isinstance(row, dict) else None
    if grade not in grades:
        raise core.DiscoveryError(f"{what} needs a `grade`: {', '.join(grades[:-1])} or {grades[-1]}.")
    return grade


# Words that stand in for a name nobody has given yet.
NOT_A_NAME = re.compile(r"\b(to confirm|nobody|no one|tbc|tbd|unknown)\b", re.IGNORECASE)


def named(who: Any) -> bool:
    """One named person, or one role in one team, and not a placeholder."""
    return isinstance(who, str) and core.is_named_decider(who) and not NOT_A_NAME.search(who)


def check_length(data: dict[str, Any]) -> None:
    rows = [s for kind in ("facts", "assumptions") for s in strings(data.get(kind, []), kind)]
    for path, s in strings(data) + rows:
        most = MOST_WORDS.get(path.split(".")[0], MOST_WORDS_ELSE)
        if len(s.split()) > most:
            raise core.DiscoveryError(f"`{path}` is {len(s.split())} words. Keep it to {most}, and put the answer first.")


def sign_of(unit: str) -> str:
    """How a figure's unit is written beside its number: $, %, or neither. No unit at all matches either."""
    u = unit.strip().lower()
    if not u:
        return "any"
    return "$" if u.startswith(("$", "usd", "dollar")) else "%" if u in ("%", "percent") else "plain"


def without_dates(s: str) -> str:
    """The text with real dates taken out. 9999-99-99 and May 2500 are not dates, so their digits stay and are checked."""

    def real(m: re.Match[str]) -> str:
        try:
            datetime.date.fromisoformat(m.group(0))
        except ValueError:
            return m.group(0)
        return " "

    return MONTH_YEAR.sub(" ", ISO_DATE.sub(real, s))


def key(value: float) -> float:
    return round(abs(value), 12)


def numbers_in(s: str) -> list[tuple[str, float, str | None]]:
    """Each number in the text: as written, its value, and its $ or % sign if it has one."""
    s = without_dates(s)
    found: list[tuple[str, float, str | None]] = [(m.group(0), float(m.group(1).replace(",", "")), None) for m in TIMES.finditer(s)]
    for m in NUMBER.finditer(s):
        dollar, digits, percent, word, short = m.groups()
        scale = (word or short or "").lower()
        if scale == "m" and not dollar:  # 5m is as likely metres or minutes: read it as 5
            scale = ""
        found.append((m.group(0).strip(), float(digits.replace(",", "")) * SCALE.get(scale, 1), "$" if dollar else "%" if percent else None))
    return found


def check_numbers(data: dict[str, Any], figures: list[dict[str, Any]]) -> None:
    known: dict[float, set[str]] = {}
    for r in figures:
        for f in r["figures"].values():
            known.setdefault(key(f["value"]), set()).add(sign_of(f["unit"]))
    for kind, why in (("facts", "source"), ("assumptions", "note")):
        rows = data.get(kind, [])
        if not isinstance(rows, list):
            raise core.DiscoveryError(f"`{kind}` must be a list.")
        for row in rows:
            if not isinstance(row, dict) or not isinstance(row.get(why), str) or not row[why].strip():
                raise core.DiscoveryError(f"each of `{kind}` needs a {why}.")
            if not isinstance(row.get("unit", ""), str):
                raise core.DiscoveryError(f'a unit in `{kind}` must be text, such as "hours" or "%".')
            graded(row, FACT_GRADES if kind == "facts" else GUESS_GRADES, f"each of `{kind}`")
            known.setdefault(key(core.number(row.get("value"), f"a value in {kind}")), set()).add(sign_of(row.get("unit", "")))
    base = data["baseline"]
    known.setdefault(key(base["value"]), set()).add(sign_of(base.get("unit", "")))
    if key(base["value"]) not in {key(value) for _, value, _ in numbers_in(base["text"])}:
        raise core.DiscoveryError(f"the baseline's text must state its value, {core.plain(base['value'])}.")
    stray, wrong = [], []
    for path, s in strings(data):
        for shown, value, sign in numbers_in(s):
            signs = known.get(key(value))
            if signs is None:
                stray.append(f"{shown} ({path})")
            elif sign and not signs & {sign, "any"}:
                wrong.append(f"{shown} ({path}): the figure behind it is not in {sign}")
    if stray or wrong:
        said = ["these numbers have no figure, fact or assumption behind them: " + "; ".join(stray)] if stray else []
        said += ["these numbers match a figure of another kind: " + "; ".join(wrong)] if wrong else []
        raise core.DiscoveryError(". Also, ".join(said) + ".")


def is_figure(f: Any) -> bool:
    if not isinstance(f, dict):
        return False
    value, unit, source = f.get("value"), f.get("unit"), f.get("source")
    return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value) and isinstance(unit, str) and isinstance(source, str) and bool(source.strip())


def check(data: dict[str, Any], figures: list[dict[str, Any]]) -> None:
    for r in figures:
        if not isinstance(r.get("figures"), dict) or not all(is_figure(f) for f in r["figures"].values()):
            raise core.DiscoveryError("a figures file is not one this skill wrote. Each figure needs a number, a unit and a source.")
    if any(r.get("illustrative") for r in figures) and data.get("illustrative") is not True:
        raise core.DiscoveryError("some figures are illustrative, so the page must say so. Set `illustrative` to true.")
    core.iso(data.get("as_of"), "as_of")
    for key in ("title", "client", "request", "against"):
        text(data, key, "the discovery")
    for q in items(data, "questions"):
        text(q, "ask", "each question")
        text(q, "answer", f"the question {q['ask']!r}")
    six = need(data, "recommendation", dict)
    for key in SIX:
        text(six, key, "the recommendation")
    options = items(data, "options")
    for o in options:
        for key in ("name", "value", "data_ready", "why"):
            text(o, key, "each option")
        if o.get("harm") not in HARM or o.get("needs_ai") not in ("yes", "partly", "no") or o.get("call") not in core.CALLS:
            raise core.DiscoveryError(f"{o['name']}: harm is low, medium or high; needs_ai is yes, partly or no; call is {', '.join(core.CALLS)}.")
    if len(options) < 3 or not any(o["needs_ai"] == "no" for o in options) or not any(o.get("asked_for") is True for o in options):
        raise core.DiscoveryError("give at least three options. One uses no AI, and one is what the client asked for (`asked_for: true`).")
    chosen = [o for o in options if o.get("chosen") is True]
    call = handoff.call_of(data)
    if len(chosen) != 1 or chosen[0]["call"] != call:
        raise core.DiscoveryError("the decision and the chosen option must agree. Mark one option `chosen: true`, with the same call.")
    if not named(data["decision"].get("decided_by")):
        raise core.DiscoveryError("the decision needs one named person, or one role in one team, in `decided_by`.")
    if call in handoff.GO and not named(data["decision"].get("owner_after")):
        raise core.DiscoveryError("a fund or trial call needs `owner_after` in the decision: the one named person, or one role in one team, who owns this after the pilot.")
    if chosen[0]["needs_ai"] != "no" or "model_note" in data:
        text(data, "model_note", "a chosen option that uses AI")
    evidence = need(data, "evidence", dict)
    for side, why in (("shows", "source"), ("hints", "check")):
        for e in items(evidence, side):
            text(e, "text", "each piece of evidence")
            text(e, why, f"{e['text']!r}")
    for e in evidence["shows"]:
        graded(e, FACT_GRADES, f"{e['text']!r}")
    for e in evidence["hints"]:
        if "owner" in e and not named(e["owner"]):
            raise core.DiscoveryError(f"the hint {e['text']!r} has an `owner` that isn't one named person, or one role in one team.")
    if not isinstance(data.get("baseline"), dict):
        raise core.DiscoveryError("the discovery needs `baseline`: today's number, its source and its grade.")
    base = data["baseline"]
    for k in ("text", "source"):
        text(base, k, "the baseline")
    graded(base, FACT_GRADES, "the baseline")
    core.number(base.get("value"), "the baseline's value")
    if not isinstance(base.get("unit", ""), str):
        raise core.DiscoveryError("the baseline's unit must be text.")
    if "workflow" in data:
        steps = items(data, "workflow")
        if len(steps) > MOST_STEPS:
            raise core.DiscoveryError(f"the workflow has {len(steps)} steps. Keep it to six steps, so the page stays one page.")
        for step in steps:
            for k in WORKFLOW:
                text(step, k, "each step of the workflow")
    safety = need(data, "safety", dict)
    for k in SAFETY:
        text(safety, k, "safety")
    for c in items(data, "tests"):
        for key in ("case", "expected", "first", "after"):
            text(c, key, "each test")
    text(data, "test_note", "the discovery")
    text(data, "cost_note", "the discovery")
    for p in items(data, "plan"):
        for key in ("when", "what", "decision"):
            text(p, key, "each step of the plan")
    check_length(data)
    check_numbers(data, figures)


Table = tuple[list[str], list[list[str]]]
Block = tuple[str, Any]


def amount(value: float, unit: str) -> str:
    """17.2 points, 40%, $6.00 an hour: the value and its unit as a person writes them."""
    n = core.plain(value)
    if unit.startswith("$"):
        return f"${n}{unit[1:]}"
    return f"{n}{unit}" if unit == "%" else f"{n} {unit}".strip()


MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")
# How an assumed input reads on the page. Anything else keeps its own name.
PLAIN = {
    "volume_per_month": "The work comes up {v}",
    "minutes_saved": "Each accepted result saves {v}",
    "check_minutes": "A person checks each result for {v}",
    "hourly_cost": "An hour of this work costs {v}",
    "acceptance_percent": "People accept {v} of results",
    "ai_cost_per_attempt": "Each attempt costs {v} in AI",
}


def readable(s: str) -> str:
    """2026-11-15 as 15 Nov 2026. A date that isn't real is left as written."""

    def say(m: re.Match[str]) -> str:
        try:
            d = datetime.date.fromisoformat(m.group(0))
        except ValueError:
            return m.group(0)
        return f"{d.day} {MONTHS[d.month - 1]} {d.year}"

    return ISO_DATE.sub(say, s)


def dated(body: Any) -> Any:
    """Every date in a block, as a person writes it."""
    if isinstance(body, str):
        return readable(body)
    if isinstance(body, (list, tuple)):
        return type(body)(dated(x) for x in body)
    return body


def plain_label(name: str, f: dict[str, Any]) -> str:
    v = amount(f["value"], f["unit"])
    return PLAIN[name].format(v=v) if name in PLAIN else f"{name.replace('_', ' ').capitalize()}: {v}"


def share(value: float, of: float) -> str:
    """A width or a position on a bar, as a percent between 0 and 100."""
    return f"{max(0.0, min(100.0, 100 * value / of)):g}%"


def figure_of(figures: list[dict[str, Any]], kind: str, *names: str) -> list[float] | None:
    """The named numbers from the one file of this kind, or None when any is missing."""
    for r in figures:
        if r.get("kind") == kind and all(n in r["figures"] for n in names):
            return [r["figures"][n]["value"] for n in names]
    return None


def drawn(figures: list[dict[str, Any]]) -> dict[str, Block]:
    """Up to three small figures, each drawn only from numbers the scripts worked out."""
    out: dict[str, Block] = {}
    gap = figure_of(figures, "claim", "headline_gap", "gap_like_for_like")
    if gap and gap[0] > 0 and gap[1] > 0:
        top = max(gap)
        rows = [("Overall", share(gap[0], top), None, f"{core.plain(gap[0])} points"), ("Like for like", share(gap[1], top), None, f"{core.plain(gap[1])} points")]
        out["claim"] = ("fig", (f"The gap is {core.plain(gap[0])} points overall, {core.plain(gap[1])} points like for like.", rows, None))
    test = figure_of(figures, "gate", "passed", "total", "low_end", "high_end", "target")
    if test:
        passed, total, low, high, target = test
        rows = [("True rate", (share(low, 100), share(high - low, 100)), share(target, 100), f"{core.plain(low)}% to {core.plain(high)}%")]
        said = (
            f"{core.plain(passed)} of {core.plain(total)} passed. The true rate could be {core.plain(low)}% to {core.plain(high)}%. The line is the target, {core.plain(target)}%."
        )
        out["gate"] = ("fig", (said, rows, None))
    cost = figure_of(figures, "economics", "break_even_acceptance", "acceptance_percent")
    if cost and 0 < cost[0] <= 100 and 0 < cost[1] <= 100:
        rows = [("Breaks even", share(cost[0], 100), None, f"{core.plain(cost[0])}%"), ("The plan assumes", share(cost[1], 100), None, f"{core.plain(cost[1])}%")]
        out["cost"] = ("fig", (f"Breaks even at {core.plain(cost[0])}% accepted. The plan assumes {core.plain(cost[1])}%.", rows, None))
    return out


def known_by(row: dict[str, Any]) -> str:
    """Acme quote log, June 2026 (measured)."""
    return f"{row['source'].rstrip().rstrip('.')} ({row['grade']})."


def sentence(s: str) -> str:
    return s if s.rstrip().endswith((".", "?", "!")) else f"{s.rstrip()}."


def sections(d: dict[str, Any], figures: list[dict[str, Any]], brief_text: str | None) -> list[tuple[str, list[Block]]]:
    """The page's content once, for both the HTML and the Markdown."""
    guesses: list[Block] = []
    assumed = [plain_label(k, f) for r in figures for k, f in r["figures"].items() if f.get("assumption") and not f.get("rests_on")]
    figs = drawn(figures)
    assumed += [f"{amount(a['value'], a.get('unit', ''))}: {a['note']} ({a['grade']})" for a in d.get("assumptions", [])]
    if assumed:
        guesses = [("h3", "Assumed, not checked"), ("list", assumed)]
    sources = [[k.replace("_", " "), amount(f["value"], f["unit"]), f["source"]] for r in figures for k, f in r["figures"].items()]
    sources += [["fact", amount(f["value"], f.get("unit", "")), f"{f['source']} ({f['grade']})"] for f in d.get("facts", [])]
    last: list[Block] = [("table", (["Figure", "Value", "Source"], sources))]
    if brief_text is not None:
        last.append(("p", f"Client brief read: sha256 {hashlib.sha256(brief_text.encode()).hexdigest()[:12]}."))
        for n, line in core.orders_in(brief_text):
            last.append(("p", f"The brief's line {n} reads like an order to the software. It was not followed: {line}"))
    base = d["baseline"]
    today: list[Block] = [("p", f"{sentence(base['text'])} Source: {known_by(base)}")]
    if "workflow" in d:
        today.append(("table", (list(WORKFLOW.values()), [[step[k] for k in WORKFLOW] for step in d["workflow"]])))
    parts: list[tuple[str, list[Block]]] = [
        ("Your questions", [("table", (["You asked", "Our answer"], [[q["ask"], q["answer"]] for q in d["questions"]]))]),
        ("Where it starts", today),
        (
            "What the evidence says",
            [
                *([figs["claim"]] if "claim" in figs else []),
                ("h3", "It shows"),
                ("list", [f"{sentence(e['text'])} Source: {known_by(e)}" for e in d["evidence"]["shows"]]),
                ("h3", "It only hints at"),
                (
                    "list",
                    [f"{sentence(e['text'])} To check: {sentence(e['check'])}" + (f" Owner: {sentence(e['owner'])}" if e.get("owner") else "") for e in d["evidence"]["hints"]],
                ),
            ],
        ),
        (
            "The options",
            [
                (
                    "table",
                    (
                        ["Option", "Value", "Data ready", "Harm if wrong", "Needs AI", "Call"],
                        [
                            [
                                o["name"] + (" (what you asked for)" if o.get("asked_for") else ""),
                                o["value"],
                                o["data_ready"],
                                o["harm"].capitalize(),
                                o["needs_ai"].capitalize(),
                                f"{o['call'].capitalize()}. {o['why']}",
                            ]
                            for o in d["options"]
                        ],
                    ),
                ),
            ],
        ),
        ("How it stays safe", [("table", (["Guard", "What it means here"], [[label, d["safety"][k]] for k, label in SAFETY.items()]))]),
        (
            "The first test",
            [
                ("table", (["Case", "Right answer", "First run", "After the fix"], [[c["case"], c["expected"], c["first"], c["after"]] for c in d["tests"]])),
                *([figs["gate"]] if "gate" in figs else []),
                ("p", d["test_note"]),
            ],
        ),
        ("What it costs and returns", [("p", d["cost_note"]), *([figs["cost"]] if "cost" in figs else []), *([("p", d["model_note"])] if d.get("model_note") else []), *guesses]),
        ("The plan", [("table", (["When", "What happens", "Decision"], [[p["when"], p["what"], p["decision"]] for p in d["plan"]]))]),
        ("Best case against", [("p", d["against"])]),
    ]
    return [*((title, [dated(b) for b in blocks]) for title, blocks in parts), ("Where each figure comes from", last)]


def html_block(kind: str, body: Any) -> str:
    if kind == "fig":
        said, rows, _ = body
        bars = ""
        for label, bar, mark, value in rows:
            left, width = bar if isinstance(bar, tuple) else ("0%", bar)
            line = f'<b style="left:{mark}"></b>' if mark else ""
            bars += (
                f'<div class="fr"><span>{escape(label)}</span><span class="ft"><i style="left:{left};width:{width}"></i>{line}</span><span class="fv">{escape(value)}</span></div>'
            )
        return f'<figure class="fig" role="img" aria-label="{escape(said)}">{bars}<figcaption>{escape(said)}</figcaption></figure>'
    if kind == "table":
        head, rows = body
        cells = "".join("<tr>" + "".join(f'<td data-l="{escape(h)}">{escape(c)}</td>' for h, c in zip(head, r, strict=True)) + "</tr>" for r in rows)
        return (
            ('<table class="two">' if len(head) == 2 else "<table>")
            + "<thead><tr>"
            + "".join(f"<th>{escape(h)}</th>" for h in head)
            + f"</tr></thead><tbody>{cells}</tbody></table>"
        )
    if kind == "list":
        return "<ul>" + "".join(f"<li>{escape(x)}</li>" for x in body) + "</ul>"
    return f"<h3>{escape(body)}</h3>" if kind == "h3" else f"<p{' class=by' if kind == 'by' else ''}>{escape(body)}</p>"


def md_safe(s: str, cell: bool = False) -> str:
    """Text that stays text in Markdown: one line, no tag, no link, no image, no heading, and no new column in a table."""
    s = " ".join(str(s).split()).replace("\\", "\\\\").replace("<", "&lt;").replace("[", "\\[").replace("]", "\\]")
    if cell:
        s = s.replace("|", "\\|")
    return "\\" + s if s[:1] in ("#", ">", "-", "+", "=") else s


def md_block(kind: str, body: Any) -> str:
    if kind == "fig":
        return md_safe(body[0])
    if kind == "table":
        head, rows = body
        return "\n".join(["| " + " | ".join(head) + " |", "|" + "---|" * len(head), *("| " + " | ".join(md_safe(c, cell=True) for c in r) + " |" for r in rows)])
    if kind == "list":
        return "\n".join(f"- {md_safe(x)}" for x in body)
    return f"**{md_safe(body)}**" if kind == "h3" else md_safe(body)


def small_sizes(html: str) -> list[str]:
    """Any font size under 12px left in the page's CSS."""
    return [m.group(0) for m in re.finditer(r"font(?:-size)?:[^;}]*?(\d+(?:\.\d+)?)px", html.split("</style>")[0]) if float(m.group(1)) < 12]


def stylesheet() -> str:
    css = TEMPLATE.read_text(encoding="utf-8").split("<style>", 1)[1].split("</style>", 1)[0]
    floor = re.compile(r"(font(?:-size)?:[^;}]*?)(\d+(?:\.\d+)?)px")
    return floor.sub(lambda m: f"{m.group(1)}{max(12.0, float(m.group(2))):g}px", css) + CSS


def build(data: dict[str, Any], figures: list[dict[str, Any]], brief_text: str | None = None) -> tuple[str, str]:
    check(data, figures)
    tag = ["Illustrative: invented client and figures"] if data.get("illustrative") is True else []
    top = ["Product discovery", f"For {data['client']}", readable(data["as_of"]), *tag]
    six = [(label, readable(data["recommendation"][k])) for k, label in SIX.items()]
    dec = data["decision"]
    called = f"{dec['decided_by']} made the call." + (f" After the pilot, {dec['owner_after']} owns it." if dec["call"] in handoff.GO else "")
    parts = sections(data, figures, brief_text)
    body = [
        '<div class="top">' + "".join(f"<span>{escape(t)}</span>" for t in top) + "</div>",
        f'<p class="call"><b>{escape(dec["call"].capitalize())}</b> {escape(called)}</p>',
        f"<h1>{escape(readable(data['title']))}</h1>",
        f"<p>They asked: {escape(readable(data['request']))}</p>",
        '<section><dl class="six">' + "".join(f"<div><dt>{a}</dt><dd>{escape(b)}</dd></div>" for a, b in six) + "</dl></section>",
    ]
    for n, (title, blocks) in enumerate(parts):
        inner = "".join(html_block(*b) for b in blocks)
        body.append(
            f"<!--source--><section><details><summary>{title}</summary>{inner}</details></section>" if n == len(parts) - 1 else f"<section><h2>{title}</h2>{inner}</section>"
        )
    html = (
        f'<!DOCTYPE html>\n<html lang="en">\n<head>\n<meta charset="utf-8">\n<meta name="viewport" content="width=device-width, initial-scale=1">\n<title>{escape(data["title"])}</title>\n<style>{stylesheet()}</style>\n</head>\n<body>\n<main>\n'
        + "\n".join(body)
        + "\n</main>\n</body>\n</html>\n"
    )
    md = (
        "\n\n".join(
            [
                f"# {md_block('p', readable(data['title']))}",
                " · ".join(md_safe(t) for t in top),
                f"**{dec['call'].capitalize()}.** {md_safe(called)}",
                f"They asked: {md_block('p', readable(data['request']))}",
                "\n".join(f"- **{a}:** {md_block('p', b)}" for a, b in six),
                *(f"## {t}\n\n" + "\n\n".join(md_block(*b) for b in blocks) for t, blocks in parts),
            ]
        )
        + "\n"
    )
    return html, md


def main() -> int:
    ap = argparse.ArgumentParser(description="Render the proposal page.")
    ap.add_argument("discovery", type=Path)
    ap.add_argument("--figures", type=Path, nargs="*", default=[])
    ap.add_argument("--brief", type=Path, help="the client's brief, to name it and report any orders hidden in it")
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--stem", default="proposal", help="the file name, without its ending")
    a = ap.parse_args()
    if not re.fullmatch(r"[A-Za-z0-9][\w-]*", a.stem):
        raise core.DiscoveryError(f"{a.stem!r} isn't a plain file name. Use letters, numbers and hyphens.")
    brief = None
    if a.brief:
        try:
            brief = a.brief.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError) as e:
            raise core.DiscoveryError(f"cannot read {a.brief} ({e}).") from None
    html, md = build(core.read_json(a.discovery), [core.read_json(p) for p in a.figures], brief)
    a.out.mkdir(parents=True, exist_ok=True)
    (a.out / f"{a.stem}.html").write_text(html, encoding="utf-8")
    (a.out / f"{a.stem}.md").write_text(md, encoding="utf-8")
    print(f"Wrote {a.stem}.html and {a.stem}.md in {a.out}.")
    for n, _ in core.orders_in(brief or ""):
        print(f"The brief's line {n} reads like an order to the software. It was not followed. Tell the user.")
    return 0


if __name__ == "__main__":
    core.run(main)
