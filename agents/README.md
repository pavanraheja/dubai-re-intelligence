# The agents in Dubai RE Intelligence

Every agent here is **real code in this repo**. Each section below links to
the file that runs it. Nothing is hidden: the data is public registry data, and
visitors' questions stay out of git (`insights/data/` is ignored).

For the whole picture first (interfaces, how the agents interact, skills, FAQ), read
[`docs/HOW_IT_WORKS.md`](../docs/HOW_IT_WORKS.md).

## How they're organised

```
                     Person asking or deciding
                       │                    │
          ┌────────────┴───────┐   ┌────────┴────────────────┐
          │ MAIN: Question     │   │ MAIN: Decision          │
          │ agent  ask/        │   │ workbench  decide/      │
          └────────────┬───────┘   └────────┬────────────────┘
       ┌───────────────┼──────────┐         ├── Conversation layer (plain language → frame)
   Refusal gate     Planner     Tools       └── Engine (rank · confidence · fragility · gaps)
   (runs first)  rules or Claude (pandas:
                 picks 1 tool   every number)
                       │
               logs of real questions
                       ▼
   SUPPORT: Learning loop ──proposes──► human gate ──► Eval grader ──► next deploy
            insights/                    (a person      evals/
                                         approves)
   SUPPORT: Data pipeline  pipeline/  ── feeds both main agents
```

**The rule that holds everything together:** models may choose *which* tool
runs, but never produce a number and never override a refusal. Numbers come
from pandas; refusals come from `ask/evidence.py`; changes to the rules go
through a person.

## Main agents

| Agent | What it does | Code | Skill |
|---|---|---|---|
| **Question agent** | Answers a plain question about the two communities, or refuses when the data can't support it | [`ask/agent.py`](../ask/agent.py) · entry [`ask.py`](../ask.py) | [dubai-property-questions](../skills/dubai-property-questions/SKILL.md) |
| **Decision workbench** | Ranks Dubai South projects on criteria and weights *the person* sets; never picks for them | [`decide/engine.py`](../decide/engine.py) | [dubai-property-questions](../skills/dubai-property-questions/SKILL.md) |

### Question agent: its parts

| Part | Job | Code |
|---|---|---|
| Refusal gate | Runs **before** planning. Refuses what the data can't support (thin samples, areas not covered, year-on-year, pooled trends) | [`ask/evidence.py`](../ask/evidence.py) |
| Planner | Picks one of 7 tools. A rule planner by default (no key, no network); optionally Claude, which [tested better](../evals/planner/README.md). Either way it only names the tool | `plan_rules` / `plan_llm` in [`ask/agent.py`](../ask/agent.py) |
| Date reader | Reads the period a question asks for and shows it. Code, for either planner | [`ask/period.py`](../ask/period.py) |
| Tools | Seven pandas functions that compute every figure. A volume question ("sales by month") leads with sales counts, and a month the extract only partly covers is flagged | [`ask/tools.py`](../ask/tools.py) |

### Decision workbench: its parts

| Part | Job | Code |
|---|---|---|
| Conversation layer | Turns "under 2M, I care about demand" or just "2 mil" into a budget and weights. Says how it read the budget, and says so when it could not read one. Answers every project or developer the person names (where it ranks, or why it is not in the frame). For "I need to sell in 3 years" it answers from resale evidence first, then gives the demand ranking as a proxy. Only writes numbers the engine produced | [`decide/converse.py`](../decide/converse.py) |
| Engine | Evidence per project, with liquidity (demand, persistence, depth, resale) counted on the units **inside the budget**; confidence grade, fragility test (does the top pick survive changed weights?), and what the data can't tell you | [`decide/engine.py`](../decide/engine.py) |
| Investor objectives | Five named weightings: steady demand (default), sell within a few years, capital growth, entry value, lower risk. Each states its objective and what to watch, and each gives weight to resale evidence. One definition is used by the conversation ("sell in 3 years" → sell within a few years) and by the evidence view's buttons | `PRESETS` in [`decide/engine.py`](../decide/engine.py) |

## Support agents

| Agent | What it does | When it runs | Code | Skill |
|---|---|---|---|---|
| **Learning loop** | Reads real questions and their [traces](../docs/TRACING.md), lists "No" votes first, replays them on current code, flags rephrases (a sign the answer missed), counts refusal demand, proposes new eval questions. Also replays **decision-workbench conversations** and flags a budget the person gave that did not take effect (added 10 Dec, after "2 mil" was silently ignored live) | Collects logs every 20 minutes and sends a [morning brief](../docs/RUNBOOK.md#the-morning-brief); the full report is on demand | [`insights/review.py`](../insights/review.py) | [review-learning-loop](../skills/review-learning-loop/SKILL.md) |
| **Eval grader** | Scores the question agent on 138 labelled questions (12 typed on the live site); reports missed refusals and over-refusals separately. The workbench is held by 38 unit tests (`decide/test_*.py`) | Before every change | [`evals/run_eval.py`](../evals/run_eval.py) | [dubai-property-questions](../skills/dubai-property-questions/SKILL.md) |
| **Data pipeline** | Pulls registry sales, writes the extract and a report of what was kept and dropped | When data needs refreshing | [`pipeline/fetch_dld.py`](../pipeline/fetch_dld.py) | [refresh-data](../skills/refresh-data/SKILL.md) |

## Skills

| Skill | For | Used by |
|---|---|---|
| [dubai-property-questions](../skills/dubai-property-questions/SKILL.md) | Answering questions with this repo, and changing it safely | Question agent, workbench, eval grader |
| [review-learning-loop](../skills/review-learning-loop/SKILL.md) | Turning real questions into approved eval cases | Learning loop |
| [refresh-data](../skills/refresh-data/SKILL.md) | Refreshing the registry extract without breaking answers | Data pipeline |

Any AI coding agent that opens this repo starts at [`AGENTS.md`](../AGENTS.md),
which points to these skills.

## How a change moves

```
 real question → learning loop flags it → person approves the label → added to evals/
   → fix the rule or tool → eval grader: missed refusals must stay 0 → unit tests → deploy
```

See [`docs/REPLAY_SANDBOX.md`](../docs/REPLAY_SANDBOX.md) for the same loop
explained as a replay sandbox.

## Who built it

Built with Claude Code working as a team of agents (main agent plus
specialist sub-agents). How that team is organised is described in
[alphagrid-orchestrator/agents](https://github.com/pavanraheja/alphagrid-orchestrator/tree/main/agents).
