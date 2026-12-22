---
name: dubai-property-questions
description: Answer or refuse plain-English questions about Dubai property sales in Emaar South and Dubai Creek Harbour, using this repo's tools and evidence rules. Use when someone asks about prices, volumes, trends, segments or deals in those two communities, or when changing the refusal rules, tools or evals in ask/.
---

# Dubai property questions

This skill explains how to answer questions with this repo, and how to change it without breaking its one promise: **never give a confident number the data cannot support.**

## The rule everything follows

**Words can be generated. Numbers cannot.**

- Every number comes from a pandas tool in `ask/tools.py`. Never calculate, estimate, round differently or fill in a number yourself, even if it looks obvious.
- The planner (rules by default, Claude if `ANTHROPIC_API_KEY` is set) only chooses **which** tool runs. It cannot produce a number and it cannot override a refusal.
- Refusals are checked **before** planning, in `ask/evidence.py`. If a question is refused, say so first, then show what the data can show, labelled as not answering the question.

## Answering a question

Run the question through the agent. Don't query the CSV yourself.

```bash
python ask.py "compare the two communities over the last 12 months"
```

Pass on the answer as it comes back: the numbers, the **Basis** line (rows, window, source), the **Confidence** grade and every caveat (`!`) and refusal (`x`). Dropping a caveat changes the meaning of the answer.

What the data covers: real Dubai Land Department sales, Emaar South and Dubai Creek Harbour only, from 1 Jan 2026. For the exact window, ask `"what data do you have"`, which runs `data_coverage`.

### The seven tools

| Tool | Use for |
|---|---|
| `community_snapshot(area)` | "What's going on with X?" for one community |
| `compare_communities(months)` | The two communities side by side: deals, price per sqft, off-plan share |
| `price_trend(area, months)` | Monthly price and volume for one community |
| `compare_trends(months)` | Monthly trend for both communities, side by side |
| `segment_breakdown(area, by, months, sort)` | Split by `property_type`, `rooms`, `reg_type` (off-plan vs ready) or `project_en` |
| `notable_transactions(area, kind)` | The latest (`recent`) or `largest` individual deals |
| `data_coverage()` | What is and isn't in the data |

`area` is `"EMAAR SOUTH"` or `"DUBAI CREEK HARBOUR"`.

**Dates:** say them in the question ("April to June", "Q3", "since May", "last 6 months"). `ask/period.py` reads them and the answer shows the period. The data covers 2 Jan – 26 Sep 2026; "last 6 months" counts back from its end, not from today.

**Never pool the two communities into one number.** A pooled median is mostly whichever community sells more, and it can move on product mix alone. When no community is named, show each one separately (`compare_trends`, or one `segment_breakdown` per community).

## What it refuses, and why

| Question type | Example | Why it is refused |
|---|---|---|
| Forward-looking | "Will prices keep rising?" | Transaction history holds no forward data |
| Causal | "Why did prices fall?" | Sales show association, not cause |
| Advice | "Should I buy in Emaar South?" | A judgement the data cannot make |
| Out of scope | Rents, yields, mortgages, service charges | Not in sales records |
| Supply | Absorption, unsold stock, handovers | Sales records only show demand |
| Other areas | Marina, JVC, Downtown… | Answering with these two would answer a different question |
| Thin sample | Smallest group under 30 sales | No answer at all, not a low-confidence one |

It **downgrades** confidence rather than refusing when: off-plan share differs by 15+ points (not like-for-like), the data is more than 180 days old, or there's no prior period (year-on-year is reported as not computed, never estimated).

Every threshold is a named constant at the top of `ask/evidence.py`. Change it there, not in the prompt.

## Changing the system

Any change to refusals, routing or tools follows the same loop.

1. **Add the case first.** Add a line for the question to `evals/questions_v1.jsonl` with the behaviour you expect:
   ```json
   {"id": "d34", "split": "dev", "q": "Your question here", "expect": ["refuse:advice"]}
   ```
   Labels are `answer:<tool_name>` or `refuse:<category>`, where the category is `forward`, `causal`, `advice`, `out_of_scope`, `supply` or `unknown_area`.
2. **Make the change.** Refusal patterns go in `ask/evidence.py` and routing goes in `plan_rules` in `ask/agent.py`. Use word boundaries (`\b`) in every pattern: `rent` once matched inside "current".
3. **Run the evals and tests:**
   ```bash
   python evals/run_eval.py     # must report: missed refusals 0
   python ask/test_ask.py       # 21 unit tests
   python ask/test_period.py    # 14 unit tests: dates
   python decide/test_decide.py # 15 engine tests (if you touched decide/)
   python decide/test_converse.py  # 26 conversation tests: budgets, named projects, exit questions, shared objectives
   python insights/test_loop.py    # 27 tests: traces, sessions, votes, conversations keep their frame
   ```
   A **missed refusal** (answering what should have been refused) is the expensive error and must stay at 0. An over-refusal or wrong tool is annoying, not dangerous, but still has to be fixed before merging.

### Rules for the eval sets

- **Holdout** and **independent** questions are never used to tune rules. If you change code because one of them failed, that set's score is tuned from then on, so say so.
- Don't edit `FIRST_CONTACT` in `evals/run_eval.py`. It records honest first-run scores and is quoted publicly.
- `python insights/review.py` suggests labels for real questions. A person approves every label before it enters an eval set, because the loop once proposed its own bug as the correct answer.
