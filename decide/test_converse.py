"""
Tests for the conversation layer: it understands the decision-maker, and it never
writes a number the engine did not produce.

Run:  python decide/test_converse.py
"""
import os, sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from decide.converse import (converse, parse, parse_budget, numbers_in, allowed_numbers,  # noqa: E402
                             template_reply)

MESSAGES = [
    "I have 4-5 mil, want to be able to exit in 3 years, leave Expo out",
    "I have 1-2m budget, which is best?",
    "between 1 and 2 million, growth matters most",
    "under 2m, cheapest entry, off-plan only",
    "AED 1,500,000 to 2,000,000, stable and low risk",
    "will prices rise in Hayat next year? budget 4 to 5 million",
    "compare windsor house and south square",
    "why windsor house",
    "I have 30-40 million",
]


def test_budget_is_understood_in_the_ways_people_say_it():
    assert parse_budget("I have 4-5 mil") == [4e6, 5e6]
    assert parse_budget("1–2m budget") == [1e6, 2e6]
    assert parse_budget("between 1 and 2 million") == [1e6, 2e6]
    assert parse_budget("under 2m") == [0, 2e6]
    assert parse_budget("AED 1,500,000 to 2,000,000") == [1.5e6, 2e6]


def test_years_and_bedrooms_are_not_budgets():
    assert parse_budget("I want to exit in 3 years") is None
    assert parse_budget("a 2-3 bed apartment") is None


def test_a_single_amount_is_a_budget_up_to_that_amount():
    # Pavan, Dec: "I have 2 million" after a 4-5M question was ignored and Hayat stayed on screen
    for q in ["I have 2 million", "change budget to 2m", "AED 2,000,000", "my budget: 2M",
              "what if I had 2 million?", "I can spend 2m", "2m budget"]:
        assert parse_budget(q) == [1.5e6, 2e6], (q, parse_budget(q))
    assert parse_budget("3 million") == [2.25e6, 3e6]
    # the exact phrases from the live session, 10 Dec, that left the old frame on screen
    assert parse_budget("2 mil") == parse_budget("2 mil price") == [1.5e6, 2e6]
    assert parse_budget("4 mil budget") == [3e6, 4e6]
    assert parse_budget("2-3mi") == [2e6, 3e6]
    assert parse_budget("500k") == [375e3, 500e3]


def test_single_numbers_that_are_not_money_stay_out():
    for q in ["sell in 3 years", "a 2 bed", "top 3", "compare the 2 leaders", "50% resale"]:
        assert parse_budget(q) is None, q


def test_changing_the_budget_moves_the_answer():
    st, b = converse("I have 4-5 mil")
    assert b["leader"]["project"] == "Hayat"
    for q in ["I have 1.5 million", "change budget to 2m", "what about 1 to 2 million"]:
        st2, b2 = converse(q, st, {"leader": b["leader"]["project"], "holds": b["holds"], "frame": b["frame"]})
        assert b2["frame"]["budget"] != b["frame"]["budget"], q
        assert b2["leader"]["project"] != "Hayat", q
        assert "Changed: budget" in b2["reply"], q


def test_a_number_it_cannot_read_is_said_not_ignored():
    st, b = converse("I have 4-5 mil")
    _, b2 = converse("make it 2.5", st, {"leader": b["leader"]["project"], "holds": b["holds"], "frame": b["frame"]})
    assert "did not read a budget" in b2["reply"] and "AED 4M to 5M" in b2["reply"]


def test_one_option_is_not_called_a_settled_ranking():
    _, b = converse("I have 5-8 million")
    assert b["count"] == 1 and "nothing to rank it against" in b["reply"] and "settles" not in b["reply"]


def test_nothing_fits_still_reports_the_change_and_the_market_size():
    st, b = converse("I have 4-5 mil")
    _, b2 = converse("change budget to 9 million", st, {"leader": b["leader"]["project"], "holds": b["holds"],
                                                         "frame": b["frame"]})
    assert b2["reply"].startswith("Changed: budget") and "sales in this budget" in b2["reply"]


def test_a_named_developer_outside_the_frame_is_explained_not_dropped():
    # Pavan, 10 Dec: "hayat and expo" at 4-5M showed no Expo project and said nothing about why
    st, b = converse("I have 4-5 mil")
    _, b2 = converse("hayat and expo", st, {"leader": b["leader"]["project"], "holds": b["holds"], "frame": b["frame"]})
    assert "Expo City / Expo Living" in b2["reply"] and "none passes this frame" in b2["reply"]
    assert "Hayat ranks #1" in b2["reply"]


def test_why_a_project_ranks_is_answered_not_refused_as_causal():
    _, b = converse("I have 4-5 mil, why hayat")
    assert "causal" not in b["reply"] and "Hayat ranks #1" in b["reply"]


