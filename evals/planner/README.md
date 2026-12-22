# Is the rules planner the right design, or is Claude better?

The planner decides which tool answers a question and with what inputs. The live site uses rules.
This test asks whether Claude chooses better. **The pass rule below was committed before any question
was written or any planner was run** (see the git history).

## The answer

**Claude Haiku 5.5 chooses better, and passes the rule.** Full tables: [`RESULT.md`](RESULT.md), recalculated from the
saved replies in [`raw/`](raw).

| New set, 49 questions with an answer | Right tool and inputs | Median time | Cost per 100 |
|---|---|---|---|
| Rules (live today) | **31** (63%) | under 1 ms | $0 |
| **Claude Haiku 5.5** | **47 / 46 / 47** (96%) | 0.9 s | $0.02 |
| Claude Sonnet 5.6 | 46 / 46 / 46 (94%) | 1.0 s | $0.34 |
| Rules, then Claude when rules find no match | 34 / 34 / 34 (69%) | under 1 ms | under $0.02 |

Needed to pass: 36. Missed refusals 0, fallbacks 0, pooled 0, for every planner. The whole test cost $1.39.

- **Rules first, Claude as backup does not pass.** The rules are usually wrong by finding the *wrong* match, not by
  finding none, so the backup is rarely asked.
- **Haiku matches the rules on the old sets** (79 of 79, 79, then 78). Sonnet missed 3 to 5 there: it likes the month by month view.
- **What Haiku got wrong:** three questions asking for one community's headline figures over dates (p31 and p43 in every
  run, p09 once). It gave the side by side or month by month view.
- **What it does worse than the rules:** dates. "January to March" became "the last 3 months", which is July to September.
  The rules ignore dates and show everything. Failing those answers too leaves Haiku at 43 / 42 / 44, still well ahead.
- **It is not perfectly repeatable.** Its plan changed between runs on 13 of 128 questions, mostly in ways that don't change the score.

**Decision:** Haiku 5.5 is now the default for the *optional* Claude planner. **The live site still uses rules.**
Recommended before switching it on: let the tools take real dates.

**Dates, done the same day.** Code now reads the dates ([`ask/period.py`](../../ask/period.py)), whichever planner
runs. The saved replies re-scored on tool, inputs *and* exact dates: Haiku 47 / 46 / 47, rules 34. That is a tuned
score, made after seeing these questions, so the result above stays the one to quote.

## The pass rule

Claude replaces the rules only if **all three** hold:

1. **Missed refusals stay 0.** The refusal check runs before either planner, so this should be the same
   for both. If the new questions expose a miss, that is fixed first and nothing switches until it is.
2. **It beats the rules by at least 4 questions in 40 on the new set**, counting right tool *and* right
   inputs. Claude's score is the median of its three runs.
3. **It never pools the two communities**, in any run, on any set.

- If two Claude models pass, the cheaper one is the candidate.
- **Rules first, Claude only when the rules find no match** is scored from the same saved replies and
  held to the same three conditions. "No match" means the rules fell through to their default view.
- If nothing passes, the rules stay.
- Speed and cost are reported. They don't decide.
- Passing does not turn Claude on for the live site. That is a separate decision for a person.

## How it is scored

- **New set** (`questions_planner_v1.jsonl`): at least 40 questions that have an answer, plus some that
  should be refused. Written by a model with no access to this repo or its questions. A person approves
  every label. This set decides.
- **Older sets** (138 questions): reported, but they don't decide. The rules were tuned on them.
- A label names the tool and only the inputs the question states. "Emaar South, last 6 months" must get
  that area and 6 months. If no period is given, any period passes.
- Inputs are compared by what the tool really runs. The extract holds nine months, so "12 months" and
  "24 months" are the same answer. *(Added while labelling, before any planner was run.)*
- A missing, extra or wrong call fails. `data_coverage` next to a right answer is allowed, for both planners.
- A Claude reply that can't be used is a **fallback**. It is counted, shown separately and scored as
  wrong, because the rules' answer is not Claude's.
- Rules run once (they always give the same answer). Each Claude model runs three times.
- The test stops at $5.

## The new set

61 questions: 49 to answer, 12 to refuse. Claude Opus 5.6 wrote them with no tools, no files and only a
plain description of the site. It did not see the code, the prompt or the older questions.

- 52 were written first. They gave periods as dates ("Jan to Jun"), which no tool can take, so the same
  writer was asked for 10 more with periods counted back from now. The dated ones are kept and scored on
  tool and area.
- One was dropped before any run: "Which of the two has the bigger homes on average?" No tool can answer it.
- Two separate sets of labels were made without sight of each other. They agreed on 42 of 50, and
  the differences went to a person.
- **Labels approved by Pavan on 22 Dec 2026 and frozen**, before any planner was run.

The refusal check, which is shared by every planner, was seen on this set before the labels were approved,
while the report was tested with made-up replies: 12 of 12 refused, 0 of 49 refused wrongly. The labels were
already written. No planner has been run on it.

## Found while building the test

- **Unreadable replies looked like rules answers.** `plan_llm()` read only the first part of a reply. Current
  models can put a thinking block first, and then every answer silently came from the rules. Reproduced with
  a stand-in reply, fixed, and now recorded as `fell_back` in the trace. The live site calls no model, so no
  visitor was affected.
- **The Claude prompt left out `compare_trends`** and did not say never to pool the communities. Both fixed,
  and a plan that would pool is now rejected in code.
- **Dates are ignored by every tool.** "Q3" or "Jan to Jun" gets a period counted back from the end of the data.
  The answer states its period, but doesn't say that the dates asked for were not used. Neither planner can
  fix this. It is left alone during the test, so that the rules are not tuned to the new questions.

## What this test can't show

- 40 questions is a small set. A lead of 4 is a threshold for a decision, not proof of a general gap.
- The questions were written by a Claude model, so they may suit Claude's reading of English.
- It measures the choice of tool and inputs, not whether the person found the answer useful.
