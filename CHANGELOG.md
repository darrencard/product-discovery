# Changelog

## 0.1.2, 2027-01-01

- The landing brief now carries What we know, a short section after the brief: who has the problem, today's number and how it is known, and each open question with the person who checks it.
- A fund or trial call needs `who` in the brief and an `owner` on each hint. "To confirm" is not an owner.
- The proposal page names each hint's owner.
- The brief's own ten lines are unchanged for Acme. The parser is the Leader Report's, v0.12.0.
- Plainer wording in the README and the skill's instructions.

## 0.1.1, 2027-01-01

- The landing brief must name the same decider as the decision. `handoff.py` refuses two different names, and says both.
- The proposal page leads with the call, who made it and who owns it after the pilot.
- Three small figures, drawn only from the scripts' numbers: the gap before and after like for like, the test's range against its target, and break-even against the plan. Each is left out when its numbers are.
- Dates print as a person writes them (15 Nov 2026). Assumed inputs print as plain sentences.
- On a phone, a two-column table drops its repeated column labels.
- The Acme landing brief is unchanged.

## 0.1.0, 2027-01-01

- First version. Seven discovery steps from a client brief to a call: fund, trial, wait or stop. Runs before step 00 of the Landing Loop.
- Live mode: one question for the room at each step, what to listen for, and what to assume if nobody answers.
- Five scripts: `claim_check.py`, `gate.py`, `economics.py`, `page.py` and `handoff.py`. The 95% range and check words are eval-kit's own code, the named-decider rule is decision-record's, and the brief parser and page template are the Leader Report's, each copied unchanged at a pinned commit.
- The Acme sample ends in the landing brief the rest of the loop's samples use, byte for byte.
- Reviewed before release by a second reader who planted 27 mistakes in the scripts. The tests caught 11.
- Every finding is fixed, and every one of those mistakes is now caught.
- A blank source is refused. A backwards claim is said first. "$40" no longer passes on a 40% figure.
- The Markdown page keeps text as text, and the tests run on a fresh clone.
- New question set: one primary and one backup for each step. It asks about the last real case, the data, and who owns it after the pilot. It is a guide, not a script.
- Every fact, every piece of evidence and the baseline carries a grade: measured, seen or heard. An assumption is heard or guessed. The page prints it.
- The page adds today's baseline, a short workflow table, a data line, the owner after the pilot, and which work goes to a small model.
- The client's own good and bad examples are the first two test cases.
- Six second opinions from public work, used at three points. Readings, not quotes.
- Short by default: the skill writes answer first with a word limit on every step, and the page refuses a field that runs on.
- A second reader planted 32 more mistakes in the new rules. The tests caught 15. Each miss now has a test.
- A placeholder such as "to confirm" is not an owner. The baseline's text must state its own number.
