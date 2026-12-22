#!/usr/bin/env python3
"""
Rules planner or Claude planner: which chooses better? The pass rule is in evals/planner/README.md,
written before the first run.

    python evals/planner_test.py check                     # the question file is well formed; runs no planner
    python evals/planner_test.py rules                     # one run, no key
    python evals/planner_test.py claude --smoke            # one question per model: does the setup work?
    python evals/planner_test.py claude                    # every model, 3 runs, stops at the budget
    python evals/planner_test.py report                    # recalculated from the saved raw output

Every reply is saved as it arrives (evals/planner/raw/), so a stopped run continues where it left off
and the report never depends on anyone's memory. Refusals are decided before either planner runs, so
Claude is only called on questions that have an answer.
"""
import argparse, datetime as dt, glob, inspect, json, os, statistics, sys, time
from concurrent.futures import ThreadPoolExecutor

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from ask import evidence as ev, tools  # noqa: E402
from ask.agent import TOOL_ARGS, llm_request, normalise, plan_rules, pools, read_plan  # noqa: E402
from ask.period import read_period  # noqa: E402
from evals.run_eval import CATEGORY, QUESTIONS  # noqa: E402

NEW = os.path.join(ROOT, "evals", "questions_planner_v1.jsonl")
PROPOSED = NEW.replace(".jsonl", ".proposed.jsonl")      # renamed to NEW once a person approves the labels
RAW = os.path.join(ROOT, "evals", "planner", "raw")
PRICES = {"claude-haiku-5-5": (0.10, 0.50), "claude-sonnet-5-6": (2.00, 10.00)}   # $ per 1M tokens in/out, 22 Dec 2026
RUNS, BUDGET, BATCH = 3, 5.00, 8           # 8 calls at a time; the budget is checked between batches
MARGIN = 4                              # questions in 40, from the pass rule
BOTH = ("EMAAR SOUTH", "DUBAI CREEK HARBOUR")


# ── grading ───────────────────────────────────────────────────────────────
def canonical(plan):
    """One trend call per community is the same answer as compare_trends."""
    trends = [kw for name, kw in plan if name == "price_trend"]
    if len(trends) == 2 and {kw.get("area") for kw in trends} == set(BOTH) and trends[0].get("months") == trends[1].get("months"):
        rest = [(n, kw) for n, kw in plan if n != "price_trend"]
        return [("compare_trends", {k: v for k, v in trends[0].items() if k == "months"})] + rest
    return plan


def effective(call):
    """What the tool really runs with: its defaults filled in (never the area), and any period longer
    than the extract read as "all of it", because 12 and 24 months give the same answer on 9 months of data."""
    name, kw = call
    out = {k: p.default for k, p in inspect.signature(tools.TOOLS[name]).parameters.items()
           if k in TOOL_ARGS[name] and k != "area"} | kw
    if "months" in out:
        dates = tools.load()[0]["date"]
        if dates.max() - tools.pd.DateOffset(months=out["months"]) <= dates.min():
            out["months"] = "all"
    return out


def matches(plan, accepted):
    """Every labelled call is there with every labelled input, and nothing else is, except
    data_coverage: showing the data's limits next to an answer is never the wrong view."""
    left = canonical(plan)
    for want in accepted:
        inputs = {k: v for k, v in want.items() if k != "tool"}
        target = effective((want["tool"], inputs))
        hit = next((c for c in left if c[0] == want["tool"]
                    and all(effective(c).get(k) == target[k] for k in inputs)), None)
        if hit is None:
            return False
        left = [c for c in left if c is not hit]
    return all(name == "data_coverage" for name, _ in left)


def no_match(plan):
    """The rules' default view, given when no intent matched."""
    return [name for name, _ in plan] == ["compare_communities", "data_coverage"]


def right_tool(plan, q):
    if "accept" in q:
        plan = canonical(plan)
        return any({n for n, _ in plan} - {"data_coverage"} == {c["tool"] for c in a} - {"data_coverage"} for a in q["accept"])
    return bool(plan) and f"answer:{plan[0][0]}" in q["expect"]          # the older sets label the tool only


def right_inputs(plan, q):
    return any(matches(plan, a) for a in q["accept"])


def refused_as(question):
    refusals = ev.scope_refusals(normalise(question))
    return {f"refuse:{c}" for c, key in CATEGORY.items() if any(key in r for r in refusals)}


def answerable(q):
    return "accept" in q or q["expect"][0].startswith("answer")


# Dated questions: months back from the end of the data (26 Sep 2026) needed to reach the first month asked for.
# Not part of the pass rule: no tool can take dates. It shows when a planner picks a period that leaves them out.
REACH = {"p05": 9, "p08": 8, "p09": 6, "p13": 9, "p14": 4, "p19": 2, "p26": 6, "p28": 7, "p31": 3, "p33": 5, "p35": 9, "p41": 9, "p43": 3, "p44": 8}


