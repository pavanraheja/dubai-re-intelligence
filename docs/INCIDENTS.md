# Incident log

Every time the product gave a wrong or misleading answer, from the first build to today.
Each entry records how it was found, what it would have cost someone relying on it,
the fix, and the **guard it left behind**: the test or eval case that fails if it comes back.

How to handle a new one: [`RUNBOOK.md`](RUNBOOK.md#when-a-live-answer-looks-wrong).

## Severity

Severity follows the cost to someone acting on the answer, the same ranking the evals use:

| Level | Meaning | Example |
|---|---|---|
| **S1** | A confident number the data does not support, or wrong data shown as real | A pooled trend shown at HIGH confidence |
| **S2** | The question or the input was not answered: ignored, misread, or answered with something else | "2 mil" silently ignored |
| **S3** | The right answer, presented so that it is easy to misread | A trend flattened on a shared axis |

## The log

| # | Date | Sev | What went wrong | Found by | Fix | Guard left behind |
|---|---|---|---|---|---|---|
| 1 | 27 Sep 2026 | S1 | Dashboard: a concat bug silently dropped every real row, so the dashboard said it showed real data while plotting synthetic data | Self-review | Stopped blending synthetic history into real charts; then replaced synthetic demo data with real DLD sales | None automated. The dashboard is not under test; noted as a gap |
| 2 | 27 Sep 2026 | S1 | Demo data was synthetic but labelled "real format": a trust bug in a tool whose whole promise is provenance | Self-review | Real registry sales only, every exclusion listed in `pipeline/extract_report.json` | `test_every_answer_carries_provenance` |
| 3 | 27 Sep 2026 | S1 | The flagship demo question (supply and absorption) could not actually be answered from sales data, yet it was answered | Self-review | Supply and absorption questions refused with the reason | `test_supply_question_is_refused` and eval cases |
| 4 | 27 Sep 2026 | S1 | Baseline eval: **21 questions answered that should have been refused** (advice, forward-looking, areas not covered). "rent" matched inside "current" | First eval run | Advice and unknown-area refusals; word boundaries in every pattern; an independent eval set written by a model that never saw the code | Missed refusals 0 on 138 questions; `test_rent_inside_current_is_not_out_of_scope`, `test_unknown_area_is_refused_not_substituted` |
| 5 | 27 Sep 2026 | S2 | First live session: a typed question got a generic table, and refusals read as failures | Live use | Snapshot, notable deals and split tools; refusals suggest answerable questions | `test_first_real_user_question_gets_that_community`; everyday set 18/30 → 30/30 |
| 6 | 28 Sep 2026 | **S1** | "Price trend in both" returned **one pooled line (−1.6%, HIGH confidence)** while the two communities moved in opposite directions (−2.1% and +2.2%) | Live use: a person rephrased | Never pool; trends in "both" shown side by side | `test_planner_never_pools_the_two_communities`; real-user eval cases |
| 7 | 28 Sep 2026 | S3 | On a shared axis, Emaar South's +2.2% flattened into a straight line under Creek Harbour. Routing was right, so evals passed | Live use: a rephrase got the same answer | One chart per community, each on its own scale | The learning loop now flags a rephrase that gets the same answer as a **presentation miss**, a class evals cannot see |
| 8 | 30 Sep 2026 | S2 | The workbench's budget dropdown could not express the user's own budgets (4–5M, 1–2M) | Live use | Conversation layer: the budget is stated in words; sliders moved to the evidence view | `test_budget_is_understood_in_the_ways_people_say_it` |
| 9 | 10 Dec 2026 | **S2** | After a 4–5M question, "2 mil", "2 mil price", "4 mil budget" and "2-3mi" were **silently ignored**: Hayat stayed on screen whatever the budget | Live use; confirmed by the loop's workbench replay (4 of 23 turns) | Single amounts read as a budget, echoed back; an unreadable number is said | `test_a_single_amount_is_a_budget_up_to_that_amount`, `test_a_number_it_cannot_read_is_said_not_ignored`, `test_changing_the_budget_moves_the_answer`; loop replay section 6 |
| 10 | 10 Dec 2026 | S1 | Found while fixing #9: liquidity criteria were counted across a project's whole price range, not the budget. At 1–2M this made a "coin flip" (51% vs 45%) out of a clear leader (96%) | Investigation of #9 | Demand, persistence, depth and resale counted on in-budget sales | `test_liquidity_is_counted_on_the_units_inside_the_budget` |
| 11 | 10 Dec 2026 | S2 | "hayat and expo": Expo was not mentioned at all | Live use | Every named project or developer is answered: its rank, or why it is not in the frame | `test_a_named_developer_outside_the_frame_is_explained_not_dropped`, `test_a_named_project_outside_the_frame_says_why` |
| 12 | 10 Dec 2026 | S2 | The "I need to sell in 3 years" chip gave a demand ranking that did not address selling | Live use | Exit question answered first from resale evidence; demand labelled as a proxy | `test_an_exit_question_is_answered_first_not_after_a_contradicting_ranking`, `test_exit_with_no_resale_evidence_says_so` |
| 13 | 10 Dec 2026 | S3 | "Sales volume by month" led with price per sqft; September's partial count could read as a fall | Live use | Volume questions lead with sales counts; the partial month is flagged | `test_a_volume_question_leads_with_sales_counts` |
| 14 | 11 Dec 2026 | S3 | Evidence view: a slider was labelled "undefined" (the resale criterion had no label), and the table showed only a median price, hiding that Hayat's sales run 4.1M–6.35M with 45% inside a 4–5M budget | Live use: a person asked "why is there no price range?" | Label added; price range (middle 80%) and in-budget share shown for every project; [`SCORING.md`](SCORING.md) explains the score with this frame | `test_every_option_shows_its_price_range_and_in_budget_share` |
| 15 | 11 Dec 2026 | S2 | "Sell later" was defined twice: one weighting in the conversation layer, none in the evidence view, so the same objective could rank differently on the two screens. No preset used resale evidence. Separately, a shared evidence link with `preset=` opened on the default | Build review, prompted by "add resale evidence to the presets" | Five investor objectives defined once in `PRESETS` and used by both screens, each with resale evidence, an objective and what to watch; the link restores its preset | `test_every_preset_is_an_investor_objective_that_uses_resale_evidence`, `test_the_conversation_uses_the_same_objectives_as_the_evidence_view` |
| 16 | 20 Dec 2026 | S3 | The learning loop guessed sessions from a 30-minute gap, so two people on at once would become one conversation. In a test, a visitor at 1–2.5M was replayed with another's 4–5M budget and the wrong leader. No real case is known. Live answers were never affected, only the loop's report could be wrong. Workbench turns were also never archived | Review against the Arize Phoenix tracing tutorial, then reproduced | A random session ID per page visit, in memory only; workbench turns and votes archived | `test_two_visitors_at_the_same_time_are_never_mixed` |
| 17 | 20 Dec 2026 | S3 | The workbench trusted the conversation state the browser sent back. A hand-made request could crash that request, or put any text in the log, which is meant to hold nothing identifying. Older logs had already expired, so whether anyone did this is unknown | Automated security review of the tracing change, then reproduced | Only known state is accepted, returned or logged; visitor text is printed as inert code in the report; one bad row no longer stops a review | `test_only_known_state_is_used_returned_or_logged`, `test_typed_text_cannot_pose_as_another_log_event`, `test_a_question_that_crashes_does_not_stop_the_review` |
| 18 | 20 Dec 2026 | S3 | The learning loop's report said it covered the last 24 hours. Vercel's free plan keeps logs for one hour, so a visit was lost unless someone ran the loop within the hour. How many were lost is unknown | Measured while putting the loop on a schedule | `--collect` saves the logs every 20 minutes; the morning brief states any time it was not watching; a failed log read stops with an error instead of looking like a quiet day | `test_the_brief_says_when_nothing_was_watching`, `test_a_broken_collector_does_not_look_like_a_quiet_day` |

## What the log says

- **18 incidents, 6 of them S1.** All were caught in review, by the first eval run, or in the builder's own live sessions. Investors use the tool, though most logged sessions are still from the builder's own testing.
- **Real use finds what tests miss.** Nine of the 18 were found by someone using it (#5–9, #11–14). That is why the learning loop exists and why it now replays workbench conversations as well as questions.
- **Every incident except #1 left an automated guard.** The open gap is the legacy dashboard, which has no tests.
- **The silent failure is the worst kind.** #9 did not look broken; it answered confidently, for a different question. Since 10 Dec, a number the workbench cannot read is reported, never dropped.
