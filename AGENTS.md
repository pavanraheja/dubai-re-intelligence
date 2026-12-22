# Notes for AI agents working in this repo

**Start here:** [`skills/dubai-property-questions/SKILL.md`](skills/dubai-property-questions/SKILL.md) explains how to answer questions with this repo and how to change it safely.

How the whole system fits (interfaces, agents, skills, FAQ): [`docs/HOW_IT_WORKS.md`](docs/HOW_IT_WORKS.md). Who the agents are and which skill each one uses: [`agents/README.md`](agents/README.md). Other skills: [`review-learning-loop`](skills/review-learning-loop/SKILL.md) (real questions → approved evals) · [`refresh-data`](skills/refresh-data/SKILL.md) (registry extract).

The short version:

- **Numbers come from code, never from a model.** Answer questions through `python ask.py "..."`. Never compute or estimate figures yourself.
- **Refusals beat answers.** `ask/evidence.py` decides what the data cannot support. No planner, prompt or model can override it.
- **Never pool** Emaar South and Dubai Creek Harbour into one number.
- **Evals before changes.** Add the question to `evals/` first, then run `python evals/run_eval.py`, `python ask/test_ask.py` and `python ask/test_period.py`. Missed refusals must stay at 0.
- A person approves every new eval label. Don't edit `FIRST_CONTACT` in `evals/run_eval.py`.

Running, deploying and rolling back: [`docs/RUNBOOK.md`](docs/RUNBOOK.md). Something went wrong live? Follow its steps and add a row to [`docs/INCIDENTS.md`](docs/INCIDENTS.md).

Setup: `pip install -r requirements.txt`. No API key is needed; set `ANTHROPIC_API_KEY` only to try the optional Claude planner.
