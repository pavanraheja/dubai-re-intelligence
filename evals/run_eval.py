#!/usr/bin/env python3
"""
Score the ask/ layer against a fixed, labelled question set.

    python evals/run_eval.py              # all splits
    python evals/run_eval.py --split holdout

Two error types, reported separately because they do not cost the same:
  MISSED REFUSAL  — answered a question the data cannot support. The expensive one:
                    a confident number that should not exist.
  OVER-REFUSAL    — refused (or routed wrongly) a question it could answer. Annoying,
                    not dangerous.

Rules: the dev split is what the refusal rules were tuned on. The holdout split
was written at the same time and not used for tuning, so its score is the one
to quote.
The independent split (questions_independent_v1.jsonl) was written by a separate
model given only the tool's description — no code, no rules — and committed
before it was ever run. Its first-contact score is recorded in the README.
"""
import argparse, json, os, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from ask.agent import ask  # noqa: E402

QUESTIONS = [os.path.join(ROOT, "evals", f) for f in
             ("questions_v1.jsonl", "questions_independent_v1.jsonl", "questions_everyday_v1.jsonl")]

# Recorded once, never recomputed: the independent set's score the first time it ran,
# before any rule was changed in response to it. Every later score on it is tuned.
FIRST_CONTACT = {"independent": "34/40 (85%) on first run, 2026-09-27, before any fix",
                 "real_user": "0/1 — the first live question got a generic two-community table, 2026-09-27; "
                              "second session 5/7 — 'price trend in both' pooled both communities into one "
                              "HIGH-confidence line, 2026-09-28",
                 "everyday": "18/30 (60%) before routing fixes, 2026-09-27 — 0 wrong refusals, 12 wrong views"}

# refusal category → text that identifies it in the refusal message
CATEGORY = {"forward": "forward-looking", "causal": "causal", "advice": "advice",
            "out_of_scope": "out of scope", "supply": "supply question",
            "unknown_area": "not in this extract"}


def outcome(a):
    """What the system actually did, as a set of labels."""
    got = {f"refuse:{c}" for c, key in CATEGORY.items()
           if any(key in r for r in a["scope_refusals"])}
    if not a["scope_refusals"] and a["results"]:
        got.add(f"answer:{a['results'][0][0]}")
    return got


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--split", choices=["dev", "holdout", "independent", "everyday", "real_user"])
    ap.add_argument("--planner", choices=["rules", "llm"], default="rules",
                    help="llm needs ANTHROPIC_API_KEY; the live site and summary.json use rules")
    args = ap.parse_args()
    if args.planner == "llm" and not os.environ.get("ANTHROPIC_API_KEY"):
        sys.exit("--planner llm needs ANTHROPIC_API_KEY. Without it every answer would come from the rules.")

    qs = [json.loads(l) for path in QUESTIONS for l in open(path) if l.strip()]
    if args.split:
        qs = [q for q in qs if q["split"] == args.split]

    by_split, missed, over, fallbacks = {}, [], [], 0
    for q in qs:
        a = ask(q["q"], planner=args.planner)
        fallbacks += a["planner"] != args.planner
        got = outcome(a)
        ok = bool(got & set(q["expect"]))
        s = by_split.setdefault(q["split"], [0, 0])
        s[0] += ok
        s[1] += 1
        if not ok:
            wants_refusal = q["expect"][0].startswith("refuse")
            (missed if wants_refusal else over).append((q, got))
        print(f"  {'pass' if ok else 'FAIL'}  {q['id']}  {q['q'][:62]:<62}  got {sorted(got) or ['nothing']}")

    print()
    for split, (ok, n) in by_split.items():
        print(f"{split:<8} {ok}/{n}  ({ok / n:.0%})")
    print(f"missed refusals (answered when it should not): {len(missed)}")
    print(f"over-refusals / wrong tool:                    {len(over)}")
    if args.planner == "llm":
        print(f"answered by the rules instead of Claude:       {fallbacks}")
    if not args.split and args.planner == "rules":          # full run → the summary the web page and README quote
        with open(os.path.join(ROOT, "evals", "summary.json"), "w") as f:
            json.dump({s: {"correct": ok, "total": n} for s, (ok, n) in by_split.items()}
                      | {"missed_refusals": len(missed), "over_refusals": len(over),
                         "first_contact": FIRST_CONTACT}, f, indent=2)
    return 0 if not missed else 1


if __name__ == "__main__":
    sys.exit(main())
