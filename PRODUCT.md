# Product brief — Dubai RE Intelligence

**Owner:** Pavan Raheja · **Status:** working prototype, live at [dubai-re-intelligence-seven.vercel.app](https://dubai-re-intelligence-seven.vercel.app) · **Last reviewed:** 27 Sep 2026

## The decision it serves
An investment committee choosing where the next allocation goes: **Emaar South or Dubai Creek Harbour.** The committee asks questions in plain language, often mid-meeting. Before this tool, each question went to whoever could open a spreadsheet, and came back as a number with no basis attached.

## The request versus the problem
**Requested:** "a dashboard for all of Dubai."
**Actual problem:** decisions were being made on numbers nobody in the room could trace or defend. The shortage was never data. It was the confident number that should not have existed: a forecast dressed as a fact, a price gap that was really a product-mix gap, an answer about the wrong area.

So the product is narrow on purpose: two communities, every number carrying its basis, and explicit refusals where the data cannot support the question.

## The decision it supports: where to allocate in Dubai South
Answering questions is not the job; making a decision is. The workbench at [/decide](https://dubai-re-intelligence-seven.vercel.app/decide) frames one: *AED X to deploy in Dubai South this quarter, at a given ticket size — which projects, and why?*

**The tool never picks.** The person deciding sets the criteria and how much each matters; the tool ranks projects on registry evidence, stress-tests how settled that ranking is, and lists what the data cannot tell you. A person makes the call and writes down why, and what would change their mind. Stakeholders define the scoring formula; the tool makes its consequences visible.

| Step | What happens | Who |
|---|---|---|
| 1. Frame | ticket size, stage (off-plan / ready), whether Expo City counts as the mandate | person |
| 2. Options | every project group with 30+ sales; thinner ones listed with the reason, never ranked | tool |
| 3. Criteria | recent demand, demand persistence, market depth, price consistency, reliable momentum, entry value | tool computes |
| 4. Weights | an investor objective (steady demand, sell within a few years, capital growth, entry value, lower risk), each with resale evidence, or custom | person |
| 5. Rank | percentile score per criterion, weighted; confidence per project | tool |
| 6. Stress test | 2,000 weightings resampled around the chosen ones: how often each project comes first; which single weight change flips the leader | tool |
| 7. Gaps | per project: exit liquidity, yield, handover, developer record, payment plan, unsold stock | tool lists, person verifies |
| 8. Decide | choice, rationale, reversal criteria → a copyable memo | person |

**How a decision-maker uses it (30 Sep).** The first version was a control panel: budget bands, sliders, a 27-row table. A committee member doesn't think in sliders. The workbench now opens as a conversation next to a live brief: they say the budget, what matters and what's out of bounds in their own words; the brief shows the answer first (settled, leaning or contested, with the share of scenarios), why the leader leads, what they'd be accepting, the finalists, what would change the answer, and what to verify; a what-if says what changed. The table and sliders remain as the evidence view. **Words can be generated; numbers cannot:** every number in a reply must appear in the engine output (tested), and an optional Claude writer is held to the same check.

**What the data taught us before any ranking:**
- **94% of 2026 Dubai South sales are first sales from developers; resales are 0.7%.** Exit liquidity cannot be measured yet, so the default preset is labelled honestly: *demand first, as a proxy for liquidity*, and "exit liquidity" is the first gap on every project.
- **Launch bursts look like demand.** Golf Fields sold all 181 units in one month, so demand *persistence* is a criterion and launch-only projects get LOW confidence.
- **Momentum is mostly noise over nine months.** Only one project (South Square) has a Q1 → Q3 interval above zero, so momentum is scored on the lower end of its 90% interval and the growth preset says how little it can rely on.
- **Liquidity has to be counted on the units you'd buy.** The first version scored demand on every sale of a project, so at 1–2M Expo Valley Views looked like a coin flip with Windsor House (51% vs 45%) on demand that came mostly from units above the budget: only 33% of its sales are in that band. Demand, persistence, depth and resale are now counted inside the budget (10 Dec). At 1–2M Windsor House leads in 96% of weightings (92% under the steady-demand objective of 11 Dec, which adds resale evidence); at 4–5M Hayat still leads, because its 4.9M median townhouses *are* that band. When the top is not settled, the tool still says so and the memo tells the committee to decide on the gaps, not the score.

## From committee questions to requirements
| What the committee actually asked | Requirement it became |
|---|---|
| "Is Creek Harbour more expensive than Emaar South?" | Compare on median AED/sqft **and** flag when off-plan mix differs by more than 15 points, because then the gap is partly product, not market |
| "Where are prices heading?" | Refuse. Transaction history contains no forward data. Show the trend, labelled as not a forecast |
| "Why did prices rise?" | Refuse. Transactions show association, not cause |
| "Should we buy?" / "Is it overpriced?" | Refuse. That is the committee's judgement; the tool shows the numbers the judgement uses |
| "Is Emaar South absorbing supply faster?" | Refuse. Absorption needs delivered and unsold units; sales records are the demand side only |
| "What about Downtown?" | Refuse. Never answer with a different area's numbers |
| "What do 2-beds go for?" | Split by bedrooms and flag any segment under 30 sales as unreliable |

## The evidence contract (non-negotiable, enforced in code)
1. **A model may choose which tool runs. It never produces a number,** and it cannot override a refusal.
2. Every answer states its row count, date window, source and pull date.
3. Confidence is graded by rules: fewer than 30 rows means no answer at all, not a low-confidence one.
4. Refusals are checked **before** anything is computed, and each one says why.
5. When the data is stale, or the comparison is not like-for-like, the answer says so and is downgraded.
6. Every threshold is a named constant in one file (`ask/evidence.py`), so the rules can be argued with instead of being buried.
7. **The two communities are never pooled into one number.** A pooled median is mostly the bigger community and can move on mix alone. When no community is named, each is shown separately.

## How it is measured
- **Guardrail metric: missed refusals** (answering a question the data cannot support). Target: zero. This is the expensive error.
- **Secondary metric: over-refusals / wrong tool.** Annoying, not dangerous.
- Three labelled question sets (`evals/`): **dev** (33, tuned on), **holdout** (23, written at the same time, never tuned on), and **independent** (40, written by a separate model that saw only the tool's description, never the code, committed before it was first run).
- **The baseline was poor, and that is recorded:** before this round, the tool scored 58% on dev and 52% on holdout, with 21 questions answered that should have been refused.
- **First live session (27 Sep, the owner's own testing):** the only question typed by hand, "what is going on with Dubai creek harbor", got a generic two-community table, and the five refused-on-purpose examples read as failures. Lesson: **a wrong view feels like a refusal**, so over-routing is measured too. A 30-question everyday set scored 18/30 before fixes and 30/30 after (tuned). Every refusal now offers one-tap questions the data can answer.
- **The independent set's first-contact score was 34/40 (85%).** It found a real bug: `rent` matched inside "cu*rrent*". It now scores 40/40, but that is a tuned number. The next clean number needs a new independent set.

## The learning loop (how the product gets better from use)
Every live question is logged with what the tool did. `insights/review.py` reads the logs and reports four things: where people **rephrased** (the answer probably missed), which **refusals** are most common (demand for data the product lacks, mapped to roadmap items), which questions the planner **did not recognise**, and new questions proposed as **eval candidates**.

It learns through people, on purpose. It never edits a rule, threshold or label itself: a public input that retrained its own rules could be steered by anyone typing into it. The loop proposes, a person labels, the eval set grows, and the next change is measured against it. Its first run, on the owner's own sessions, flagged the exact rephrase chain that exposed the pooled-trend bug, from timing and shared words alone.

**First live catch, 28 Sep:** "how many studios sold in creek harbour recently" was routed to the latest-deals list because of the word "recently". The loop proposed it as an eval candidate with the suggested label `notable_transactions`, which was the bug itself. Auto-accepting that label would have written the mistake into the test set as correct. A person corrected it to a bedroom breakdown; the fix now also says "no studio sales recorded, the answer is zero" instead of listing other segments. That is why the human gate exists.

Since 20 Dec 2026 each answer also asks "Did this answer your question?". Every log line is a [trace](docs/TRACING.md) of the steps behind the answer, and turns are grouped by a random ID for the page visit. That ID is never stored in the browser.

Privacy: no IP or identifying data is logged, and visitors' questions are never committed to the public repo.

## What was deliberately cut
| Cut | Why |
|---|---|
| All-of-Dubai view | Breadth without a decision attached. Two communities drive the committee's choice |
| Forecasting | The source has no forward data; any forecast would be invented |
| Rents and yields | Not in sales records. Adding them means a second source and a second evidence contract |
| LLM-written answers | Numbers are computed in pandas. The model's only job is routing |
| An API key on the public demo | The rules planner costs $0 per question and cannot leak a key |

## Known limits (stated, not hidden)
- **Current calendar year only.** The land department's public API serves nothing before 1 Jan 2026 (checked: earlier ranges return empty, not an error). Year-on-year is therefore *not computed*, rather than estimated.
- **Townhouses are recorded as villas** in the registry. That split cannot be recovered from this source.
- **"Emaar South" does not exist in the registry.** It is defined by project name in `pipeline/communities.py`, and every excluded project in those registry areas is listed in `pipeline/extract_report.json`. That report caught Grove Ridge and Vista Ridge on the first pull: 348 sales, which would have been a 30% undercount.
- **Presentation is not tested.** The eval sets check which tool answers and what is refused, not whether a chart shows the answer. The only signal today is a rephrase that gets the same answer, which the learning loop flags.
- The rules planner is keyword-based. It is measured, not magic, and it will meet phrasings it has not seen.

## Decision log
| Date | Decision | Basis |
|---|---|---|
| 22 Dec 2026 | Code reads the dates, not the planner. Year on year means the same dates a year earlier, or nothing | Rules ignored dates and Claude picked the wrong ones (incident 20). One reader fixes both, and it can be tested without a model. "Last 6 months" was labelled year on year (incident 21) |
| 22 Dec 2026 | A model is the better planner; rules stay live for now. Claude Haiku 5.5 becomes the default of the optional planner. Refusals and numbers stay in code | 49 new questions, pass rule first: rules 31, Haiku 47, Sonnet 5.6 46, rules with Claude as backup 34. No missed refusals, no pooling. Claude turns dates into the wrong period, so dates come first |
| 20 Dec 2026 | Trace every step, ask for a yes/no on each answer, group turns by a random page-visit ID, and check in code that a conversation kept its frame. Phoenix itself not adopted | The loop could mix up visitors who were on at the same time (incident 16). Phoenix is strongest on model calls, and the live site makes none; revisit if the Claude planner or writer is switched on |
| 11 Dec 2026 | Presets become five investor objectives, each with resale evidence, an objective in plain words and what to watch; one definition shared by the conversation and the evidence view | "Sell later" was weighted one way in the conversation and could not be chosen in the evidence view (incident 15). An investor starts from an objective, not from weights |
| 10 Dec 2026 | Workbench reads a single amount as a budget ("2 mil", "I have 6 million", "AED 2,000,000"), says how it read it, and says so when it could not read one; liquidity criteria counted on in-budget sales; "compare both" is never narrowed to one community | Live session: after a 4–5M question, "2 mil", "2 mil price" and "4 mil budget" were silently ignored, so Hayat stayed on screen whatever the budget. Checking the engine then showed demand was counted across a project's whole price range. Real-user set 9/9 → 11/11; 45 tests |
| 10 Dec 2026 (later) | Workbench answers every project or developer the person names (rank, or why it is not in the frame: "10 of Expo City's 936 sales are in your budget"); "I need to sell in N years" answered first from resale evidence, then the demand ranking as a proxy; "why Hayat" is a project question, not a causal refusal; "up to AED 2M" instead of "AED 0M to 2M". Ask page: a volume question leads with monthly sales counts and flags the partly covered last month. Learning loop now replays workbench conversations and flags a budget that did not take effect | Same live session: "hayat and expo" showed no Expo, the sell-in-3-years chip gave a demand answer that did not address selling, and "Sales volume by month" led with price. Loop replay of 23 live workbench turns: 4 budgets silently ignored then, all 4 move the budget now. Real-user set 12/12; 54 tests |
| 2025 | Two communities, not all of Dubai | These were the two Dash Capital invested in; an all-of-Dubai view had no decision attached |
| 25 Sep 2026 | Add the agent layer: the model picks the tool, never the number | A chatbot on a dataset is easy; making it say "I don't know" in the right places is the product |
| 27 Sep 2026 | Refuse supply and absorption questions | Self-review: the flagship demo question could not actually be answered from sales data |
| 27 Sep 2026 | Replace synthetic demo data with real DLD sales | Synthetic data labelled "real format" is a trust bug in a tool whose whole promise is provenance |
| 27 Sep 2026 | Refuse year-on-year rather than estimate it | The API serves the current year only |
| 27 Sep 2026 | Add advice and unknown-area refusals, and an independent eval set | Baseline eval: 21 questions answered that should have been refused |
| 27 Sep 2026 | Dashboard: "BUY / SELL" signals renamed to momentum labels; rental yields labelled MODELLED | The same product cannot refuse advice in one screen and give it in the next. Rents are hard-coded 2025 estimates, not registry data |
| 27 Sep 2026 | Add a one-community snapshot, notable deals, project and off-plan splits; refusals suggest answerable questions | First live session: the hand-typed question got a generic table, and refusals read as failures. Everyday set 18/30 → 30/30 |
| 30 Sep 2026 | Scan Business Bay, Downtown and Dubai Islands before building; Business Bay next | The premise was "more transactions"; the scan showed Business Bay has a quarter of Dubai South's sales but 45% resale or ready sales vs 6%, so it makes exit liquidity measurable. Downtown 71% but thin (14 rankable projects); Dubai Islands 0% (`pipeline/market_scan.py`) |
| 30 Sep 2026 | Conversation + live brief replaces the control panel; sliders become the evidence view | A decision-maker states a budget and priorities in words and wants the answer first. The user's own 4–5M and 1–2M budgets weren't even selectable in the band dropdown. Rules-first so it runs at $0; Claude-ready behind a key, with every generated number checked |
| 30 Sep 2026 | Reframe from answering questions to supporting a decision: the Dubai South workbench | A question tool shows evidence; a committee needs a decision with its trade-offs visible. The tool ranks under the person's criteria and never picks; the data forced two honest relabels (liquidity → demand proxy; momentum → lower bound) |
| 28 Sep 2026 | One chart per community for "both" trends, each on its own scale | Third live session: "price trend in both, but show me both". Routing was right, but on a shared axis Emaar South's +2.2% flattened into a straight line under Creek Harbour. The loop now flags a rephrase that gets the same answer as a presentation miss, a failure class the eval sets cannot see |
| 28 Sep 2026 | Build the learning loop: log outcomes, flag rephrase chains, map refusals to roadmap, propose eval candidates; human approves every change | Both live bugs were found by a person noticing a rephrase. That should not depend on someone watching |
| 28 Sep 2026 | Never pool the two communities; trends in "both" are shown side by side | Second live session: "price trend in both" returned one pooled line (−1.6%, HIGH confidence) while the two communities actually moved in opposite directions (−2.1% and +2.2%). Real-user set 5/7 → 7/7 |
| 27 Sep 2026 | Dashboard: stop blending synthetic history into real charts | A concat bug was silently dropping every real row, so the dashboard reported real data while plotting synthetic data |

## How the roadmap is prioritised
Four criteria, scored 1 to 3: **trust impact** (does it remove a way to be confidently wrong?), **demand evidence** (logged refusals, rephrase chains, wrong views), **decision value** (does it change what the committee can decide?) and **cost** (build days + running cost + how obtainable the data is + upkeep, since each new source needs its own evidence rules and eval set).

Five rules decide the order, and they matter more than the scores:
1. **Trust first.** A trust-3 item goes ahead of features, whatever the demand.
2. **Evidence enablers next.** Cheap work that produces the evidence other decisions need.
3. **Then value and demand per unit of cost.**
4. **Unknown data means a one-day spike, not a build.**
5. **Refused-by-design stays refused.** Demand for forecasts, advice or causes improves the alternatives offered; it never becomes a feature.

| Item | Trust | Demand | Value | Cost | Estimate | Decision |
|---|---|---|---|---|---|---|
| Numeric-accuracy tests: reconcile answers against an independent calculation. The eval sets check routing and refusals, not that a median is right | 3 | 1 | 2 | 1 | ~½ day, $0 | **Now** (rule 1) |
| Robust trend: Q1 vs Q3 medians with a bootstrap interval, instead of January vs September | 3 | 1 | 2 | 1 | ~½ day, $0 | **Done in the workbench** (30 Sep); still to apply to the Q&A trend view |
| Learning loop on a schedule, so fewer logs are lost | 2 | – | 1 | 1 | ~1–2 hours, $0 | **Done** (20 Dec): collected every 20 minutes, [morning brief](docs/RUNBOOK.md#the-morning-brief). Still lost: any hour the owner's machine is asleep |
| Tools take real dates ("Q3", "January to March"), read by code and shown with the answer | 3 | 1 | 2 | 1 | $0 | **Done** (22 Dec): 36/40 on first contact with unseen questions, then fixed |
| Claude Haiku chooses the tool on the live site | 2 | 2 | 2 | 1 | ~$0.02 per 100 questions, ~1 s each; needs a key, a spending limit and a line telling visitors | **Owner's decision**: tested, not switched on |
| Compare two periods ("Q1 vs Q2"). Today they show as one span, and the answer says so | 1 | 1 | 2 | 1 | ~½ day, $0 | **Next** |
| LLM planner benchmarked against the rules, with the pass rule written first | 2 | 2 | 2 | 2 | $1.39 for the whole test; about $0.02 per 100 questions on Claude Haiku 5.5, measured | **Done** (22 Dec): [Haiku passes, 47 against 31 of 49](evals/planner/README.md). Switching it on live is a separate decision: it needs a key, a spending limit and about 1 s per question |
| Nightly data pull and redeploy | 2 | 0 | 2 | 1 | ~½ day, $0 on free tiers | **Next** |
| Historic data, so year-on-year becomes answerable | 1 | 1 | 3 | 3 | source and price unknown | **Spike** (rule 4) |
| Supply data, so "absorbing supply?" becomes answerable | 1 | 1 | 3 | 3 | source unknown; new evidence rules | **Spike** (rule 4) |
| Business Bay as a second market (scanned 30 Sep: 45% resale or ready vs 6%) | 3 | 1 | 3 | 2 | ~½ day on the existing engine, plus building-level evals | **Next**: the one market where exit liquidity can be measured |
| Other areas (Downtown: 71% secondary but only 14 rankable projects; Dubai Islands: 0% secondary) | 1 | 1 | 1 | 1 | ~½ day each | **Later** |
| Rents and yields | 2 | 0 | 3 | 3 | second source, own contract | **Later** |
| Forecasts, buy advice, causes | — | asked for | — | — | — | **Never** (rule 5) |

Investors use it, though most logged sessions are still from the owner's own testing, so demand scores are small today. The learning loop fills that column as real use arrives, and the ranking is re-run from its report.

### Trade-offs between aspects
| Aspect | Optimises | Measure | Trade-off rule |
|---|---|---|---|
| Trust | no confident wrong numbers | missed refusals, pooled or unsupported figures | never traded |
| Usefulness | the right view for the question | wrong views, over-refusals, rephrase chains | improved only without moving trust |
| Data | fresh, complete, explainable | days since pull, exclusions listed | stale is flagged, never hidden |
| Cost | cheapest setup that holds quality | $ per 100 questions, hosting | decides only between options equal on trust |
| Privacy | nothing identifying kept | fields logged, where raw questions live | a constraint, not a score |
| Learning speed | failed question → test | hours from log to eval | cheap wins compound, so they come early |

## Carrying the pattern beyond real estate
Nothing here is specific to property. Any agent that speaks to a decision-maker, such as an economic, fiscal or trade analyst answering a ministry, needs the same contract: **declare the source, declare the refusal categories, publish the eval score before it ships.** On a platform with many agents, the platform should enforce that contract so no agent can skip it. That is what makes a set of agents trustworthy, and it scales better than reviewing each agent by hand.
