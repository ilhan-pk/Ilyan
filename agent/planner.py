"""Deterministic tool-intent routing for Ilyan's agent interface.

Small on-device models sometimes forget or invent a tool name. Clear requests for
arithmetic, date/time, weather, URLs, memory and web search are therefore
pre-routed to the real tools by the interface first; the model then phrases the
final answer from the tool observation. The GGUF itself remains a normal LLM.
"""

from __future__ import annotations

import re
from typing import Any

from .tools import calculator, normalize_tool_name
from .webgen import is_html_generation_request

DATETIME_INTENT = re.compile(
    r"\b(?:"
    r"what\s+time\s+is\s+it|"
    r"what\s+(?:is\s+)?the\s+(?:current\s+)?time(?:\s+(?:now|in)\b|\s*\??)|"
    r"what\s+(?:is\s+)?the\s+(?:current\s+)?date(?:\s+(?:and\s+time|today|now)\b|\s*\??)|"
    r"what\s+(?:is\s+)?today'?s?\s+date|"
    r"today'?s?\s+(?:date|time)|"
    r"current\s+(?:date|time|day)|"
    r"date\s+and\s+time|"
    r"what\s+day\s+is\s+it(?:\s+today)?|"
    r"(?:time|date)\s+right\s+now"
    r")\b",
    re.I,
)

# Explicit search verbs. A bare noun like "search bar" or "web search tool"
# must never trigger a live lookup.
EXPLICIT_SEARCH = re.compile(
    r"(?ix)\b(?:"
    r"search\s+(?:(?:in|on|through)\s+)?(?:the\s+)?(?:web|internet|online)\b|"
    r"search\s+(?:for|about)\b|"
    r"look\s+up\b|"
    r"google\b|"
    r"browse\s+(?:the\s+)?(?:web|internet)\b|"
    r"find\s+out\s+online\b|"
    r"find\s+(?:[^?.!]{1,80}?)\s+online\b"
    r")"
)
EXPLICIT_SEARCH_CMD = re.compile(
    r"(?is)^\s*(?:(?:please|can\s+you|could\s+you|would\s+you)\s+)*"
    r"(?:search|google|look\s+up)\b"
    r"(?!\s+(?:bar|box|input|app|engine|tool|function|feature|results?|field|button|page)\b)"
)

def _is_capability_or_meta(text: str) -> bool:
    """Questions about Ilyan's tools/capabilities should be answered, not routed."""
    lower = text.strip().lower()
    if re.match(
        r"(?is)^(?:what|which|list|tell\s+me\s+(?:about\s+)?)"
        r"(?:\s+all)?(?:\s+your)?\s*(?:tools|capabilities|features|functions)\b",
        lower,
    ):
        return True
    if re.match(
        r"(?is)^(?:what\s+can\s+you\s+do|what\s+are\s+you\s+able\s+to\s+do|"
        r"how\s+(?:can|do)\s+you\s+help|what\s+do\s+you\s+support)\b",
        lower,
    ):
        return True
    if re.search(r"\btools?\b", lower):
        if re.search(
            r"\b(?:do\s+you\s+have|have\s+you\s+got|can\s+you\s+use|"
            r"are\s+you\s+able\s+to\s+use|how\s+do\s+i\s+use|how\s+do\s+you\s+use|"
            r"what\s+tools|which\s+tools|list\s+(?:your\s+)?tools|"
            r"available\s+tools|your\s+tools|use\s+any\s+tools|using\s+tools|"
            r"can\s+you\s+access)\b",
            lower,
        ):
            return True
    if re.match(
        r"(?is)^(?:can\s+you|do\s+you)\s+(?:search|browse|access)\s+"
        r"(?:the\s+)?(?:web|internet|online)\s*\??\s*$",
        lower,
    ):
        return True
    if re.match(
        r"(?is)^(?:do\s+you\s+have|can\s+you\s+access|can\s+you\s+use|"
        r"are\s+you\s+able\s+to\s+use)\s+(?:a\s+|an\s+|any\s+)?"
        r"(?:web|internet|online|weather|calculator|python|memory|search|"
        r"browsing|fetching)\b[^?]*\??\s*$",
        lower,
    ):
        return True
    return False


