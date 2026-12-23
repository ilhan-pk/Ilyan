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

TOOL_NAMES = (
    "calculator",
    "python",
    "get_datetime",
    "web_search",
    "fetch_url",
    "weather",
    "remember",
    "recall",
    "forget",
)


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
_TIMEZONE_ALIASES = {
    "kerala": "Asia/Kolkata",
    "malappuram": "Asia/Kolkata",
    "kolkata": "Asia/Kolkata",
    "delhi": "Asia/Kolkata",
    "mumbai": "Asia/Kolkata",
    "india": "Asia/Kolkata",
    "ist": "Asia/Kolkata",
    "tokyo": "Asia/Tokyo",
    "japan": "Asia/Tokyo",
    "london": "Europe/London",
    "uk": "Europe/London",
    "new york": "America/New_York",
    "newyork": "America/New_York",
    "dubai": "Asia/Dubai",
    "singapore": "Asia/Singapore",
    "sydney": "Australia/Sydney",
    "utc": "UTC",
    "gmt": "UTC",
}


def _canonical_timezone(timezone_name: str) -> str:
    label = str(timezone_name or "").strip()
    if not label or label.lower() == "local":
        return label
    return _TIMEZONE_ALIASES.get(label.lower().replace("_", " "), label)


def get_datetime(timezone_name: str = "") -> str:
    """Return the current date/time in UTC or an IANA timezone (e.g. Asia/Kolkata)."""
    raw_label = str(timezone_name or "").strip()
    tz_label = _canonical_timezone(raw_label)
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


_WEB_FAILURE_PREFIXES = (
    "Error:",
    "No web results found",
    "No relevant web results",
)
_WEB_QUERY_STOPWORDS = {
    "who", "what", "which", "when", "where", "why", "how", "is", "are", "was",
    "were", "the", "a", "an", "of", "in", "on", "for", "to", "and", "or", "about",
    "does", "do", "did", "can", "could", "please", "tell", "me", "current", "biggest",
    "most", "that", "this", "with", "from", "by", "at", "as", "be", "has", "have",
}
_DDG_LITE_LINK_RE = re.compile(
    r"""<a[^>]+class=["']result-link["'][^>]*>(.*?)</a>""",
    re.S | re.I,
)
_DDG_LITE_SNIPPET_RE = re.compile(
    r"""<td[^>]+class=["']result-snippet["'][^>]*>(.*?)</td>""",
    re.S | re.I,
)


def is_web_search_failure(result: str) -> bool:
    """True when a web_search observation contains no usable results."""
    text = str(result or "").strip()
    if not text:
        return True
    if text.startswith(_WEB_FAILURE_PREFIXES):
        return True
    return "web search may be offline" in text.lower()


def _strip_html_fragment(fragment: str) -> str:
    text = re.sub(r"(?is)<[^>]+>", " ", str(fragment or ""))
    text = html.unescape(text)
    return re.sub(r"\s+", " ", text).strip()


def _duckduckgo_lite_search(query: str, max_results: int = 4) -> list[str]:
    """Search DuckDuckGo's lightweight HTML endpoint and return title/snippets."""
    url = "https://lite.duckduckgo.com/lite/?" + urllib.parse.urlencode({"q": query})
    try:
        raw = _http_text(url, timeout=8.0, max_bytes=260000)
    except Exception:
        return []
    titles = [_strip_html_fragment(m.group(1)) for m in _DDG_LITE_LINK_RE.finditer(raw)]
    snippets = [_strip_html_fragment(m.group(1)) for m in _DDG_LITE_SNIPPET_RE.finditer(raw)]
    results: list[str] = []
    seen: set[str] = set()
    for idx, title in enumerate(titles):
        snippet = snippets[idx] if idx < len(snippets) else ""
        if not title and not snippet:
            continue
        line = f"{title}: {snippet}".strip(": ").strip()
        if not line:
            continue
        key = line.lower()[:120]
        if key in seen:
            continue
        seen.add(key)
        results.append(line)
        if len(results) >= max_results:
            break
    return results


