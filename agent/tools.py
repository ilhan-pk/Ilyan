"""Tool implementations and a robust parser for Ilyan's one-line TOOL protocol.

All tools return a short string that is fed back to the model as an
observation. Tool errors are returned as text (never raised to the UI) so the
agent can recover and still give a final answer.
"""

from __future__ import annotations

import ast
import html
import json
import math
import operator
import os
import re
import subprocess
import sys
import tempfile
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from typing import Any, Callable

TOOL_NAMES = ("calculator", "python", "get_datetime", "web_search")


class ToolError(Exception):
    """A user/model-facing tool error."""


# ------------------------------------------------------------------ calculator
_MAX_EXPR_LEN = 300
_BIN_OPS: dict[type[ast.operator], Callable[[Any, Any], Any]] = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.FloorDiv: operator.floordiv,
    ast.Mod: operator.mod,
    ast.Pow: operator.pow,
}
_UNARY_OPS: dict[type[ast.unaryop], Callable[[Any], Any]] = {
    ast.UAdd: operator.pos,
    ast.USub: operator.neg,
}
_FUNCS: dict[str, Callable[..., Any]] = {
    "abs": abs,
    "round": round,
    "min": min,
    "max": max,
    "sqrt": math.sqrt,
    "sin": math.sin,
    "cos": math.cos,
    "tan": math.tan,
    "asin": math.asin,
    "acos": math.acos,
    "atan": math.atan,
    "log": math.log,
    "log2": math.log2,
    "log10": math.log10,
    "exp": math.exp,
    "floor": math.floor,
    "ceil": math.ceil,
    "factorial": math.factorial,
    "degrees": math.degrees,
    "radians": math.radians,
}
_CONSTS: dict[str, float] = {"pi": math.pi, "e": math.e, "tau": math.tau}


def _eval_node(node: ast.AST) -> Any:
    if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
        if isinstance(node.value, bool):
            raise ToolError("booleans are not allowed")
        return node.value
    if isinstance(node, ast.Name):
        if node.id in _CONSTS:
            return _CONSTS[node.id]
        raise ToolError(f"unknown name {node.id!r}")
    if isinstance(node, ast.UnaryOp) and type(node.op) in _UNARY_OPS:
        return _UNARY_OPS[type(node.op)](_eval_node(node.operand))
    if isinstance(node, ast.BinOp) and type(node.op) in _BIN_OPS:
        left = _eval_node(node.left)
        right = _eval_node(node.right)
        if isinstance(node.op, ast.Pow) and abs(right) > 1000:
            raise ToolError("exponent is too large")
        if isinstance(node.op, (ast.FloorDiv, ast.Mod)) and right == 0:
            raise ToolError("division by zero")
        if isinstance(node.op, ast.Div) and right == 0:
            raise ToolError("division by zero")
        return _BIN_OPS[type(node.op)](left, right)
    if isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
        fn = _FUNCS.get(node.func.id)
        if fn is None:
            raise ToolError(f"unknown function {node.func.id!r}")
        if node.keywords:
            raise ToolError("keyword arguments are not allowed")
        args = [_eval_node(a) for a in node.args]
        if len(args) > 4:
            raise ToolError("too many arguments")
        return fn(*args)
    raise ToolError("unsupported expression")


def calculator(expression: str) -> str:
    """Evaluate an arithmetic expression safely (no eval)."""
    expr = str(expression or "").strip()
    if not expr:
        raise ToolError("empty expression")
    if len(expr) > _MAX_EXPR_LEN:
        raise ToolError("expression is too long")
    # People often type ^ for powers; allow it.
    expr = expr.replace("^", "**")
    try:
        tree = ast.parse(expr, mode="eval")
    except SyntaxError as exc:
        raise ToolError(f"invalid expression: {exc.msg}") from exc
    try:
        value = _eval_node(tree.body)
    except ZeroDivisionError as exc:
        raise ToolError("division by zero") from exc
    except (OverflowError, ValueError) as exc:
        raise ToolError(str(exc)) from exc
    if isinstance(value, complex):
        raise ToolError("result is complex")
    if isinstance(value, float):
        if math.isnan(value) or math.isinf(value):
            raise ToolError("result is not a finite number")
        if value.is_integer() and abs(value) < 1e18:
            value = int(value)
        else:
            value = round(value, 12)
    return str(value)


