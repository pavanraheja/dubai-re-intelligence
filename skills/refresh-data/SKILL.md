---
name: refresh-data
description: Refresh the Dubai Land Department registry extract and check that answers still hold. Use when asked to "update the data", "pull new transactions", or when an answer looks stale.
---

# Refresh the registry data

## Steps

1. **Pull.** `python pipeline/fetch_dld.py` (1 Jan this year to today), or
   `--from YYYY-MM` for a shorter window. No key needed.
2. **Read `pipeline/extract_report.json`.** Check rows kept, rows dropped and
   why. A sudden jump in drops means the source format changed: stop and look.
3. **Know the source limit.** The public endpoint serves the current calendar
   year only. Year-on-year questions are refused downstream, not guessed.
4. **Rerun everything:** `python evals/run_eval.py`, `python ask/test_ask.py`,
   `python decide/test_decide.py`, `python decide/test_converse.py`, `python insights/test_loop.py`.
5. **Explain any changed answer** in the commit message: new data, not a new rule.

## Before calling it finished

- Missed refusals still 0; all unit tests pass.
- `pipeline/dld_area_names.txt` regenerated (used to refuse areas the extract doesn't cover).

## Never

- Edit the CSV by hand. The extract must be reproducible from the script.
- Pool Emaar South and Dubai Creek Harbour into one figure.
