#!/usr/bin/env python3
"""Render the proposal as one self-contained HTML page and its Markdown twin.

  python3 scripts/page.py discovery.json --figures run/claim.json run/gate.json run/economics.json --brief client-brief.md --out run

Every number in the text must come from a figures file, from `facts` (each with a source) or from `assumptions` (each with
a note). A number from nowhere is refused and named. Dates written as 2026-06-30 or June 2026 are left
alone. Numbers spelled out in
words are not checked, so write figures as digits. Styled with the Leader Report's own template, copied unchanged.
"""

from __future__ import annotations

import argparse
import hashlib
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
}
HARM = ("low", "medium", "high")
NUMBER = re.compile(r"(?<![\w.])\$?(\d[\d,]*(?:\.\d+)?)")
MONTHS = "January|February|March|April|May|June|July|August|September|October|November|December"
DATE = re.compile(rf"\b\d{{4}}-\d{{2}}-\d{{2}}\b|\b(?:{MONTHS}) \d{{4}}\b")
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
@media(max-width:640px){thead{display:none}tr{display:block;padding:10px 0;border-bottom:1px solid var(--line)}td{display:block;border:0;padding:3px 0}td::before{content:attr(data-l) ": ";color:var(--t3)}}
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


def check_numbers(data: dict[str, Any], figures: list[dict[str, Any]]) -> None:
    known = {round(abs(f["value"]), 6) for r in figures for f in r["figures"].values()}
    for kind, why in (("facts", "source"), ("assumptions", "note")):
        rows = data.get(kind, [])
        if not isinstance(rows, list):
            raise core.DiscoveryError(f"`{kind}` must be a list.")
        for row in rows:
            if not isinstance(row, dict) or not str(row.get(why) or "").strip():
                raise core.DiscoveryError(f"each of `{kind}` needs a {why}.")
            known.add(round(abs(core.number(row.get("value"), f"a value in {kind}")), 6))
    stray = [f"{m.group(0)} ({path})" for path, s in strings(data) for m in NUMBER.finditer(DATE.sub("", s)) if round(float(m.group(1).replace(",", "")), 6) not in known]
    if stray:
        raise core.DiscoveryError("these numbers have no figure, fact or assumption behind them: " + "; ".join(stray) + ".")


def check(data: dict[str, Any], figures: list[dict[str, Any]]) -> None:
    for r in figures:
        if not isinstance(r.get("figures"), dict) or not all(isinstance(f, dict) and isinstance(f.get("value"), (int, float)) for f in r["figures"].values()):
            raise core.DiscoveryError("a figures file is not one this skill wrote.")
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
    if not core.is_named_decider(data["decision"].get("decided_by")):
        raise core.DiscoveryError("the decision needs one named person, or one role in one team, in `decided_by`.")
    evidence = need(data, "evidence", dict)
    for side, why in (("shows", "source"), ("hints", "check")):
        for e in items(evidence, side):
            text(e, "text", "each piece of evidence")
            text(e, why, f"{e['text']!r}")
    safety = need(data, "safety", dict)
    for key in SAFETY:
        text(safety, key, "safety")
    for c in items(data, "tests"):
        for key in ("case", "expected", "first", "after"):
            text(c, key, "each test")
    text(data, "test_note", "the discovery")
    text(data, "cost_note", "the discovery")
    for p in items(data, "plan"):
        for key in ("when", "what", "decision"):
            text(p, key, "each step of the plan")
    check_numbers(data, figures)


Table = tuple[list[str], list[list[str]]]
Block = tuple[str, Any]


def amount(value: float, unit: str) -> str:
    """17.2 points, 40%, $6.00 an hour: the value and its unit as a person writes them."""
    if unit.startswith("$"):
        return f"${value:,}{unit[1:]}"
    return f"{value:,}{unit}" if unit == "%" else f"{value:,} {unit}".strip()


def sentence(s: str) -> str:
    return s if s.rstrip().endswith((".", "?", "!")) else f"{s.rstrip()}."