# ---------------------------------------------------------------------- python
_MAX_CODE_LEN = 8000
_MAX_OUTPUT_CHARS = 4000


def run_python(code: str, timeout: float = 8.0) -> str:
    """Run short Python code in an isolated subprocess with a timeout.

    This is a convenience sandbox (isolated mode, temp cwd, timeout, minimal
    environment), NOT a security boundary. Keep the UI toggle off for
    untrusted users.
    """
    code = str(code or "")
    if not code.strip():
        raise ToolError("empty code")
    if len(code) > _MAX_CODE_LEN:
        raise ToolError("code is too long")
    with tempfile.TemporaryDirectory(prefix="ilyan_py_") as workdir:
        env = {
            "PATH": os.environ.get("PATH", "/usr/bin:/bin"),
            "HOME": workdir,
            "TMPDIR": workdir,
            "PYTHONIOENCODING": "utf-8",
            "PYTHONDONTWRITEBYTECODE": "1",
        }
        try:
            proc = subprocess.run(
                [sys.executable, "-I", "-c", code],
                capture_output=True,
                text=True,
                timeout=timeout,
                cwd=workdir,
                env=env,
            )
        except subprocess.TimeoutExpired as exc:
            raise ToolError(f"Python timed out after {timeout:.0f}s") from exc
        except OSError as exc:
            raise ToolError(f"could not start Python: {exc}") from exc
    stdout = (proc.stdout or "").strip()
    stderr = (proc.stderr or "").strip()
    parts: list[str] = []
    if proc.returncode != 0:
        parts.append(f"exit code {proc.returncode}")
    if stdout:
        parts.append(stdout)
    if stderr:
        parts.append("stderr:\n" + stderr)
    if not parts:
        parts.append("(no output)")
    return "\n".join(parts)[:_MAX_OUTPUT_CHARS]


# ------------------------------------------------------------------- datetime
def get_datetime(timezone_name: str = "") -> str:
    """Return the current date/time in UTC or an IANA timezone (e.g. Asia/Kolkata)."""
    tz_label = str(timezone_name or "").strip()
    if not tz_label or tz_label.lower() == "local":
        now = datetime.now().astimezone()
        label = now.tzname() or "local"
    else:
        try:
            from zoneinfo import ZoneInfo

            now = datetime.now(ZoneInfo(tz_label))
            label = tz_label
        except Exception as exc:
            raise ToolError(f"unknown timezone {tz_label!r}; use e.g. UTC or Asia/Kolkata") from exc
    return now.strftime("%Y-%m-%d %H:%M:%S %Z (%A)") + f" [{label}]"


