# Changelog

## 0.1.0, 2027-01-01

- First version. Seven discovery steps from a client brief to a call: fund, trial, wait or stop. Runs before step 00 of the Landing Loop.
- Live mode: one question for the room at each step, what to listen for, and what to assume if nobody answers.
- Five scripts: `claim_check.py`, `gate.py`, `economics.py`, `page.py` and `handoff.py`. The 95% range and check words are eval-kit's own code, the named-decider rule is decision-record's, and the brief parser and page template are the Leader Report's, each copied unchanged at a pinned commit.
- The Acme sample ends in the landing brief the rest of the loop's samples use, byte for byte.
- Reviewed before release by a second reader who planted 27 mistakes in the scripts. The tests caught 11. Every finding is fixed and every planted mistake is now caught: a blank source is refused, a backwards claim is said first, "$40" no longer passes on a 40% figure, the Markdown page keeps text as text, and the tests run on a fresh clone.