def _has_explicit_search(text: str) -> bool:
    return bool(EXPLICIT_SEARCH.search(text) or EXPLICIT_SEARCH_CMD.search(text))
FRESH_SEARCH = re.compile(
    r"\b(?:latest|breaking|most\s+recent|recent\s+news|news\s+about|today'?s\s+news|"
    r"current\s+(?:price|news|score|temperature|weather|president|prime\s+minister|"
    r"richest|wealthiest|champion|winner)|"
    r"newly\s+(?:released|launched|announced|introduced)|just\s+(?:released|launched)|"
    r"recently\s+(?:released|launched)|upcoming\s+(?:phone|mobile|release|launch|game|movie)|"
    r"(?:released|launched)\s+(?:in|on|for)\s+(?:this\s+year|next\s+year|20[2-9]\d)|"
    r"weather(?:\s+(?:today|tomorrow|forecast|in))?|forecast|who\s+won|winner\s+of|"
    r"live\s+score|stock\s+price)\b",
    re.I,
)

# Factual/current lookups that a small offline model cannot safely answer from
# memory.  Ordinary chat, explanations and stable school facts do not match.
FACT_LOOKUP = re.compile(
    r"(?ix)\b(?:"
    r"who\s+(?:is|was|are|were)\s+(?:the\s+)?(?:current\s+)?(?:richest|wealthiest|"
    r"poorest|tallest|shortest|youngest|oldest|best|biggest|largest|greatest|"
    r"most\s+\w+)\b|"
    r"which\s+(?:is\s+|are\s+)?(?:the\s+)?(?:best|top|newest|latest|cheapest|"
    r"fastest|richest|wealthiest|biggest|largest|most\s+\w+)\b|"
    r"(?:best|top|richest|wealthiest|biggest|largest|newest|latest)\b"
    r"[^?.!]{0,60}\b(?:in|of|for)\s+20[2-9]\d\b|"
    r"released\s+(?:in|on|during)\s+20[2-9]\d\b|"
    r"launched\s+(?:in|on|during)\s+20[2-9]\d\b"
    r")"
)

URL_RE = re.compile(r"https?://[^\s<>()\"']+", re.I)
WEATHER_INTENT = re.compile(
    r"\b(?:weather|forecast|temperature|humidity|rain(?:ing)?|"
    r"how\s+(?:hot|cold)\s+is\s+it)\b",
    re.I,
)
WEATHER_LOCATION = re.compile(
    r"(?is)\b(?:weather|forecast|temperature|humidity|rain(?:ing)?|how\s+(?:hot|cold)\s+is\s+it)\b"
    r"(?:\s+like)?"
    r"(?:\s+(?:today|tomorrow|tonight|right\s+now|now|this\s+week))?"
    r"(?:\s+(?:in|for|at|of))?\s+([A-Za-z][A-Za-z .'-]{1,60})"
)
RECALL_INTENT = re.compile(
    r"\b(?:what\s+(?:do\s+you|did\s+you)\s+remember|do\s+you\s+remember|recall|"
    r"what\s+have\s+you\s+(?:saved|stored)|"
    r"what\s+is\s+in\s+(?:your\s+)?memor(?:y|ies)|"
    r"show\s+(?:your\s+)?memor(?:y|ies))\b",
    re.I,
)
FORGET_INTENT = re.compile(r"(?is)^\s*(?:please\s+)?forget\s+(?:that\s+)?(.+)$")
REMEMBER_INTENT = re.compile(
    r"(?is)^\s*(?:please\s+)?"
    r"(?:remember(?:\s+that)?|save\s+(?:this|that)|store\s+this|note\s+that)\b"
    r"[:\s,-]*(.+)$"
)