# ------------------------------------------------------------------ web search
def _http_json(url: str, timeout: float = 8.0) -> Any:
    req = urllib.request.Request(url, headers={"User-Agent": "ilyan-agent/1.0"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8", "ignore"))


def web_search(query: str, max_results: int = 4) -> str:
    """Small no-key web lookup: DuckDuckGo instant answer + Wikipedia extracts."""
    query = str(query or "").strip()
    if not query:
        raise ToolError("empty query")
    lines: list[str] = []

    # 1) DuckDuckGo Instant Answer API (answers/abstracts, no HTML scraping).
    try:
        params = urllib.parse.urlencode(
            {"q": query, "format": "json", "no_html": "1", "skip_disambig": "1"}
        )
        data = _http_json("https://api.duckduckgo.com/?" + params)
        if data.get("Answer"):
            lines.append(str(data["Answer"]).strip())
        if data.get("AbstractText"):
            heading = str(data.get("Heading") or "").strip()
            abstract = str(data["AbstractText"]).strip()
            lines.append(f"{heading}: {abstract}" if heading else abstract)
        for item in data.get("RelatedTopics") or []:
            if len(lines) >= max_results:
                break
            if isinstance(item, dict) and item.get("Text"):
                lines.append(str(item["Text"]).strip())
            elif isinstance(item, dict) and item.get("Topics"):
                for sub in item["Topics"]:
                    if len(lines) >= max_results:
                        break
                    if isinstance(sub, dict) and sub.get("Text"):
                        lines.append(str(sub["Text"]).strip())
    except Exception:
        pass

    # 2) Wikipedia search extracts as a reliable fallback / supplement.
    if len(lines) < max_results:
        try:
            params = urllib.parse.urlencode(
                {
                    "action": "query",
                    "generator": "search",
                    "gsrsearch": query,
                    "gsrlimit": max_results,
                    "prop": "extracts",
                    "exintro": 1,
                    "explaintext": 1,
                    "format": "json",
                }
            )
            data = _http_json("https://en.wikipedia.org/w/api.php?" + params)
            pages = ((data.get("query") or {}).get("pages") or {}).values()
            for page in sorted(pages, key=lambda p: int(p.get("index") or 999)):
                if len(lines) >= max_results:
                    break
                extract = re.sub(r"\s+", " ", str(page.get("extract") or "")).strip()
                if extract:
                    lines.append(f"{page.get('title', '')}: {extract[:700]}")
        except Exception:
            pass

    if not lines:
        return f"No web results found for {query!r} (web search may be offline)."
    cleaned = [html.unescape(re.sub(r"\s+", " ", line)).strip() for line in lines if line.strip()]
    return "\n".join(f"- {line}" for line in cleaned[:max_results + 1])[:2500]


# ------------------------------------------------------------------ dispatcher
def execute_tool(
    name: str,
    arguments: dict[str, Any] | None,
    *,
    allow_python: bool = True,
    allow_web: bool = True,
) -> str:
    """Run one tool and return text. Errors are returned as 'Error: ...' text."""
    tool = str(name or "").strip().lower().replace("-", "_")
    args = arguments if isinstance(arguments, dict) else {}
    try:
        if tool == "calculator":
            expr = args.get("expression", args.get("expr", args.get("input", "")))
            return calculator(expr)
        if tool == "python":
            if not allow_python:
                raise ToolError("Python execution is disabled in this UI")
            code = args.get("code", args.get("input", ""))
            return run_python(code)
        if tool == "get_datetime":
            tz = args.get("timezone", args.get("timezone_name", args.get("tz", "")))
            return get_datetime(tz)
        if tool == "web_search":
            if not allow_web:
                raise ToolError("Web search is disabled in this UI")
            query = args.get("query", args.get("q", args.get("input", "")))
            return web_search(query)
        raise ToolError(f"unknown tool {name!r}; available: {', '.join(TOOL_NAMES)}")
    except ToolError as exc:
        return f"Error: {exc}"
    except Exception as exc:  # keep the agent loop alive on unexpected failures
        return f"Error: {type(exc).__name__}: {exc}"


# ---------------------------------------------------------------- call parser
_TOOL_TAG_RE = re.compile(r"<tool_call>\s*(\{.*?\})\s*</tool_call>", re.S | re.I)
_TOOL_LINE_RE = re.compile(r"(?im)^\s*(?:TOOL|ACTION)\s*:\s*(.+?)\s*$")
_TOOL_FUNC_RE = re.compile(
    r"(?is)^\s*(?:TOOL|ACTION)\s*:\s*([A-Za-z_][\w-]*)\s*\((.*)\)\s*$"
)


def _parse_arguments(raw: Any) -> dict[str, Any]:
    if isinstance(raw, dict):
        return raw
    if isinstance(raw, str):
        text = raw.strip()
        if not text:
            return {}
        try:
            parsed = json.loads(text)
            if isinstance(parsed, dict):
                return parsed
            return {"input": parsed}
        except Exception:
            return {"input": text}
    return {}


def _normalize_call(obj: Any) -> tuple[str, dict[str, Any]] | None:
    if not isinstance(obj, dict):
        return None
    name = obj.get("name") or obj.get("tool") or obj.get("function")
    if isinstance(obj.get("function"), dict):
        name = obj["function"].get("name")
    if not isinstance(name, str) or not name.strip():
        return None
    args = obj.get("arguments")
    if args is None:
        args = obj.get("args")
    if args is None:
        args = obj.get("input")
    if args is None:
        args = obj.get("parameters")
    if args is None:
        args = {}
    return name.strip().lower().replace("-", "_"), _parse_arguments(args)


def _first_json_object(text: str) -> Any:
    """Return the first complete JSON object embedded in text, or None."""
    start = text.find("{")
    while start != -1:
        depth = 0
        in_string = False
        escaped = False
        for i in range(start, len(text)):
            ch = text[i]
            if in_string:
                if escaped:
                    escaped = False
                elif ch == "\\":
                    escaped = True
                elif ch == '"':
                    in_string = False
            else:
                if ch == '"':
                    in_string = True
                elif ch == "{":
                    depth += 1
                elif ch == "}":
                    depth -= 1
                    if depth == 0:
                        try:
                            return json.loads(text[start : i + 1])
                        except Exception:
                            break
        start = text.find("{", start + 1)
    return None


def parse_tool_call(text: str) -> tuple[str, dict[str, Any]] | None:
    """Parse the first tool call from model output, or return None.

    Accepts:
      TOOL: {"name": "calculator", "arguments": {"expression": "17 * 6"}}
      <tool_call>{"name": ...}</tool_call>
      a bare JSON object with name+arguments
      multi-line pretty-printed JSON after TOOL:
      TOOL: calculator(17 * 6)  (fallback shorthand)
    """
    text = (text or "").strip()
    if not text:
        return None

    candidates: list[str] = []
    tag_match = _TOOL_TAG_RE.search(text)
    if tag_match:
        candidates.append(tag_match.group(1))
    for match in _TOOL_LINE_RE.finditer(text):
        candidates.append(match.group(1).strip())
    if not candidates and text.startswith("{") and text.endswith("}"):
        candidates.append(text)

    for candidate in candidates:
        cand = candidate.strip()
        if cand.startswith("```"):
            cand = re.sub(r"^```(?:json)?\s*|\s*```$", "", cand, flags=re.S | re.I).strip()
        obj = None
        try:
            obj = json.loads(cand)
        except Exception:
            start, end = cand.find("{"), cand.rfind("}")
            if start >= 0 and end > start:
                try:
                    obj = json.loads(cand[start : end + 1])
                except Exception:
                    obj = _first_json_object(cand)
        call = _normalize_call(obj)
        if call is not None:
            return call

    # Multi-line or pretty-printed JSON after a TOOL:/ACTION: marker.
    marker = re.search(r"(?is)(?:TOOL|ACTION)\s*:", text)
    if marker and "{" in text[marker.end() :]:
        call = _normalize_call(_first_json_object(text[marker.end() :]))
        if call is not None:
            return call

    func_match = _TOOL_FUNC_RE.match(text)
    if func_match:
        name = func_match.group(1).strip().lower().replace("-", "_")
        raw = func_match.group(2).strip()
        try:
            parsed = json.loads(raw)
            args = _parse_arguments(parsed)
        except Exception:
            args = _guess_arg(name, raw)
        return name, args
    return None


def _guess_arg(tool: str, raw: str) -> dict[str, Any]:
    value = raw.strip().strip('"').strip("'")
    if tool == "calculator":
        return {"expression": value}
    if tool == "python":
        return {"code": value}
    if tool == "get_datetime":
        return {"timezone": value}
    if tool == "web_search":
        return {"query": value}
    return {"input": value}
