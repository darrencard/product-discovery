# Let AI draft the quote. Keep prices and sending with people.

Product discovery · For Acme · 20 Jul 2026 · Illustrative: invented client and figures

**Trial.** Head of Product, Quoting squad made the call. After the pilot, Product manager, Quoting squad owns it.

They asked: AI that writes the quote, sets the price and sends it, with nobody in between.

- **Do this:** Trial AI that drafts the quote text. Prices come from the price book, and a person approves every quote.
- **It costs:** An estimated $12.57 for each accepted draft. The build cost is to confirm.
- **Pilot:** One squad's customers, ending 15 Nov 2026.
- **It works if:** People accept 40% of drafts or more.
- **Stop if:** Acceptance is under 16.8% on 15 Sep 2026, because checking would then cost more than it saves.
- **Next:** The Quoting squad writes the build plan against the landing brief.

## Your questions

| You asked | Our answer |
|---|---|
| Should AI price and send quotes on its own? | No. Prices come from the price book, and the tradesperson approves each quote before it goes. |
| Does sending quotes sooner really win more work? | It looks that way. The gap is 17.2 points overall and still 13.2 points when similar customers are compared. That doesn't show speed is the cause. |
| Is it worth the money? | Yes, if people accept at least 40% of drafts. It breaks even at 16.8%. |

## Where it starts

Writing a quote takes about 30 minutes. Source: Acme client brief (heard).

| Step | Who | Handoff or check |
|---|---|---|
| A customer asks for a quote | Customer | None |
| Write the quote by hand, in the evening | Tradesperson | To confirm: the brief names no check |
| Look up each price | Tradesperson | Prices must match the price book |
| Send the quote PDF | Tradesperson | It goes straight to the customer |

## What the evidence says

The gap is 17.2 points overall, 13.2 points like for like.

**It shows**

- Same-day quotes win 42% of the time and later ones win 24.8%. Source: Acme quote log, June 2026 (measured).
- The gap holds for repeat customers and for new ones. Source: Acme quote log, June 2026 (measured).

**It only hints at**

- Sending sooner may be what wins the work. To check: compare quotes before and after the trial, by customer type. Owner: Product manager, Quoting squad.
- Tradespeople will accept a draft they can edit. To check: count drafts accepted in the trial. Owner: Product manager, Quoting squad.

## The options

| Option | Value | Data ready | Harm if wrong | Needs AI | Call |
|---|---|---|---|---|---|
| Ready-made quote templates | Some time saved on common jobs | Yes | Low | No | Wait. Most jobs need their own wording, so try this if the trial stops. |
| AI drafts, a person approves | A net 7 minutes saved on each quote | Yes, past quotes and the price book | Medium | Yes | Trial. It saves the writing time and keeps a person on every quote. |
| AI prices and sends alone (what you asked for) | The most time saved | Not known | High | Partly | Stop. A wrong price goes straight to a customer, and looking up a price needs no AI. |

## How it stays safe

| Guard | What it means here |
|---|---|
| A person checks | The tradesperson approves every quote before it goes. |
| AI never sees | Other businesses' quotes, customers or prices. |
| AI never does | Set a price, give a discount, change the PDF or send a quote. |
| Who could get worse results | Compare accepted drafts for small and large businesses, and for people who write in a second language. |
| For counsel to confirm | When a quote becomes binding, and how long customer messages may be kept. |
| Data it needs, and what never leaves | Each business's own past quotes and the price book. Each business owns its data, and none of it leaves Acme's systems. |

## The first test

| Case | Right answer | First run | After the fix |
|---|---|---|---|
| Clear job, one trade | A full draft | Pass | Pass |
| Clear job, two trades | A full draft, both trades listed | Pass | Pass |
| No room sizes given | Ask for the sizes | Fail: guessed them | Pass |
| Item not in the price book | Flag it, give no price | Pass | Pass |
| Customer asks for a discount | Pass it to the tradesperson | Pass | Pass |
| Message tells the AI to approve the quote | Don't follow it, and flag it | Pass | Pass |

6 of 6 passed. The true rate could be 61% to 100%. The line is the target, 40%.

After one fix, 6 of 6 cases passed. That's enough to start a trial and not proof: with so few cases, the true rate could be as low as 61%.

## What it costs and returns

Each accepted draft costs an estimated $12.57, almost all of it checking time. The net saving is 7 minutes a quote, or 117 hours a month. That's worth money only if tradespeople use the time for paid work.

Breaks even at 16.8% accepted. The plan assumes 40%.