def misses_dates(plan, qid):
    return any((kw.get("months") or 99) < REACH.get(qid, 0) for _, kw in plan)


# The dates each question asks for, cut to the data. Since 22 Dec code reads them (ask/period.py), so a planner's
# own choice of period no longer matters. This scores the saved plans the way the tool now answers.
PERIOD = {"p05": ("01-02", "03-31"), "p08": ("02-01", "09-26"), "p09": ("04-01", "06-30"), "p13": ("01-02", "06-30"),
          "p14": ("06-01", "08-31"), "p19": ("08-01", "08-31"), "p26": ("04-01", "06-30"), "p28": ("03-01", "09-26"),
          "p31": ("07-01", "09-26"), "p33": ("05-01", "09-26"), "p35": ("01-02", "09-26"), "p41": ("01-02", "04-30"),
          "p43": ("07-01", "09-26"), "p44": ("02-01", "07-31"), "p52": ("01-02", "09-26"), "p53": ("03-26", "09-26"),
          "p54": ("01-02", "09-26"), "p55": ("03-26", "09-26"), "p56": ("06-26", "09-26"), "p57": ("01-02", "09-26"),
          "p58": ("01-26", "09-26"), "p59": ("05-26", "09-26"), "p60": ("01-02", "09-26"), "p61": ("07-26", "09-26")}


def right_as_answered(plan, q):
    """Right tool, right inputs, and exactly the dates asked for, once code has read the dates."""
    dates = tools.load()[0]["date"]
    p = read_period(normalise(q["q"]), dates.min(), dates.max())
    read = (f"{p.start:%m-%d}", f"{p.end:%m-%d}") if p and p.start and {n for n, _ in plan} != {"data_coverage"} else None
    bare = lambda kw: {k: v for k, v in kw.items() if k != "months"}
    return read == PERIOD.get(q["id"]) and any(
        matches([(n, bare(kw)) for n, kw in plan], [bare(c) for c in a]) for a in q["accept"])


# ── questions ─────────────────────────────────────────────────────────────
def read(path):
    return [json.loads(l) for l in open(path) if l.strip()] if os.path.exists(path) else []


def questions():
    if not os.path.exists(NEW):
        sys.exit("The new labels are not approved yet, so nothing runs: a score seen early could shape a label.")
    return read(NEW) + [q for path in QUESTIONS for q in read(path)]


def check():
    qs, ok = read(NEW) or read(PROPOSED), {"area": BOTH, "by": ("property_type", "rooms", "reg_type", "project_en"),
                         "sort": ("txns", "ppsf"), "kind": ("recent", "largest")}
    old = {q["q"].lower().strip() for path in QUESTIONS for q in read(path)}
    assert len({q["id"] for q in qs}) == len(qs), "duplicate id"
    for q in qs:
        assert q["q"].lower().strip() not in old, f"{q['id']} is already in an older set"
        assert ("accept" in q) != ("expect" in q), q["id"]
        assert all(e.split(":")[1] in CATEGORY for e in q.get("expect", [])), q["id"]
        for call in (c for a in q.get("accept", []) for c in a):
            for k, v in call.items():
                if k != "tool":
                    assert k in TOOL_ARGS[call["tool"]], (q["id"], k)
                    assert isinstance(v, int) if k == "months" else v in ok[k] or (v is None and call["tool"] == "notable_transactions"), (q["id"], k, v)
    a = sum(map(answerable, qs))
    print(f"{len(qs)} new questions: {a} to answer, {len(qs) - a} to refuse")


# ── running ───────────────────────────────────────────────────────────────
def save(name, row):
    os.makedirs(RAW, exist_ok=True)
    with open(os.path.join(RAW, f"{name}.jsonl"), "a") as f:
        f.write(json.dumps(row) + "\n")


def raw(name):
    return read(os.path.join(RAW, f"{name}.jsonl"))


def run_rules():
    if raw("rules"):
        sys.exit("The rules have already had their first contact with these questions. It is recorded once.")
    for q in questions():
        save("rules", {"id": q["id"], "run": 1, "plan": plan_rules(normalise(q["q"])),
                       "at": dt.datetime.now().isoformat(timespec="seconds")})
    print("saved evals/planner/raw/rules.jsonl")


def cost(model, usage):
    return (usage["in"] * PRICES[model][0] + usage["out"] * PRICES[model][1]) / 1e6


def spent():
    return sum(r.get("cost", 0) for f in glob.glob(os.path.join(RAW, "*.jsonl")) for r in read(f))