SEARCH_PREFIX = re.compile(
    r"(?is)^\s*(?:(?:please|can\s+you|could\s+you|would\s+you|will\s+you)\s+)*"
    r"(?:(?:search|google|look\s+up|browse|find\s+out|find)\b"
    r"(?:\s+(?:(?:in|on|through)\s+)?(?:the\s+)?(?:web|internet|online))?"
    r"|(?:search|browse)\s+(?:the\s+)?(?:web|internet|online)\b)"
    r"(?:\s+(?:for|about))?\s*(?:the\s+)?",
    re.I,
)
SEARCH_TRAILING = re.compile(
    r"(?i)\s*\b(?:please\s+)?(?:"
    r"search(?:\s+(?:(?:in|on|through)\s+)?(?:the\s+)?(?:web|internet|online))?|"
    r"look\s+it\s+up|google\s+it|(?:on|in)\s+(?:the\s+)?(?:web|internet|online)|"
    r"for\s+me|please"
    r")\s*[.!?]*$"
)
SEARCH_ONLINE_SUFFIX = re.compile(
    r"(?i)\s*\b(?:on\s+the\s+web|on\s+the\s+internet|in\s+online|online|for\s+me)\s*[.!?]*$"
)

TIMEZONES = [
    ("kerala", "Asia/Kolkata"),
    ("malappuram", "Asia/Kolkata"),
    ("kolkata", "Asia/Kolkata"),
    ("delhi", "Asia/Kolkata"),
    ("india", "Asia/Kolkata"),
    ("ist", "Asia/Kolkata"),
    ("tokyo", "Asia/Tokyo"),
    ("japan", "Asia/Tokyo"),
    ("london", "Europe/London"),
    ("new york", "America/New_York"),
    ("dubai", "Asia/Dubai"),
    ("singapore", "Asia/Singapore"),
    ("sydney", "Australia/Sydney"),
    ("utc", "UTC"),
    ("gmt", "UTC"),
]

_ARITH_TRIGGER = re.compile(
    r"(?is)^\s*(?:(?:please|also)\s+)*(?:calculate|compute|evaluate|what\s+is|what's|how\s+much\s+is|solve)\s+"
)
_ARITH_ALLOWED = re.compile(r"^[0-9\s+\-*/().,%^*]+$")
_WEATHER_STOPWORDS = {
    "today", "tomorrow", "tomorrow's", "tomorrows", "tonight", "right", "now",
    "please", "this", "week", "and", "then", "on", "monday", "tuesday",
    "wednesday", "thursday", "friday", "saturday", "sunday", "for", "the",
    "next", "in", "at", "of", "like", "weather", "forecast", "temperature",
    "humidity", "rain", "raining", "what", "what's", "whats", "is", "it",
    "how", "hot", "cold", "current", "latest", "news", "about", "state",
    "city", "place", "search", "web", "internet", "online", "look", "up",
    "google", "find", "out", "me", "a", "an", "be", "will", "there",
    "tell", "show", "give", "get", "check", "know", "can", "could", "would",
    "you", "how's", "hows", "much", "many", "degrees", "degree", "wind",
    "windy", "sunny", "cloudy", "climate", "conditions", "condition",
}
_WEATHER_LOCATION_SPLIT = re.compile(
    r"(?i)\s+(?:today|tomorrow|tonight|right\s+now|now|please|this\s+week|and|then|"
    r"on\s+(?:monday|tuesday|wednesday|thursday|friday|saturday|sunday))\b"
)


def detect_timezone(text: str) -> str:
    for name, zone in TIMEZONES:
        if re.search(r"\b" + re.escape(name) + r"\b", text, re.I):
            return zone
    return ""


