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


# ── the optional Claude planner (no network: a stand-in client replies) ───
def with_claude(reply=None, stop="end_turn", first="thinking"):
    """Answer one question with a stand-in Claude and return the answer and the planner's trace."""
    import json                 # the anthropic package is optional, so a stand-in module replaces it
    from types import SimpleNamespace as NS
    from ask.tracing import trace
    blocks = ([NS(type="thinking", thinking="")] if first == "thinking" else []) + [NS(type="text", text=json.dumps(reply))]
    client = NS(messages=NS(create=lambda **k: NS(stop_reason=stop, content=blocks)))
    real, key, lines = sys.modules.get("anthropic"), os.environ.get("ANTHROPIC_API_KEY"), []
    sys.modules["anthropic"], os.environ["ANTHROPIC_API_KEY"] = NS(Anthropic=lambda **k: client), "stand-in"
    try:
        with trace("ask", out=lambda l, **k: lines.append(json.loads(l))):
            a = ask("Compare the two communities over 6 months")
    finally:
        sys.modules.pop("anthropic") if real is None else sys.modules.update(anthropic=real)
        os.environ.pop("ANTHROPIC_API_KEY") if key is None else os.environ.update(ANTHROPIC_API_KEY=key)
    return a, next(s for s in lines[0]["steps"] if s["step"] == "planner")


def call(tool, **kw):
    return {"tool": tool, **{k: kw.get(k) for k in ("area", "by", "months", "sort", "kind")}}


def test_a_reply_that_opens_with_a_thinking_block_is_read():
    # found 22 Dec: content[0] was read, so such a reply silently became a rules answer
    a, s = with_claude({"calls": [call("compare_communities", months=6)]})
    assert a["planner"] == "llm" and "fell_back" not in s


def test_a_claude_fallback_is_recorded_never_silent():
    for bad in (dict(reply={"calls": []}), dict(reply={"calls": [call("compare_trends")]}, stop="max_tokens")):
        a, s = with_claude(**bad)
        assert a["planner"] == "rules" and s["fell_back"] is True
    assert "fell_back" not in str(ask("compare them", planner="rules"))


def test_claude_can_never_pool_the_two_communities():
    a, s = with_claude({"calls": [call("price_trend")]})
    assert a["planner"] == "rules" and s["fell_back"] is True


def test_claude_is_told_about_every_tool():
    from ask.agent import PLANNER_PROMPT, TOOL_ARGS
    assert set(TOOL_ARGS) == set(tools.TOOLS)
    assert all(f"- {name}(" in PLANNER_PROMPT for name in tools.TOOLS)


def test_the_planner_grader_checks_inputs_and_not_only_the_tool():
    from evals.planner_test import matches
    want = [{"tool": "price_trend", "area": "EMAAR SOUTH", "months": 6}]
    assert matches([("price_trend", {"area": "EMAAR SOUTH", "months": 6})], want)
    assert not matches([("price_trend", {"area": "DUBAI CREEK HARBOUR", "months": 6})], want)
    assert not matches([("price_trend", {"area": "EMAAR SOUTH", "months": 24})], want)
    two = [("price_trend", {"area": a, "months": 6}) for a in ("EMAAR SOUTH", "DUBAI CREEK HARBOUR")]
    assert matches(two, [{"tool": "compare_trends", "months": 6}]) and not matches(two, want)
    # the extract is nine months long, so these two are the same answer
    assert matches([("price_trend", {"area": "EMAAR SOUTH", "months": 24})], [{"tool": "price_trend", "area": "EMAAR SOUTH", "months": 12}])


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
