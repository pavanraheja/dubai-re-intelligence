# The trace of one question

When an answer is wrong, the question is *which step* went wrong: was it refused, sent to the wrong
tool, given the wrong inputs, or computed on too few rows? A trace answers that. Every request to
the live site leaves one, and you can print your own:

```bash
python ask/tracing.py "price trend in both"
python ask/tracing.py --decide "I have 4-5M, I need to sell in 3 years" "leave Expo out"
```

## A question

```
ask: "price trend in both" · 27.6 ms
├─ refusal_gate     5.7 ms  refused=[]
├─ planner          0.2 ms  planner="rules"  chose=["compare_trends"]
├─ period           0.4 ms  
└─ tool             6.6 ms  tool="compare_trends"  args={}  rows=3974  confidence="HIGH"
```

Read it top to bottom: nothing was refused, the rules planner chose `compare_trends`, no dates were
named (the `period` line is empty; "April to June" shows `1 Apr – 30 Jun 2026` there), and the tool
ran on every sale in the extract. If someone says the answer was wrong, you know where to look.

## A refusal

```
ask: "Should I buy in Emaar South?" · 22.8 ms
├─ refusal_gate     5.3 ms  refused=["advice question"]
├─ planner          0.3 ms  planner="rules"  chose=["community_snapshot"]
├─ period           0.4 ms  
└─ tool             5.6 ms  tool="community_snapshot"  args={"area": "EMAAR SOUTH"}  rows=1150  confidence="HIGH"
```

The gate refused first. The planner still ran, because a refusal shows the closest numbers it has,
marked as *not* answering the question.

## A workbench conversation

```
converse: "I have 4-5M, I need to sell in 3 years" · 673.7 ms
├─ read             6.3 ms  intent="brief"  frame={"budget": [4000000.0, 5000000.0], "stage": "all", "include_expo": true}  objective=["exit"]  notes=0
├─ rank           665.8 ms  ranked=3  leader="HAYAT"  first_in=0.998
└─ write            0.0 ms  writer="template"

converse: "leave Expo out" · 912.1 ms
├─ read             2.5 ms  intent="brief"  frame={"budget": [4000000.0, 5000000.0], "include_expo": false, "stage": "all"}  objective=["exit"]  notes=0
├─ rank           909.1 ms  ranked=3  leader="HAYAT"  first_in=0.998
└─ write            0.0 ms  writer="template"
```

The second message never mentions money or selling, yet the budget and objective are still there.
That is the thing to check in a conversation, and the loop now checks it on every one.
Almost all the time goes to `rank`, which re-runs the ranking under 2,000 weightings. Timings are
from a laptop; the live figures are in section 7 of the loop's report.

## What is in the log line

| Field | What it is |
|---|---|
| `trace` | Random ID for this answer. A yes/no vote points back to it |
| `sid` | Random ID for this page visit, so two visitors are never mixed up |
| `version` | Which deploy answered |
| `steps` | Each step: what it was given, what it found, `ms`, and `error` if it failed |
| `q`, plus the outcome | The words, and the tools and refusals (Ask) or the frame and leader (workbench) |

**Privacy.** Both IDs are random numbers. `sid` lives in the page's memory: there is no cookie and
nothing is stored in the browser, so reloading the page starts a new one. No IP or header is logged. The server drops
any session ID that isn't 32 hex characters, and any conversation state it doesn't recognise, so
neither can be used to slip something else into the log. The questions people type stay out of git.

## How the loop uses it

`python insights/review.py` reads these lines:

1. **Votes** (section 0). Each answer asks "Did this answer your question?". Every "no" is listed
   first, read by what the tool did: an answer is a miss to look at; a refusal is either demand for
   data we lack, or a refusal that should explain itself better.
2. **Sessions.** Turns are grouped by `sid`. Before 20 Dec 2026 they were grouped by time, which
   could replay one visitor's question with another's budget ([incident 16](INCIDENTS.md)).
3. **Lost context** (section 6). If the budget, stage, Expo choice or objective moved and the
   message never mentioned it, the turn is flagged.
4. **Failures and slow steps** (section 7).

Each "no" shows its trace ID. To see what happened inside that answer:

```bash
python insights/review.py --trace <trace id>
```

**Anyone can type into this log.** So the report prints visitors' words as inert code, an event's
kind is read from the parsed line rather than its text, and a question that crashes the tool is
reported instead of stopping the review.

A vote changes nothing by itself. It moves an answer up the list for a person to read.

## Where the ideas came from

The [Arize Phoenix tracing tutorial](https://arize.com/docs/phoenix/tracing/tutorial): trace every
step, attach feedback to the trace, group turns into sessions, then evaluate whole conversations.

| The tutorial | Here | Why |
|---|---|---|
| Phoenix and OpenTelemetry | One JSON line per request, 94 lines of Python | Phoenix is strongest at inspecting model calls, and the live site makes none. Another service to host isn't worth it yet |
| A model judges whether context was kept | A code check | The frame is structured data, so the check is exact, free and repeatable |
| Thumbs up/down attached to a span | Yes/No attached to the trace | Same idea |

**When to revisit:** if the optional Claude planner or writer is switched on. Prompts, tokens and
model output would then need inspecting, and Phoenix does that well.