def clean_search_query(text: str) -> str:
    q = text.strip()
    q = SEARCH_PREFIX.sub("", q, count=1)
    q = SEARCH_TRAILING.sub("", q).strip()
    q = SEARCH_ONLINE_SUFFIX.sub("", q).strip()
    q = q.strip().strip("\"'").rstrip("?.!, ").strip()
    q = re.sub(r"(?i)\b(?:biggest|largest)\s+(richest|wealthiest)\b", r"\1", q)
    q = re.sub(r"(?i)\b(richest|wealthiest)\s+(?:biggest|largest)\b", r"\1", q)
    q = re.sub(r"(?i)\bchemobile\b", "mobile", q)
    q = re.sub(r"(?i)\b(released|launched)\s+on\s+(20\d\d)\b", r"\1 in \2", q)
    q = re.sub(r"\s+", " ", q)
    if not q:
        q = re.sub(r"\s+", " ", text).strip().rstrip("?.!, ")
    return q[:180]


def _valid(expr: str) -> bool:
    try:
        calculator(expr)
        return True
    except Exception:
        return False


def _parse_arithmetic_phrase(text: str) -> str | None:
    s = _ARITH_TRIGGER.sub("", text.strip(), count=1).strip()
    s = re.sub(r"(?is)\s*(?:as\s+a\s+decimal|as\s+a\s+fraction|as\s+a\s+number|please)\s*\??\s*$", "", s)
    s = re.sub(r"(?is)\s*[?]+\s*$", "", s).strip()
    if not re.search(r"\d", s):
        return None

    s = re.sub(r"(?i)(\d+(?:\.\d+)?)\s*(?:%|percent)\s*of\s*(\d+(?:\.\d+)?)", r"\1 / 100 * \2", s)
    s = re.sub(r"(?i)\bsquare\s+root\s+of\s+(\d+(?:\.\d+)?)\b", r"sqrt(\1)", s)
    s = re.sub(r"(?i)\b(\d+(?:\.\d+)?)\s+squared\b", r"(\1 ** 2)", s)
    s = re.sub(r"(?i)\b(\d+(?:\.\d+)?)\s+cubed\b", r"(\1 ** 3)", s)
    s = re.sub(r"(?i)\bto\s+the\s+power\s+of\b", "**", s)
    s = re.sub(r"(?i)\b(?:times|multiplied\s+by)\b", "*", s)
    s = re.sub(r"(?i)\bplus\b", "+", s)
    s = re.sub(r"(?i)\bminus\b", "-", s)
    s = re.sub(r"(?i)\bdivided\s+by\b", "/", s)
    s = re.sub(r"(?i)\bover\b", "/", s)
    s = s.replace("×", "*").replace("÷", "/").replace("^", "**")
    s = re.sub(r"\s+", " ", s).strip().rstrip(".,;:!? ")
    if not s or not _ARITH_ALLOWED.match(s):
        return None
    s = s.replace("=", "")
    # Avoid treating plain numbers or dates as a calculation.
    if not re.search(r"[+\-*/^%]|sqrt|\)", s):
        return None
    if re.fullmatch(r"\d{1,4}[-/]\d{1,2}[-/]\d{1,4}", s):
        return None
    return s if _valid(s) else None


