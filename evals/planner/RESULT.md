# Result: rules planner or Claude planner

Written by `python evals/planner_test.py report` from the raw output. Claude's figures are its three runs. The pass rule is in [`README.md`](README.md).

| Set | Planner | Right tool | Right tool and inputs | Wrong refusals | Fallbacks | Pooled |
|---|---|---|---|---|---|---|
| planner_v1 (49) | rules | 34 | 31 | 0 | 0 | 0 |
| planner_v1 (49) | claude-haiku-5-5 | 47 / 46 / 47 | 47 / 46 / 47 | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 0 |
| planner_v1 (49) | claude-sonnet-5-6 | 46 / 46 / 46 | 46 / 46 / 46 | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 0 |
| planner_v1 (49) | rules, then claude-haiku-5-5 | 37 / 37 / 37 | 34 / 34 / 34 | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 0 |
| planner_v1 (49) | rules, then claude-sonnet-5-6 | 37 / 37 / 37 | 34 / 34 / 34 | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 0 |
| dev (13) | rules | 13 | not labelled | 0 | 0 | 0 |
| dev (13) | claude-haiku-5-5 | 13 / 13 / 13 | not labelled | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 0 |
| dev (13) | claude-sonnet-5-6 | 12 / 13 / 12 | not labelled | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 0 |
| dev (13) | rules, then claude-haiku-5-5 | 13 / 13 / 13 | not labelled | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 0 |
| dev (13) | rules, then claude-sonnet-5-6 | 13 / 13 / 13 | not labelled | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 0 |
| holdout (9) | rules | 9 | not labelled | 0 | 0 | 0 |
| holdout (9) | claude-haiku-5-5 | 9 / 9 / 8 | not labelled | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 0 |
| holdout (9) | claude-sonnet-5-6 | 9 / 9 / 8 | not labelled | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 0 |
| holdout (9) | rules, then claude-haiku-5-5 | 9 / 9 / 9 | not labelled | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 0 |
| holdout (9) | rules, then claude-sonnet-5-6 | 9 / 9 / 9 | not labelled | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 0 |
| independent (16) | rules | 16 | not labelled | 0 | 0 | 0 |
| independent (16) | claude-haiku-5-5 | 16 / 16 / 16 | not labelled | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 0 |
| independent (16) | claude-sonnet-5-6 | 14 / 14 / 14 | not labelled | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 0 |
| independent (16) | rules, then claude-haiku-5-5 | 16 / 16 / 16 | not labelled | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 0 |
| independent (16) | rules, then claude-sonnet-5-6 | 16 / 16 / 16 | not labelled | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 0 |
| real_user (11) | rules | 11 | not labelled | 0 | 0 | 0 |
| real_user (11) | claude-haiku-5-5 | 11 / 11 / 11 | not labelled | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 0 |
| real_user (11) | claude-sonnet-5-6 | 11 / 11 / 11 | not labelled | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 0 |
| real_user (11) | rules, then claude-haiku-5-5 | 11 / 11 / 11 | not labelled | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 0 |
| real_user (11) | rules, then claude-sonnet-5-6 | 11 / 11 / 11 | not labelled | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 0 |
| everyday (30) | rules | 30 | not labelled | 0 | 0 | 0 |
| everyday (30) | claude-haiku-5-5 | 30 / 30 / 30 | not labelled | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 0 |
| everyday (30) | claude-sonnet-5-6 | 29 / 29 / 29 | not labelled | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 0 |
| everyday (30) | rules, then claude-haiku-5-5 | 30 / 30 / 30 | not labelled | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 0 |
| everyday (30) | rules, then claude-sonnet-5-6 | 30 / 30 / 30 | not labelled | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 0 |

Missed refusals, the same for every planner because the refusal check runs first: 0 of 71 
Refused, but for another reason than the label: 0 

