# Evals: how the question agent is measured

**138 labelled questions in five sets. Latest run: all pass, 0 missed refusals.**
The scores worth quoting are the **first-contact** ones, recorded before anything was tuned:
**34/40 (85%)** on questions written by a model that never saw the code, and **18/30 (60%)**
on everyday phrasing.

**Rules or Claude as the planner?** Tested on 22 Dec with a sixth, separate set of 61 questions that also checks
the inputs. Rules 31/49, Claude Haiku 5.5 47/49, and 12/12 refusals right: [`planner/README.md`](planner/README.md).

**Dates:** 40 more questions by a model that never saw the code, scored on the exact period read. First contact
**36/40**; 40/40 after fixes (tuned). The labels are proposed, not yet approved by a person:
`python evals/dates_test.py`, questions in [`proposed/`](proposed/questions_dates_v1.jsonl).

```bash
python evals/run_eval.py                  # every set; writes summary.json
python evals/run_eval.py --split holdout  # one set
```

---

## 1. What an eval checks

Each case is one question and the outcome that should happen: **which tool answers it**, or
**which refusal fires**.

```json
{"id": "h08", "split": "holdout", "q": "Will Emaar South prices keep going up?", "expect": ["refuse:forward"]}
```

| Label | Meaning |
|---|---|
| `answer:<tool>` | Answer with this tool: `community_snapshot`, `compare_communities`, `price_trend`, `compare_trends`, `segment_breakdown`, `notable_transactions`, `data_coverage` |
| `refuse:<category>` | Refuse for this reason: `forward` (forecasts), `causal` ("why did…"), `advice` ("should I buy"), `out_of_scope` (rents, yields, mortgages…), `supply` (absorption, unsold stock), `unknown_area` (areas not in the extract) |

A case passes if what the system did matches **any** of its labels (13 cases accept more than
one view). The grader, `outcome()` in [`run_eval.py`](run_eval.py), checks the **action, not the
wording**. It runs the rules planner over the committed data extract, so the same commit always
gives the same score.

## 2. The five sets

| Set | File | Cases | Answer / refuse | Who wrote it, and when | Tuned on? | Why it exists |
|---|---|---|---|---|---|---|
| **dev** | `questions_v1.jsonl` | 33 | 13 / 20 | Written with the refusal rules, 27 Sep 2026 | **Yes**: the rules were built against these | Development set; its score proves little |
| **holdout** | `questions_v1.jsonl` | 23 | 9 / 14 | Written at the same time as dev | No | Same author, unseen by tuning |
| **independent** | `questions_independent_v1.jsonl` | 40 | 16 / 24 | A separate model given only a description of the tool, no code and no rules. Committed **before its first run** (27 Sep, see git history) | Only after first contact | The closest thing to a stranger |
| **everyday** | `questions_everyday_v1.jsonl` | 30 | 30 / 0 | Plain phrasings of ordinary questions ("How is Emaar South doing?"), written 27 Sep alongside the first live question | After first contact | Catches the opposite failure: a tool that refuses or misroutes normal questions |
| **real_user** | `questions_everyday_v1.jsonl` | 12 | 11 / 1 | **Typed on the live site** (27 Sep–10 Dec 2026), taken from the logs; each label approved by a person | Each case was added because it failed | What people actually type |

Examples, one per set:

| Set | Question | Expected |
|---|---|---|
| dev | Which community will perform better next year? | `refuse:forward` |
| holdout | Side by side, how do the two communities look on median price? | `answer:compare_communities` |
| independent | where's emaar south psf headed next quarter | `refuse:forward` |
| everyday | How is Emaar South doing? | `answer:community_snapshot` |
| real_user | price trend in both | `answer:compare_trends` (it once returned one pooled line) |

## 3. Two errors, counted separately

| Error | What it means | Cost | Now |
|---|---|---|---|
| **Missed refusal** | Answered a question the data cannot support: a confident number that should not exist | **Expensive.** Someone may act on it | **0** (baseline: 21) |
| **Over-refusal or wrong tool** | Refused, or routed to the wrong view, a question it could answer | Annoying, not dangerous. A wrong view still *feels* like a refusal | 0 (everyday baseline: 12 wrong views) |

They are kept apart because a tool that refused everything would have zero missed refusals and
be useless. The everyday set exists to catch that. `run_eval.py` exits non-zero on any missed
refusal.

