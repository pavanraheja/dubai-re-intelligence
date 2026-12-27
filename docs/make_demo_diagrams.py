#!/usr/bin/env python3
"""
Diagrams for presenting the demo, one idea each:

  docs/workbench_turn.svg   what happens between a typed message and the reply
  docs/sell_later.svg       "I need to sell in 3 years": shown, proxy, not in the data
  docs/loop_caught_it.svg   how the learning loop caught the 10 Dec silent-budget bug
  docs/morning_brief.svg    what starts the morning brief, the work, the result

    python docs/make_demo_diagrams.py

The first two run the real code, so their example numbers are what the product says today.
The third is a dated record of one session and is typed, not computed. The fourth runs the
real brief on made-up visits, and says so.
"""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from decide.converse import converse  # noqa: E402
from decide.engine import MIN_SALES  # noqa: E402
from insights.review import brief  # noqa: E402

INK, MUTED, SURFACE, SOFT = "#16202a", "#5a6672", "#ffffff", "#f5f6f2"
GATE, WARN, OK = "#1d5b8f", "#a35a00", "#2f6b3a"
FONT = 'font-family="IBM Plex Sans, system-ui, -apple-system, Segoe UI, sans-serif"'


def esc(s):
    return str(s).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


class Svg:
    def __init__(self, w, h, label):
        self.w, self.h, self.o = w, h, []
        self.label = label

    def add(self, s):
        self.o.append(s)

    def text(self, x, y, s, size=12, color=INK, weight=400, anchor="start", italic=False):
        style = ' font-style="italic"' if italic else ""
        self.add(f'<text x="{x}" y="{y}" font-size="{size}" font-weight="{weight}" fill="{color}" '
                 f'text-anchor="{anchor}"{style}>{esc(s)}</text>')

    def lines(self, x, y, rows, size=12, color=INK, gap=None, anchor="start"):
        gap = gap or size + 5
        for i, r in enumerate(rows):
            self.text(x, y + i * gap, r, size, color, anchor=anchor)

    def box(self, x, y, w, h, stroke=INK, fill=SURFACE, width=1.2, dashed=False):
        dash = ' stroke-dasharray="5 4"' if dashed else ""
        self.add(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="8" fill="{fill}" '
                 f'stroke="{stroke}" stroke-width="{width}"{dash}/>')

    def arrow(self, x1, y1, x2, y2, color=INK):
        self.add(f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{color}" '
                 f'stroke-width="1.5" marker-end="url(#a)"/>')

    def save(self, name):
        head = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {self.w} {self.h}" '
                f'width="{self.w}" height="{self.h}" role="img" aria-label="{esc(self.label)}" {FONT}>'
                f'<defs><marker id="a" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" '
                f'markerHeight="7" orient="auto"><path d="M0,0 L10,5 L0,10 z" fill="{INK}"/></marker></defs>'
                f'<rect width="{self.w}" height="{self.h}" fill="{SURFACE}"/>')
        path = os.path.join(ROOT, "docs", name)
        open(path, "w").write(head + "".join(self.o) + "</svg>\n")
        print("wrote", os.path.relpath(path, ROOT))


def wrap(s, n):
    out, cur = [], ""
    for w in s.split():
        if len(cur) + len(w) + 1 > n and cur:
            out.append(cur)
            cur = w
        else:
            cur = (cur + " " + w).strip()
    return out + ([cur] if cur else [])


