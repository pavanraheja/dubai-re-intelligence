"""
Reads the dates in a question: "January to March", "Q3", "since June", "last 6 months".

Code does this, not the planner, so the rules and Claude get the same dates and neither can pick
the wrong ones. (22 Dec planner test: the rules ignored dates; Claude read "January to March" as
"the last 3 months".) What was read is shown with the answer. A date that can't be read, or that
the data doesn't cover, is said, never swapped for another period in silence.
"""
import re
from dataclasses import dataclass, field
from datetime import datetime

import pandas as pd

MONTH = (r"jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|june?|july?|aug(?:ust)?|sept?(?:ember)?|"
         r"oct(?:ober)?|nov(?:ember)?|dec(?:ember)?")
NAMES = ["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"]
NTH = {"first": 1, "1st": 1, "second": 2, "2nd": 2, "third": 3, "3rd": 3, "fourth": 4, "4th": 4}
WORDS = {"a": 1, "an": 1, "one": 1, "two": 2, "couple of": 2, "couple": 2, "three": 3, "few": 3, "four": 4, "five": 5,
         "six": 6, "seven": 7, "eight": 8, "nine": 9, "ten": 10, "eleven": 11, "twelve": 12}
N = r"\d{1,3}|" + "|".join(sorted(WORDS, key=len, reverse=True))
UNIT = r"day|week|wk|month|mth|mo|quarter|year|yr"

TYPOS = {"agust": "august", "augst": "august", "febuary": "february", "feburary": "february", "janurary": "january",
         "janury": "january", "septmber": "september", "setember": "september"}
TH = r"(?:st|nd|rd|th)"
NUMERIC = re.compile(r"\b(\d{1,2})[/.](\d{1,2})[/.](20\d\d)\b")          # day first, as written in Dubai
DAYS_OF = re.compile(rf"\b(\d{{1,2}}){TH}?\s?(?:-|–|to|and)\s?(\d{{1,2}}){TH}?(?: of)? ({MONTH})\b")     # "1-15 June"
POINT = re.compile(rf"\b(?:(?:(?P<d>\d{{1,2}})(?P<th>{TH})?(?: of)? )?(?P<month>{MONTH})"
                   rf"(?: (?P<d2>\d{{1,2}}){TH}?(?! ?(?:bed|br|b/r|month|deal|sale)))?|(?P<iso>20\d\d-\d\d-\d\d)|q(?P<q>[1-4])|quarter (?P<q2>[1-4])|(?P<nq>{'|'.join(NTH)}) quarter|"
                   rf"h(?P<h>[12])|(?P<nh>first|1st|second|2nd) half|(?P<summer>summer)|"
                   rf"first (?P<fn>{N}) months)\b\.?(?:(?: of)?(?: the year)?,?\s*(?P<y>20\d\d)\b)?|\b(?P<year>20[12]\d)\b(?!-)")
# A number before a month is a day when it reads like one: "from 5 June", "5th June", but not "top 5 June sales"
DAY_BEFORE = re.compile(r"\b(from|to|and|since|on|after|before|until|till|between|by|of)\s$")
PART = re.compile(r"\b(mid|early|late|week (of|in)|(start|beginning|end) of)[\s-]$")
# "may" is also a verb: a month only next to a date word, a year or a range
MAY_BEFORE = re.compile(r"(\b(in|since|from|during|for|of|until|till|to|through|between|before|after|by|vs|last|early|late)\s+|\w\s?[-–]\s?)$")
MAY_AFTER = re.compile(r"\s*([-–]|(to|through|until|vs|20\d\d)\b)")
RANGE = re.compile(r"\s*(-|–|—|to|through|thru|until|till|up to)\s*(the )?(end of )?\s*")
RELATIVE = re.compile(rf"\b(?P<half>half (?:a )?year)\b|(?P<pre>\b(?:last|past|previous|trailing|latest|recent)\s+)?"
                      rf"(?<!next )\b(?P<n>{N})[\s-]*(?P<unit>{UNIT})s?\b|"
                      rf"(?P<the>\b(?:the|this) )?\b(?P<which>last|past|previous|latest)\s+(?P<unit2>{UNIT})\b")