def _query_terms(query: str) -> list[str]:
    terms: list[str] = []
    for token in re.findall(r"[a-z0-9]+", query.lower()):
        if len(token) <= 1 or token in _WEB_QUERY_STOPWORDS:
            continue
        if token.endswith("s") and len(token) > 3:
            token = token[:-1]
        if token not in terms:
            terms.append(token)
    return terms


def _rank_results(query: str, lines: list[str], limit: int) -> list[str]:
    terms = _query_terms(query)

    def score(line: str) -> int:
        low = line.lower()
        return sum(2 if term in low else 0 for term in terms)

    ranked = sorted(enumerate(lines), key=lambda pair: (-score(pair[1]), pair[0]))
    out: list[str] = []
    seen: set[str] = set()
    for _, line in ranked:
        key = line.lower()[:120]
        if key in seen:
            continue
        seen.add(key)
        out.append(line)
        if len(out) >= limit:
            break
    return out


def web_search(query: str, max_results: int = 4) -> str:
    """Small no-key web lookup: DuckDuckGo Lite, instant answers + Wikipedia."""
    query = str(query or "").strip()
    if not query:
        raise ToolError("empty query")
    try:
        wanted = max(1, min(8, int(max_results)))
    except Exception:
        wanted = 4
    lines = _duckduckgo_lite_search(query, wanted)

    # Fallback / supplement: DuckDuckGo Instant Answer API + Wikipedia extracts
    # when the HTML endpoint is unavailable or very sparse.
    if len(lines) < 2:
        fallback: list[str] = []
        try:
            params = urllib.parse.urlencode(
                {"q": query, "format": "json", "no_html": "1", "skip_disambig": "1"}
            )
            data = _http_json("https://api.duckduckgo.com/?" + params)
            if data.get("Answer"):
                fallback.append(str(data["Answer"]).strip())
            if data.get("AbstractText"):
                heading = str(data.get("Heading") or "").strip()
                abstract = str(data["AbstractText"]).strip()
                fallback.append(f"{heading}: {abstract}" if heading else abstract)
            for item in data.get("RelatedTopics") or []:
                if len(fallback) + len(lines) >= wanted:
                    break
                if isinstance(item, dict) and item.get("Text"):
                    fallback.append(str(item["Text"]).strip())
                elif isinstance(item, dict) and item.get("Topics"):
                    for sub in item["Topics"]:
                        if len(fallback) + len(lines) >= wanted:
                            break
                        if isinstance(sub, dict) and sub.get("Text"):
                            fallback.append(str(sub["Text"]).strip())
        except Exception:
            pass

        if len(fallback) + len(lines) < wanted:
            try:
                params = urllib.parse.urlencode(
                    {
                        "action": "query",
                        "generator": "search",
                        "gsrsearch": query,
                        "gsrlimit": wanted,
                        "prop": "extracts",
                        "exintro": 1,
                        "explaintext": 1,
                        "format": "json",
                    }
                )
                data = _http_json("https://en.wikipedia.org/w/api.php?" + params)
                pages = ((data.get("query") or {}).get("pages") or {}).values()
                for page in sorted(pages, key=lambda p: int(p.get("index") or 999)):
                    if len(fallback) + len(lines) >= wanted:
                        break
                    extract = re.sub(r"\s+", " ", str(page.get("extract") or "")).strip()
                    if extract:
                        fallback.append(f"{page.get('title', '')}: {extract[:700]}")
            except Exception:
                pass

        if fallback:
            fallback = _rank_results(query, fallback, wanted - len(lines))
            lines.extend(fallback)

    if not lines:
        return f"No web results found for {query!r} (web search may be offline)."
    cleaned = [html.unescape(re.sub(r"\s+", " ", line)).strip() for line in lines if line.strip()]
    if not cleaned:
        return f"No web results found for {query!r} (web search may be offline)."
    return "\n".join(f"- {line}" for line in cleaned[: wanted + 1])[:2500]


