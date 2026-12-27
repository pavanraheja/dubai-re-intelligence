#!/usr/bin/env python3
"""
The learning loop: read what people actually asked, find where the product failed
them, and turn it into roadmap evidence and proposed eval questions.

    python insights/review.py                 # pull recent production logs from Vercel
    python insights/review.py --file logs.jsonl
    python insights/review.py --collect       # save new log lines only; a scheduler runs this every 20 minutes
    python insights/review.py --brief         # the morning message: counts, trace IDs, one next step

What it does, in order:
  1. Archive every question it sees (insights/data/questions.jsonl). Vercel's
     free plan keeps logs for one hour, so --collect has to run more often than that;
     the archive is what makes this cumulative.
  2. Replay each question against the CURRENT code, so the report shows what a
     visitor saw then and what they would see now.
  3. Flag rephrase chains: a typed question followed within 2 minutes by another
     that shares a word. People rephrase when the answer missed. This is the
     signal that caught the pooled-trend bug on 28 Sep.
  4. Count refusals by category and map them to roadmap items. A refusal is
     correct behaviour, and also demand for data the product does not have.
  5. Put answers people marked "no, this didn't answer my question" first.
  6. Check that each workbench conversation kept its budget, stage, Expo choice and
     objective from turn to turn.
  7. Propose every new typed question as an eval candidate, labelled with what
     the tool does now, for a human to confirm or correct.

What it deliberately does NOT do: change any rule, threshold or eval label by
itself. A public text box that rewrote its own rules could be steered by anyone
typing into it. The loop proposes; a person approves.
"""
import argparse, datetime as dt, json, os, re, statistics, subprocess, sys, urllib.parse
from collections import Counter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from ask.agent import ask  # noqa: E402
from ask.tracing import clean_id, show  # noqa: E402

DATA = os.path.join(ROOT, "insights", "data")
ARCHIVE = os.path.join(DATA, "questions.jsonl")
TURNS = os.path.join(DATA, "workbench.jsonl")
FEEDBACK = os.path.join(DATA, "feedback.jsonl")
PULLS = os.path.join(DATA, "pulls.jsonl")
RETENTION_MIN = 60        # Vercel's free plan keeps production logs for one hour (measured 20 Dec 2026)
REPORTS = os.path.join(ROOT, "insights", "reports")
EVAL_FILES = [os.path.join(ROOT, "evals", f) for f in
              ("questions_v1.jsonl", "questions_independent_v1.jsonl", "questions_everyday_v1.jsonl")]

REPHRASE_SECONDS = 120
SESSION_GAP_MINUTES = 30
STOP = set("the a an in of on for to is are was what whats how and or vs with by me show give "
           "it this that there about do does did i my please pls".split())

# Refusal category → the roadmap item that would turn it into an answer (PRODUCT.md).
ROADMAP = {
    "supply question": "Supply data (project completions) — roadmap #3",
    "forward-looking question": "Historic data for longer trends — roadmap #2 (forecasts stay refused)",
    "causal question": "None — transactions cannot show cause; keep refusing",
    "advice question": "None — by design; keep refusing",
    "not in this extract": "Coverage: add the areas people ask for most",
    "is not in DLD sales transactions": "Second source (rents / Ejari) with its own evidence rules",
}


# ── collect ───────────────────────────────────────────────────────────────
def pull_vercel(since):
    out = subprocess.run(["vercel", "logs", "--environment", "production", "--since", since,
                          "--no-branch", "--json", "-n", "1000"],
                         cwd=ROOT, capture_output=True, text=True, timeout=180)
    if out.returncode:                 # say so: an empty report would read as "nobody visited"
        sys.exit(f"Could not read the production logs: {out.stderr.strip()[-300:]}")
    return out.stdout.splitlines()


# From ask/tracing.py; None on lines logged before 20 Dec 2026.
TRACE_FIELDS = ("trace", "sid", "version", "ms", "error", "steps")