def _word_problem_expr(text: str) -> str | None:
    patterns = [
        # A pen costs 18 rupees. What do 7 pens cost? -> 18 * 7
        # If a pen costs 18 rupees, how much do 7 pens cost? -> 18 * 7
        (
            r"(?is)^\s*(?:if\s+)?(?:a|an|the|one|each)\s+[\w\s-]+?\bcosts?\s+(?:is\s+|of\s+)?"
            r"(?:₹|rs\.?|rupees?|\$)?\s*(\d+(?:\.\d+)?)\b.*"
            r"\b(?:what\s+do|how\s+much\s+do|how\s+much\s+for|what\s+is\s+the\s+cost\s+of|"
            r"what\s+is\s+the\s+price\s+of)\s+(\d+(?:\.\d+)?)\b",
            lambda m: f"{m.group(1)} * {m.group(2)}",
        ),
        # A packet has 24 biscuits. How many biscuits are in 7 packets? -> 24 * 7
        (
            r"(?is)\bhas\s+(\d+(?:\.\d+)?)\s+\w+.*\bhow\s+many\b.*\bin\s+(\d+(?:\.\d+)?)\s+\w+",
            lambda m: f"{m.group(1)} * {m.group(2)}",
        ),
        # A class has 42 students split equally into 6 groups. -> 42 / 6
        (
            r"(?is)\b(\d+(?:\.\d+)?)\s+\w+\s+split\s+(?:equally\s+)?into\s+(\d+(?:\.\d+)?)\s+\w+",
            lambda m: f"{m.group(1)} / {m.group(2)}",
        ),
        # A car travels 60 km/h for 2.5 hours. How far? -> 60 * 2.5
        (
            r"(?is)\b(\d+(?:\.\d+)?)\s*(?:km/h|km\s+per\s+hour|mph)\s+for\s+(\d+(?:\.\d+)?)\s*hours?",
            lambda m: f"{m.group(1)} * {m.group(2)}",
        ),
    ]
    for pattern, build in patterns:
        m = re.search(pattern, text)
        if m:
            expr = build(m)
            if _valid(expr):
                return expr
    return None


def _infer_math(text: str) -> str | None:
    parts = re.split(r"(?is),?\s*\bthen\b", text, maxsplit=1)
    head = parts[0].strip()
    expr = _parse_arithmetic_phrase(head) or _word_problem_expr(head)
    if not expr:
        return None
    if len(parts) > 1:
        tail = parts[1]
        m = re.search(
            r"(?is)\b(divide|multiply|add|subtract)\s+"
            r"(?:the\s+result\s+|the\s+answer\s+|it\s+|that\s+)?(?:by\s+)?"
            r"(\d+(?:\.\d+)?)\b",
            tail,
        )
        if m:
            op = {"divide": "/", "multiply": "*", "add": "+", "subtract": "-"}[m.group(1).lower()]
            combined = f"({expr}) {op} {m.group(2)}"
            if _valid(combined):
                expr = combined
    return expr


def extract_weather_location(text: str) -> str:
    m = WEATHER_LOCATION.search(text)
    if not m:
        return ""
    loc = m.group(1)
    loc = _WEATHER_LOCATION_SPLIT.split(loc)[0]
    loc = loc.strip()
    loc = re.sub(
        r"(?i)^(?:(?:be|is|will|to|like|in|for|at|of|the|it|please|tell|show|give|get|check|me)\b[\s,]*)+",
        "",
        loc,
    )
    loc = loc.strip(" .,!?-")[:80]
    if not loc or loc.lower() in {"of", "in", "for", "at", "the", "a", "an", "like"}:
        return ""
    return loc


def _weather_only_query(text: str) -> bool:
    if not WEATHER_INTENT.search(text):
        return False
    query = clean_search_query(text).lower()
    loc = extract_weather_location(text).lower()
    if loc:
        query = query.replace(loc, " ")
    tokens = re.findall(r"[a-z']+", query)
    return not tokens or all(token in _WEATHER_STOPWORDS for token in tokens)


def _clauses(text: str) -> list[str]:
    return [
        part.strip()
        for part in re.split(r"(?is)(?<=[.!?])\s+|\s+\band\b\s+|\s+\balso\b\s+", text)
        if part.strip()
    ]


def _needs_web_search(text: str) -> bool:
    for clause in _clauses(text):
        if _weather_only_query(clause):
            continue
        if _is_capability_or_meta(clause):
            continue
        if _has_explicit_search(clause) or FRESH_SEARCH.search(clause) or FACT_LOOKUP.search(clause):
            return True
    return False


_EMPTY_QUERY_WORDS = {
    "search", "search the web", "search web", "search online", "search internet",
    "search in online", "search on online", "look up", "look it up", "google",
    "web", "online", "internet", "please", "for me",
}