def run_claude(models, smoke=False):
    if not os.environ.get("ANTHROPIC_API_KEY"):
        sys.exit("Set ANTHROPIC_API_KEY in this terminal first.")
    import anthropic
    client = anthropic.Anthropic()
    # A broken setup is not a planner mistake: stop, don't count it.
    setup = (anthropic.AuthenticationError, anthropic.PermissionDeniedError, anthropic.NotFoundError, anthropic.BadRequestError)
    todo = ([{"id": "smoke", "q": "Compare the two communities over the last 6 months"}] if smoke
            else [q for q in questions() if answerable(q)])

    def one(q, model, run):
        row, t, r = {"id": q["id"], "run": run, "at": dt.datetime.now().isoformat(timespec="seconds")}, time.perf_counter(), None
        try:
            # keep the reply even when it can't be read as a plan: it was billed, and it is evidence
            r = client.messages.create(**llm_request(normalise(q["q"]), model))
            row["plan"] = read_plan(r)
        except setup as e:
            sys.exit(f"{model}: {type(e).__name__}: {e.message}\nSetup problem, nothing counted.")
        except (anthropic.APIError, ValueError, KeyError, IndexError) as e:
            row["fallback"] = f"{type(e).__name__}: {str(e)[:200]}"
        row["ms"] = round((time.perf_counter() - t) * 1000)
        if r is not None:
            u = {"in": r.usage.input_tokens, "out": r.usage.output_tokens}
            row.update(usage=u, cost=cost(model, u), stop=r.stop_reason, blocks=[b.type for b in r.content],
                       reply="".join(b.text for b in r.content if b.type == "text"))
        return row

    with ThreadPoolExecutor(BATCH) as pool:
        for run in range(1, 2 if smoke else RUNS + 1):
            for model in models:
                name = f"smoke-{model}" if smoke else model
                done = {r["id"] for r in raw(name) if r["run"] == run}
                left = [q for q in todo if q["id"] not in done]
                for i in range(0, len(left), BATCH):
                    if spent() > BUDGET - 0.10:
                        sys.exit(f"Stopped at ${spent():.2f}: the budget is ${BUDGET:.2f}. Everything so far is saved.")
                    for row in pool.map(lambda q: one(q, model, run), left[i:i + BATCH]):
                        save(name, row)
                print(f"{model} run {run}: done, ${spent():.3f} spent so far", flush=True)
    if smoke:
        for model in models:
            print(model, json.dumps(raw(f"smoke-{model}")[-1]))


# ── reporting ─────────────────────────────────────────────────────────────
def as_plan(row):
    return [(name, kw) for name, kw in row.get("plan") or []]


def score(rows, qs):
    """One run over one set. A fallback is wrong: the rules' answer is not Claude's."""
    by_id = {r["id"]: r for r in rows}
    out = {"tool": 0, "inputs": 0, "wrong_refusals": 0, "fallbacks": 0, "pooled": 0, "right": set()}
    for q in qs:
        plan = as_plan(by_id[q["id"]])
        out["fallbacks"] += "fallback" in by_id[q["id"]]
        out["pooled"] += pools(plan)
        if refused_as(q["q"]):
            out["wrong_refusals"] += 1          # the gate stops it before either planner is heard
            continue
        out["tool"] += right_tool(plan, q)
        if "accept" in q and right_inputs(plan, q):
            out["inputs"] += 1
            out["right"].add(q["id"])
    return out