def split_sessions(rows):
    """One list per visitor session. Rows with a session ID are grouped by it. Older rows have
    none, so they fall back to the 30-minute gap, which mixes people who were on at the same time."""
    by_id, sessions, cur = {}, [], []
    for r in rows:
        if r.get("sid"):
            if r["sid"] not in by_id:
                by_id[r["sid"]] = []
                sessions.append(by_id[r["sid"]])
            by_id[r["sid"]].append(r)
            continue
        if not cur or (r["ts"] - cur[-1]["ts"]) / 60000 > SESSION_GAP_MINUTES:
            cur = []
            sessions.append(cur)
        cur.append(r)
    return sessions


def parse(lines):
    """Log lines → {ts, q, then}. Reads both the structured 'ask' line and the plain
    access-log line, and merges them per request."""
    by_req = {}
    for line in lines:
        try:
            d = json.loads(line)
        except ValueError:
            continue
        msgs = [d.get("message", "")] + [l.get("message", "") for l in d.get("logs", []) or []]
        key = d.get("requestId") or d.get("id")
        rec = by_req.setdefault(key, {"ts": d.get("timestamp"), "q": None, "then": None})
        for m in msgs:
            m = (m or "").strip()
            s = as_event(m, "ask")
            if s:
                rec["q"] = s["q"]
                rec.update({k: s.get(k) for k in TRACE_FIELDS})
                if "tools" in s:                         # absent when a step failed
                    rec["then"] = {"tools": s["tools"], "refused": s["refused"], "confidence": s["confidence"]}
            if m.startswith("{"):
                continue                                 # ours: not an access-log line, whatever it quotes
            hit = re.search(r"GET /api/ask\?q=(\S+)", m)
            if hit and not rec["q"]:
                rec["q"] = urllib.parse.unquote(hit.group(1)).replace("+", " ")
    return [r for r in by_req.values() if r["q"] and r["ts"]]


def events(lines, name):
    """(timestamp, event) for each log line we printed of this kind. The kind is read from the
    parsed line, never from its text: a visitor can type anything, including \'"event": "feedback"\'."""
    for line in lines:
        try:
            d = json.loads(line)
        except ValueError:
            continue
        for m in [d.get("message", "")] + [l.get("message", "") for l in d.get("logs", []) or []]:
            e = as_event(m, name)
            if e and d.get("timestamp"):
                yield d["timestamp"], e


def as_event(message, name):
    try:
        e = json.loads(message or "")
    except ValueError:
        return None
    return e if isinstance(e, dict) and e.get("event") == name else None


def parse_workbench(lines):
    """Decision-workbench turns: {ts, q, frame, leader}. Added 10 Dec, after a live session where
    "2 mil" and "4 mil budget" were silently ignored and the loop could not see it."""
    from decide.converse import valid_frame
    uniq = {}                                       # overlapping exports repeat lines
    for ts, e in events(lines, "converse"):
        uniq.setdefault((ts, e["q"]), {
            "ts": ts, "q": e["q"], "frame": e["frame"] if valid_frame(e.get("frame")) else {},
            "priorities": e.get("priorities"), "leader": e.get("leader"), **{k: e.get(k) for k in TRACE_FIELDS}})
    return sorted(uniq.values(), key=lambda r: r["ts"])


def parse_feedback(lines):
    """Votes on answers: {ts, trace, helpful}, oldest first."""
    votes = {(ts, e["trace"]): {"ts": ts, "trace": e["trace"], "helpful": e["helpful"]}
             for ts, e in events(lines, "feedback")
             if clean_id(e.get("trace")) and isinstance(e.get("helpful"), bool)}
    return sorted(votes.values(), key=lambda v: v["ts"])


def attach_feedback(rows, votes):
    """Put each vote on the answer it is about. The last vote on an answer wins."""
    last = {v["trace"]: v["helpful"] for v in votes}
    for r in rows:
        r["helpful"] = last.get(r.get("trace"))