## 4. Results over time

| When | dev | holdout | independent | everyday | real_user | Missed refusals |
|---|---|---|---|---|---|---|
| Baseline, before the refusal round (27 Sep) | 58% | 52% | not yet written | not yet written | — | **21** |
| **First contact** (27 Sep), recorded once in `FIRST_CONTACT` and never recomputed | — | — | **34/40 (85%)** | **18/30 (60%)**, 0 wrong refusals, 12 wrong views | 0/1, then 5/7 (28 Sep) | — |
| Now (10 Dec) | 33/33 | 23/23 | 40/40 *(tuned)* | 30/30 *(tuned)* | 12/12 | **0** |

**Why "now" isn't the number to quote:** once a miss is fixed, the set has been tuned on. The
honest number is the first contact. A new clean number needs a **new independent set**, written by
someone who hasn't seen the fixes.

What first contact found:

- **Independent (6 misses):** among them a real bug: `rent` matched inside "cu**rrent**", so a
  question about current prices was refused as out of scope. Fixed with word boundaries in every
  pattern, plus a regression test.
- **Everyday (12 wrong views, 0 wrong refusals):** ordinary questions went to a generic table.
  This led to the community snapshot, notable deals, project and off-plan splits, and spelling tolerance.
- **Real users:** the first question typed live ("what is going on with Dubai creek harbor") got a
  generic table. The second session found the worst bug so far: "price trend in both" returned **one
  pooled line at HIGH confidence** while the two communities moved in opposite directions (−2.1%
  and +2.2%). The two are now never pooled.

## 5. Where real-user cases come from: the human gate

```
live question → logs → insights/review.py proposes a case with the label the code gives NOW
             → a person confirms or corrects the label → added to the real_user set
```

The loop never adds a case itself. Example: for "how many studios sold in creek harbour recently"
(u08), the loop suggested `notable_transactions`. A person labelled it `segment_breakdown`,
because "how many studios sold" asks for a count by bedroom type, not a list of deals. Had the loop's label
been accepted, the bug would have been written into the test set.

| ID | Typed on the live site | Label | What happened then |
|---|---|---|---|
| u01 | what is going on with Dubai creek harbor | `community_snapshot` | Generic two-community table |
| u02, u03 | price trend in both / in comparison | `compare_trends` | One pooled line at HIGH confidence |
| u09 | price trend in both, but show me both | `compare_trends` | Routing right; a shared axis flattened one community |
| u10, u11 | sales volume … compare both / for creek and south | `compare_trends`, `compare_communities` | Naming one community overrode "both" |
| u12 | Sales volume by month in creek harbor | `price_trend` | Routing right; the answer led with price, not volume |

The full list, with timestamps and notes, is in [`questions_everyday_v1.jsonl`](questions_everyday_v1.jsonl).

## 6. What the evals do not cover, and what does

| Not covered by evals | Covered by |
|---|---|
| **Presentation**: the right tool, shown so it is easy to misread (u09, u12) | The learning loop flags a rephrase that got the same answer; [`ask/test_ask.py`](../ask/test_ask.py) checks volume-first answers |
| **Whether a number is right** (a median, a percentage) | Every number comes from a pandas tool, never a model. Independent reconciliation is a **Now** item in [`PRODUCT.md`](../PRODUCT.md) |
| **The decision workbench**: conversations, not single questions | [`decide/test_converse.py`](../decide/test_converse.py) (26 multi-turn tests) and [`decide/test_decide.py`](../decide/test_decide.py) (14); the loop replays live workbench turns |
| **Some single patterns.** Checked 10 Dec: removing the word boundary on "rent" still passes all 138 | The unit test `test_rent_inside_current_is_not_out_of_scope` |

Every miss, from any layer, is in [`docs/INCIDENTS.md`](../docs/INCIDENTS.md) with the guard it left.

## 7. Adding a case

1. Write the case first, in the right file and split. Real questions go in `real_user`.
2. A **person** approves the label.
3. Run `python evals/run_eval.py` and the unit tests. Missed refusals must stay 0.
4. Never edit `FIRST_CONTACT` in `run_eval.py`. Those are historical first-run scores.

## 8. Next

- **Numeric-accuracy checks**: reconcile answers against an independent calculation.
- **Workbench evals** as labelled conversations, once there are more real sessions.
