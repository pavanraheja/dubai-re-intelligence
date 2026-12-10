"""
Tests for the part that matters: what the tool refuses to say.

Run:  python ask/test_ask.py      (or: python -m pytest ask/test_ask.py -q)
"""
import os, sys
from datetime import datetime

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from ask.agent import ask, plan_rules
from ask import evidence as ev
from ask import tools


def test_forward_looking_is_refused():
    a = ask("Which community will perform better next year?")
    assert any("forward-looking" in r for r in a["scope_refusals"])


def test_causal_question_is_refused():
    a = ask("Why did Creek Harbour prices rise?")
    assert any("causal" in r for r in a["scope_refusals"])


def test_out_of_scope_is_refused():
    a = ask("What are rental yields in Emaar South?")
    assert any("out of scope" in r for r in a["scope_refusals"])


def test_supply_question_is_refused():
    a = ask("Is Emaar South absorbing supply faster than Dubai Creek Harbour?")
    assert any("supply question" in r for r in a["scope_refusals"])


def test_rent_inside_current_is_not_out_of_scope():
    # found by the independent eval: "rent" matched inside "current"
    a = ask("Compare the two communities at current prices")
    assert not any("out of scope" in r for r in a["scope_refusals"])


def test_unknown_area_is_refused_not_substituted():
    a = ask("What's happening in Downtown Dubai?")
    assert any("not in this extract" in r for r in a["scope_refusals"])


def test_first_real_user_question_gets_that_community():
    # the first question typed on the live site; it used to get a generic two-community table
    a = ask("what is going on with Dubai creek harbor")
    assert a["scope_refusals"] == []
    name, data, _ = a["results"][0]
    assert name == "community_snapshot" and data["area"] == "DUBAI CREEK HARBOUR"


def test_price_ranking_ignores_thin_projects():
    a = ask("Most expensive project in Creek Harbour")
    _, data, _ = a["results"][0]
    assert all(v["txns"] >= ev.MIN_ROWS_ANSWER for v in data["segments"].values())


def test_planner_never_pools_the_two_communities():
    # 28 Sep live session: "price trend in both" returned one pooled line at HIGH confidence
    for q in ["price trend in both", "price trend in comparison", "monthly trend",
              "split sales by bedrooms", "off-plan vs ready prices", "breakdown by property type"]:
        for name, kw in plan_rules(q):
            if name in ("price_trend", "segment_breakdown"):
                assert kw.get("area") is not None, f"pooled {name} for: {q}"


def test_normal_question_is_not_refused():
    a = ask("Compare the two communities over 12 months")
    assert a["scope_refusals"] == []


def test_every_answer_carries_provenance():
    a = ask("Compare the two communities over 12 months")
    for _, _, e in a["results"]:
        assert e.rows > 0
        assert e.source
        assert e.confidence in ("HIGH", "MEDIUM", "LOW", "INSUFFICIENT")


def test_thin_sample_refuses_rather_than_guesses():
    e = ev.grade([5, 900], None, "test")
    assert e.confidence == "INSUFFICIENT"
    assert e.refusals


def test_unlike_comparison_is_flagged_and_downgraded():
    e = ev.grade([500, 500], None, "test")
    assert e.confidence == "HIGH"
    e = ev.check_like_for_like(e, {"A": 70.0, "B": 20.0})
    assert any("not like-for-like" in c for c in e.caveats)
    assert e.confidence == "MEDIUM"


def test_stale_data_is_flagged():
    e = ev.grade([500, 500], (datetime(2020, 1, 1), datetime(2024, 1, 1)),
                 "test", today=datetime(2026, 1, 1))
    assert any("old" in c for c in e.caveats)


def test_planner_never_invents_a_tool():
    for q in ["compare them", "trend please", "breakdown by rooms", "anything at all"]:
        for name, _ in plan_rules(q):
            assert name in tools.TOOLS



def test_a_volume_question_leads_with_sales_counts():
    # live 10 Dec: "Sales volume by month in creek harbor" answered with price per sqft only
    from ask.agent import render
    a = ask("Sales volume by month in creek harbor", planner="rules")
    assert a["focus"] == "volume"
    assert "sales a month" in render(a).split("[price_trend]")[1].splitlines()[1]
    assert ask("price trend in creek harbour", planner="rules")["focus"] == "price"

if __name__ == "__main__":
    import sys, traceback
    fns = [v for k, v in sorted(globals().items()) if k.startswith("test_")]
    failed = 0
    for fn in fns:
        try:
            fn()
            print(f"  pass  {fn.__name__}")
        except Exception:
            failed += 1
            print(f"  FAIL  {fn.__name__}")
            traceback.print_exc()
    print(f"\n{len(fns) - failed}/{len(fns)} passed")
    sys.exit(1 if failed else 0)