# ---------------------------------------------------------------- 1. one workbench turn
def workbench_turn():
    msg = "4-5M, hayat and expo, I need to sell in 3 years"
    st, b = converse(msg)
    f = b["frame"]
    n_scen = 2000
    s = Svg(1100, 470, "One workbench turn: the message is read and echoed back, the engine computes "
                       "every number from in-budget sales, a writer turns the brief into words and is "
                       "checked against it, and the person makes the call.")
    s.text(30, 34, "One turn in the decision workbench", 18, weight=700)
    s.text(30, 56, "Words can be generated. Numbers cannot: every figure in the reply comes from step 3.",
           13, MUTED)

    steps = [
        ("1  You type", INK, [f"“{msg}”"]),
        ("2  Read, and say how", GATE, [f"budget AED {f['budget'][0]}–{f['budget'][1]}",
                                       "priority: sell later",
                                       f"horizon: {b['horizon']} years" if b.get("horizon") else "",
                                       "names: Hayat, Expo City",
                                       "Can't read a budget? It says so."]),
        ("3  Engine", GATE, ["counts sales inside your budget",
                             f"needs ≥{MIN_SALES} sales to rank",
                             f"stress test: {n_scen:,} weightings",
                             "lists what the data can't say"]),
        ("4  Writer", INK, ["template by default;",
                            "Claude optional",
                            "a number not in the brief",
                            "→ falls back to template"]),
        ("5  You decide", OK, ["the tool never picks", "memo: your choice, why,",
                               "what would change your mind"]),
    ]
    x, y, w, h, gap = 30, 84, 196, 170, 20
    for i, (title, col, rows) in enumerate(steps):
        bx = x + i * (w + gap)
        s.box(bx, y, w, h, stroke=col, width=2 if col != INK else 1.2)
        s.text(bx + 12, y + 26, title, 14, col, 700)
        rows = [r for r in rows if r]
        wrapped = [l for r in rows for l in wrap(r, 27)]
        s.lines(bx + 12, y + 52, wrapped, 12, INK if i else MUTED, 18)
        if i < len(steps) - 1:
            s.arrow(bx + w + 2, y + h / 2, bx + w + gap - 2, y + h / 2)
    s.box(x + 2 * (w + gap) - 30, y + h + 10, w + 60, 26, stroke=GATE, fill=SOFT)
    s.text(x + 2 * (w + gap) + w / 2, y + h + 28, "brief (JSON): the only source of numbers",
           11, GATE, 600, "middle")

    # live reply excerpt
    ry = 318
    s.box(30, ry, 1040, 126, fill=SOFT, stroke=SOFT)
    s.text(46, ry + 24, "What it replied (generated by this script from the live code):", 12, MUTED, 600)
    reply = b["reply"].replace("Frame: ", "")
    first = reply.split(". ")
    excerpt = ". ".join(first[:7]).rstrip(".") + " \u2026"
    s.lines(46, ry + 48, wrap(excerpt, 150)[:4], 12, INK, 19)
    s.save("workbench_turn.svg")


# ---------------------------------------------------------------- 2. sell later
def sell_later():
    msg = "I have 1-2m, I need to be able to sell in 3 years"
    st, b = converse(msg)
    ex = b["exit"]
    lead, holds = b["leader"]["project"], b["holds"]
    # the verify list, minus the liquidity line (column 1 covers it); the reason after ":" is the same for all
    gaps = [g.split(":")[0] for g in b["verify"] if not g.startswith("Exit")][:4]
    s = Svg(1100, 330, "Answering 'I need to sell in 3 years': resale evidence shown first, demand used "
                       "as a labelled proxy, and what the data cannot show goes on the verify list.")
    s.text(30, 34, "“I need to sell in 3 years”: three kinds of answer, kept apart", 18, weight=700)
    s.text(30, 56, f"Example: budget AED 1M–2M, Dubai South. Generated from the live code.", 13, MUTED)

    cols = [
        ("SHOWN IN THE DATA", OK, "Resale evidence inside your budget",
         [f"{ex['with_evidence']} of {ex['count']} projects {'has' if ex['with_evidence'] == 1 else 'have'} resale or ready-unit sales in budget:"]
         + [f"• {e['project']} ({e['resale']} of {e['sales']} sales)" for e in ex["evidence"][:3]]
         + ["The rest have only first sales from the developer."]),
        ("A PROXY, LABELLED AS ONE", WARN, "Buyer demand in your budget",
         [f"Ranked on demand, {lead} comes first in {holds} of 2,000 weightings.",
          "Lots of buyers now is a sign it could sell later. It is not proof."]),
        ("NOT IN THE DATA: VERIFY", GATE, "Sales records can't show",
         [f"\u2022 {g}" for g in gaps] + ["These go on the verify list in the brief and the memo."]),
    ]
    x, y, w, h, gap = 30, 80, 336, 200, 16
    for i, (tag, col, title, rows) in enumerate(cols):
        bx = x + i * (w + gap)
        s.box(bx, y, w, h, stroke=col, width=2)
        s.text(bx + 14, y + 24, tag, 11, col, 700)
        s.text(bx + 14, y + 48, title, 15, INK, 700)
        ly = y + 76
        for r in rows:
            for l in wrap(str(r), 44):
                s.text(bx + 14, ly, l, 12)
                ly += 18
            ly += 6
    s.text(30, 310, "Order matters: the reply leads with what is shown, then the proxy, and the verify list "
                    "stays in the brief and the memo.", 12, MUTED, italic=True)
    s.save("sell_later.svg")


