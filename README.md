# Find out if it's worth building, before you build it

A free Claude skill. It takes a client's request through seven steps to one clear call: fund, trial, wait or stop.

**What it does:** checks the client's main claim, compares options (one without AI), tests the idea on a few real cases and works out the cost. In a live session, it gives you the next question to ask the room.

**What you get:** a one-page proposal. If the answer is go, you also get a landing brief (a one-page plan for the build). The page shows:

- today's number
- how each fact is known: measured, seen or heard
- where a person checks the work
- who owns it after the pilot

**Why it matters:** most requests arrive as a solution. Building it well doesn't help if it was the wrong thing to build.

**Where it sits:** before step 00 of the [Landing Loop](https://github.com/darrencard/landing-loop). The loop starts with a landing brief. This skill decides whether there should be one, and writes it if so.

**How it works:** you make every call. Claude stops after each step and waits. A script does all the maths. A number with no source, and not marked as an assumption, is refused.

**How it writes:** answer first, one idea to a line, and a word limit on every step and every line on the page. You don't have to ask.

## Try it in one minute

Acme is invented: invoicing software for trades businesses. Every figure is illustrative.

Acme asks for AI that writes, prices and sends quotes alone. Discovery finds that same-day quotes do win more, even when like is compared with like. It turns down the version they asked for. It trials drafts that a person approves instead.

See [the proposal](examples/acme/product-discovery.md), [its HTML page](examples/acme/product-discovery.html) and [the landing brief](examples/acme/briefs/quote-drafting.md).

## What's in it

| Part | What it does for you |
|---|---|
| Claim check | Says whether a headline gap holds, shrinks or reverses inside each group. Says first when the claim is backwards |
| Small-test reader | Reads a small test honestly: 6 of 6 could be a true rate of 61% |
| Cost check | Cost per accepted result, with checking time in it, the break-even point, and the input that matters most |
| Proposal page | The one-page proposal. Refuses a number with nothing behind it |
| Brief writer | The landing brief. Refuses a missing part, or a decider nobody can name |
| [questions.md](skills/product-discovery/references/questions.md) | One question and one backup for each step, what to listen for, and what to assume if nobody answers |
| [viewpoints.md](skills/product-discovery/references/viewpoints.md) | Six second opinions from public work, used at three points. Readings, not quotes |

## Limits

- It checks that a number has a source. It can't tell if the source is right.
- A grade is what you told it. It can't check that "measured" was measured.
- One session with a client is second-hand evidence. AI-made users are never evidence.
- It matches a number by its value and its $ or % sign, not by what it counts. "6 weeks" passes when any figure is 6.
- Numbers written as words aren't checked.
- It compares groups. It doesn't show cause.
- Its scan for hidden orders in a brief catches the obvious ones only. It can flag an ordinary line.
- It can read a call transcript when you ask. It doesn't listen in real time. Get everyone's agreement before you record.
- Not yet run with a real client.

## For engineers

**Install.** In Claude Code:

```text
/plugin marketplace add darrencard/landing-loop
/plugin install product-discovery@landing-loop
```

Then say: "Run discovery on this brief with me, live." Standalone: clone this repository and copy `skills/product-discovery` into `~/.claude/skills/product-discovery`.

**Run the sample.** Needs Python 3.11 or later:

```bash
python3 examples/acme/sample.py
```

The landing brief it writes is the one every other Landing Loop sample follows, byte for byte. After it comes What we know: who has the problem, today's evidence, and each open question with its owner.

**The scripts.**

| Script | Job |
|---|---|
| `claim_check.py` | Like-for-like check of a headline gap |
| `gate.py` | 95% range for a small test |
| `economics.py` | Cost per accepted result, break-even, most sensitive input |
| `page.py` | Builds the one-page proposal. Refuses a number with no source, and "$40" when the only 40 is a percentage |
| `handoff.py` | Writes the landing brief and checks it with the loop's own parser. Refuses a decider who differs from the page's |

**Tests.** Run `python3 -m unittest discover -s evals`. They need Python 3.11 or later and nothing else.

Version 0.1.2. Python 3.11 or later, standard library only, no network calls. MIT licence. Made by [Dacard](https://www.dacard.ai).

Claude and Claude Code are trademarks of Anthropic, PBC. These skills are independent and not affiliated with or endorsed by Anthropic.