UNREAD = re.compile(r"\b(\d{1,2}[/.]\d{1,2}|\d{4}-\d\d(-\d\d)?|ramadan|eid|spring|autumn|winter|quarter|yesterday)\b")
DAYS = {"day": 1, "week": 7, "wk": 7}
MONTHS = {"month": 1, "mth": 1, "mo": 1, "quarter": 3, "year": 12, "yr": 12}


@dataclass
class Period:
    start: datetime = None          # None: no dates could be read, so the tool shows the whole period
    end: datetime = None
    notes: list = field(default_factory=list)
    outside: str = ""               # why nothing can be shown, when the data doesn't cover the dates

    @property
    def label(self):
        a, b = self.start, self.end
        if a and a.date() == b.date():
            return _day(a)
        return "" if a is None else f"{a.day} {a:%b}{'' if a.year == b.year else f' {a.year}'} – {b.day} {b:%b} {b.year}"


def _day(d):
    return f"{d.day} {d:%b} {d.year}"


def _points(q, year):
    """Every month, quarter, half, summer or year named: (start, end, match, had its own year)."""
    out = []
    for m in POINT.finditer(q):
        g = m.groupdict()
        if g["month"] == "may" and not g["y"] and not g["d"] and not MAY_BEFORE.search(q[:m.start()]) and not MAY_AFTER.match(q[m.end():]):
            continue
        if g["iso"]:
            d = pd.to_datetime(g["iso"], errors="coerce")
            out += [(d, d, m)] if pd.notna(d) else []
            continue
        y = int(g["y"] or g["year"] or year)
        day = int(g["d2"] or (g["d"] if g["th"] or DAY_BEFORE.search(q[:m.start()]) else 0) or 0) if g["month"] else 0
        if day:
            d = pd.to_datetime(f"{y}-{NAMES.index(g['month'][:3]) + 1:02}-{day:02}", errors="coerce")
            if pd.notna(d):
                out.append((d, d, m))
                continue
        if g["month"]:
            a = b = NAMES.index(g["month"][:3]) + 1
        elif g["q"] or g["q2"] or g["nq"]:
            a = 3 * int(g["q"] or g["q2"] or NTH[g["nq"]]) - 2; b = a + 2
        elif g["h"] or g["nh"]:
            a = 6 * int(g["h"] or NTH[g["nh"]]) - 5; b = a + 5
        elif g["fn"]:
            a, b = 1, min(WORDS.get(g["fn"]) or int(g["fn"]), 12)
        else:
            a, b = (6, 8) if g["summer"] else (1, 12)
        out.append((pd.Timestamp(y, a, 1), pd.Timestamp(y, b, 1) + pd.offsets.MonthEnd(0), m))
    named = [p for p in out if not p[2]["summer"] and not p[2]["year"]]
    return named or out                             # "over the summer, June to August" is June to August