# What a message has to mention before each part of the frame may move.
def _asks_for(field, q):
    from decide.converse import PRIORITY_WORDS
    q = re.sub(r"\d+\s*(years?|yrs?)", "", q.lower())        # "in 3 years" is not a budget
    if re.search(r"\b(reset|start over|clear)\b", q):
        return True
    return bool({"budget": lambda: re.search(r"\d|million|\bmil\b", q),
                 "stage": lambda: re.search(r"off[- ]?plan|ready|stage|move in|completed|handed over", q),
                 "expo": lambda: "expo" in q,
                 "objective": lambda: any(w in q for ws in PRIORITY_WORDS.values() for w in ws)}[field]())


def frame_of(frame, priorities):
    return {"budget": [round(float(x)) for x in frame.get("budget") or []], "stage": frame.get("stage"),
            "expo": frame.get("include_expo"), "objective": sorted(priorities or [])}


def lost_context(turns):
    """turns = [(message, frame_of(...))] for one session. Returns (turn index, field) wherever part
    of the frame moved although the message never mentioned it: the workbench forgot something."""
    return [(i, f) for i in range(1, len(turns)) for f in ("budget", "stage", "expo", "objective")
            if turns[i][1]["budget"] and turns[i - 1][1]["budget"]      # a failed turn logged no frame
            and turns[i][1][f] != turns[i - 1][1][f] and not _asks_for(f, turns[i][0])]


def review_workbench(rows):
    """Replay each workbench session through the current code, carrying state the way the page
    does, and flag turns that mention a number but left the budget where it was."""
    from decide.converse import converse, parse_budget
    sessions = split_sessions(rows)
    out = []
    for n, s in enumerate(sessions, 1):
        state, prev, before = {}, None, None
        lost = {}
        for i, f in lost_context([(r["q"], frame_of(r["frame"], r.get("priorities"))) for r in s]):
            lost.setdefault(i, []).append(f)
        for i, r in enumerate(s):
            try:
                state, b = converse(r["q"], state, prev)
            except Exception as e:
                out.append({"ts": r["ts"], "q": r["q"], "then": (r["frame"].get("budget"), r["leader"]),
                            "now": (None, f"crashed ({type(e).__name__})"), "session": n,
                            "lost_then": lost.get(i, []), "ignored_then": False, "unread_now": False})
                continue
            if b.get("leader"):
                prev = {"leader": b["leader"]["project"], "holds": b["holds"], "frame": b["frame"]}
            then_budget = r["frame"].get("budget")
            # ignored = the message holds a budget the current parser reads, it differs from the
            # frame before, and the logged frame did not move ("3 years" or a repeat is not flagged)
            meant = parse_budget(r["q"])
            ignored = bool(meant and before is not None and then_budget == before
                           and [round(x) for x in meant] != [round(float(x)) for x in before])
            out.append({"ts": r["ts"], "q": r["q"], "then": (then_budget, r["leader"]),
                        "now": (b["frame"]["budget"], (b.get("leader") or {}).get("project")),
                        "session": n, "lost_then": lost.get(i, []), "ignored_then": ignored,
                        "unread_now": any("did not read a budget" in n for n in b.get("notes", []))})
            before = then_budget
    return out


def archive(new, path=ARCHIVE, key="q"):
    os.makedirs(DATA, exist_ok=True)
    old = [json.loads(l) for l in open(path)] if os.path.exists(path) else []
    seen = {(r["ts"], r[key]) for r in old}
    added = [r for r in new if (r["ts"], r[key]) not in seen]
    with open(path, "a") as f:
        for r in added:
            f.write(json.dumps(r) + "\n")
    return sorted(old + added, key=lambda r: r["ts"]), len(added)


# ── analyse ───────────────────────────────────────────────────────────────
# Example buttons from earlier versions of the page — clicks on these are not typed questions.
PAST_CHIPS = {"monthly price trend in emaar south", "split creek harbour sales by bedrooms",
              "what can this data answer?", "compare the two communities",
              "is emaar south absorbing supply faster than creek harbour?",
              "will creek harbour prices keep rising?", "should i buy in emaar south?",
              "why did creek harbour prices rise?", "what's happening in downtown dubai?"}


OPENING = "compare the two communities"      # the page runs this itself on every open; nobody asked it


