# How Dubai RE Intelligence works

The one page to read first. Every section answers a question people ask, and links to the
detail. Live: <https://dubai-re-intelligence-seven.vercel.app>

![System map: three interfaces, the agents behind them, the code that computes every number, the data, and the learning loop with its human gate](system_map.svg)

**Contents:**
1. [In one minute](#1-in-one-minute)
2. [The investor problem and the five objectives](#2-the-investor-problem-and-the-five-objectives)
3. [The interfaces: what each does and why it exists](#3-the-interfaces-what-each-does-and-why-it-exists)
4. [What happens when you use it](#4-what-happens-when-you-use-it)
5. [The agents and how they interact](#5-the-agents-and-how-they-interact)
6. [Skills](#6-skills)
7. [The data](#7-the-data)
8. [How quality is kept](#8-how-quality-is-kept)
9. [What went wrong along the way](#9-what-went-wrong-along-the-way)
10. [Systematic answers (FAQ)](#10-systematic-answers-faq)
11. [Where everything is](#11-where-everything-is)

---

## 1. In one minute

- **What it is.** Two tools on real Dubai Land Department (DLD) sales data, Jan–Sep 2026:
  - a **question tool** for two communities (Emaar South, Dubai Creek Harbour);
  - a **decision workbench** for choosing among Dubai South projects.
- **The rule that makes it trustworthy.** Words can be generated; **numbers cannot**. Every number
  is computed by Python code (pandas) on the registry data. A model, where one is used at all,
  may only pick which code runs or phrase the result, and any number it writes is checked.
- **What it refuses.** Forecasts, "why did prices…", "should I buy", rents and yields, supply, and
  areas outside the data. Each refusal says why and offers a question it *can* answer.
- **What it never does.** Pick for you. The workbench ranks projects under the objective *you*
  choose, shows how settled that ranking is, and lists what to verify. You decide, and write down why.
- **On the live site, no model is called.** The rules planner and the template writer are the
  defaults, so it runs at $0 per question and gives the same answer every time.

## 2. The investor problem and the five objectives

**The decision:** "I have AED X to put into Dubai South. Which projects, and why?"

**What the data can say:** who is buying, at what price per sqft, how steadily, and whether prices
moved. **What it can't:** rental yield, handover dates, the developer's delivery record, payment
plans, unsold stock. Those go on every project's verify list.

**One hard fact shapes everything:** 94% of 2026 Dubai South sales are first sales from developers;
resales are 0.7%. So "how easily can I sell?" can mostly not be measured yet. The workbench says so,
uses resale evidence wherever it exists, and treats demand as a **labelled proxy**.

An investor starts from an objective, so the workbench does too. Each objective is a named set of
weights over seven measured factors. **Every objective includes resale evidence**, because where
resales or ready-unit sales exist in your budget they are the only direct sign that units change hands.

| Objective | Pick it when | Weights | Watch |
|---|---|---|---|
| **Steady demand** (default) | You want buyers active in your budget now and all year | demand 30 · persistence 25 · depth 15 · resale 15 · consistency 15 | Demand today is not a resale market |
| **Sell within a few years** | You expect to sell before or soon after handover | resale 30 · demand 25 · persistence 15 · depth 15 · consistency 15 | Few projects have resale evidence; check handover dates |
| **Capital growth** | You want the price to rise | momentum 45 · demand 20 · persistence 15 · consistency 10 · resale 10 | Nine months of prices barely support a growth view |
| **Entry value** | You want a lower price per sqft than the area | value 40 · consistency 20 · demand 15 · persistence 15 · resale 10 | Cheap can mean worse location or spec |
| **Lower risk** | You want no surprises: steady demand, consistent prices, a deep market | persistence 30 · consistency 30 · depth 20 · resale 20 | Sales data can't show delivery risk |

Say it in words ("I need to sell in 3 years") or click it in the evidence view: **both use the same
definition** (`PRESETS` in [`decide/engine.py`](../decide/engine.py)). The weights are judgment
calls, written down so they can be argued with. Exact factor definitions and a worked example:
[`SCORING.md`](SCORING.md).

## 3. The interfaces: what each does and why it exists

| Interface | URL | Who it's for | What it does | Why it exists |
|---|---|---|---|---|
| **Ask** | [`/`](https://dubai-re-intelligence-seven.vercel.app) | Anyone with a question about Emaar South or Dubai Creek Harbour | Answers in plain English with charts, the basis (rows, dates, source) and a confidence grade, or refuses and says why | Prove that a data tool can say "I don't know" in the right places |
| **Decision workbench** | [`/decide`](https://dubai-re-intelligence-seven.vercel.app/decide) | An investor or committee deciding where in Dubai South to put a budget | You say your budget, stage, Expo stance and objective in words. It frames the decision, ranks projects, says how settled the ranking is, explains named projects, answers "can I sell in N years" from resale evidence first, and drafts a memo | A decision-maker states a budget and priorities in words and wants the answer first, not a control panel |
| **Evidence view** | [`/decide/evidence`](https://dubai-re-intelligence-seven.vercel.app/decide/evidence) | The analyst, or the investor who wants to check the working | The full table behind the brief: objective buttons, weight sliders, every project's numbers, price range and in-budget share, the stress test, excluded projects and why, and the memo | Every number in the brief must be checkable, and stakeholders must be able to change the formula |
| **API** | `/api/ask`, `/api/converse`, `/api/decide`, `/api/decide/meta`, `/api/meta` | The pages above; anyone scripting | JSON versions of the same answers | One engine, three views: nothing is computed in the browser |
| Dashboard (legacy) | `dashboard/app.py`, local only | Historical | Charts for the two communities | The first prototype; kept, not developed, and not under test |

**How the three pages connect:** the brief links to the evidence view on the same frame, the
evidence view links back, and both link to Ask.

## 4. What happens when you use it

**Ask a question** (`/` → `/api/ask`):

1. **Normalise:** common misspellings fixed ("harbor" → "harbour").
2. **Refusal gate** ([`ask/evidence.py`](../ask/evidence.py)): forward, causal, advice, out of
   scope, supply, unknown area. This runs **before** any planning, and nothing can override it.
3. **Plan:** pick one of seven tools ([`ask/agent.py`](../ask/agent.py), rules by default).
4. **Read the dates** ([`ask/period.py`](../ask/period.py)): "April to June", "Q3", "since May", "last 6 months".
   Code reads them, whichever planner ran, and the answer shows the period. Dates the data doesn't cover get
   no answer, and dates it can't read are said, never ignored.
5. **Compute** ([`ask/tools.py`](../ask/tools.py)): pandas on the extract. Every result carries its
   basis, caveats and a confidence grade (thin samples, unlike comparisons and stale data lower it).
6. **Show:** sales counts lead for volume questions and price for price questions. A partial last
   month is flagged.
7. **Trace:** log one line with each step's inputs, result and time (nothing identifying), and ask
   "Did this answer your question?". See [the trace of one question](TRACING.md).

**Decide in the workbench** (`/decide` → `/api/converse`):

1. **Read** ([`decide/converse.py`](../decide/converse.py)): budget ("2 mil", "4–5M", "under 2M"),
   stage, Expo, objective, a horizon ("3 years"), and any project or developer named. It **says
   how it read** the budget, and says so when it couldn't read one.
2. **Refuse** forecasts and causal questions, using the same gate as Ask.
3. **Rank** ([`decide/engine.py`](../decide/engine.py)) under the objective's weights:
   1. eligibility (30+ sales, 25%+ of them in budget);
   2. seven factors (liquidity counted on in-budget sales);
   3. percentile ranks, weighted;
   4. a stress test under 2,000 weightings;
   5. single-weight flips.
4. **Brief:** a JSON of facts covering the frame, objective, leader, how settled, why it leads,
   trade-offs, named projects, exit evidence and the verify list.
5. **Write:** a template turns the brief into words. Optionally Claude writes it instead, but any
   number not in the brief means the text is discarded and the template is used.
6. **You decide:** choice, why, and what would change your mind, written as a memo.

**Check the working** (`/decide/evidence` → `/api/decide`): the same engine with your sliders.
Every change re-runs the engine on the server; the page only displays the result.

## 5. The agents and how they interact

An "agent" here is a component with one job and a clear boundary on what it may decide. Most are
plain code. **Models may choose or phrase; they never produce a number and never override a refusal.**

| Agent | Job | Decides | May a model do it? | Code |
|---|---|---|---|---|
| **Refusal gate** | Stop questions the data can't support | Refuse or pass | **No**: rules only, always first | `ask/evidence.py` |
| **Planner** | Choose which tool answers | Tool and arguments | Optional (Claude, constrained to known tools; falls back to rules). **Off on the live site** | `plan_rules` / `plan_llm` in `ask/agent.py` |
| **Date reader** | Read the period a question asks for | The dates shown | **No** | `ask/period.py` |
| **Tools** | Compute every figure | The numbers | **No** | `ask/tools.py` |
| **Conversation layer** | Turn words into a decision frame; explain names; answer exit first | The frame | No: rules | `decide/converse.py` |
| **Decision engine** | Rank, stress-test, list gaps | Ranking and confidence | **No** | `decide/engine.py` |
| **Writer** | Phrase the brief | Wording only | Optional (Claude); numbers checked against the brief. **Template on the live site** | `template_reply` / `llm_reply` |
| **Learning loop** | Read real use; flag misses; propose eval cases | Proposals only | No | `insights/review.py` |
| **Eval grader** | Score routing and refusals on 138 labelled questions | Pass/fail | No | `evals/run_eval.py` |
| **Data pipeline** | Pull and clean registry sales | The extract | No | `pipeline/` |

**How they interact:**

```
 question ─► refusal gate ─► planner ─► tools ─► answer + basis ─┐
                 (first)     (names a     (pandas)                │
                              tool only)                          ├─► logs ─► learning loop ─► proposed
 decision ─► conversation ─► engine ─► brief (JSON) ─► writer ────┘                             eval cases
   words      layer          (rank,      every number   (template;                                  │
                             stress,     lives here      checked)                                   ▼
                             gaps)                                                         a person approves
                                                                                                  │
 data pipeline ─► versioned CSV ─► tools and engine                    eval grader + tests ◄──────┘
                                                                       must pass before deploy
```

Two gates hold it together. The **refusal gate** runs before any planning. The **human gate**
runs before any change to the eval set: the loop proposes, and a person approves every label.

Agent-by-agent detail: [`agents/README.md`](../agents/README.md).

## 6. Skills

Skills are written procedures that any AI coding agent (or person) follows when working in the
repo. [`AGENTS.md`](../AGENTS.md) is where an agent starts.

| Skill | Use it when | What it enforces |
|---|---|---|
| [`dubai-property-questions`](../skills/dubai-property-questions/SKILL.md) | Answering a question with the repo, or changing it | Numbers only through code; evals first; missed refusals stay 0; never pool the two communities |
| [`review-learning-loop`](../skills/review-learning-loop/SKILL.md) | "What did people ask?", "why did that miss?", before changing a refusal rule | Read rephrase chains and the workbench replay first; a person labels every case; visitors' text stays out of git |
| [`refresh-data`](../skills/refresh-data/SKILL.md) | Updating the registry extract | Read the drop report; rerun every check; explain changed answers as new data |

## 7. The data

| | Ask | Workbench |
|---|---|---|
| Area | Emaar South, Dubai Creek Harbour | Dubai South registry area (incl. Emaar South, Expo City / Expo Living) |
| Sales | 3,974 | 13,240 (93 project groups) |
| Period | 2 Jan – 26 Sep 2026 | 2 Jan – 30 Sep 2026 |
| Source | DLD open-data API, current year only, so year-on-year is refused, not guessed | same |
| Storage | Versioned CSV in the repo, no database: any answer can be reproduced from a commit | same |
| Exclusions | Every dropped row and why: [`pipeline/extract_report.json`](../pipeline/extract_report.json) | [`pipeline/dubai_south_report.json`](../pipeline/dubai_south_report.json) |

## 8. How quality is kept

| Layer | What it catches | Where |
|---|---|---|
| **Refusal gate** | Questions the data can't support | `ask/evidence.py` |
| **Evals**: 138 labelled questions in five sets | Wrong routing; missed refusals (must be 0) | [`evals/README.md`](../evals/README.md) |
| **Unit tests**: 103 (ask 21, dates 14, engine 15, conversation 26, tracing and loop 27) | Specific behaviours: never pool, never pick, every reply number comes from the engine, budgets always read | `ask/test_ask.py`, `decide/test_*.py`, `insights/test_loop.py` |
| **Traces and votes** | Which step went wrong, and which answers people said didn't help | [`TRACING.md`](TRACING.md) |
| **Learning loop** | What tests miss: rephrase chains, presentation misses, budgets that silently didn't apply, conversations that forgot something | [`REPLAY_SANDBOX.md`](REPLAY_SANDBOX.md) |
| **Morning brief** | Problems nobody went looking for: each morning it names what failed or got a "No", with trace IDs and one next step | [`RUNBOOK.md`](RUNBOOK.md#the-morning-brief) |
| **Human gate** | The loop writing a bug into the test set | Every eval label is approved by a person |
| **Incident log** | Repeats: each incident leaves a guard | [`INCIDENTS.md`](INCIDENTS.md) |

## 9. What went wrong along the way

21 incidents so far, each with how it was found, the fix and the guard it left:
[`INCIDENTS.md`](INCIDENTS.md). The ones that shaped the design:

| What happened | What it changed |
|---|---|
| The first eval run: **21 questions answered that should have been refused** | The refusal gate runs first; an independent eval set; missed refusals must stay 0 |
| "Price trend in both" returned **one pooled line at HIGH confidence** while the two communities moved in opposite directions | Never pool; trends side by side; a test enforces it |
| A trend flattened on a shared axis: routing was right, the screen was wrong | The loop now flags presentation misses, which evals can't see |
| The workbench's dropdown couldn't express real budgets | Budgets are stated in words |
| **"2 mil" silently ignored**: the screen kept showing the old budget | Every budget read is echoed back; an unreadable number is said; the loop replays workbench turns |
| Liquidity counted across a project's whole price range | Liquidity counted on in-budget sales only |
| "Sell in 3 years" answered with a demand ranking | Exit answered first from resale evidence; one shared definition of each objective |
| Dates in a question silently ignored; "last 6 months" labelled year on year | Code reads the dates and shows them; year on year means a year or nothing |
| No price range in the evidence table; a slider labelled "undefined" | Price range (middle 80%) and in-budget share shown; scoring explained in [`SCORING.md`](SCORING.md) |

## 10. Systematic answers (FAQ)

**How do you debug a wrong answer?** Open its trace: what was refused, which tool ran with which
inputs, how many rows it used, how long each step took. `python ask/tracing.py "your question"`
prints one. See [`TRACING.md`](TRACING.md).

**Does anything run on its own?** Two things, and neither changes the product. A collector saves the
logs every 20 minutes, and a morning brief sends the owner what went wrong and one next step. Rules,
labels and deploys all wait for a person. See [`RUNBOOK.md`](RUNBOOK.md#the-morning-brief).

**Can a model invent a number?** No. On the live site no model is called. With a key set, the
planner may only name one of seven known tools, and the writer's text is discarded if it contains
any number not in the engine's brief (`test_a_generated_number_is_rejected_by_the_check`).

**Why does it refuse so much?** A confident wrong number is the expensive error. Refusals are
counted separately from wrong views, and the everyday eval set exists to stop it refusing ordinary
questions (it wrongly refused 0 of 30 at first contact).

**Why doesn't it just recommend a project?** The objective and its weights are the investor's
call. The tool makes the consequences visible: who leads, how settled that is, what would flip it,
and what to verify. A recommendation would hide the judgment inside the tool.

**Why only 3 projects at AED 4–5M?** 90 of 93 project groups fail the frame there: too few sales,
or under 25% of their sales in that budget. The page warns that a ranking of so few says more about
the budget than the market.

**How settled is a ranking?** Read "1st in": the share of 2,000 weightings near yours in which a
project comes first. The brief calls 80%+ "settled", 60–80% "leans one way", and under 60% "does not settle it".

**How is "able to sell later" measured?** Directly only where resales or ready-unit sales exist
in your budget (resale evidence). Elsewhere, recent and steady demand is used as a labelled proxy.
The "sell within a few years" objective weights resale evidence most.

**What are the scores out of?** They're relative: a percentile among the ranked projects, weighted.
0.53 means "where it sits among these", not "53% good". See [`SCORING.md`](SCORING.md).

**How current is the data?** January–September 2026. The source serves the current year only.

**What does it cost to run?** $0 per question on the live site (rules and template; Vercel
serverless). With the optional Claude planner, about $0.02 per 100 questions on
Haiku 5.5 (measured 22 Dec).

**Why rules and not a model for choosing the tool?** It was tested. On 49 new questions the rules got 31
right and Claude Haiku 5.5 got 47, so the model is the better chooser. The live site still uses rules: the
switch is a separate decision. The model's one weak spot was dates, so code now reads those too, along with
the refusals and the numbers. See [`evals/planner/README.md`](../evals/planner/README.md).

**How do you know it works?** First-contact scores, recorded before tuning: 34/40 on questions
written by a model that never saw the code, and 18/30 on everyday phrasing. A new set on 22 Dec, scored on
inputs as well as the tool: 31/49, with 12/12 refusals right. Real use found 9 of the
21 incidents, which is why the learning loop exists.

**What would it take to add an area?** The engine is area-agnostic. Business Bay was scanned
first, because 45% of its sales are resales or ready units (vs 6% here), which would make exit
liquidity measurable. See the roadmap in [`PRODUCT.md`](../PRODUCT.md).

**How is it deployed and rolled back?** Vercel, from the CLI, after a merged PR; rollback is
one command. See [`RUNBOOK.md`](RUNBOOK.md).

## 11. Where everything is

| Question | Read |
|---|---|
| How it works, end to end | this page |
| The product thinking, decision log, roadmap | [`PRODUCT.md`](../PRODUCT.md) |
| How projects are scored | [`SCORING.md`](SCORING.md) |
| The agents, one by one | [`agents/README.md`](../agents/README.md) |
| How it's measured | [`evals/README.md`](../evals/README.md) · [`REPLAY_SANDBOX.md`](REPLAY_SANDBOX.md) |
| What happened inside one answer | [`TRACING.md`](TRACING.md) |
| What went wrong | [`INCIDENTS.md`](INCIDENTS.md) |
| Running, deploying, rolling back | [`RUNBOOK.md`](RUNBOOK.md) |
| Presenting it | [`DEMO.md`](DEMO.md) |
| Architecture diagram | [`architecture.svg`](architecture.svg) (regenerate: `python docs/make_architecture.py`) |
