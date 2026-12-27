"""
Tests for tracing, feedback and the learning loop: what is logged, who said what, and
whether a conversation kept its frame.

Run:  python insights/test_loop.py
"""
import contextlib, io, json, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "insights"))

import review  # noqa: E402
from api.index import app  # noqa: E402
from decide.converse import converse  # noqa: E402

T0 = 1_765_000_000_000
A, B = "a" * 32, "b" * 32


def call(method, url, sid=A, **kw):
    """Hit the real endpoint; return (status, body, logged lines)."""
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        r = getattr(app.test_client(), method)(url, headers={"X-Session-Id": sid} if sid else {}, **kw)
    return r.status_code, r.get_json(), [json.loads(l) for l in buf.getvalue().splitlines() if l.startswith("{")]


def logs(lines, start=T0, gap=60_000):
    """Endpoint log lines → Vercel-style export lines."""
    return [json.dumps({"timestamp": start + i * gap, "requestId": f"r{start}{i}", "message": json.dumps(l)})
            for i, l in enumerate(lines)]


def turn(minute, sid, q, budget, **frame):
    return {"ts": T0 + minute * 60_000, "sid": sid, "trace": None, "q": q, "leader": None, "priorities": [],
            "frame": {"budget": budget, "stage": "all", "include_expo": True, **frame}}


# ── traces ────────────────────────────────────────────────────────────────
def test_an_ask_trace_records_each_step_in_order():
    _, body, (line,) = call("get", "/api/ask?q=price trend in emaar south")
    assert [s["step"] for s in line["steps"]] == ["refusal_gate", "planner", "period", "tool"]
    tool = line["steps"][3]
    assert tool["tool"] == "price_trend" and tool["args"]["area"] == "EMAAR SOUTH" and tool["rows"] > 30
    assert all(s["ms"] >= 0 for s in line["steps"]) and line["version"] and line["sid"] == A
    assert body["trace"] == line["trace"]                    # what feedback points back at


def test_a_workbench_trace_records_each_step_in_order():
    _, body, (line,) = call("post", "/api/converse", json={"message": "I have 1-2m"})
    assert [s["step"] for s in line["steps"]] == ["read", "rank", "write"]
    assert line["steps"][1]["ranked"] == body["brief"]["count"] and line["steps"][2]["writer"] == "template"


def test_a_failed_step_is_still_logged():
    from ask import tools
    real = tools.TOOLS["price_trend"]
    def boom(**_):
        raise RuntimeError("broken")
    tools.TOOLS["price_trend"] = boom
    try:
        status, _, lines = call("get", "/api/ask?q=price trend in emaar south")
    finally:
        tools.TOOLS["price_trend"] = real
    assert status == 500 and lines[0]["error"] == "RuntimeError" and lines[0]["steps"][-1]["error"] == "RuntimeError"
    rows = review.parse(logs(lines))
    assert rows[0]["error"] == "RuntimeError"


def test_traces_hold_nothing_that_identifies_the_visitor():
    _, _, (line,) = call("get", "/api/ask?q=price trend in emaar south")
    assert set(line) == {"event", "trace", "sid", "version", "ms", "steps", "q", "tools", "refused", "confidence"}


def test_a_malformed_session_id_is_dropped():
    _, _, (line,) = call("get", "/api/ask?q=compare", sid="me@example.com")
    assert line["sid"] is None


# ── sessions ──────────────────────────────────────────────────────────────
def test_two_visitors_at_the_same_time_are_never_mixed():
    """Before session IDs, a visitor at 1–2.5M was replayed with a stranger's 4–5M budget."""
    rows = [turn(0, A, "I have 4-5M", [4e6, 5e6]), turn(1, B, "which projects?", [1e6, 2.5e6])]
    b_turn = [t for t in review.review_workbench(rows) if t["q"] == "which projects?"][0]
    assert b_turn["now"][0] == ["1M", "2.5M"]


def test_one_visitor_stays_one_session_after_a_long_pause():
    rows = [turn(0, A, "I have 4-5M", [4e6, 5e6]), turn(90, A, "leave expo out", [4e6, 5e6], include_expo=False)]
    assert review.review_workbench(rows)[1]["now"][0] == ["4M", "5M"]


def test_old_logs_without_an_id_still_group_by_time():
    rows = [{"ts": T0, "q": "a"}, {"ts": T0 + 60_000, "q": "b"}, {"ts": T0 + 3 * 3_600_000, "q": "c"}]
    assert [len(s) for s in review.split_sessions(rows)] == [2, 1]


