#!/usr/bin/env python3
"""
Three diagrams for presenting the demo, one idea each:

  docs/workbench_turn.svg   what happens between a typed message and the reply
  docs/sell_later.svg       "I need to sell in 3 years": shown, proxy, not in the data
  docs/loop_caught_it.svg   how the learning loop caught the 10 Dec silent-budget bug

    python docs/make_demo_diagrams.py

The first two run the real code, so their example numbers are what the product says today.
The third is a dated record of one session and is typed, not computed.
"""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from decide.converse import converse  # noqa: E402
from decide.engine import MIN_SALES  # noqa: E402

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


if __name__ == "__main__":
    workbench_turn()
    sell_later()
    loop_caught_it()
