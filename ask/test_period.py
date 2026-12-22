"""
Tests for reading dates: the period is read by code, whichever planner chose the tool.

Run:  python ask/test_period.py
"""
import os, sys
from datetime import datetime

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from ask import evidence as ev, tools
from ask.agent import ask, render
from ask.period import read_period

FIRST, LAST, TODAY = datetime(2026, 1, 2), datetime(2026, 9, 25), datetime(2026, 12, 22)


def span(q):
    p = read_period(q, FIRST, LAST, TODAY)
    return None if p is None or p.start is None else (f"{p.start:%m-%d}", f"{p.end:%m-%d}")


def test_named_months_and_quarters():
    for q, want in {
        "sales between January and March": ("01-02", "03-31"),
        "general picture from April through June?": ("04-01", "06-30"),
        "numbers next to each other for Jan to Jun.": ("01-02", "06-30"),
        "over the summer in DCH, June to August?": ("06-01", "08-31"),
        "top projects by no. of deals, may-sept": ("05-01", "09-25"),
        "which place had more sales in August": ("08-01", "08-31"),
        "psf, Q3": ("07-01", "09-25"), "biggest deal in the second quarter": ("04-01", "06-30"),
        "sales in the first half of the year": ("01-02", "06-30"), "Q1 2026 prices": ("01-02", "03-31"),
        "how did it do last summer": ("06-01", "08-31"), "sales in may": ("05-01", "05-31"),
        "the first three months of 2026": ("01-02", "03-31")}.items():
        assert span(q) == want, (q, span(q))


def test_open_ended_periods():
    for q, want in {
        "going up or down since January": ("01-02", "09-25"), "since the start of June": ("06-01", "09-25"),
        "i bought in february, price now is more or less than that time?": ("02-01", "09-25"),
        "sales before June": ("01-02", "05-31"), "sales until June": ("01-02", "06-30"),
        "sales after March": ("04-01", "09-25"), "from March onwards": ("03-01", "09-25"),
        "prices compared to March": ("03-01", "09-25")}.items():
        assert span(q) == want, (q, span(q))


def test_last_n_counts_back_from_the_end_of_the_data_and_says_so():
    for q, want in {
        "last 6 months": ("03-25", "09-25"), "past half a year": ("03-25", "09-25"),
        "these past four months?": ("05-25", "09-25"), "over the past 8 months": ("01-25", "09-25"),
        "last month": ("08-25", "09-25"), "past couple of months": ("07-25", "09-25"),
        "last 2 weeks": ("09-11", "09-25"), "trailing 10 mths": ("01-02", "09-25"),
        "for the last year pls": ("01-02", "09-25"), "past two years": ("01-02", "09-25")}.items():
        assert span(q) == want, (q, span(q))
    assert any("not from today" in n for n in read_period("last month", FIRST, LAST, TODAY).notes)
    assert any("starts 2 Jan 2026" in n for n in read_period("over 24 months", FIRST, LAST, TODAY).notes)


def test_exact_days():
    for q, want in {
        "deals from 15 march to 15 may": ("03-15", "05-15"), "between 1/6/2026 and 30/6/2026": ("06-01", "06-30"),
        "on or after 1 May 2026 in Emaar South": ("05-01", "09-25"), "since 5th June": ("06-05", "09-25"),
        "from June 10 to June 20": ("06-10", "06-20"), "sales on 3 March": ("03-03", "03-03"),
        "from 2026-04-10 to 2026-04-20": ("04-10", "04-20"), "week of 10 August": ("08-10", "08-16"), "1-15 June": ("06-01", "06-15"),
        "between 1 and 15 June": ("06-01", "06-15"), "mar 1st to mar 15th": ("03-01", "03-15"),
        "top 5 June sales": ("06-01", "06-30"), "june 3 bed sales": ("06-01", "06-30"),
        "creek harbour sales in agust": ("08-01", "08-31")}.items():
        assert span(q) == want, (q, span(q))


def test_words_that_are_not_a_period():
    for q in ("prices may rise", "I may buy", "sales volume by month", "monthly trend", "how many sales a month",
              "compare the two communities", "how many transactions in 2026", "which had more sales this year?",
              "2 bed under 2M", "4-5M, sell in 3 years", "which month was the busiest"):
        assert read_period(q, FIRST, LAST, TODAY) is None, q