def search_query_source(text: str) -> str:
    clauses = _clauses(text)

    def pick(skip_weather_only: bool) -> str | None:
        for clause in clauses:
            if skip_weather_only and _weather_only_query(clause):
                continue
            if _is_capability_or_meta(clause):
                continue
            if _has_explicit_search(clause) or FRESH_SEARCH.search(clause) or FACT_LOOKUP.search(clause):
                q = clean_search_query(clause)
                if q and q.lower() not in _EMPTY_QUERY_WORDS:
                    return clause
        return None

    if any(WEATHER_INTENT.search(clause) for clause in clauses):
        non_weather = pick(skip_weather_only=True)
        if non_weather:
            return non_weather
    return pick(skip_weather_only=False) or text


def recall_query(text: str) -> str:
    m = re.search(
        r"(?is)\b(?:what\s+(?:do\s+you|did\s+you)\s+remember|do\s+you\s+remember|"
        r"remember|recall)\s+(?:about\s+)?(.+)$",
        text,
    )
    if m:
        q = m.group(1).strip().rstrip("?.! ")
        if q.lower() in ("me", "myself", "i", "anything"):
            return ""
        return q[:120]
    return ""


def _extract_math_any(text: str) -> str | None:
    expr = _infer_math(text)
    if expr:
        return expr
    clauses = re.split(r"(?is)\s+\band\b\s+|[,;]+", text)
    if len(clauses) > 1:
        for clause in clauses:
            expr = _infer_math(clause.strip())
            if expr:
                return expr
    return None


def plan_tool_calls(message: str) -> list[tuple[str, dict[str, Any]]]:
    """Return deterministic tool calls for clear tool intents, or an empty list."""
    text = str(message or "").strip()
    if not text:
        return []

    lower = text.lower()

    # Capability/meta questions and web-app generation requests are answered
    # directly by the model, never routed to a tool.
    if _is_capability_or_meta(text) or is_html_generation_request(text):
        return []

    # Persistent memory: explicit recall / forget / remember requests.
    if RECALL_INTENT.search(text):
        return [("recall", {"query": recall_query(text)})]
    forget_match = FORGET_INTENT.match(text)
    if forget_match:
        query = forget_match.group(1).strip().strip("?.! ")[:500]
        if query:
            return [("forget", {"text": query})]
    remember_match = REMEMBER_INTENT.match(text)
    if remember_match:
        fact = remember_match.group(1).strip().strip("?.! ")[:1000]
        if fact:
            return [("remember", {"text": fact})]

    calls: list[tuple[str, dict[str, Any]]] = []

    # URL reader: fetch the first explicit link in the message.
    urls = URL_RE.findall(text)
    if urls:
        calls.append(("fetch_url", {"url": urls[0].rstrip(".,;:!?)]")}))

    # Weather has a dedicated structured tool.
    has_weather = False
    if WEATHER_INTENT.search(text):
        location = extract_weather_location(text)
        if location:
            calls.append(("weather", {"location": location}))
            has_weather = True

    # Date/time questions.
    if "time complexity" not in lower and "time zone" not in lower and DATETIME_INTENT.search(text):
        calls.append(("get_datetime", {"timezone": detect_timezone(text)}))

    # General web search (skip when a weather call already covers the query).
    if _needs_web_search(text):
        calls.append(("web_search", {"query": clean_search_query(search_query_source(text))}))

    # Arithmetic / word problems.
    expr = _extract_math_any(text)
    if expr:
        calls.append(("calculator", {"expression": expr}))

    # Deduplicate while preserving order, and cap to a sensible plan size.
    unique: list[tuple[str, dict[str, Any]]] = []
    seen: set[str] = set()
    for name, args in calls:
        key = name + ":" + str(sorted(args.items()))
        if key not in seen:
            seen.add(key)
            unique.append((name, args))
    return unique[:4]