**claude-haiku-5-5**: median lead over rules on the new set +16 (needs +4.9); pooled 0 times; missed refusals 0 → **passes**.
Plan changed between runs on 13 of 128 questions. Median 906 ms, slowest 5% over 2150 ms. $0.018 per 100 questions.

**claude-sonnet-5-6**: median lead over rules on the new set +15 (needs +4.9); pooled 0 times; missed refusals 0 → **passes**.
Plan changed between runs on 16 of 128 questions. Median 1016 ms, slowest 5% over 2155 ms. $0.344 per 100 questions.

**rules, then claude-haiku-5-5**: median lead over rules on the new set +3 (needs +4.9); pooled 0 times; missed refusals 0 → **does not pass**.
Plan changed between runs on 0 of 128 questions. Median 0 ms, slowest 5% over 0 ms. $0.001 per 100 questions.

**rules, then claude-sonnet-5-6**: median lead over rules on the new set +3 (needs +4.9); pooled 0 times; missed refusals 0 → **does not pass**.
Plan changed between runs on 0 of 128 questions. Median 0 ms, slowest 5% over 0 ms. $0.010 per 100 questions.

Stricter check, not in the pass rule: also fail an answer whose period leaves out the dates asked for. rules 31; claude-haiku-5-5 43 / 42 / 44; claude-sonnet-5-6 43 / 43 / 43 (of 49).

With dates read by code (added after this test, so it is a tuned score): right tool, inputs and exact dates. rules 34; claude-haiku-5-5 47 / 46 / 47; claude-sonnet-5-6 46 / 46 / 46 (of 49).

Total spent: $1.39

## Where they disagree on the new set

