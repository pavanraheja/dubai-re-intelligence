# Demo script: about 8 minutes

Open these tabs before you start:

1. Ask page: <https://dubai-re-intelligence-seven.vercel.app>
2. Decision workbench: <https://dubai-re-intelligence-seven.vercel.app/decide>
3. This repo, on the README (it has the architecture diagram)

Each beat has three parts: what to do, what to point at, and the diagram to show if there's a question.
The numbers below were current on 22 Dec 2026. The diagrams regenerate from the live code
(`python docs/make_demo_diagrams.py`), so trust a diagram over this page if they differ.

---

## 1. It refuses what the data can't support (1 min): Ask page

| Do | Point at |
|---|---|
| Click **Will Creek Harbour prices keep rising?** | It refuses and gives the reason (forward-looking). The two chips underneath are questions it *can* answer |
| Click **Monthly price trend in Dubai Creek Harbour** (offered under the refusal) | Every number shows its basis: rows, date range, source, confidence grade |
| Type **Compare the two communities from April to June** | The period it read is shown first, and every number is for those dates only. Year on year says "not computed": the data has no 2025 |
| Type **Creek Harbour sales in October** | No answer, with the reason: the data ends 26 Sep. It doesn't quietly show another month |
| Type **Sales volume by month in creek harbor** | It leads with monthly sales counts. September is flagged as a partial month (data runs to 25 Sep), so the drop isn't read as a fall |

Say: *"Words can be generated. Numbers cannot. Every figure comes from pandas, and the refusal gate runs before any model."*

Diagram if asked how: [`architecture.svg`](architecture.svg) (README).

## 2. From a question to a decision (3 min): workbench

| Do | Point at |
|---|---|
| Click **4–5M, I need to be able to sell in 3 years, leave Expo out** | The first line repeats the frame back: budget, stage, Expo out, priority. It then answers **selling later first**: which projects have resale or ready-unit sales in your budget. After that comes the demand ranking, labelled as a proxy |
| Type **hayat and expo** | It answers both names: Hayat's rank, and why Expo City isn't in the frame (only a handful of its sales fall in this budget) |
| Type **2 mil** | The budget changes and the reply says how it read it ("up to AED 2M, from AED 1.5M"). This bug was caught live; see beat 4 |
| Point at the line under the frame tags | The **objective** in plain words and what to **watch**. "Sell in 3 years" maps to the *Sell within a few years* objective, which weights resale evidence most. The evidence view's buttons use the same five objectives |
| Click **What if growth matters more?** | It says whether the leader changed and how settled the answer is (share of 2,000 weightings) |
| Click **Write the memo**, pick a choice, tick a verify box | The memo is the person's decision: choice, why, and what would change their mind. The tool never picks |

Say: *"It ranks, stress-tests and lists what to verify. The person decides and writes down why."*

Diagrams: [`workbench_turn.svg`](workbench_turn.svg) (what happens in one turn) ·
[`sell_later.svg`](sell_later.svg) (what's shown, what's a proxy, what isn't in the data).

## 3. The evidence behind it (1 min): evidence view

| Do | Point at |
|---|---|
| Click **Evidence view** from the brief | The full table with the same frame. Liquidity columns are counted on sales **inside the budget** |
| Drag the **Entry value** slider to 100 | The leader changes, and the stress test shows how fragile the ranking was |

## 4. How it learns from real use (2 min): repo

| Do | Point at |
|---|---|
| Show [`loop_caught_it.svg`](loop_caught_it.svg) | In one live session, 4 of 23 turns gave a budget that silently didn't apply. The loop replayed them, a person turned them into tests, and after the fix all 4 apply |
| Show [`morning_brief.svg`](morning_brief.svg) | What starts it, the work, the result. Each morning a short message names what went wrong, the trace ID and one next step. It can't change anything; a person decides |
| Open [`REPLAY_SANDBOX.md`](REPLAY_SANDBOX.md) | Eval sets, the grader and the learning loop work as one replay loop. A person approves every new label |

Say: *"Unit tests only cover what I thought of. The loop replays what people actually typed."*

## 5. Close (30 s)

- 138 labelled questions, 0 missed refusals. The number I quote is **first contact: 34/40 (85%)** on questions written by a model that never saw the code. Everything after the fixes is tuned, so I don't quote it.
- What's next: [`PRODUCT.md`](../PRODUCT.md), the prioritisation table.

---

## If he asks…

| Question | Open |
|---|---|
| "How does it all fit together? Which parts are AI?" | [`HOW_IT_WORKS.md`](HOW_IT_WORKS.md): the system map, the agents table (what is a model, what is code) and the FAQ |
| "Why these weights?" | [`SCORING.md`](SCORING.md#the-five-investor-objectives-presets): five investor objectives, each written down so it can be argued with |
| "Why rules and not an LLM? Is this the best design?" | [`evals/planner/README.md`](../evals/planner/README.md): I tested it. Pass rule first, then 49 new questions: rules 31, Claude Haiku 47. The model should choose the tool; code should keep the refusals and the numbers. Live still runs rules. Claude's weak spot was dates, so code reads those now |
| "How do you debug a wrong answer?" | [`TRACING.md`](TRACING.md): the trace of one question, step by step, and how a "No" vote reaches the review list |
| "Can I try to break it?" | [`REPLAY_SANDBOX.md`](REPLAY_SANDBOX.md#try-it-three-commands-no-key-about-a-minute): three commands, and how to break it on purpose |
| "What runs on its own?" | [`RUNBOOK.md`](RUNBOOK.md#the-morning-brief): only log collection and the morning brief. Rules, labels and deploys wait for a person |
| "What has gone wrong so far?" | [`INCIDENTS.md`](INCIDENTS.md): 21 incidents, 7 of them S1, each with its fix; all but one left an automated guard |
| "How would you run this in production?" | [`RUNBOOK.md`](RUNBOOK.md): deploy, rollback, logs, and the steps when a live answer looks wrong |

## If something goes wrong live

- **A reply looks wrong:** say so, and open the evidence view on the same frame. The numbers there are the engine's.
- **Slow first response:** the serverless function is cold-starting. The second click is fast.
- **A question it should answer gets refused:** that's the cheaper error by design. Show the suggested questions under the refusal.