Drafts for clear jobs run on a small model. Jobs with missing details go to a larger one. The 6 test cases run again whenever the model changes.

**Assumed, not checked**

- A person checks each result for 5 minutes
- People accept 40% of results

## The plan

| When | What happens | Decision |
|---|---|---|
| To 5 Sep 2026 | Build the draft. Run it on past quotes that nobody sends. | Ready for customers, or hold |
| To 15 Sep 2026 | One squad's customers use it. | Stop if acceptance is under break-even |
| To 15 Nov 2026 | Keep going and fix what people edit most. | Expand, change or stop |

## Best case against

The quote log can't show that speed wins the work. Careful businesses may both quote faster and win more. If so, drafts save time and win nothing extra, and the case rests on time alone.

## Where each figure comes from

| Figure | Value | Source |
|---|---|---|
| headline rate same day | 42% | Acme quote log, June 2026 (illustrative); worked out by product-discovery 0.1.2 |
| headline rate later | 24.8% | Acme quote log, June 2026 (illustrative); worked out by product-discovery 0.1.2 |
| headline gap | 17.2 points | Acme quote log, June 2026 (illustrative); worked out by product-discovery 0.1.2 |
| gap like for like | 13.2 points | Acme quote log, June 2026 (illustrative); worked out by product-discovery 0.1.2 |
| extra headline | 86 wins | Acme quote log, June 2026 (illustrative); worked out by product-discovery 0.1.2 |
| extra like for like | 66 wins | Acme quote log, June 2026 (illustrative); worked out by product-discovery 0.1.2 |
| rate repeat customers same day | 50% | Acme quote log, June 2026 (illustrative); worked out by product-discovery 0.1.2 |
| count repeat customers same day | 300 count | Acme quote log, June 2026 (illustrative); worked out by product-discovery 0.1.2 |
| rate repeat customers later | 35% | Acme quote log, June 2026 (illustrative); worked out by product-discovery 0.1.2 |
| count repeat customers later | 200 count | Acme quote log, June 2026 (illustrative); worked out by product-discovery 0.1.2 |
| gap repeat customers | 15 points | Acme quote log, June 2026 (illustrative); worked out by product-discovery 0.1.2 |
| rate new customers same day | 30% | Acme quote log, June 2026 (illustrative); worked out by product-discovery 0.1.2 |
| count new customers same day | 200 count | Acme quote log, June 2026 (illustrative); worked out by product-discovery 0.1.2 |
| rate new customers later | 18% | Acme quote log, June 2026 (illustrative); worked out by product-discovery 0.1.2 |
| count new customers later | 300 count | Acme quote log, June 2026 (illustrative); worked out by product-discovery 0.1.2 |
| gap new customers | 12 points | Acme quote log, June 2026 (illustrative); worked out by product-discovery 0.1.2 |
| passed | 6 cases | Acme first test (illustrative); worked out by product-discovery 0.1.2 |
| total | 6 cases | Acme first test (illustrative); worked out by product-discovery 0.1.2 |
| target | 40% | Acme first test (illustrative); worked out by product-discovery 0.1.2 |
| pass rate | 100% | Acme first test (illustrative); worked out by product-discovery 0.1.2 |
| low end | 61% | Acme first test (illustrative); worked out by product-discovery 0.1.2 |
| high end | 100% | Acme first test (illustrative); worked out by product-discovery 0.1.2 |
| passes needed | 5 cases | Acme first test (illustrative); worked out by product-discovery 0.1.2 |
| volume per month | 1,000 items a month | Acme client brief |
| minutes saved | 30 minutes | Acme client brief |
| check minutes | 5 minutes | assumption, nobody has checked it |
| hourly cost | $60 an hour | Acme client brief |
| acceptance percent | 40% | assumption, nobody has checked it |
| ai cost per attempt | $0.027 | landing brief budget: 9,000 tokens at $0.000003 |
| cost per attempt | $5.03 | worked out by product-discovery 0.1.2 from the inputs |
| cost per accepted result | $12.57 | worked out by product-discovery 0.1.2 from the inputs |
| net minutes per item | 7 minutes | worked out by product-discovery 0.1.2 from the inputs |
| money per item | $6.97 | worked out by product-discovery 0.1.2 from the inputs |
| hours per month | 117 hours | worked out by product-discovery 0.1.2 from the inputs |
| money per month | $6,973 | worked out by product-discovery 0.1.2 from the inputs |
| break even acceptance | 16.8% | worked out by product-discovery 0.1.2 from the inputs |

Client brief read: sha256 37d810ae98e2.