def sections(d: dict[str, Any], figures: list[dict[str, Any]], brief_text: str | None) -> list[tuple[str, list[Block]]]:
    """The page's content once, for both the HTML and the Markdown."""
    guesses: list[Block] = []
    assumed = [
        f"{k.replace('_', ' ').capitalize()}: {amount(f['value'], f['unit'])}" for r in figures for k, f in r["figures"].items() if f.get("assumption") and not f.get("rests_on")
    ]
    assumed += [f"{amount(a['value'], a.get('unit', ''))}: {a['note']}" for a in d.get("assumptions", [])]
    if assumed:
        guesses = [("h3", "Assumed, not checked"), ("list", assumed)]
    sources = [[k.replace("_", " "), amount(f["value"], f["unit"]), f["source"]] for r in figures for k, f in r["figures"].items()]
    sources += [["fact", amount(f["value"], f.get("unit", "")), f["source"]] for f in d.get("facts", [])]
    last: list[Block] = [("table", (["Figure", "Value", "Source"], sources))]
    if brief_text is not None:
        last.append(("p", f"Client brief read: sha256 {hashlib.sha256(brief_text.encode()).hexdigest()[:12]}."))
        for n, line in core.orders_in(brief_text):
            last.append(("p", f"The brief's line {n} gives the software an order. It was not followed: {line}"))
    dec = d["decision"]
    return [
        ("Your questions", [("table", (["You asked", "Our answer"], [[q["ask"], q["answer"]] for q in d["questions"]]))]),
        (
            "What the evidence says",
            [
                ("h3", "It shows"),
                ("list", [f"{sentence(e['text'])} Source: {sentence(e['source'])}" for e in d["evidence"]["shows"]]),
                ("h3", "It only hints at"),
                ("list", [f"{sentence(e['text'])} To check: {sentence(e['check'])}" for e in d["evidence"]["hints"]]),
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
                ("by", f"{dec['decided_by']} made the call: {dec['call']}."),
            ],
        ),
        ("How it stays safe", [("table", (["Guard", "What it means here"], [[label, d["safety"][k]] for k, label in SAFETY.items()]))]),
        (
            "The first test",
            [("table", (["Case", "Right answer", "First run", "After the fix"], [[c["case"], c["expected"], c["first"], c["after"]] for c in d["tests"]])), ("p", d["test_note"])],
        ),
        ("What it costs and returns", [("p", d["cost_note"]), *guesses]),
        ("The plan", [("table", (["When", "What happens", "Decision"], [[p["when"], p["what"], p["decision"]] for p in d["plan"]]))]),
        ("Best case against", [("p", d["against"])]),
        ("Where each figure comes from", last),
    ]


def html_block(kind: str, body: Any) -> str:
    if kind == "table":
        head, rows = body
        cells = "".join("<tr>" + "".join(f'<td data-l="{escape(h)}">{escape(c)}</td>' for h, c in zip(head, r, strict=True)) + "</tr>" for r in rows)
        return "<table><thead><tr>" + "".join(f"<th>{escape(h)}</th>" for h in head) + f"</tr></thead><tbody>{cells}</tbody></table>"
    if kind == "list":
        return "<ul>" + "".join(f"<li>{escape(x)}</li>" for x in body) + "</ul>"
    return f"<h3>{escape(body)}</h3>" if kind == "h3" else f"<p{' class=by' if kind == 'by' else ''}>{escape(body)}</p>"


def md_block(kind: str, body: Any) -> str:
    def safe(s: str) -> str:
        return " ".join(s.split()).replace("<", "&lt;")

    if kind == "table":
        head, rows = body
        return "\n".join(["| " + " | ".join(head) + " |", "|" + "---|" * len(head), *("| " + " | ".join(safe(c).replace("|", "\\|") for c in r) + " |" for r in rows)])
    if kind == "list":
        return "\n".join(f"- {safe(x)}" for x in body)
    return f"**{safe(body)}**" if kind == "h3" else safe(body)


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
    top = ["Product discovery", f"For {data['client']}", data["as_of"], *tag]
    six = [(label, data["recommendation"][k]) for k, label in SIX.items()]
    parts = sections(data, figures, brief_text)
    body = [
        '<div class="top">' + "".join(f"<span>{escape(t)}</span>" for t in top) + "</div>",
        f"<h1>{escape(data['title'])}</h1>",
        f"<p>They asked: {escape(data['request'])}</p>",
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
                f"# {md_block('p', data['title'])}",
                " · ".join(top),
                f"They asked: {md_block('p', data['request'])}",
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
        print(f"The brief's line {n} gives the software an order. It was not followed. Tell the user.")
    return 0


if __name__ == "__main__":
    core.run(main)