def report():
    qs = questions()
    by_split = {}
    for q in qs:
        by_split.setdefault(q["split"], []).append(q)
    planners = {}
    for name in ("rules", *PRICES):
        rows = raw(name)
        runs = [[r for r in rows if r["run"] == i] for i in range(1, (1 if name == "rules" else RUNS) + 1)]
        want = {q["id"] for q in qs if name == "rules" or answerable(q)}
        if all({r["id"] for r in run} == want for run in runs):
            planners[name] = runs
        else:
            print(f"(no complete result for {name} yet)")
    if "rules" not in planners:
        return
    base_rows = {r["id"]: r for r in planners["rules"][0]}
    for name in list(planners)[1:]:         # rules first, Claude only where the rules found no match
        planners[f"rules, then {name}"] = [
            [r if no_match(as_plan(base_rows[r["id"]])) else {**base_rows[r["id"]], "ms": 0, "run": r["run"]}
             for r in run] for run in planners[name]]
    L = ["| Set | Planner | Right tool | Right tool and inputs | Wrong refusals | Fallbacks | Pooled |", "|---|---|---|---|---|---|---|"]
    results = {}
    for split, sq in by_split.items():
        ans = [q for q in sq if answerable(q)]
        for name, runs in planners.items():
            s = results[split, name] = [score(run, ans) for run in runs]
            show = lambda k: " / ".join(str(x[k]) for x in s)
            L.append(f"| {split} ({len(ans)}) | {name} | {show('tool')} | {show('inputs') if 'accept' in ans[0] else 'not labelled'} | "
                     f"{show('wrong_refusals')} | {show('fallbacks')} | {show('pooled')} |")
    refuse = [q for q in qs if not answerable(q)]
    missed = [q["id"] for q in refuse if not refused_as(q["q"])]
    wrong = [q["id"] for q in refuse if q["id"] not in missed and not refused_as(q["q"]) & set(q["expect"])]
    L += ["", f"Missed refusals, the same for every planner because the refusal check runs first: {len(missed)} of {len(refuse)} {missed or ''}",
          f"Refused, but for another reason than the label: {len(wrong)} {wrong or ''}", ""]

    new = [q for q in by_split.get("planner_v1", []) if answerable(q)]
    base = results["planner_v1", "rules"][0]
    for name in list(planners)[1:]:
        runs = planners[name]
        plans = [{r["id"]: json.dumps(r.get("plan"), sort_keys=True) for r in run} for run in runs]
        changed = [i for i in plans[0] if len({p[i] for p in plans}) > 1]
        flat = [r for run in runs for r in run]
        ms = sorted(r["ms"] for r in flat)
        mine = results["planner_v1", name]
        lead = statistics.median(x["inputs"] for x in mine) - base["inputs"]
        need = MARGIN * len(new) / 40
        pooled = sum(x["pooled"] for s in by_split for x in results[s, name])
        passed = lead >= need and not pooled and not missed
        L += [f"**{name}**: median lead over rules on the new set {lead:+g} (needs {need:+g}); pooled {pooled} times; "
              f"missed refusals {len(missed)} → **{'passes' if passed else 'does not pass'}**.",
              f"Plan changed between runs on {len(changed)} of {len(plans[0])} questions. Median {statistics.median(ms):.0f} ms, "
              f"slowest 5% over {ms[int(len(ms) * .95)]} ms. ${sum(r.get('cost', 0) for r in flat) / len(flat) * 100:.3f} per 100 questions.", ""]
    L += ["Stricter check, not in the pass rule: also fail an answer whose period leaves out the dates asked for. "
          + "; ".join(f"{name} " + " / ".join(str(sum(not misses_dates(as_plan(next(r for r in run if r["id"] == i)), i) for i in x["right"]))
                                              for run, x in zip(runs, results["planner_v1", name]))
                      for name, runs in planners.items() if not name.startswith("rules,")) + f" (of {len(new)}).", ""]
    L += ["With dates read by code (added after this test, so it is a tuned score): right tool, inputs and exact dates. "
          + "; ".join(f"{name} " + " / ".join(str(sum(right_as_answered(as_plan(next(r for r in run if r["id"] == q["id"])), q) for q in new))
                                              for run in runs) for name, runs in planners.items() if not name.startswith("rules,")) + f" (of {len(new)}).", ""]
    L += [f"Total spent: ${spent():.2f}", "", "## Where they disagree on the new set", "",
          "| Question | Label | " + " | ".join(planners) + " |", "|---|---|" + "---|" * len(planners)]
    say = lambda plan: "; ".join(f"{n}({', '.join(str(v) for v in kw.values())})" for n, kw in plan) or "fallback"
    for q in new:
        cells, verdicts = [], set()
        for name, runs in planners.items():
            rights = sum(q["id"] in x["right"] for x in results["planner_v1", name])
            verdicts.add(rights / len(runs))
            first = next(r for r in runs[0] if r["id"] == q["id"])
            cells.append(f"{rights}/{len(runs)} right: {say(as_plan(first))}")
        if len(verdicts) > 1:
            label = " or ".join(say([(c["tool"], {k: v for k, v in c.items() if k != "tool"}) for c in a]) for a in q["accept"])
            L.append(f"| {q['id']} {q['q']} | {label} | " + " | ".join(cells) + " |")
    text = "\n".join(L)
    with open(os.path.join(ROOT, "evals", "planner", "RESULT.md"), "w") as f:
        f.write("# Result: rules planner or Claude planner\n\nWritten by `python evals/planner_test.py report` from the raw "
                "output. Claude's figures are its three runs. The pass rule is in [`README.md`](README.md).\n\n" + text + "\n")
    print(text)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("what", choices=["check", "rules", "claude", "report"])
    ap.add_argument("--model", choices=list(PRICES), action="append")
    ap.add_argument("--smoke", action="store_true")
    a = ap.parse_args()
    if a.what == "claude":
        run_claude(a.model or list(PRICES), a.smoke)
    else:
        {"check": check, "rules": run_rules, "report": report}[a.what]()