# ------------------------------------------------------------------ fetch url
def _http_text(url: str, timeout: float = 8.0, max_bytes: int = 250000) -> str:
    req = urllib.request.Request(
        url,
        headers={
            "User-Agent": "Mozilla/5.0 (Linux; Android 14) ilyan-agent/1.0",
            "Accept": "text/html,application/xhtml+xml,text/plain,*/*",
        },
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        raw = resp.read(max_bytes + 1)
    if len(raw) > max_bytes:
        raw = raw[:max_bytes]
    return raw.decode("utf-8", "ignore")


def fetch_url(url: str, max_chars: int = 2200) -> str:
    """Fetch a web page and return its title plus cleaned readable text."""
    u = str(url or "").strip().strip("<>\"'")
    if not re.match(r"^https?://", u, re.I):
        if re.match(r"^[\w.-]+\.[A-Za-z]{2,}(?:/.*)?$", u):
            u = "https://" + u
        else:
            raise ToolError("url must start with http:// or https://")
    try:
        raw = _http_text(u)
    except Exception as exc:
        raise ToolError(f"could not fetch URL: {exc}") from exc

    title_match = re.search(r"(?is)<title[^>]*>(.*?)</title>", raw)
    title = html.unescape(re.sub(r"<[^>]+>", " ", title_match.group(1))).strip() if title_match else ""
    title = re.sub(r"\s+", " ", title)
    text = re.sub(r"(?is)<(script|style|noscript|svg|template)[^>]*>.*?</\1>", " ", raw)
    text = re.sub(r"(?is)<!--.*?-->", " ", text)
    text = re.sub(r"(?s)<[^>]+>", " ", text)
    text = html.unescape(text)
    text = re.sub(r"\s+", " ", text).strip()
    if not text:
        return f"Fetched {u} but no readable text was found."
    header = f"URL: {u}\n"
    if title:
        header = f"Title: {title}\nURL: {u}\n"
    try:
        limit = max(300, min(6000, int(max_chars)))
    except Exception:
        limit = 2200
    return (header + text)[: limit + len(header)]


# -------------------------------------------------------------------- weather
def get_weather(location: str) -> str:
    """Current weather plus a short daily forecast from wttr.in."""
    loc = str(location or "").strip()
    if not loc:
        raise ToolError("location required")
    url = "https://wttr.in/" + urllib.parse.quote(loc, safe="") + "?format=j1"
    try:
        data = _http_json(url, timeout=10.0)
    except Exception as exc:
        raise ToolError(f"weather service unavailable: {exc}") from exc
    try:
        current = (data.get("current_condition") or [{}])[0]
        desc = ""
        desc_list = current.get("weatherDesc") or []
        if isinstance(desc_list, list) and desc_list and isinstance(desc_list[0], dict):
            desc = str(desc_list[0].get("value") or "").strip()
        parts = [
            f"{loc} now: {current.get('temp_C', '?')}°C",
            f"feels like {current.get('FeelsLikeC', '?')}°C",
        ]
        if desc:
            parts.append(desc)
        parts.extend([
            f"humidity {current.get('humidity', '?')}%",
            f"wind {current.get('windspeedKmph', '?')} km/h",
        ])
        lines = [", ".join(parts)]
        for day in (data.get("weather") or [])[:3]:
            if not isinstance(day, dict):
                continue
            line = f"{day.get('date', '')}: {day.get('mintempC', '?')}°C to {day.get('maxtempC', '?')}°C"
            hourly = day.get("hourly") or []
            if isinstance(hourly, list) and hourly:
                mid = hourly[len(hourly) // 2] if isinstance(hourly[len(hourly) // 2], dict) else {}
                hdesc = ""
                hd = mid.get("weatherDesc") or []
                if isinstance(hd, list) and hd and isinstance(hd[0], dict):
                    hdesc = str(hd[0].get("value") or "").strip()
                if hdesc:
                    line += f", {hdesc}"
            lines.append(line)
        if len(lines) == 1:
            raise ToolError("weather service returned no forecast")
        return "\n".join(lines)[:1200]
    except ToolError:
        raise
    except Exception as exc:
        raise ToolError(f"invalid weather response: {exc}") from exc


# --------------------------------------------------------------------- memory
def _default_memory_path() -> str:
    return os.environ.get("ILYAN_MEMORY_FILE") or os.path.join(
        os.path.expanduser("~"), ".ilyan_agent_memory.json"
    )


def _load_memory(path: str) -> list[str]:
    try:
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
        if isinstance(data, dict):
            data = data.get("items", [])
        if isinstance(data, list):
            return [str(x).strip() for x in data if str(x).strip()]
    except FileNotFoundError:
        return []
    except Exception:
        return []
    return []


def _save_memory(items: list[str], path: str) -> None:
    try:
        parent = os.path.dirname(os.path.abspath(path))
        os.makedirs(parent, exist_ok=True)
        tmp = path + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(items, f, ensure_ascii=False, indent=2)
        os.replace(tmp, path)
    except Exception as exc:
        raise ToolError(f"could not save memory: {exc}") from exc


def remember(text: str, memory_path: str | None = None) -> str:
    fact = re.sub(r"\s+", " ", str(text or "")).strip()
    if not fact:
        raise ToolError("nothing to remember")
    path = memory_path or _default_memory_path()
    items = _load_memory(path)
    if any(item.lower() == fact.lower() for item in items):
        return f"Already remembered: {fact}"
    items.append(fact[:1000])
    if len(items) > 200:
        items = items[-200:]
    _save_memory(items, path)
    return f"Remembered: {fact}"


def recall(query: str = "", limit: int = 5, memory_path: str | None = None) -> str:
    path = memory_path or _default_memory_path()
    items = _load_memory(path)
    if not items:
        return "No memories stored yet."
    try:
        count = max(1, min(10, int(limit)))
    except Exception:
        count = 5
    q = str(query or "").strip()
    if q:
        words = [w for w in re.findall(r"[\w'-]+", q.lower()) if len(w) > 1]
        scored = []
        for idx, item in enumerate(items):
            low = item.lower()
            score = 0
            if q.lower() in low:
                score += 2
            score += sum(1 for w in words if w in low)
            if score > 0:
                scored.append((score, idx, item))
        if not scored:
            return f"No matching memories for {q!r}."
        scored.sort(key=lambda x: (-x[0], -x[1]))
        selected = [item for _, _, item in scored[:count]]
        title = f"Memories matching {q!r}:"
    else:
        selected = items[-count:]
        title = "Stored memories:"
    return "\n".join([title] + [f"- {item}" for item in selected])[:1600]


def forget(query: str, memory_path: str | None = None) -> str:
    q = str(query or "").strip()
    if not q:
        raise ToolError("memory query required")
    path = memory_path or _default_memory_path()
    items = _load_memory(path)
    if q.lower() in {"everything", "all", "all memories", "my memories", "all of my memories"}:
        keep = []
    else:
        keep = [item for item in items if q.lower() not in item.lower()]
    removed = len(items) - len(keep)
    if removed == 0:
        return f"No memories matched {q!r}."
    _save_memory(keep, path)
    return f"Forgot {removed} memory item(s) matching {q!r}."


# ------------------------------------------------------------------ dispatcher
_TOOL_ALIASES = {
    "calculator": "calculator",
    "calc": "calculator",
    "calculate": "calculator",
    "math": "calculator",
    "arithmetic": "calculator",
    "python": "python",
    "run_python": "python",
    "python_exec": "python",
    "exec_python": "python",
    "get_datetime": "get_datetime",
    "datetime": "get_datetime",
    "date_time": "get_datetime",
    "get_date": "get_datetime",
    "get_time": "get_datetime",
    "current_time": "get_datetime",
    "current_date": "get_datetime",
    "date": "get_datetime",
    "time": "get_datetime",
    "clock": "get_datetime",
    "web_search": "web_search",
    "websearch": "web_search",
    "search": "web_search",
    "search_web": "web_search",
    "web": "web_search",
    "browse": "web_search",
    "google": "web_search",
    "internet_search": "web_search",
    "web_lookup": "web_search",
    "fetch_url": "fetch_url",
    "fetch": "fetch_url",
    "open_url": "fetch_url",
    "read_url": "fetch_url",
    "visit_url": "fetch_url",
    "browser": "fetch_url",
    "url": "fetch_url",
    "weather": "weather",
    "forecast": "weather",
    "get_weather": "weather",
    "remember": "remember",
    "save_memory": "remember",
    "memory_save": "remember",
    "store_memory": "remember",
    "recall": "recall",
    "get_memory": "recall",
    "memory_recall": "recall",
    "retrieve_memory": "recall",
    "search_memory": "recall",
    "forget": "forget",
    "delete_memory": "forget",
    "memory_forget": "forget",
}
_PLACEHOLDER_TOOLS = {"tool_name", "tool", "system", "function", "none", "null"}
_KNOWN_TOOL_SET = set(TOOL_NAMES)


def is_known_tool(name: Any) -> bool:
    """True if a parsed/aliased tool name is one of Ilyan's real tools."""
    canonical = normalize_tool_name(name)
    return bool(canonical) and canonical in _KNOWN_TOOL_SET


def normalize_tool_name(name: Any) -> str:
    """Canonicalise common model-invented aliases to real tool names."""
    cleaned = re.sub(r"[-\s]+", "_", str(name or "").strip().lower()).strip("_")
    return _TOOL_ALIASES.get(cleaned, cleaned)


def _arg(args: dict[str, Any], *keys: str) -> str:
    for key in keys:
        value = args.get(key)
        if value is not None and str(value).strip():
            return str(value)
    return ""


def execute_tool(
    name: str,
    arguments: dict[str, Any] | None,
    *,
    allow_python: bool = True,
    allow_web: bool = True,
    memory_path: str | None = None,
) -> str:
    """Run one tool and return text. Errors are returned as 'Error: ...' text."""
    raw_tool = re.sub(r"[-\s]+", "_", str(name or "").strip().lower()).strip("_")
    tool = normalize_tool_name(name)
    args = arguments if isinstance(arguments, dict) else {}
    try:
        if tool == "calculator":
            expr = _arg(args, "expression", "expr", "input")
            return calculator(expr)
        if tool == "python":
            if not allow_python:
                raise ToolError("Python execution is disabled in this UI")
            code = _arg(args, "code", "input")
            return run_python(code)
        if tool == "get_datetime":
            tz = _arg(args, "timezone", "timezone_name", "tz")
            return get_datetime(tz)
        if tool == "web_search":
            if not allow_web:
                raise ToolError("Web search is disabled in this UI")
            query = _arg(args, "query", "q", "input", "location", "state", "city", "place")
            return web_search(query)
        if tool == "fetch_url":
            if not allow_web:
                raise ToolError("Web access is disabled in this UI")
            return fetch_url(_arg(args, "url", "link", "input", "query"))
        if tool == "weather":
            if not allow_web:
                raise ToolError("Web access is disabled in this UI")
            return get_weather(
                _arg(args, "location", "city", "place", "state", "query", "input")
            )
        if tool == "remember":
            return remember(_arg(args, "text", "fact", "content", "memory", "input"), memory_path)
        if tool == "recall":
            limit_raw = args.get("limit", 5)
            try:
                limit = int(limit_raw)
            except Exception:
                limit = 5
            return recall(
                _arg(args, "query", "about", "topic", "input"),
                limit,
                memory_path,
            )
        if tool == "forget":
            return forget(_arg(args, "query", "text", "fact", "input"), memory_path)
        raise ToolError(f"unknown tool {name!r}; available: {', '.join(TOOL_NAMES)}")
    except ToolError as exc:
        return f"Error: {exc}"
    except Exception as exc:  # keep the agent loop alive on unexpected failures
        return f"Error: {type(exc).__name__}: {exc}"


# ---------------------------------------------------------------- call parser
_TOOL_TAG_RE = re.compile(r"<tool_call>\s*(.*?)\s*</tool_call>", re.S | re.I)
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
    if isinstance(obj, list):
        for item in obj:
            call = _normalize_call(item)
            if call is not None:
                return call
        return None
    if not isinstance(obj, dict):
        return None
    name = obj.get("name") or obj.get("tool") or obj.get("function")
    if isinstance(obj.get("function"), dict):
        name = obj["function"].get("name")
    if not isinstance(name, str) or not name.strip():
        return None
    canonical = normalize_tool_name(name)
    if not canonical or canonical in _PLACEHOLDER_TOOLS:
        return None
    args = obj.get("arguments")
    if args is None:
        args = obj.get("args")
    if args is None:
        args = obj.get("input")
    if args is None:
        args = obj.get("parameters")
    if args is None:
        # Some aliases put arguments in sibling keys instead of an arguments dict.
        rest = {k: v for k, v in obj.items() if k not in ("name", "tool", "function")}
        args = rest if rest else {}
    return canonical, _parse_arguments(args)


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
    if not candidates and (
        (text.startswith("{") and text.endswith("}"))
        or (text.startswith("[") and text.endswith("]"))
    ):
        candidates.append(text)
    if not candidates and text.startswith("```"):
        fenced = re.sub(r"^```(?:json)?\s*|\s*```$", "", text, flags=re.S | re.I).strip()
        if fenced.startswith(("{", "[")):
            candidates.append(fenced)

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
        name = normalize_tool_name(func_match.group(1))
        if not name or name in _PLACEHOLDER_TOOLS:
            return None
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
    tool = normalize_tool_name(tool)
    if tool == "calculator":
        return {"expression": value}
    if tool == "python":
        return {"code": value}
    if tool == "get_datetime":
        return {"timezone": value}
    if tool == "web_search":
        return {"query": value}
    if tool == "fetch_url":
        return {"url": value}
    if tool == "weather":
        return {"location": value}
    if tool in ("remember", "forget"):
        return {"text": value}
    if tool == "recall":
        return {"query": value}
    return {"input": value}


_TOOL_TAG_BLOCK_RE = re.compile(r"<tool_call\b[^>]*>.*?</tool_call>", re.S | re.I)
_TOOL_TAG_OPEN_RE = re.compile(r"<tool_call\b.*", re.S | re.I)


def strip_tool_markup(text: str) -> str:
    """Remove leaked XML tool tags, TOOL/ACTION lines and tool JSON from a final answer."""
    out = _TOOL_TAG_BLOCK_RE.sub(" ", str(text or ""))
    out = _TOOL_TAG_OPEN_RE.sub(" ", out)

    # Remove fenced JSON blocks that are only tool calls.
    def _drop_fence(match: re.Match[str]) -> str:
        block = match.group(0)
        if parse_tool_call(block) is not None:
            return " "
        return block

    out = re.sub(r"```(?:json)?\s*(?:\[|\{).*?```", _drop_fence, out, flags=re.S | re.I)
    lines = []
    for line in out.splitlines():
        stripped = line.strip()
        upper = stripped.upper()
        if upper.startswith(("TOOL:", "ACTION:", "<TOOL_CALL")):
            continue
        if stripped.startswith(("{", "[")) and '"name"' in stripped and '"arguments"' in stripped:
            if (
                parse_tool_call(stripped) is not None
                or re.search(r'"name"\s*:\s*"(?:tool_name|tool|system|function)"', stripped)
            ):
                continue
        lines.append(line)
    out = "\n".join(lines)
    out = re.sub(r"[ \t]+\n", "\n", out)
    return re.sub(r"\n{3,}", "\n\n", out).strip()
