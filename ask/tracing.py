#!/usr/bin/env python3
"""
One trace per request: what each step was given, what it found, and how long it took.

    python ask/tracing.py "price trend in both"                  # show the trace of a question
    python ask/tracing.py --decide "I have 1-2M" "leave Expo out"   # ...or of a workbench conversation

The live site prints each trace as one JSON line, which insights/review.py reads. A trace holds
the words, the steps and two random IDs. No IP, no headers, nothing that identifies the visitor.
Steps run outside a request (tests, the CLI, replays) are simply not recorded.
"""
import contextvars, json, os, re, sys, time, uuid
from contextlib import contextmanager

_steps = contextvars.ContextVar("steps", default=None)
ID = re.compile(r"[0-9a-f]{32}")
VERSION = (os.environ.get("VERCEL_GIT_COMMIT_SHA", "")[:7] or os.environ.get("VERCEL_DEPLOYMENT_ID") or "local")


def clean_id(v):
    """A random 32-hex ID made by the page, or None. Anything else is dropped, so nobody can
    put an email address or a note in the logs through this field."""
    return v if isinstance(v, str) and ID.fullmatch(v) else None


def _ms(t):
    return round((time.perf_counter() - t) * 1000, 1)


@contextmanager
def step(name, **attrs):
    """Record one step of the current trace. The caller adds what it found to the yielded dict."""
    s = {"step": name, **attrs}
    steps, t = _steps.get(), time.perf_counter()
    try:
        yield s
    except Exception as e:
        s["error"] = type(e).__name__
        raise
    finally:
        s["ms"] = _ms(t)
        if steps is not None:
            steps.append(s)


@contextmanager
def trace(event, sid=None, out=print):
    """Collect the steps of one request and emit one line, including when a step fails."""
    line = {"event": event, "trace": uuid.uuid4().hex, "sid": clean_id(sid), "version": VERSION}
    steps, t = [], time.perf_counter()
    token = _steps.set(steps)
    try:
        yield line
    except Exception as e:
        line["error"] = type(e).__name__
        raise
    finally:
        _steps.reset(token)
        line.update(ms=_ms(t), steps=steps)
        out(json.dumps(line, default=str), flush=True)


def show(line):
    """A trace as readable text."""
    out = [f"{line['event']}: {json.dumps(line.get('q', ''))} · {line['ms']} ms"]
    for i, s in enumerate(line["steps"]):
        rest = "  ".join(f"{k}={json.dumps(v, default=str)}" for k, v in s.items() if k not in ("step", "ms"))
        out.append(f"{'└─' if i == len(line['steps']) - 1 else '├─'} {s['step']:<13}{s['ms']:>7} ms  {rest}")
    return "\n".join(out)


def main():
    args = sys.argv[1:]
    if not [a for a in args if a != "--decide"]:
        sys.exit(__doc__)
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    from api.index import app
    import contextlib, io
    client, state, prev = app.test_client(), {}, None
    for q in [a for a in args if a != "--decide"]:
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            if "--decide" in args:
                r = client.post("/api/converse", json={"message": q, "state": state, "previous": prev}).get_json()
                state, b = r["state"], r["brief"]
                if b.get("leader"):
                    prev = {"leader": b["leader"]["project"], "holds": b["holds"], "frame": b["frame"]}
            else:
                client.get("/api/ask", query_string={"q": q})
        print(show(json.loads(buf.getvalue().splitlines()[-1])), end="\n\n")


if __name__ == "__main__":
    main()