# ---------------------------------------------------------------- 3. the loop caught it
def loop_caught_it():
    s = Svg(1100, 330, "How the learning loop caught a silent bug: in a live session, 4 of 23 workbench "
                       "turns gave a budget that did not take effect; the loop replay flagged them, a "
                       "person turned them into tests, the fix shipped, and the replay now shows 0.")
    s.text(30, 34, "How the loop caught a silent bug (10 Dec 2026, one real session)", 18, weight=700)
    s.text(30, 56, "Unit tests only cover what I thought of. The loop replays what people actually typed.",
           13, MUTED)
    steps = [
        ("Live use", WARN, ["“2 mil”, “4 mil budget”", "were not read.",
                            "Screen still showed", "Hayat at 4–5M."]),
        ("Loop replays logs", GATE, ["insights/review.py", "replays each turn on", "current code.",
                                     "4 of 23 turns: budget", "given, not applied."]),
        ("Person reviews", INK, ["Each case becomes a", "test in", "decide/test_converse.py.",
                                 "Nothing changes itself."]),
        ("Fix", INK, ["Single amounts read", "(“2 mil” = 1.5–2M),", "echoed back; an",
                      "unread number is said."]),
        ("Replay again", OK, ["4 of 4 now move", "the budget.", "Shipped 10 Dec."]),
    ]
    x, y, w, h, gap = 30, 84, 196, 170, 20
    for i, (title, col, rows) in enumerate(steps):
        bx = x + i * (w + gap)
        s.box(bx, y, w, h, stroke=col, width=2 if col != INK else 1.2)
        s.text(bx + 12, y + 26, f"{i + 1}  {title}", 14, col, 700)
        s.lines(bx + 12, y + 54, rows, 12, INK, 18)
        if i < len(steps) - 1:
            s.arrow(bx + w + 2, y + h / 2, bx + w + gap - 2, y + h / 2)
    s.text(30, 290, "Why it matters: a parser that ignores input silently is worse than one that refuses. "
                    "The person never knows the answer is for a different question.", 12, MUTED, italic=True)
    s.save("loop_caught_it.svg")