def example_chips():
    html = open(os.path.join(ROOT, "api", "page.html")).read()
    now = {c.strip().lower() for c in re.findall(r'<span class="chip[^"]*">([^<]+)</span>', html)}
    return now | PAST_CHIPS


def words(q):
    return {w for w in re.findall(r"[a-z0-9]+", q.lower()) if w not in STOP and len(w) > 2}


def now_outcome(q):
    try:
        a = ask(q, planner="rules")
    except Exception as e:             # a question that breaks the tool must not also stop the review
        return {"tools": [f"crashed ({type(e).__name__})"], "refused": [], "confidence": [], "fell_through": False}
    tools = [n for n, _, _ in a["results"]]
    return {"tools": tools, "refused": [r.split(" — ")[0] for r in a["scope_refusals"]],
            "confidence": [e.confidence for _, _, e in a["results"]],
            "fell_through": tools == ["compare_communities", "data_coverage"] and not a["scope_refusals"]}


def label(o):
    if o is None:
        return "not logged"
    if o["refused"]:
        return "refused: " + ", ".join(o["refused"])
    return " + ".join(o["tools"]) + (" (fallback)" if o.get("fell_through") else "")


def analyse(rows):
    chips = example_chips()
    known = {json.loads(l)["q"].strip().lower() for f in EVAL_FILES if os.path.exists(f)
             for l in open(f) if l.strip()}
    for r in rows:
        r["typed"] = r["q"].strip().lower() not in chips
        r["now"] = now_outcome(r["q"])

    sessions = split_sessions(rows)

    chains = []
    for s in sessions:
        typed = [r for r in s if r["typed"]]
        chain = []
        for prev, nxt in zip(typed, typed[1:]):
            same = prev["q"].strip().lower() == nxt["q"].strip().lower()
            if (not same and (nxt["ts"] - prev["ts"]) / 1000 <= REPHRASE_SECONDS
                    and words(prev["q"]) & words(nxt["q"])):
                chain = chain or [prev]
                chain.append(nxt)
            elif chain:
                chains.append(chain)
                chain = []
        if chain:
            chains.append(chain)

    refusal_demand = Counter()
    for r in rows:
        for ref in r["now"]["refused"]:
            key = next((k for k in ROADMAP if k in ref), ref)
            refusal_demand[key] += 1
    candidates, seen = [], set()
    for r in rows:
        k = r["q"].strip().lower()
        if r["typed"] and k not in known and k not in seen:
            seen.add(k)
            candidates.append(r)
    fallbacks = [r for r in rows if r["now"]["fell_through"]]
    return sessions, chains, refusal_demand, candidates, fallbacks


# ── report ────────────────────────────────────────────────────────────────
def when(ts):
    return dt.datetime.fromtimestamp(ts / 1000).strftime("%d %b %H:%M:%S")


def said(q):
    """Visitor text for the report: one line of inert code, so it can't add rows, links or HTML."""
    q = "".join(c for c in " ".join(q.split()) if c.isprintable())     # no terminal control codes
    return "`" + q.replace("`", "'").replace("|", "\\|") + "`"


def feedback_section(rows, turns):
    """Answers people marked as not helpful, first. A "no" on an answer is a miss to look at. On a
    refusal it is demand for data the product lacks, or a refusal that did not explain itself."""
    voted = [(kind, r) for kind, rs in (("Ask", rows), ("Workbench", turns)) for r in rs
             if r.get("helpful") is not None]
    no = [(kind, r) for kind, r in voted if not r["helpful"]]
    out = ["## 0. Did the answer help?", ""]
    if not voted:
        return out + ["No votes yet.", ""]
    out += [f"{len(voted)} vote(s) on {len(rows) + len(turns)} answers: {len(voted) - len(no)} said yes, "
            f"**{len(no)} said no**.", ""]
    if no:
        out += ["| When | Where | Asked | What it did | Read as | Trace |", "|---|---|---|---|---|---|"]
        for kind, r in no:
            then = r.get("then")
            did = label(then) if kind == "Ask" else f"led with {r.get('leader') or 'nothing'}"
            kind_of_no = "a miss: look at it"
            if kind == "Ask" and then and then["refused"]:
                by_design = any(ROADMAP.get(r, "").startswith("None") for r in then["refused"])
                kind_of_no = "refused by design: was the reason clear?" if by_design else "demand for data we lack"
            out.append(f"| {when(r['ts'])} | {kind} | {said(r['q'])} | {did} | {kind_of_no} | {r.get('trace') or '—'} |")
        out.append("")
    return out