def test_why_prices_rose_is_still_refused():
    _, b = converse("why did prices rise in Dubai South? budget 1-2m")
    assert "causal" in b["reply"]


def test_under_a_budget_reads_up_to_not_zero():
    _, b = converse("Under 2M, best entry value")
    assert "up to AED 2M" in b["reply"] and "0M" not in b["reply"]


def test_the_exit_paragraph_is_not_repeated_on_a_follow_up():
    st, b = converse("I have 1-2m, I need to be able to sell in 3 years")
    _, b2 = converse("Compare Windsor House and Terra Woods", st,
                     {"leader": b["leader"]["project"], "holds": b["holds"], "frame": b["frame"]})
    assert "For selling later" in b["reply"] and "For selling later" not in b2["reply"]
    assert b2["exit"]["evidence"]          # still in the brief panel


def test_the_conversation_uses_the_same_objectives_as_the_evidence_view():
    from decide.converse import PRIORITY_WEIGHTS, PRESET_FOR
    from decide.engine import PRESETS
    for p, k in PRESET_FOR.items():
        assert PRIORITY_WEIGHTS[p] == PRESETS[k]["weights"], p
    _, b = converse("I have 1-2m, I need to be able to sell in 3 years")
    assert b["objectives"][0]["label"] == PRESETS["exit"]["label"]
    assert b["objectives"][0]["objective"] == PRESETS["exit"]["objective"]


def test_a_named_project_outside_the_frame_says_why():
    _, b = converse("I have 4-5 mil, what about expo valley views")
    assert "Expo Valley Views is not in this frame" in b["reply"]


def test_mandate_stage_and_priorities():
    st, _, _ = parse("leave Expo out, off-plan only, growth matters", {})
    assert st["frame"]["include_expo"] is False and st["frame"]["stage"] == "offplan"
    assert st["priorities"] == ["growth"]
    st2, _, _ = parse("also value", st)
    assert set(st2["priorities"]) == {"growth", "value"}


def test_every_number_in_a_reply_comes_from_the_engine():
    for msg in MESSAGES:
        _, b = converse(msg)
        stray = numbers_in(b["reply"]) - allowed_numbers(b)
        assert not stray, f"{msg!r} wrote numbers the engine did not produce: {stray}"


def test_a_generated_number_is_rejected_by_the_check():
    _, b = converse("I have 1-2m budget")
    assert numbers_in("Windsor House will return 17.3% a year") - allowed_numbers(b)


def test_weak_criteria_are_never_offered_as_reasons():
    _, b = converse("I have 4-5 mil, want to be able to exit in 3 years, leave Expo out")
    assert not any("resales" in w for w in b["leader"]["why"])   # Hayat has none


def test_it_never_picks():
    for msg in MESSAGES:
        _, b = converse(msg)
        assert "I don't pick" in b["reply"] or b["status"] == "none"
        assert "recommend" not in b["reply"].lower()


def test_forecasts_are_refused_before_answering():
    _, b = converse("will prices rise in Hayat next year? budget 4 to 5 million")
    assert b["reply"].startswith("Before anything else: forward-looking")


def test_a_what_if_reports_what_changed():
    st, b = converse("I have 1-2m, leave Expo out")
    _, b2 = converse("what if growth matters more?", st,
                     {"leader": b["leader"]["project"], "holds": b["holds"], "frame": b["frame"]})
    assert "Compared with before" in b2["reply"]
    assert b2["reply"].startswith("Changed: priority capital growth")


def test_exit_names_the_one_option_with_resale_evidence():
    _, b = converse("I have 4-5 mil, want to be able to exit in 3 years")
    assert [e["project"] for e in b["exit"]["evidence"]] == ["The Pulse Beachfront"]


def test_an_exit_question_is_answered_first_not_after_a_contradicting_ranking():
    # Pavan, 10 Dec, chip "I need to be able to sell in 3 years" at 1-2M: the reply put
    # Windsor House (no resales, off-plan) first and only then said another project had the evidence
    _, b = converse("I have 1-2m, I need to be able to sell in 3 years")
    r = b["reply"]
    assert r.index("Majestique Residence") < r.index("Windsor House")
    assert "your 3-year timeline" in r and "demand as a proxy" in r
    assert b["verify"][1].startswith("Handover date")


def test_exit_with_no_resale_evidence_says_so():
    _, b = converse("I have 1.5-2m, off-plan only, I need to resell")
    assert b["exit"]["evidence"] == [] and "none of the" in b["reply"]


def test_a_frame_nothing_fits_says_so():
    _, b = converse("I have 30-40 million")
    assert b["status"] == "none" and "No project passes" in b["reply"]


if __name__ == "__main__":
    import traceback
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