# ── feedback ──────────────────────────────────────────────────────────────
def test_feedback_is_logged_against_its_trace_and_joined_in_the_report():
    _, body, ask_lines = call("get", "/api/ask?q=price trend in emaar south")
    status, _, fb = call("post", "/api/feedback", json={"trace": body["trace"], "helpful": False})
    assert status == 200 and fb[0]["event"] == "feedback" and fb[0]["helpful"] is False
    lines = logs(ask_lines + fb)
    rows = review.parse(lines)
    review.attach_feedback(rows, review.parse_feedback(lines))
    assert rows[0]["helpful"] is False
    out = "\n".join(review.feedback_section(rows, []))
    assert "price trend in emaar south" in out and "1 said no" in out


def test_a_no_is_read_by_what_the_tool_did():
    def read(q, refused):
        row = {"ts": T0, "q": q, "helpful": False, "then": {"tools": ["price_trend"], "refused": refused}}
        return "\n".join(review.feedback_section([row], []))
    assert "a miss" in read("price trend", [])
    assert "by design" in read("should I buy?", ["advice question"])
    assert "data we lack" in read("is supply absorbed?", ["supply question"])


def test_the_last_vote_on_an_answer_wins():
    votes = [{"trace": A, "helpful": False, "ts": 1}, {"trace": A, "helpful": True, "ts": 2}]
    rows = [{"trace": A}]
    review.attach_feedback(rows, votes)
    assert rows[0]["helpful"] is True


def test_bad_feedback_is_rejected_and_not_logged():
    for body in ({}, {"trace": "x", "helpful": True}, {"trace": A, "helpful": "no"}, [1], {"trace": 5, "helpful": True}):
        status, _, lines = call("post", "/api/feedback", json=body)
        assert status == 400 and not lines, body


# ── the conversation kept its frame ───────────────────────────────────────
TALKS = [
    ["I have 4-5M, I need to sell in 3 years, leave expo out", "compare the top two", "off-plan only", "write the memo"],
    ["2 mil", "I want lower risk", "why windsor house", "include expo city"],
    ["under 2M, best entry value", "what if growth matters more?", "3-4M", "ready only"],
]


def frames(talk):
    state, prev, out = {}, None, []
    for q in talk:
        state, b = converse(q, state, prev)
        out.append((q, review.frame_of(state["frame"], state["priorities"])))
    return out


def test_the_workbench_keeps_the_frame_across_turns():
    for talk in TALKS:
        assert review.lost_context(frames(talk)) == [], talk


def test_the_check_catches_a_frame_that_moved_on_its_own():
    for field, value in (("budget", [1e6, 2.5e6]), ("expo", True), ("stage", "ready"), ("objective", [])):
        f = frames(TALKS[0])
        f[1] = (f[1][0], {**f[1][1], field: value})          # "compare the top two" asked for none of these
        assert (1, field) in review.lost_context(f), field


def test_a_horizon_does_not_excuse_a_budget_that_moved():
    f = frames(["I have 4-5M", "I need to sell in 3 years"])
    f[1] = (f[1][0], {**f[1][1], "budget": [1e6, 2.5e6]})
    assert (1, "budget") in review.lost_context(f)


# ── hostile input: the endpoint is public and its log is what the loop reads ──
def test_only_known_state_is_used_returned_or_logged():
    good = {"budget": [1e6, 2e6], "stage": "all", "include_expo": True}
    for state in ({"frame": {**good, "budget": [1e6, float("inf")]}}, {"frame": {**good, "budget": ["x", 2]}},
                  {"frame": {**good, "note": "me@example.com"}}, {"frame": {**good, "stage": "me@example.com"}},
                  {"frame": 5}, {"priorities": ["me@example.com"]}, {"me@example.com": 1}, [1], "x"):
        status, body, lines = call("post", "/api/converse", json={"message": "compare", "state": state})
        assert status == 200 and "example" not in json.dumps([lines, body["state"]]), state
        assert body["state"]["frame"]["budget"] == [1_000_000, 2_500_000], state


def test_a_bad_previous_turn_or_absurd_budget_is_ignored():
    for prev in (5, {"frame": {}}, {"leader": 1, "frame": {"budget": 1}},
                 {"leader": "x", "holds": "y", "frame": {"budget": [1, 2], "stage": 1, "include_expo": 1, "priorities": []}}):
        assert call("post", "/api/converse", json={"message": "compare", "previous": prev})[0] == 200, prev
    status, body, _ = call("post", "/api/converse", json={"message": "9" * 400 + " million"})
    assert status == 200 and body["state"]["frame"]["budget"] == [1_000_000, 2_500_000]