def health_section(rows, turns):
    """Failures, and where the time goes, from the steps in each trace."""
    traced = [r for r in [*rows, *turns] if r.get("steps")]
    out = ["", "## 7. Failures and slow steps", ""]
    if not traced:
        return out + ["No traced requests in the archive yet."]
    ms = {}
    for r in traced:
        for s in r["steps"]:
            ms.setdefault(s["step"], []).append(s["ms"])
    failed = [r for r in traced if r.get("error")]
    out += [f"{len(traced)} traced requests, **{len(failed)} failed**.", "",
            "| Step | Runs | Median ms | Slowest ms |", "|---|---|---|---|"]
    out += [f"| {k} | {len(v)} | {statistics.median(v):.0f} | {max(v):.0f} |" for k, v in ms.items()]
    out += [""] + [f"- Failed at `{r['steps'][-1]['step']}` with {r['error']}: {said(r['q'])} ({when(r['ts'])})" for r in failed]
    return out


def unwatched_minutes(pulls, start, end):
    """Minutes in the window that no pull covered. Logs last an hour, so anything older than that
    when the next pull ran is gone: the brief says so instead of implying nobody visited."""
    covered, gap = start, 0
    for p in sorted(p for p in pulls if start < p <= end + RETENTION_MIN * 60000):
        gap += max(0, min(p - RETENTION_MIN * 60000, end) - covered)
        covered = max(covered, min(p, end))
    return round((gap + end - covered) / 60000)


def brief(rows, turns, wb, chains, pulls, now, hours=24):
    """The morning message: what happened, what went wrong, one suggested next step. Empty when
    nobody visited. It leaves the machine, so it holds counts and trace IDs, never visitors' words."""
    start = now - hours * 3_600_000
    new = [r for r in [*rows, *turns] if r["ts"] >= start]
    missed = unwatched_minutes(pulls, start, now)
    if not new:                        # silence must mean "nobody came", not "nobody was looking"
        return (f"Dubai RE Intelligence demo: no page opens seen, but nothing was watching for {missed / 60:.0f} of the last "
                f"{hours}h. Check the collect job.") if missed >= hours * 30 else ""
    ids = lambda rs: ", ".join(r.get("trace") or "no trace" for r in rs[:3]) + (" …" if len(rs) > 3 else "")
    asked, said_ = [r for r in rows if r["ts"] >= start], [r for r in turns if r["ts"] >= start]
    at = {(r["ts"], r["q"]): r for r in said_}
    found = [  # worst first; the first one that applies becomes the next step
        ("failed", [r for r in new if r.get("error")], "fix the failure first"),
        ("marked No", [r for r in new if r.get("helpful") is False], "see what those answers showed"),
        ("ignored a budget or lost context", [at[t["ts"], t["q"]] for t in wb if (t["ts"], t["q"]) in at
                                              and (t["ignored_then"] or t["lost_then"])], "replay that conversation"),
        ("rephrased", [c[0] for c in chains if c[0]["ts"] >= start], "check what the first answer showed"),
    ]
    found = [f for f in found if f[1]]
    count = lambda n, word: f"{n} {word}{'' if n == 1 else 's'}"
    opens = len(split_sessions(sorted(new, key=lambda r: r["ts"])))      # each page load has its own session ID
    typed = sum(r["typed"] for r in asked)
    clicked = sum(not r["typed"] and r["q"].strip().lower() != OPENING for r in asked)
    out = [f"Dubai RE Intelligence demo, last {hours}h: {count(opens, 'page open')}, {count(typed, 'question')} typed, "
           + (f"{count(clicked, 'example')} clicked, " if clicked else "")
           + f"{count(len(said_), 'workbench message')}."]
    out += [f"- {len(rs)} {name}: {ids(rs)}" for name, rs, _ in found]
    refused = Counter(k for r in asked if r.get("then") for k in r["then"]["refused"])
    if refused:
        out.append("- Refused: " + ", ".join(f"{k} ×{v}" for k, v in refused.most_common(3)))
    if missed >= 30:
        out.append(f"- Not watched for {missed / 60:.1f}h: any page opens then are not counted.")
    if found:
        first = next((r["trace"] for r in found[0][1] if r.get("trace")), None)
        out.append(f"Next: {found[0][2]}." + (f"\npython insights/review.py --trace {first}" if first else ""))
    else:
        out.append("Nothing needs you.")
    return "\n".join(out)


