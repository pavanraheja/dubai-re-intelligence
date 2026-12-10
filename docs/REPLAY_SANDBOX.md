# The evals as a replay sandbox

The pieces described in the README (`evals/`, `ask/evidence.py`, `insights/`)
form one loop: past questions are replayed against fixed data, graded
automatically, and every new miss becomes a permanent case. This page shows
that loop in one place.

```
 labelled past questions ──► current code ──► frozen registry extract
 (138, five sets)             (ask/)            (versioned CSV)
          ▲                                          │
          │                                          ▼
 a person approves         grader: did it answer with the right view,
 every new case            or refuse for the right reason? (evals/run_eval.py)
          ▲                                          │
          │                                          ▼
 insights/review.py ◄── live questions     score, with two error types
 proposes new cases      (rephrase chains)  counted separately
```

## Try it (three commands, no key, about a minute)

```bash
python evals/run_eval.py        # replay all 138 labelled questions on the fixed extract, graded
python decide/test_converse.py  # replay the workbench conversations that broke, including "2 mil"
python ask.py "Will Creek Harbour prices keep rising?"   # watch a refusal fire, with the reason
```

To break it on purpose: in `ask/evidence.py`, change `rf"\b{w}"` to `rf"{w}"` (the word boundary
that stops "rent" firing inside "current"), then run `python evals/run_eval.py` and
`python ask/test_ask.py`. Checked on 10 Dec: the evals still pass 138/138, but the unit test
`test_rent_inside_current_is_not_out_of_scope` fails. Neither layer covers everything on its own,
which is why there are both. Undo the change afterwards.

How each set was written, and the scores over time: [`evals/README.md`](../evals/README.md).

## The parts

| Part | Here | Why it matters |
|---|---|---|
| Past cases | 138 labelled questions: dev 33, holdout 23, independent 40, everyday 30, real users 12 | Each one is a question with the outcome that should happen |
| Fixed environment | The extract is a versioned CSV, not a live database | The same question gives the same answer at the same commit, so a score change means the code changed |
| Grader | `outcome()` in `evals/run_eval.py` compares what the tool did with the label | Grades the action (which tool ran, or which refusal fired), not the wording |
| Held-out cases | The holdout split was never tuned on; the independent set was written by a separate model that never saw the code, and its first-contact score is recorded once and never recomputed | The only scores worth quoting: 34/40 independent, 18/30 everyday |
| Feedback loop | `insights/review.py` replays live questions, flags rephrase chains, proposes eval candidates; also replays decision-workbench conversations and flags a budget that did not take effect | Real use finds what offline tests miss: the pooled-trend bug was caught this way |

## The workbench has its own replay

The decision workbench is a conversation, so its cases are conversations, not single questions:

| Part | Here |
|---|---|
| Replayed cases | `decide/test_converse.py`: multi-turn cases carrying state the way the page does, for example a 4–5M frame followed by "2 mil" |
| Hard checks | Every number in a reply must appear in the engine's brief; the tool never picks; a number it cannot read is said, not dropped |
| Live replay | `insights/review.py` section 6 replays every logged workbench turn on the current code and flags a budget that did not take effect. On 10 Dec: 4 of 23 turns then, 0 now ([diagram](loop_caught_it.svg)) |

Every miss these found is in the [incident log](INCIDENTS.md), with the guard it left behind.

## Not every mistake costs the same

- **Missed refusal:** a confident number the data cannot support. This is the
  expensive error. Baseline: 21. Now: 0.
- **Over-refusal or wrong view:** a question it could answer, refused or routed
  to the wrong table. Annoying, not dangerous. Fixed with routing rules
  (everyday set 18/30 → 30/30).

They are reported separately because a tool that refused everything would
score zero missed refusals and be useless. The everyday set is there to catch
that.

## How a miss gets fixed

Each miss is fixed in one of four ways, and leaves a test behind:

| Fix | Example in this repo |
|---|---|
| Cross-check the source | Every number comes from a pandas tool over the registry extract |
| Rewrite the rule | Routing for everyday phrasing; never pooling the two communities |
| Hard check in code | `decide/test_converse.py` fails if a reply contains a number the engine didn't produce |
| Refuse or hand back | Forward-looking, causal, advice, supply and other-area questions are refused with the reason |

## Why there is no training

The shape (cases, a grader, a score, a loop) is the same as the environments
AI labs use for reinforcement learning. Here it is used only to **test** and
fix. Training a model against it would not pay: volume is low, the default
planner is rules at $0 per question, and the model never produces a number
anyway. A loop that changed its own rules from public input could also be
steered by anyone typing into the box, which is why a person approves every
change.

## Next, not built

**As-of replay:** freeze the data at a past date, ask the question, and grade
against what happened afterwards, with no later data visible. It needs a
longer history than the current January–September 2026 extract.

The same pattern applied to agents that act on money is in
[alphagrid-orchestrator's replay sandbox](https://github.com/pavanraheja/alphagrid-orchestrator/blob/main/docs/REPLAY_SANDBOX.md).
