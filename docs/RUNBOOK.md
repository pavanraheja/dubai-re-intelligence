# Runbook

How to run, ship, roll back and investigate. Past incidents are in [`INCIDENTS.md`](INCIDENTS.md).

## Run it locally

```bash
pip install -r requirements.txt
python -c "from api.index import app; app.run(port=5055)"     # http://127.0.0.1:5055 and /decide
python ask.py "Compare the two communities"                   # the question agent, no server
```

No API key needed. Set `ANTHROPIC_API_KEY` only to try the optional Claude planner or narrator;
the rules planner and the template writer are the defaults.

## Before any change ships

All must pass. A missed refusal is the one number that must stay at 0.

```bash
python evals/run_eval.py          # 138 questions · missed refusals 0
python ask/test_ask.py
python ask/test_period.py
python decide/test_decide.py
python decide/test_converse.py
python insights/test_loop.py
```

If a real question prompted the change, add it to `evals/` first. A person approves the label.

## Deploy

Vercel, deployed from the CLI. There is no git integration, so merging does **not** deploy.

```bash
vercel deploy --yes                 # preview (behind Vercel login; test with `vercel curl`)
vercel deploy --prod --yes          # production, after the PR is merged and main is checked out
```

**Verify production** (one call per surface):

```bash
U=https://dubai-re-intelligence-seven.vercel.app
curl -s "$U/api/ask?q=Compare%20the%20two%20communities" | head -c 200
curl -s -X POST "$U/api/converse" -H 'Content-Type: application/json' \
     -d '{"message":"4-5M, I need to sell in 3 years"}' | head -c 200
```

## Roll back

```bash
vercel ls dubai-re-intelligence --prod     # find the previous Ready production deployment
vercel rollback <deployment-url>           # instant; no rebuild
vercel rollback status
```

Then revert the commit on a branch and open a PR, so main matches what is live.

## Logs

```bash
vercel logs --project dubai-re-intelligence --no-branch --environment production --since 1h -n 500 -j > logs.jsonl
```

**Logs last one hour** on Vercel's free plan, whatever `--since` says (measured 20 Dec 2026). The collector
below saves them before they go. Each question is an `"event": "ask"` line and each workbench turn a `"event": "converse"`
line. Visitors' text stays out of git: only `insights/data/` (ignored) holds it.

## Run the learning loop

```bash
python insights/review.py --file logs.jsonl      # or no flag: pulls the last hour live, plus everything archived
```

Read `insights/reports/<date>.md`: "No" votes first (section 0), then rephrase chains, then the workbench replay (section 6),
then eval candidates. Full steps: [`skills/review-learning-loop`](../skills/review-learning-loop/SKILL.md).

## The morning brief

![Every 20 minutes the collector saves the logs; each morning the loop replays them and sends a short message with trace IDs and one next step; a person decides](morning_brief.svg)

Two commands do it. Any scheduler can run them (cron shown; the owner's runs on a Mac with launchd):

```bash
*/20 * * * *  cd <repo> && python insights/review.py --collect    # save the logs before they expire
30 8 * * *    cd <repo> && python insights/review.py --brief      # print the message; pipe it to any chat
```

- **It says nothing when nobody visited**, and says so when *it* was not watching: "Not watched for 6.0h".
  A machine that sleeps for more than an hour loses that time. An always-on host would close the gap.
- **It counts page opens, not people.** One person opening the page twice is two opens, and bots count too. The example
  that runs by itself on each open is not counted as a question.
- **It carries no visitor's words**, only counts, refusal types and trace IDs, because the message leaves the machine.
- **It changes nothing.** Look up an ID with `python insights/review.py --trace <id>`, then decide.

## Refresh the data

[`skills/refresh-data`](../skills/refresh-data/SKILL.md). In short: `python pipeline/fetch_dld.py`,
read `pipeline/extract_report.json`, rerun everything above, and explain any changed answer in the
commit as new data, not a new rule.

## When a live answer looks wrong

1. **Reproduce it.** The same question at the same commit gives the same answer (fixed extract).
   Run it locally: `python ask.py "..."`, or `converse()` for the workbench.
2. **Grade the severity** ([scale](INCIDENTS.md#severity)). For an S1 (a confident number the
   data does not support) roll back first if the last deploy caused it, then investigate.
3. **Find the class, not just the case.** Is it routing (evals catch it), a rule (`ask/evidence.py`),
   the engine (`decide/engine.py`), reading the input (`decide/converse.py`), or presentation
   (evals cannot see it: check what the screen showed)?
4. **Write the failing test or eval case first**, then fix.
5. **Ship with the checks above,** and add a row to [`INCIDENTS.md`](INCIDENTS.md) with the guard
   it left behind.
6. **Replay.** Run the learning loop on the logs that showed it and confirm the case now behaves.