def test_dates_outside_the_data_are_refused_not_swapped():
    for q in ("Creek Harbour sales in October", "compare the two communities in Q4", "Emaar South snapshot for 2025",
              "price trend in Creek Harbour last year", "Creek Harbour sales this month"):
        for name, data, e in ask(q, planner="rules")["results"]:
            assert name == "data_coverage" or (e.confidence == "INSUFFICIENT" and "2026" in e.refusals[0]), (q, name)


def test_a_refused_forecast_still_shows_the_closest_numbers():
    for q in ("Predict Creek Harbour prices for Q1 2027", "will Creek Harbour prices go up by December"):
        a = ask(q, planner="rules")
        assert a["scope_refusals"] and a["period"] is None and a["results"][0][2].confidence != "INSUFFICIENT", q


def test_a_date_that_cannot_be_read_is_said():
    for q in ("sales on 12/03", "sales on 45/45/2026", "sales during ramadan", "prices compared to last year"):
        p = read_period(q, FIRST, LAST, TODAY)
        assert p and p.start is None and p.notes, q
        assert any("whole period" in n for n in p.notes), q


def test_two_separate_periods_are_said_to_be_one_span():
    p = read_period("Q1 vs Q2", FIRST, LAST, TODAY)
    assert (p.start.month, p.end.month) == (1, 6) and any("one span" in n for n in p.notes)
    assert not any("one span" in n for n in read_period("March to June", FIRST, LAST, TODAY).notes)


def test_every_tool_answers_for_the_dates_asked():
    for q, tool in {"Compare the two communities from April to June": "compare_communities",
                    "price trend in both, April to June": "compare_trends",
                    "price trend in Creek Harbour April to June": "price_trend",
                    "what's going on in Emaar South April to June": "community_snapshot",
                    "off-plan vs ready in Emaar South April to June": "segment_breakdown",
                    "largest sales in Creek Harbour April to June": "notable_transactions"}.items():
        a = ask(q, planner="rules")
        name, _, e = a["results"][0]
        assert name == tool, (q, name)
        assert datetime(2026, 4, 1) <= e.window[0] and e.window[1] <= datetime(2026, 6, 30), (q, e.window)
        assert a["period"]["label"] == "1 Apr – 30 Jun 2026"
    df = tools.load()[0]
    n = ((df.area == "EMAAR SOUTH") & (df.date >= "2026-04-01") & (df.date <= "2026-06-30")).sum()
    assert ask("Emaar South April to June", planner="rules")["results"][0][1]["transactions"] == n


def test_a_one_month_trend_includes_the_month_before():
    d = ask("price trend in Creek Harbour in August", planner="rules")["results"][0][1]
    assert list(d["monthly_sales"]) == ["2026-07", "2026-08"]


def test_an_earlier_period_is_not_stale_and_a_short_trend_says_what_it_shows():
    # seen on the page: January was marked "326 days old", and a flat month counted as "opposite directions"
    ends = datetime(2026, 9, 26)
    e = ev.grade([500], (datetime(2026, 1, 2), datetime(2026, 1, 30)), "test", today=datetime(2026, 12, 22), data_ends=ends)
    assert e.confidence == "HIGH" and not e.caveats
    _, _, e = ask("price trend in both in August", planner="rules")["results"][0]
    assert any("Jul 2026 is shown too" in c for c in e.caveats) and not any("opposite" in c for c in e.caveats)
    assert "change over" not in render(ask("price trend in Creek Harbour in January", planner="rules"))


def test_a_full_month_is_not_called_partial():
    d = ask("sales volume by month in Creek Harbour until June", planner="rules")["results"][0][1]
    assert d["partial_month"] is None
    assert ask("sales volume by month in Creek Harbour", planner="rules")["results"][0][1]["partial_month"] == "2026-09"


def test_an_earlier_part_of_this_year_is_never_called_year_on_year():
    # live until 22 Dec: "last 6 months" compared with January to March and showed it as "+0.4% YoY"
    for q in ("Compare the two communities over the last 6 months", "Compare the two communities July to August"):
        _, d, e = ask(q, planner="rules")["results"][0]
        assert all(v["yoy_ppsf_pct"] is None for v in d.values()), q
        assert any("year-on-year not computed" in c for c in e.caveats)


if __name__ == "__main__":
    tests = [v for k, v in sorted(globals().items()) if k.startswith("test_")]
    failed = 0
    for t in tests:
        try:
            t(); print(f"  ok    {t.__name__}")
        except Exception as e:
            failed += 1; print(f"  FAIL  {t.__name__}: {type(e).__name__} {e}")
    print(f"\n{len(tests) - failed}/{len(tests)} passed")
    sys.exit(bool(failed))
