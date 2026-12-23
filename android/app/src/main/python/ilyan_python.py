"""Ilyan on-device Python tool (runs inside the Chaquopy embedded CPython).

Mirrors agent/tools.py::run_python: execute short Python 3 code, capture stdout
and stderr, stop runaway loops with a trace hook, and return plain text.
"""

import contextlib
import io
import sys
import time
import traceback

MAX_CODE_LEN = 8000
MAX_OUTPUT_CHARS = 4000
MAX_TIMEOUT = 10.0


def run_code(code, timeout=8.0):
    code = str(code or "")
    if not code.strip():
        return "Error: empty code"
    if len(code) > MAX_CODE_LEN:
        return "Error: code is too long"
    try:
        limit = float(timeout)
    except Exception:
        limit = 8.0
    limit = max(1.0, min(MAX_TIMEOUT, limit))
    deadline = time.monotonic() + limit

    out = io.StringIO()
    env = {"__name__": "__main__", "__builtins__": __builtins__}
    tick = {"count": 0}

    def trace(frame, event, arg):
        if event == "line":
            tick["count"] += 1
            if (tick["count"] & 63) == 0 or tick["count"] < 64:
                if time.monotonic() > deadline:
                    raise TimeoutError("Python timed out after %ds" % int(limit))
        return trace

    old_trace = sys.gettrace()
    status = "ok"
    error_text = ""
    try:
        compiled = compile(code, "<ilyan>", "exec")
        sys.settrace(trace)
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
            exec(compiled, env)
    except TimeoutError as exc:
        status = "error"
        error_text = "TimeoutError: %s" % exc
    except BaseException as exc:  # never let model code crash the app
        status = "error"
        tb = traceback.format_exc(limit=6)
        error_text = "%s: %s" % (type(exc).__name__, exc)
        if tb and "Traceback" in tb:
            lines = [ln for ln in tb.strip().splitlines() if ln.strip()]
            error_text += "\n" + "\n".join(lines[-6:])
    finally:
        sys.settrace(old_trace)

    output = out.getvalue().strip()
    parts = []
    if status != "ok":
        parts.append("Error: " + error_text)
    if output:
        parts.append(output)
    if not parts:
        parts.append("(no output)")
    return "\n".join(parts)[:MAX_OUTPUT_CHARS]