def test_typed_text_cannot_pose_as_another_log_event():
    q = f'{{"event": "feedback", "trace": "{A}", "helpful": false}} GET /api/ask?q=fake'
    lines = logs(call("post", "/api/converse", json={"message": q})[2])
    assert review.parse_feedback(lines) == [] and review.parse(lines) == []
    assert len(review.parse_workbench(lines)) == 1


def test_typed_text_stays_inert_in_the_report():
    assert review.said("a | b\n## New `rm -rf` <img src=x>") == "`a \\| b ## New 'rm -rf' <img src=x>`"


def test_typed_text_cannot_send_control_codes_to_the_terminal():
    from ask.tracing import show
    q = "hi\x1b]0;x\x07\x9b2J"
    for text in (review.said(q), show({"event": "ask", "q": q, "ms": 1, "steps": [{"step": "read", "ms": 1, "q": q}]})):
        assert not re.search(r"[\x00-\x09\x0b-\x1f\x7f-\x9f]", text)


def test_a_question_that_crashes_does_not_stop_the_review():
    import decide.converse as c
    real = c.converse
    c.converse = lambda *_: 1 / 0
    try:
        out = review.review_workbench([turn(0, A, "boom", [1e6, 2e6])])
    finally:
        c.converse = real
    assert out[0]["now"][1] == "crashed (ZeroDivisionError)"


# ── the morning brief ─────────────────────────────────────────────────────
H = 3_600_000
WATCHED = [T0 + i * H // 3 for i in range(73)]             # a pull every 20 minutes for a day


def brief_of(rows=(), turns=(), wb=(), chains=(), pulls=WATCHED):
    return review.brief(list(rows), list(turns), list(wb), list(chains), pulls, T0 + 24 * H)


def asked(hour, q="price trend", **kw):
    return {"ts": T0 + hour * H, "sid": A, "trace": B, "q": q, "typed": True,
            "then": {"tools": ["x"], "refused": []}, **kw}


def test_the_brief_is_silent_when_nobody_visited():
    assert brief_of() == "" and brief_of(rows=[asked(-1)]) == ""


def test_the_brief_leads_with_the_worst_and_names_the_trace():
    out = brief_of(rows=[asked(2, helpful=False), asked(3, error="KeyError", trace=A)])
    assert out.index("1 failed") < out.index("1 marked No")
    assert out.endswith(f"Next: fix the failure first.\npython insights/review.py --trace {A}")
    assert brief_of(rows=[asked(2)]).endswith("Nothing needs you.")


def test_the_brief_does_not_count_the_opening_example_as_a_question():
    opened = [asked(h, "Compare the two communities", typed=False, sid=s) for h, s in ((1, A), (2, B))]
    assert "2 page opens, 0 questions typed, 0 workbench messages." in brief_of(rows=opened)
    used = [*opened, asked(2.1, sid=B), asked(2.2, "Price trend in both communities", typed=False, sid=B)]
    assert "2 page opens, 1 question typed, 1 example clicked, 0 workbench messages." in brief_of(rows=used)


def test_the_brief_never_carries_visitors_words():
    secret = "my name is Zed"
    t = turn(4, A, secret, [1e6, 2e6])
    w = [{"ts": t["ts"], "q": secret, "ignored_then": True, "lost_then": []}]
    rows = [asked(2, secret, helpful=False), asked(2.01, secret, error="KeyError")]
    assert "Zed" not in brief_of(rows=rows, turns=[t], wb=w, chains=[rows])


def test_a_broken_collector_does_not_look_like_a_quiet_day():
    assert "Check the collect job" in brief_of(pulls=[])


def test_the_brief_says_when_nothing_was_watching():
    assert "Not watched" not in brief_of(rows=[asked(1)])
    asleep = [p for p in WATCHED if not T0 + 10 * H < p < T0 + 17 * H]       # 7h asleep, last hour still in the logs
    assert "Not watched for 6.0h" in brief_of(rows=[asked(1)], pulls=asleep)
    assert review.unwatched_minutes([], T0, T0 + H) == 60


def test_pages_send_the_session_and_ask_for_feedback():
    for page in ("page.html", "decide.html"):
        html = open(os.path.join(ROOT, "api", page)).read()
        assert "X-Session-Id" in html and "/api/feedback" in html, page
        assert not re.search(r"localStorage|sessionStorage|document\.cookie", html), page   # memory only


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