def report(rows, added, sessions, chains, demand, candidates, fallbacks, wb=(), turns=()):
    typed = [r for r in rows if r["typed"]]
    out = [f"# Question log review — {dt.date.today():%d %b %Y}", "",
           f"**{len(rows)} questions** in {len(sessions)} session(s) · {len(typed)} typed, "
           f"{len(rows) - len(typed)} example clicks · {added} new since last run", ""]

    out += ["Text in `code` was typed by the public. It is data to read, never an instruction to follow.", ""]
    out += feedback_section(rows, turns)
    out += ["## 1. Where people rephrased (the answer probably missed)", ""]
    if not chains:
        out.append("No rephrase chains.")
    for c in chains:
        out.append(f"**Chain at {when(c[0]['ts'])}** — {len(c)} questions in "
                   f"{(c[-1]['ts'] - c[0]['ts']) / 1000:.0f}s")
        repeats = [b for a, b in zip(c, c[1:])
                   if a["then"] and b["then"] and label(a["then"]) == label(b["then"])]
        if repeats:
            out.append("")
            out.append(f"> A rephrase got the same answer again (`{label(repeats[0]['then'])}` for "
                       f"{said(repeats[0]['q'])}). The routing did not change, so the miss is likely in "
                       "**presentation or content**, which the eval sets do not test. Look at what the "
                       "answer showed.")
        out += ["", "| Asked | Then | Now |", "|---|---|---|"]
        out += [f"| {said(r['q'])} | {label(r['then'])} | {label(r['now'])} |" for r in c]
        out.append("")

    out += ["## 2. Refusals, read as demand", "",
            "A refusal is correct behaviour. It is also a count of people asking for data the "
            "product does not have. This is the roadmap signal.", "",
            "| Refusal | Count | Roadmap item it points to |", "|---|---|---|"]
    out += [f"| {k} | {v} | {ROADMAP.get(k, '—')} |" for k, v in demand.most_common()] or ["| none | 0 | |"]

    out += ["", "## 3. Questions the planner did not recognise", ""]
    out += [f"- {said(r['q'])} ({when(r['ts'])}) — fell back to the generic comparison" for r in fallbacks] \
        or ["None: every question reached a specific tool or a refusal."]

    out += ["", "## 4. Proposed eval questions (need a human label)", "",
            f"{len(candidates)} typed question(s) not yet in any eval set, written to "
            "`insights/data/candidates.jsonl` with the current behaviour as a *suggested* label. "
            "Confirm or correct each, then add it to `evals/`. Nothing is added automatically.", ""]
    out += [f"- {said(r['q'])} → suggested `{('refuse' if r['now']['refused'] else 'answer')}:"
            f"{(r['now']['refused'] or r['now']['tools'])[0]}`" for r in candidates]

    changed = [r for r in rows if r["then"] and label(r["then"]) != label(r["now"])]
    out += ["", "## 5. Answers that changed since they were asked", ""]
    out += [f"- {said(r['q'])}: {label(r['then'])} → {label(r['now'])}" for r in changed] \
        or ["None (or the questions were logged before outcomes were recorded)."]

    def m(v):
        return "–".join(f"{float(x) / 1e6:g}M" if not isinstance(x, str) else x for x in v) if v else "?"
    out += ["", "## 6. Decision workbench: turns replayed on the current code", ""]
    if not wb:
        out.append("No workbench turns in these logs.")
    else:
        flagged = [t for t in wb if t["ignored_then"]]
        out.append(f"{len(wb)} turns. **{len(flagged)} gave a new budget that did not take effect then** "
                   "(a silent ignore: the person changed the budget and the screen did not).")
        if flagged:
            out.append("Replayed now: " + ("every one of them now moves the budget." if all(
                t["now"][0] != t["then"][0] for t in flagged) else "some still do not move the budget: see the flags."))
        forgot = [t for t in wb if t["lost_then"]]
        out.append(f"**{len(forgot)} turn(s) lost context**: part of the frame moved although the message "
                   "never mentioned it.")
        out += ["", "| Session | When | Said | Budget · leader then | Budget · leader now | Flag |", "|---|---|---|---|---|---|"]
        for t in wb:
            flag = ("ignored then" if t["ignored_then"] else "") + (" · still unread now" if t["unread_now"] else "")
            flag += " · lost: " + ", ".join(t["lost_then"]) if t["lost_then"] else ""
            out.append(f"| {t['session']} | {when(t['ts'])} | {said(t['q'])} | {m(t['then'][0])} · {t['then'][1] or '—'} | "
                       f"{m(t['now'][0])} · {t['now'][1] or '—'} | {flag.strip(' ·') or ''} |")
    out += health_section(rows, turns)
    return "\n".join(out) + "\n"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--file", help="Vercel logs as JSON lines, instead of pulling live")
    ap.add_argument("--since", default="24h")
    ap.add_argument("--collect", action="store_true", help="save new log lines to the archive and stop; run often")
    ap.add_argument("--brief", action="store_true", help="print the morning message instead of the summary")
    ap.add_argument("--trace", help="print one archived answer step by step, by its trace ID, and stop")
    ap.add_argument("--out", help="report path (default insights/reports/<date>.md)")
    args = ap.parse_args()

    if args.trace:
        for path in (ARCHIVE, TURNS):
            for r in map(json.loads, open(path) if os.path.exists(path) else ()):
                if clean_id(args.trace) and r.get("trace") == args.trace:
                    print(show({"event": "ask" if path == ARCHIVE else "converse", **r}))
                    return
        sys.exit("No archived answer has that trace ID.")

    lines = open(args.file).read().splitlines() if args.file else pull_vercel(args.since)
    rows, added = archive(parse(lines))
    turns, _ = archive(parse_workbench(lines), TURNS)
    votes, _ = archive(parse_feedback(lines), FEEDBACK, "trace")
    now = int(dt.datetime.now().timestamp() * 1000)
    if not args.file:
        with open(PULLS, "a") as f:
            f.write(f"{now}\n")
    if args.collect:
        return
    attach_feedback(rows, votes)
    attach_feedback(turns, votes)
    sessions, chains, demand, candidates, fallbacks = analyse(rows)

    os.makedirs(REPORTS, exist_ok=True)
    path = args.out or os.path.join(REPORTS, f"{dt.date.today()}.md")
    wb = review_workbench(turns)
    open(path, "w").write(report(rows, added, sessions, chains, demand, candidates, fallbacks, wb, turns))
    with open(os.path.join(DATA, "candidates.jsonl"), "w") as f:
        for r in candidates:
            f.write(json.dumps({"q": r["q"], "suggested": ("refuse:" + r["now"]["refused"][0])
                                if r["now"]["refused"] else "answer:" + r["now"]["tools"][0],
                                "status": "needs human label"}) + "\n")
    if args.brief:
        pulls = [int(l) for l in open(PULLS)] if os.path.exists(PULLS) else []
        print(brief(rows, turns, wb, chains, pulls, now), end="")
        return
    print(f"{len(rows)} questions · {len(chains)} rephrase chain(s) · {len(candidates)} candidate(s) · "
          f"{len(wb)} workbench turns, {sum(t['ignored_then'] for t in wb)} silently ignored then, "
          f"{sum(bool(t['lost_then']) for t in wb)} lost context · "
          f"{sum(r['helpful'] is False for r in [*rows, *turns])} marked not helpful → {path}")


if __name__ == "__main__":
    main()