# ----------------------------------------------------------------- interaction
_REQUESTS_PYTHON = re.compile(
    r"(?ix)\b(?:"
    r"(?:run|execute|debug|test|write|create|make|show|give|fix|complete|edit|"
    r"generate|print|implement)\b[^.!?]{0,80}\bpython\b|"
    r"\bpython\b[^.!?]{0,80}\b(?:code|script|program|function|snippet|"
    r"solution|repl|shell|output)\b|"
    r"(?:run|execute|test|debug)\s+(?:this\s+|the\s+|following\s+)?"
    r"(?:python\s+)?(?:code|script|program|snippet)\b|"
    r"^\s*(?:python|py)\s*[:\n]"
    r")"
)
_MATH_INTENT_WORD = re.compile(
    r"(?ix)\b(?:calculate|compute|evaluate|solve|multiply|divide|add|subtract|"
    r"sum|average|percent(?:age)?|square\s+root|squared|cubed|times|plus|minus|"
    r"to\s+the\s+power|how\s+much\s+is)\b"
)
_QUESTION_START = re.compile(
    r"(?is)^\s*(?:please\s+|kindly\s+)?(?:(?:can|could|would|will)\s+you\s+)?"
    r"(?:who|what|which|when|where|why|how|is|are|was|were|do|does|did|"
    r"will|should|tell\s+me\s+(?:about|who|what|which|when|where|why|how)|"
    r"find\s+out|look\s+up|search|google)\b"
)
_SOCIAL_OR_PERSONAL = re.compile(
    r"(?is)^\s*(?:hi|hello|hey|good\s+(?:morning|evening|afternoon)|"
    r"how\s+are\s+you|how(?:'s|\s+is)\s+it\s+going|what(?:'s|\s+is)\s+up|"
    r"thanks?(?:\s+you)?|bye|goodbye|i\s+(?:have|like|love|feel|am|'m|want|need)|"
    r"my\s+|we\s+|let(?:'s|\s+us)|please\s+(?:write|make|give|show)|"
    r"write\s+(?:me\s+)?(?:a|an|the)\b|tell\s+me\s+a\s+joke|"
    r"what\s+should\s+i\b|what\s+can\s+i\b|how\s+(?:do|can|should)\s+i\b)"
)
_IDENTITY_OR_KNOWN = re.compile(
    r"(?ix)^\s*(?:who|what)\s+(?:are|is)\s+you\b|"
    r"\b(?:who\s+(?:created|made|trained|owns?|built)|your\s+(?:name|creator|owner)|"
    r"who\s+is\s+ilhan|who\s+is\s+(?:muhammed|muhammad)\s+salih|"
    r"jacinto|diakos|jdc\s+community\s+clinic|do\s+you\s+know\s+ilhan)\b"
)
_HOWTO_OR_OPINION = re.compile(
    r"(?is)^\s*(?:how\s+(?:do|can|could|should|would)\s+(?:i|you|we)\b|"
    r"what\s+(?:should|would|could|can)\s+(?:i|you|we)\b|"
    r"write\s+|translate\s+|summari[sz]e\s+|fix\s+this\s+|explain\s+|"
    r"give\s+me\s+(?:a|an|some|three|two|tips)\b|tell\s+me\s+a\s+joke\b)"
)
_UNCERTAIN_ANSWER = re.compile(
    r"(?ix)\b(?:i\s*(?:'m|am)?\s*not\s+sure|i\s+do\s+not\s+know|"
    r"i\s+don'?t\s+know|i\s+(?:can'?t|cannot|couldn'?t|could\s+not)\s+"
    r"(?:find|answer|say|verify|confirm|tell)|not\s+certain|uncertain|unknown|"
    r"no\s+(?:reliable\s+)?(?:information|results)|"
    r"i\s+have\s+no\s+(?:information|idea)|i\s+lack\s+(?:information|knowledge)|"
    r"i\s+don'?t\s+have\s+(?:enough\s+)?(?:information|knowledge)|"
    r"(?:i\s+think|probably|possibly|i\s+believe))\b"
)
_WEB_LOOKUP_START = re.compile(
    r"(?is)^\s*(?:please\s+|kindly\s+)?(?:(?:can|could|would|will)\s+you\s+)?"
    r"(?:who|what|which|when|where|tell\s+me\s+(?:about|who|what|which|when|where)|"
    r"find\s+out|look\s+up|search|google)\b"
)


