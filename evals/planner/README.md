# Is the rules planner the right design, or is Claude better?

The planner decides which tool answers a question and with what inputs. The live site uses rules.
This test asks whether Claude chooses better. **The pass rule below was committed before any question
was written or any planner was run** (see the git history).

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
- A missing, extra or wrong call fails. `data_coverage` next to a right answer is allowed, for both planners.
- A Claude reply that can't be used is a **fallback**. It is counted, shown separately and scored as
  wrong, because the rules' answer is not Claude's.
- Rules run once (they always give the same answer). Each Claude model runs three times.
- The test stops at $5.

## What this test can't show

- 40 questions is a small set. A lead of 4 is a threshold for a decision, not proof of a general gap.
- The questions were written by a Claude model, so they may suit Claude's reading of English.
- It measures the choice of tool and inputs, not whether the person found the answer useful.
