# How the workbench scores projects

Code: [`decide/engine.py`](../decide/engine.py) (`metrics`, `score`, `stress`). Every threshold is a
named constant at the top of that file.

## The five steps

1. **Frame: who is eligible.** A project is ranked only if it has a name, at least **30 sales**
   this year, and at least **25% of its sales inside your budget**. Stage and Expo filters apply
   here too. Everyone else is listed under "not ranked", with the reason.
2. **Measure: one raw number per criterion.**

   | Criterion | Raw number | Counted on |
   |---|---|---|
   | Recent demand | average sales per month, Jul–Sep | sales **inside your budget** |
   | Demand persistence | 1 − share of sales in the busiest month | sales inside your budget |
   | Market depth | number of sales this year | sales inside your budget |
   | Resale evidence | share that are resales or ready-unit sales | sales inside your budget |
   | Price consistency | 1 − (interquartile range ÷ median) of AED/sqft | the whole project |
   | Momentum (reliable) | Q1 → Q3 change in median AED/sqft, **lower end of its 90% interval** (bootstrap; needs 10+ sales in both quarters) | the whole project |
   | Entry value | project AED/sqft ÷ Dubai South median (lower is better) | the whole project |

   Liquidity is counted inside the budget, because a project's 1M flats say nothing about how its
   5M villas sell. Price behaviour is project-wide, where there is enough data to measure it.
3. **Rank each criterion among the eligible projects** as a percentile from 0 to 1. Ties share
   the average rank. Raw units never mix: sales per month and AED/sqft can't be added, but ranks can.
4. **Weight and add.** Score = Σ weight × percentile, with weights rescaled to sum to 1. If a
   project has no value for a criterion (no momentum without two quarters of sales), that criterion
   is left out of its score, the other weights are rescaled, and its confidence drops to LOW.
5. **Stress-test.** The scoring is rerun under **2,000 weightings** drawn around yours (a Dirichlet
   distribution centred on your weights), counting how often each project comes first and in the
   top 3. Then each weight is halved and raised by half, one at a time, to see if first place changes.

**Confidence** is HIGH with 200+ in-budget sales, MEDIUM below that, and LOW if over 60% of a
project's sales came in one launch month or a criterion is missing.

## The five investor objectives (presets)

Defined once in `PRESETS` ([`decide/engine.py`](../decide/engine.py)). The evidence view's buttons and
the workbench conversation ("I need to sell in 3 years" → *Sell within a few years*) use the same
weights, objective and "watch" text. Every objective gives some weight to resale evidence. Resales are
0.7% of sales, so most projects tie on it and get a middling percentile. It separates projects only
where evidence exists.

| Objective | demand | persistence | depth | resale | consistency | momentum | value |
|---|---|---|---|---|---|---|---|
| Steady demand (default) | .30 | .25 | .15 | .15 | .15 | | |
| Sell within a few years | .25 | .15 | .15 | **.30** | .15 | | |
| Capital growth | .20 | .15 | | .10 | .10 | **.45** | |
| Entry value | .15 | .15 | | .10 | .20 | | **.40** |
| Lower risk | | **.30** | .20 | .20 | **.30** | | |

Full objective and "watch" text: [`HOW_IT_WORKS.md`](HOW_IT_WORKS.md#2-the-investor-problem-and-the-five-objectives).
The weights are judgment calls, written down so they can be argued with. Any slider move turns the
objective into "Custom", and the memo should then say what you are optimising for.

## Worked example: AED 4–5M, custom growth-heavy weights

[Open it live](https://dubai-re-intelligence-seven.vercel.app/decide/evidence?bmin=4&bmax=5&stage=all&expo=1&w_momentum=0.5&w_demand=0.2&w_persistence=0.15&w_stability=0.15).
Weights: momentum 0.50, demand 0.20, persistence 0.15, stability 0.15 (the growth preset before
11 Dec; kept here as custom weights so the link and figures stay reproducible). Figures as of the
September 2026 extract.

**Step 1.** 93 project groups; 90 fail the frame. 84 have under 25% of their sales inside 4–5M, 56 have
fewer than 30 sales (many fail both), and 1 has no project name. **Three are ranked.**

**Steps 2–3:**

| | Hayat | South Bay | The Pulse Beachfront |
|---|---|---|---|
| Price, middle 80% of sales (median) | 4.1M–6.35M (4.91M) | 3.35M–5.34M (4.15M) | 3.28M–5.1M (4.19M) |
| Sales inside 4–5M | 45% | 34% | 52% |
| Momentum, lower bound (point) | +5.2% (+10.1%) → **1.00** | −19.9% (−15.9%) → **0.33** | −17.5% (−10.6%) → **0.67** |
| Demand, sales/month in budget | 19.7 → **1.00** | 3.7 → **0.67** | 1.7 → **0.33** |
| Persistence | 0.71 → **0.83** (tie) | 0.71 → **0.83** (tie) | 0.65 → **0.33** |
| Price consistency | 0.82 → **1.00** | 0.77 → **0.67** | 0.76 → **0.33** |

**Step 4:**

- Hayat: 0.50×1.00 + 0.20×1.00 + 0.15×0.83 + 0.15×1.00 = **0.97**
- South Bay: 0.50×0.33 + 0.20×0.67 + 0.15×0.83 + 0.15×0.67 = **0.53**
- The Pulse Beachfront: 0.50×0.67 + 0.20×0.33 + 0.15×0.33 + 0.15×0.33 = **0.50**

**Step 5.** Hayat comes first in 100% of the 2,000 weightings, and no single weight change moves it.
All three are "top 3 in 100%" because only three are ranked. Confidence is MEDIUM for all three:
none has 200 in-budget sales (Hayat has 149).

## How to read a score

- **It is relative.** 0.53 doesn't mean "53% good". It means where South Bay sits *among these
  three* under these weights. With three projects, a percentile can only be 0.33, 0.67 or 1.00, so
  the score is close to a rank order. The page warns about this whenever three or fewer pass.
- **Read "1st in" before the score.** It says how settled first place is, which a single score
  can't.
- **Check the price range against your budget.** Hayat leads, but only 45% of its sales are inside 4–5M:
  47% are above 5M and 8% below 4M. The units you'd buy need to exist in band.
- **The tool never picks.** It ranks under *your* weights and shows how fragile that is.