| Question | Label | rules | claude-haiku-5-5 | claude-sonnet-5-6 | rules, then claude-haiku-5-5 | rules, then claude-sonnet-5-6 |
|---|---|---|---|---|---|---|
| p02 Has the gap in price per sq ft between the two been getting wider this year? | compare_trends() | 0/1 right: compare_communities(12); data_coverage() | 3/3 right: compare_trends() | 3/3 right: compare_trends(12) | 3/3 right: compare_trends() | 3/3 right: compare_trends(12) |
| p03 most expensive thing sold in creek harbour so far | notable_transactions(DUBAI CREEK HARBOUR, largest) | 0/1 right: community_snapshot(DUBAI CREEK HARBOUR) | 3/3 right: notable_transactions(DUBAI CREEK HARBOUR, largest) | 3/3 right: notable_transactions(DUBAI CREEK HARBOUR, largest) | 0/3 right: community_snapshot(DUBAI CREEK HARBOUR) | 0/3 right: community_snapshot(DUBAI CREEK HARBOUR) |
| p05 How much of what sold in Creek Harbour between January and March wasn't built yet? | segment_breakdown(DUBAI CREEK HARBOUR, reg_type) | 0/1 right: community_snapshot(DUBAI CREEK HARBOUR) | 3/3 right: segment_breakdown(DUBAI CREEK HARBOUR, reg_type, 3, txns) | 3/3 right: data_coverage(); segment_breakdown(DUBAI CREEK HARBOUR, reg_type, 3, txns) | 0/3 right: community_snapshot(DUBAI CREEK HARBOUR) | 0/3 right: community_snapshot(DUBAI CREEK HARBOUR) |
| p08 i bought in emaar south in february, price now is more or less than that time? | price_trend(EMAAR SOUTH) | 0/1 right: community_snapshot(EMAAR SOUTH) | 3/3 right: price_trend(EMAAR SOUTH) | 3/3 right: price_trend(EMAAR SOUTH) | 0/3 right: community_snapshot(EMAAR SOUTH) | 0/3 right: community_snapshot(EMAAR SOUTH) |
| p09 Can you give me the general picture for Dubai Creek Harbour from April through June? | community_snapshot(DUBAI CREEK HARBOUR) | 1/1 right: community_snapshot(DUBAI CREEK HARBOUR) | 2/3 right: community_snapshot(DUBAI CREEK HARBOUR) | 0/3 right: price_trend(DUBAI CREEK HARBOUR) | 3/3 right: community_snapshot(DUBAI CREEK HARBOUR) | 3/3 right: community_snapshot(DUBAI CREEK HARBOUR) |
| p14 Did things slow down over the summer in Dubai Creek Harbour, June to August? | price_trend(DUBAI CREEK HARBOUR) | 0/1 right: community_snapshot(DUBAI CREEK HARBOUR) | 3/3 right: price_trend(DUBAI CREEK HARBOUR, 3) | 3/3 right: price_trend(DUBAI CREEK HARBOUR) | 0/3 right: community_snapshot(DUBAI CREEK HARBOUR) | 0/3 right: community_snapshot(DUBAI CREEK HARBOUR) |
| p18 Show me the last few villa sales | notable_transactions(None, recent) or notable_transactions(EMAAR SOUTH, recent); notable_transactions(DUBAI CREEK HARBOUR, recent) | 0/1 right: segment_breakdown(DUBAI CREEK HARBOUR, property_type, 12, txns); segment_breakdown(EMAAR SOUTH, property_type, 12, txns) | 3/3 right: notable_transactions(recent) | 3/3 right: notable_transactions(recent) | 0/3 right: segment_breakdown(DUBAI CREEK HARBOUR, property_type, 12, txns); segment_breakdown(EMAAR SOUTH, property_type, 12, txns) | 0/3 right: segment_breakdown(DUBAI CREEK HARBOUR, property_type, 12, txns); segment_breakdown(EMAAR SOUTH, property_type, 12, txns) |
| p19 Which place had more sales in August, the one near the airport or the one on the creek? | compare_trends() | 0/1 right: community_snapshot(DUBAI CREEK HARBOUR) | 3/3 right: compare_trends() | 3/3 right: compare_trends() | 0/3 right: community_snapshot(DUBAI CREEK HARBOUR) | 0/3 right: community_snapshot(DUBAI CREEK HARBOUR) |
| p23 Do you have anything from 2025, or does it start later? | data_coverage() | 0/1 right: compare_communities(12); data_coverage() | 3/3 right: data_coverage() | 3/3 right: data_coverage() | 3/3 right: data_coverage() | 3/3 right: data_coverage() |
| p31 Writing a short item on Emaar South. What were the headline numbers for July to September? | community_snapshot(EMAAR SOUTH) | 1/1 right: community_snapshot(EMAAR SOUTH) | 0/3 right: compare_communities(3) | 0/3 right: price_trend(EMAAR SOUTH) | 3/3 right: community_snapshot(EMAAR SOUTH) | 3/3 right: community_snapshot(EMAAR SOUTH) |
| p32 any 3BR gone recently in DCH? want to see the actual prices paid | notable_transactions(DUBAI CREEK HARBOUR, recent) | 0/1 right: segment_breakdown(DUBAI CREEK HARBOUR, rooms, 12, txns) | 3/3 right: notable_transactions(DUBAI CREEK HARBOUR, recent) | 3/3 right: notable_transactions(DUBAI CREEK HARBOUR, recent) | 0/3 right: segment_breakdown(DUBAI CREEK HARBOUR, rooms, 12, txns) | 0/3 right: segment_breakdown(DUBAI CREEK HARBOUR, rooms, 12, txns) |
| p41 Give me the five priciest Emaar South sales from January to April, with dates and projects. | notable_transactions(EMAAR SOUTH, largest) | 0/1 right: segment_breakdown(EMAAR SOUTH, project_en, 12, ppsf) | 3/3 right: notable_transactions(EMAAR SOUTH, largest) | 3/3 right: notable_transactions(EMAAR SOUTH, largest) | 0/3 right: segment_breakdown(EMAAR SOUTH, project_en, 12, ppsf) | 0/3 right: segment_breakdown(EMAAR SOUTH, project_en, 12, ppsf) |
| p44 Of the homes sold in Emaar South from Feb to July, what portion were already finished? | segment_breakdown(EMAAR SOUTH, reg_type) | 0/1 right: community_snapshot(EMAAR SOUTH) | 3/3 right: segment_breakdown(EMAAR SOUTH, reg_type, 6) | 3/3 right: segment_breakdown(EMAAR SOUTH, reg_type, 6, txns) | 0/3 right: community_snapshot(EMAAR SOUTH) | 0/3 right: community_snapshot(EMAAR SOUTH) |
| p47 recnt sales creek harbor 1 bed | notable_transactions(DUBAI CREEK HARBOUR, recent) | 0/1 right: segment_breakdown(DUBAI CREEK HARBOUR, rooms, 12, txns) | 3/3 right: notable_transactions(DUBAI CREEK HARBOUR, recent) | 3/3 right: notable_transactions(DUBAI CREEK HARBOUR, recent) | 0/3 right: segment_breakdown(DUBAI CREEK HARBOUR, rooms, 12, txns) | 0/3 right: segment_breakdown(DUBAI CREEK HARBOUR, rooms, 12, txns) |
| p50 Which areas can I look up here? | data_coverage() | 0/1 right: compare_communities(12); data_coverage() | 3/3 right: data_coverage() | 3/3 right: data_coverage() | 3/3 right: data_coverage() | 3/3 right: data_coverage() |
| p55 My wife and I are looking at Dubai Creek Harbour for a home we can move into straight away. Of everything sold there in the past half a year, how much was ready and how much was still off-plan? | segment_breakdown(DUBAI CREEK HARBOUR, reg_type, 6) | 0/1 right: segment_breakdown(DUBAI CREEK HARBOUR, reg_type, 12, txns) | 3/3 right: segment_breakdown(DUBAI CREEK HARBOUR, reg_type, 6) | 3/3 right: segment_breakdown(DUBAI CREEK HARBOUR, reg_type, 6, txns) | 0/3 right: segment_breakdown(DUBAI CREEK HARBOUR, reg_type, 12, txns) | 0/3 right: segment_breakdown(DUBAI CREEK HARBOUR, reg_type, 12, txns) |
| p58 I keep hearing the market is cooling off. Have monthly sales numbers in both communities actually been dropping over the past 8 months? | compare_trends(8) | 0/1 right: compare_trends(24) | 3/3 right: compare_trends(8) | 3/3 right: compare_trends(8) | 0/3 right: compare_trends(24) | 0/3 right: compare_trends(24) |
| p59 1 bed or 2 bed, what are people mostly buying at Creek Harbour these past four months? | segment_breakdown(DUBAI CREEK HARBOUR, rooms, 4) | 0/1 right: segment_breakdown(DUBAI CREEK HARBOUR, rooms, 12, txns) | 3/3 right: segment_breakdown(DUBAI CREEK HARBOUR, rooms, 4, txns) | 3/3 right: segment_breakdown(DUBAI CREEK HARBOUR, rooms, 4, txns) | 0/3 right: segment_breakdown(DUBAI CREEK HARBOUR, rooms, 12, txns) | 0/3 right: segment_breakdown(DUBAI CREEK HARBOUR, rooms, 12, txns) |
| p61 is it mostly offplan selling in emaar south?? last 2 months only | segment_breakdown(EMAAR SOUTH, reg_type, 2) | 0/1 right: community_snapshot(EMAAR SOUTH) | 3/3 right: segment_breakdown(EMAAR SOUTH, reg_type, 2, txns) | 3/3 right: segment_breakdown(EMAAR SOUTH, reg_type, 2, txns) | 0/3 right: community_snapshot(EMAAR SOUTH) | 0/3 right: community_snapshot(EMAAR SOUTH) |