def _named(q, first, last, notes):
    pts = _points(q, last.year)
    if not pts or all(p[2]["year"] and p[0].year == last.year for p in pts):
        return None                                  # "in 2026" is everything the data has
    (a, b, m), (_, z, w) = pts[0], pts[-1]
    before = q[:m.start()]
    if len(pts) == 1:
        if re.search(r"\b(compared (to|with)|than|vs|versus|since|from|on or after)\s+(the )?((start|beginning|end) of )?$", before) \
                or re.search(r"\b(now|today|since then|onwards?)\b", q[m.end():]):
            return a, max(last, b)
        if re.search(r"\bafter\s+$", before):
            return b + pd.Timedelta(days=1), max(last, pd.Timestamp(b.year, 12, 31))
        if re.search(r"\bbefore\s+$", before):
            return min(first, a - pd.Timedelta(days=1)), a - pd.Timedelta(days=1)
        if re.search(r"\b(on or before|until|till|up to|through|by)\s+(the )?(end of )?$", before):
            return min(first, b), b
        if re.search(r"\bweek of $", before) and a == b:
            return a, a + pd.Timedelta(days=6)
        if PART.search(before):
            notes.append("dates are read to the whole month here, not part of it")
        return a, b
    gap = q[m.end():pts[1][2].start()]
    joined = RANGE.fullmatch(gap) or (re.fullmatch(r"\s*and\s*", gap) and re.search(r"\bbetween\s+$", before))
    if a > z:                                        # "Nov to Feb 2026"
        a = a - pd.DateOffset(years=1)
    if len(pts) > 2 or not joined:
        a, z = min(p[0] for p in pts), max(p[1] for p in pts)
        notes.append("you named separate dates; these are shown as one span, not compared with each other")
    return a, z


def _relative(q, last, notes, today):
    if re.search(r"\bthis (week|month|quarter)\b", q):
        return pd.Timestamp(today.year, today.month, 1), pd.Timestamp(today)
    for m in RELATIVE.finditer(q):
        n, unit = m["n"], m["unit"] or m["unit2"]
        if n and not n.isdigit() and not m["pre"]:
            continue
        if n and unit in ("year", "yr") and re.search(r"\bin $", q[:m.start()]):
            continue                                 # "sell in 3 years" is a plan, "sales a month" a rate
        if m["which"] == "last" and unit in ("year", "yr") and not m["the"]:
            if re.search(r"\b(than|to|with|vs|versus|over|from)\s+$", q[:m.start()]):
                notes.append("last year isn't in this data, so nothing is compared with it. This shows the whole period")
                return None
            return pd.Timestamp(today.year - 1, 1, 1), pd.Timestamp(today.year - 1, 12, 31)
        count = 6 if m["half"] else (WORDS.get(n) or int(n)) if n else 1
        unit = "month" if m["half"] else unit
        notes.append(f"counted back from {_day(last)}, where the data ends, not from today")
        back = pd.DateOffset(days=count * DAYS[unit]) if unit in DAYS else pd.DateOffset(months=count * MONTHS[unit])
        return pd.Timestamp(last) - back, last
    return None


def read_period(question, first, last, today=None):
    """The period a question asks for, cut to what the data covers. None when it names no dates."""
    q, notes, today = " ".join(question.lower().split()), [], today or datetime.now()
    for wrong, right in TYPOS.items():
        q = re.sub(rf"\b{wrong}\b", right, q)
    q = DAYS_OF.sub(r"\1th \3 to \2th \3", q)
    slashes = NUMERIC.search(q)
    q = NUMERIC.sub(lambda m: f"{m[3]}-{int(m[2]):02}-{int(m[1]):02}", q)
    got = _named(q, first, last, notes) or _relative(q, last, notes, today)
    if got is None:
        if not notes and UNREAD.search(q):
            notes.append("I couldn't read the dates in this question. This shows the whole period. "
                         "Months, quarters and \"last 3 months\" all work")
        return Period(notes=notes) if notes else None
    a, z = got
    if a > last or z < first:
        p = Period(a, z)
        p.outside = f"no sales here for {p.label}: the data runs from {_day(first)} to {_day(last)}"
        return p
    if a < pd.Timestamp(first.year, first.month, 1):
        notes.append(f"the data starts {_day(first)}, so anything earlier is missing")
    if z > last:
        notes.append(f"the data ends {_day(last)}, so the period stops there")
    if slashes:
        notes.append("dates are read as day/month/year")
    return Period(pd.Timestamp(max(a, first)).to_pydatetime(), pd.Timestamp(min(z, last)).to_pydatetime(), notes)