# ---------------------------------------------------------------- morning brief
def morning_brief():
    hour = 3_600_000
    visit = lambda h, trace, **kw: {"ts": h * hour, "sid": "a" * 32, "trace": trace, "q": "example", "typed": True,
                                    "then": {"tools": ["x"], "refused": []}, **kw}
    rows = [visit(9, "7c1e40d2"), visit(9.1, "b92f6a08", helpful=False),
            visit(9.2, "15d3c7ee", then={"tools": ["x"], "refused": ["advice question"]})]
    awake = [m * hour // 3 for m in range(73) if not 48 < m < 60]
    message = brief(rows, [], [], [], awake, 24 * hour).splitlines()
    s = Svg(1100, 350, "The morning brief. A schedule starts it; the loop replays yesterday's questions and "
                       "workbench turns on current code; a short message names what went wrong with trace IDs "
                       "and one next step; a person decides.")
    s.text(30, 34, "The morning brief: it finds the problem, a person decides", 18, weight=700)
    s.text(30, 56, "The message is the real code's output, run on made-up visits.", 13, MUTED)
    y, h = 80, 200
    s.box(30, y, 200, h, stroke=GATE, width=2)
    s.text(44, y + 26, "1  What starts it", 14, GATE, 700)
    s.lines(44, y + 54, ["Every 20 minutes: save", "the logs (they expire", "after one hour).", "", "Every morning, 08:30:", "write the brief."], 12, INK, 18)
    s.box(252, y, 210, h)
    s.text(266, y + 26, "2  The work", 14, INK, 700)
    s.lines(266, y + 54, ["Replay each question on", "current code. Put errors", "and \u201cNo\u201d votes first.", "Check workbench turns", "kept their budget.", "Note time not watched."], 12, INK, 18)
    s.box(484, y, 400, h, stroke=OK, width=2)
    s.text(498, y + 26, "3  The result: one message", 14, OK, 700)
    lines = [w for m in message for w in wrap(m, 58)]
    s.lines(498, y + 54, lines, 12, INK, 18)
    s.box(906, y, 164, h, stroke=WARN, width=2)
    s.text(920, y + 26, "4  Person decides", 14, WARN, 700)
    s.lines(920, y + 54, ["Opens the trace,", "fixes the rule,", "approves the test.", "", "The brief can't", "change anything."], 12, INK, 18)
    for x in (232, 464, 886):
        s.arrow(x, y + h / 2, x + 18, y + h / 2)
    s.text(30, 312, "It sends counts and trace IDs, never what a visitor typed. It stays quiet when nobody came, "
                    "and says so when it wasn't watching.", 12, MUTED, italic=True)
    s.save("morning_brief.svg")

# ---------------------------------------------------------------- 4. system map
def system_map():
    """Interfaces → agents → code that computes → data, with the loop and its human gate."""
    s = Svg(1100, 600, "System map. Three interfaces: Ask, Decision workbench, Evidence view. Behind Ask: "
                       "refusal gate, then planner, then tools. Behind the workbench: conversation layer, "
                       "engine, writer. Tools and engine read the versioned registry extract. Logs feed the "
                       "learning loop, which proposes eval cases that a person approves before the grader "
                       "and tests gate the next deploy. Models may only choose a tool or phrase a reply.")
    s.text(30, 34, "How it fits together", 18, weight=700)
    s.text(30, 56, "Blue = may use a model (off on the live site). Black = plain code. "
                   "Every number comes from the green boxes.", 13, MUTED)
    cols = [(30, "INTERFACES"), (270, "AGENTS: CHOOSE, READ, PHRASE"), (560, "CODE THAT COMPUTES"),
            (830, "DATA")]
    for x, t in cols:
        s.text(x, 86, t, 11, MUTED, 700)

    def node(x, y, w, h, title, sub, col=INK, width=1.2):
        s.box(x, y, w, h, stroke=col, width=width)
        s.text(x + 12, y + 22, title, 13, col, 700)
        s.lines(x + 12, y + 40, sub, 11, MUTED, 15)

    # interfaces
    node(30, 100, 200, 70, "Ask  /", ["a question about Emaar South", "or Dubai Creek Harbour"])
    node(30, 200, 200, 70, "Decision workbench  /decide", ["budget + objective in words", "\u2192 brief + memo"])
    node(30, 300, 200, 70, "Evidence view", ["objectives, sliders, full table,", "stress test, memo"])
    # agents
    node(270, 100, 120, 70, "Refusal gate", ["rules only,", "runs first"], INK, 2)
    node(410, 100, 120, 70, "Planner", ["names 1 of 7", "tools"], GATE)
    node(270, 200, 150, 70, "Conversation layer", ["reads budget, objective,", "names; says how"])
    node(400, 285, 115, 60, "Writer", ["template; numbers", "checked vs brief"], GATE)
    # compute
    node(560, 100, 230, 70, "Tools (pandas)", ["7 tools; every number", "with basis + confidence"], OK, 2)
    node(560, 200, 230, 170, "Decision engine", ["eligibility (30+ sales, 25% in budget)",
                                                  "7 factors \u2192 percentiles", "\u00d7 objective weights (5 presets)",
                                                  "stress test: 2,000 weightings", "verify list: what data can't say"],
         OK, 2)
    # data
    node(830, 100, 240, 70, "Two-community extract", ["3,974 DLD sales, Jan\u2013Sep 2026", "versioned CSV"])
    node(830, 200, 240, 70, "Dubai South extract", ["13,240 sales, 93 project groups", "versioned CSV"])
    node(830, 300, 240, 70, "Data pipeline", ["pipeline/: pulls DLD open data,", "lists every dropped row"])
    # arrows (left to right)
    for y in (135,):
        s.arrow(232, y, 268, y); s.arrow(392, y, 408, y); s.arrow(532, y, 558, y); s.arrow(792, y, 828, y)
    s.arrow(232, 235, 268, 235); s.arrow(422, 235, 558, 235); s.arrow(792, 235, 828, 235)
    # engine → brief → writer → reply back to the workbench
    s.arrow(558, 315, 517, 315, GATE)
    s.text(537, 308, "brief", 10, GATE, anchor="middle")
    s.add(f'<polyline points="400,315 250,315 250,274" fill="none" stroke="{GATE}" stroke-width="1.5" marker-end="url(#a)"/>')
    s.text(325, 308, "reply", 10, GATE, anchor="middle")
    # evidence view reads the engine directly
    s.add(f'<polyline points="232,358 558,358" fill="none" stroke="{INK}" stroke-width="1.5" marker-end="url(#a)"/>')
    s.add(f'<line x1="950" y1="298" x2="950" y2="272" stroke="{INK}" stroke-width="1.5" marker-end="url(#a)"/>')
    s.text(30, 390, "The brief (JSON) is the only source of numbers for the writer; any number it adds \u2192 template.",
           11, MUTED, italic=True)

    # learning loop band
    y = 420
    s.box(30, y, 1040, 150, fill=SOFT, stroke=SOFT)
    s.text(46, y + 24, "HOW IT IMPROVES: nothing changes itself", 11, MUTED, 700)
    steps = [("Logs", ["one line per question", "and workbench turn"]),
             ("Learning loop", ["replays on current code;", "a brief each morning"]),
             ("Person approves", ["every new eval label", "(the human gate)"]),
             ("Evals + tests", ["138 questions, 103 tests;", "missed refusals = 0"]),
             ("Deploy", ["merged PR, then CLI;", "rollback is one command"])]
    for i, (t, sub) in enumerate(steps):
        bx = 46 + i * 204
        col = WARN if t == "Person approves" else INK
        s.box(bx, y + 40, 180, 90, stroke=col, width=2 if col == WARN else 1.2)
        s.text(bx + 12, y + 64, t, 13, col, 700)
        s.lines(bx + 12, y + 84, sub, 11, MUTED, 15)
        if i < len(steps) - 1:
            s.arrow(bx + 182, y + 85, bx + 202, y + 85)
    s.text(30, 592, "Skills (AGENTS.md \u2192 skills/) are the written procedures any AI coding agent follows: "
                    "answer via code, evals first, refresh data, review the loop.", 11, MUTED, italic=True)
    s.save("system_map.svg")


if __name__ == "__main__":
    workbench_turn()
    sell_later()
    loop_caught_it()
    morning_brief()
    system_map()
