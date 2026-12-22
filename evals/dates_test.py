#!/usr/bin/env python3
"""
Does the date reader (ask/period.py) read the dates people ask for?

    python evals/dates_test.py

40 questions by a model that never saw the code. The labels are PROPOSED until a person approves them,
so this set is not part of run_eval.py yet.
"""
import json, os, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from ask import tools  # noqa: E402
from ask.agent import normalise  # noqa: E402
from ask.period import read_period  # noqa: E402

dates = tools.load()[0]["date"]
rows = [json.loads(l) for l in open(os.path.join(ROOT, "evals", "proposed", "questions_dates_v1.jsonl"))]
right = 0
for r in rows:
    p = read_period(normalise(r["q"]), dates.min(), dates.max())
    got = (None, None) if p is None or p.start is None else ("outside", "outside") if p.outside else (str(p.start.date()), str(p.end.date()))
    ok = got == (r["start"], r["end"])
    right += ok
    if not ok:
        print(f"  {r['id']} {json.dumps(r['q'])}\n      read {got}, label {(r['start'], r['end'])}, said {p.notes if p else []}")
print(f"{right}/{len(rows)} dates read as labelled")