def _requests_python(text: str) -> bool:
    return bool(_REQUESTS_PYTHON.search(text))


def _has_math_intent(text: str) -> bool:
    if not re.search(r"\d", text):
        return False
    if re.search(r"\d\s*[+\-*/^%×÷=]|[+\-*/^%×÷=]\s*\d", text):
        return True
    return bool(_MATH_INTENT_WORD.search(text))


def _is_web_lookup_question(text: str) -> bool:
    if _is_capability_or_meta(text) or is_html_generation_request(text):
        return False
    if _IDENTITY_OR_KNOWN.search(text) or _HOWTO_OR_OPINION.match(text):
        return False
    if _SOCIAL_OR_PERSONAL.match(text):
        return False
    if not _QUESTION_START.search(text):
        return False
    # Facts/time/weather/memory/math have their own deterministic routes.
    if DATETIME_INTENT.search(text) or WEATHER_INTENT.search(text):
        return False
    if RECALL_INTENT.search(text) or FORGET_INTENT.match(text) or REMEMBER_INTENT.match(text):
        return False
    if _extract_math_any(text) or _requests_python(text):
        return False
    return True


def is_tool_call_justified(
    message: str,
    name: str,
    arguments: dict[str, Any] | None = None,
) -> bool:
    """Guard model-initiated calls so casual chat never triggers tools."""
    text = str(message or "").strip()
    if not text:
        return False
    tool = normalize_tool_name(name)
    args = arguments if isinstance(arguments, dict) else {}
    if _is_capability_or_meta(text) or is_html_generation_request(text):
        return False
    planned = {call_name for call_name, _ in plan_tool_calls(text)}

    if tool == "python":
        code = args.get("code") or args.get("input") or ""
        return _requests_python(text) and bool(str(code).strip())
    if tool == "calculator":
        expr = args.get("expression") or args.get("expr") or args.get("input") or ""
        return ("calculator" in planned or _has_math_intent(text)) and bool(str(expr).strip())
    if tool == "web_search":
        query = args.get("query") or args.get("q") or args.get("input") or ""
        if not str(query).strip():
            return False
        if "web_search" in planned:
            return True
        if planned:
            return False
        return _is_web_lookup_question(text)
    if tool == "get_datetime":
        return "get_datetime" in planned
    if tool == "weather":
        return "weather" in planned
    if tool == "remember":
        return "remember" in planned
    if tool == "recall":
        return "recall" in planned
    if tool == "forget":
        return "forget" in planned
    if tool == "fetch_url":
        url = str(args.get("url") or args.get("link") or args.get("input") or "").strip()
        return "fetch_url" in planned and bool(URL_RE.search(text)) and bool(url)
    return False


def should_search_after_answer(message: str, answer: str) -> bool:
    """True when an answer admits uncertainty on a factual question."""
    text = str(message or "").strip()
    reply = str(answer or "").strip()
    if not text or not reply:
        return False
    if _is_capability_or_meta(text) or is_html_generation_request(text):
        return False
    if _IDENTITY_OR_KNOWN.search(text) or _SOCIAL_OR_PERSONAL.match(text):
        return False
    if _HOWTO_OR_OPINION.match(text):
        return False
    if not _is_web_lookup_question(text) and not (
        _WEB_LOOKUP_START.search(text) and ("?" in text or _QUESTION_START.search(text))
    ):
        return False
    return bool(_UNCERTAIN_ANSWER.search(reply))
