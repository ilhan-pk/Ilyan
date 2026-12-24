#!/usr/bin/env python3
"""Fast regression checks for Ilyan's training pipeline.

Run before every training run (and locally): python3 tools/regression_tests.py
No GPU or model download needed. Checks datasets, probe/fix coverage, persistent
failure tracking, web lesson validity, and the continual-learning safeguards.
"""
import json
import os
import re
import sys
from html.parser import HTMLParser

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

ERRORS = []


def check(condition, message):
    if not condition:
        ERRORS.append(message)


def load_jsonl(path):
    rows = []
    with open(path, encoding="utf-8") as f:
        for i, line in enumerate(f, 1):
            line = line.strip()
            if not line:
                continue
            try:
                rows.append(json.loads(line))
            except Exception as e:
                ERRORS.append(f"{path}:{i}: invalid JSON ({e})")
    return rows


def expect_matches(expect, answer):
    low = answer.lower()
    return any(str(k).lower() in low for k in expect)


# ------------------------------------------------------------ local datasets
for path, minimum in [
    ("data.jsonl", 200), ("kerala.jsonl", 100), ("math.jsonl", 1000),
    ("arith.jsonl", 200), ("ilhanmade.jsonl", 2060), ("python.jsonl", 400),
    ("python_advanced.jsonl", 100), ("coding.jsonl", 35), ("reasoning.jsonl", 25), ("web_lessons.jsonl", 30),
    ("agent_lessons.jsonl", 250), ("probe_fixes.jsonl", 77), ("probe_history.jsonl", 1),
]:
    check(os.path.exists(path), f"missing {path}")
    if os.path.exists(path):
        rows = load_jsonl(path)
        check(len(rows) >= minimum, f"{path} has only {len(rows)} rows, expected >= {minimum}")
        if path not in ("probe_history.jsonl",):
            bad = [r for r in rows if not str(r.get("user", "")).strip() or not str(r.get("assistant", "")).strip()]
            check(not bad, f"{path} has {len(bad)} row(s) missing user/assistant")

# -------------------------------------------------------------------- probes
probes = load_jsonl("probe.jsonl")
check(len(probes) == 77, f"probe.jsonl must keep 77 probes, found {len(probes)}")
probe_users = [p["user"] for p in probes]
check(len(set(probe_users)) == len(probe_users), "probe.jsonl contains duplicate users")
check(all(p.get("expect") for p in probes), "probe.jsonl has a probe with empty expect list")

# every probe has a corrective answer and every corrective answer passes its probe
fixes = load_jsonl("probe_fixes.jsonl")
fix_by_user = {}
for row in fixes:
    fix_by_user.setdefault(row["user"], []).append(row)
for p in probes:
    rows = fix_by_user.get(p["user"], [])
    check(bool(rows), f"probe_fixes.jsonl missing correction for: {p['user']!r}")
    for row in rows:
        check(expect_matches(p["expect"], row["assistant"]),
              f"probe fix fails its own expect keywords: {p['user']!r} -> {row['assistant']!r}")
for user in fix_by_user:
    check(user in probe_users, f"probe_fixes.jsonl has non-probe user {user!r}")

# failure tracking covers every historical failure and every failed probe has a fix
history = load_jsonl("probe_history.jsonl")
history_failures = set()
for rec in history:
    _fail = list(rec.get("before_failures") or [])
    for chk in rec.get("checks") or []:
        _fail.extend(chk.get("failures") or [])
    _fail.extend(rec.get("raw_after_failures") or [])
    if not rec.get("raw_after_failures"):
        _fail.extend(rec.get("after_failures") or [])
    _fail.extend(rec.get("final_failures") or [])
    for q in _fail:
        history_failures.add(q)
        check(q in probe_users, f"probe_history.jsonl references unknown probe {q!r}")
        check(q in fix_by_user, f"historical failure has no probe fix: {q!r}")

# --------------------------------------------------------------- web lessons
web = load_jsonl("web_lessons.jsonl")
full_pages = [r for r in web if r["assistant"].lstrip().lower().startswith("<!doctype html>")]
check(len(full_pages) >= 8, "expected at least 8 complete web app lessons")
VOID = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link",
        "meta", "param", "source", "track", "wbr"}


class Balance(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=False)
        self.stack = []
        self.errors = []

    def handle_starttag(self, tag, attrs):
        if tag not in VOID:
            self.stack.append(tag)

    def handle_endtag(self, tag):
        if tag in VOID:
            return
        if not self.stack or self.stack[-1] != tag:
            self.errors.append(f"unexpected </{tag}>")
        else:
            self.stack.pop()

    def close(self):
        super().close()
        if self.stack:
            self.errors.append("unclosed " + ",".join(self.stack))


def validate_page(text, label):
    check('name="viewport"' in text, f"{label}: missing responsive viewport meta")
    b = Balance()
    b.feed(text)
    b.close()
    check(not b.errors, f"{label}: HTML tag errors {b.errors[:3]}")
    style = "\n".join(re.findall(r"<style[^>]*>(.*?)</style>", text, re.S | re.I))
    check(style.count("{") == style.count("}"), f"{label}: unbalanced CSS braces")
    defined = set(re.findall(r"\.([A-Za-z][\w-]*)", style))
    used = set()
    for attr in re.findall(r'class=["\']([^"\']+)["\']', text):
        used.update(attr.split())
    for attrs in re.findall(r'className\s*=\s*["\']([^"\']+)["\']', text):
        used.update(attrs.split())
    for attr in re.findall(r'classList\.(?:add|toggle)\(\s*["\']([^"\']+)["\']', text):
        used.update(attr.split())
    missing = sorted(c for c in used if c not in defined)
    check(not missing, f"{label}: undefined CSS classes {missing}")
    ids = set(re.findall(r'\bid=["\']([^"\']+)["\']',
                         re.sub(r"<script.*?</script>", "", text, flags=re.S | re.I)))
    refs = set(re.findall(r'getElementById\(\s*["\']([^"\']+)["\']', text))
    refs.update(re.findall(r'\$\(\s*["\']([^"\']+)["\']', text))
    missing_ids = sorted(x for x in refs if x not in ids)
    check(not missing_ids, f"{label}: JS references missing ids {missing_ids}")
    check(len(text) <= 3600, f"{label}: page too long ({len(text)} chars) for MAX_LEN_APP budget")
    for banned in ("border-right-offset-0", "lg:px-12", "See all", "Time is of the mind"):
        check(banned not in text, f"{label}: broken-output artifact {banned!r} leaked into fixed page")


for r in full_pages:
    validate_page(r["assistant"], "web lesson: " + r["user"][:50])

note_rows = [r for r in full_pages if "note" in r["user"].lower() and "notes" in r["assistant"].lower()]
check(len(note_rows) >= 1, "no complete note-taking app lesson found")
if note_rows:
    note = note_rows[0]["assistant"]
    for token in ("localStorage", "JSON.parse", "JSON.stringify", "Edit", "Delete",
                  "Search", "addEventListener" if "addEventListener" in note else "oninput",
                  "onsubmit", "render()"):
        check(token in note, f"note app missing required feature token: {token}")
    check('id="q"' in note or "id='q'" in note, "note app has no search input")
    check("preventDefault" in note, "note app form does not prevent page reload")
fix_rows = [r for r in web if "broken note-app" in r["user"].lower()]
check(len(fix_rows) >= 2, "missing note-app diagnosis + corrected code lessons")
debug_rows = [r for r in web if any(w in r["user"].lower() for w in ("fix", "debug", "why", "broken", "wrong"))]
check(len(debug_rows) >= 8, "too few self-debugging web lessons")
check(any("undefined" in r["assistant"].lower() and "class" in r["assistant"].lower() for r in web),
      "missing lesson about undefined CSS classes")
check(any("etElementById" in r["user"] for r in web), "missing fix for truncated JS fragment")
check(any("localStorage" in r["user"] and ("refresh" in r["user"] or "disappear" in r["user"] or "save" in r["user"])
          for r in web), "missing localStorage debugging lesson")

web_text = "\n".join((r["user"] + " " + r["assistant"]).lower() for r in web)
for topic in ["flexbox", "grid-template-columns", "@keyframes", "@media", "semantic",
              "validation", "debounce", "localstorage",
              "async", "destructuring", "clamp(", "intersectionobserver",
              "sticky", "specificity", "box-sizing", "canvas", "intl"]:
    check(topic in web_text, f"web_lessons.jsonl missing HTML/CSS/JS lesson topic: {topic}")

# ------------------------------------------------------------ agent lessons
agent_rows = load_jsonl("agent_lessons.jsonl")
agent_tools = {"calculator", "python", "get_datetime", "web_search", "fetch_url", "weather", "remember", "recall", "forget"}
agent_kinds = {}
agent_tool_calls = 0
agent_direct = 0
for idx, row in enumerate(agent_rows, 1):
    turns = row.get("turns")
    check(isinstance(turns, list) and len(turns) >= 2, f"agent_lessons.jsonl:{idx}: missing turns")
    if not isinstance(turns, list):
        continue
    agent_kinds[row.get("kind", "")] = agent_kinds.get(row.get("kind", ""), 0) + 1
    check(turns[0].get("role") == "user" and turns[-1].get("role") == "assistant",
          f"agent_lessons.jsonl:{idx}: turns must start with user and end with assistant")
    for msg in turns:
        role, content = msg.get("role"), str(msg.get("content", ""))
        check(role in ("user", "assistant") and content.strip(),
              f"agent_lessons.jsonl:{idx}: empty or invalid turn")
        if role != "assistant":
            continue
        if content.startswith("TOOL:"):
            agent_tool_calls += 1
            try:
                call = json.loads(content[5:].strip())
                args = call.get("arguments")
                check(call.get("name") in agent_tools, f"agent_lessons.jsonl:{idx}: unknown tool {call.get('name')!r}")
                check(isinstance(args, dict) and args, f"agent_lessons.jsonl:{idx}: tool arguments must be a non-empty dict")
            except Exception as exc:
                check(False, f"agent_lessons.jsonl:{idx}: invalid TOOL JSON ({exc})")
        else:
            check("TOOL:" not in content.upper(), f"agent_lessons.jsonl:{idx}: final answer leaks TOOL line")
            if row.get("kind") == "direct":
                agent_direct += 1
    if row.get("kind") == "direct":
        check(not any(str(m.get("content", "")).startswith("TOOL:") for m in turns),
              f"agent_lessons.jsonl:{idx}: direct row must not call a tool")
    check(turns[-1].get("content") == row.get("assistant"),
          f"agent_lessons.jsonl:{idx}: assistant field must match final turn")
check(agent_tool_calls >= 150, f"too few agent tool-call turns: {agent_tool_calls}")
check(agent_direct >= 100, f"too few direct/no-tool agent lessons: {agent_direct}")
check(agent_kinds.get("multi_tool", 0) >= 5, "agent lessons need multi-tool chains")
check(agent_kinds.get("recovery", 0) >= 1, "agent lessons need tool-error recovery examples")
check(all("OBSERVATION (" in str(m.get("content", ""))
          for r in agent_rows for m in (r.get("turns") or [])
          if m.get("role") == "user" and str(m.get("content", "")).startswith("OBSERVATION (")),
      "malformed observation turns")
check(any("17 * 6" in str(m.get("content", "")) for r in agent_rows for m in (r.get("turns") or [])),
      "agent lessons missing basic calculator example")

# Screenshot-driven agent regressions: deterministic routing, aliases and
# markup cleanup must keep tools working even when the small model flails.
lesson_by_user = {str(r.get("user", "")): r for r in agent_rows}
for user, expected_name in [
    ("A pen costs 18 rupees. What do 7 pens cost?", "calculator"),
    ("What is the current date and time?", "get_datetime"),
    ("Search the web for the latest news about ISRO.", "web_search"),
    ("Search the web for tomorrow's weather in Malappuram.", "weather"),
    ("Who won the most recent Formula 1 race?", "web_search"),
]:
    row = lesson_by_user.get(user)
    check(row is not None, f"agent_lessons.jsonl missing screenshot regression lesson: {user!r}")
    if row:
        tool_contents = [
            str(m.get("content", ""))
            for m in (row.get("turns") or [])
            if m.get("role") == "assistant" and str(m.get("content", "")).startswith("TOOL:")
        ]
        check(tool_contents, f"agent lesson for {user!r} has no tool call")
        if tool_contents:
            try:
                call = json.loads(tool_contents[0][5:].strip())
                check(call.get("name") == expected_name,
                      f"agent lesson for {user!r} calls {call.get('name')!r}, expected {expected_name!r}")
            except Exception as exc:
                check(False, f"agent lesson for {user!r} has invalid TOOL JSON ({exc})")
for row in agent_rows:
    final = str(row.get("assistant", ""))
    check("<tool_call" not in final.lower(), "agent lesson final answer leaks <tool_call> markup")
    check("tool_name" not in final.lower(), "agent lesson final answer leaks placeholder tool_name")

try:
    from agent.planner import (
        clean_search_query, is_tool_call_justified, plan_tool_calls,
        should_search_after_answer,
    )
    from agent.tools import parse_tool_call, strip_tool_markup

    planner_cases = [
        ("Who won the most recent Formula 1 race?", "web_search", "query", "Formula 1"),
        ("Search the web for the latest news about ISRO.", "web_search", "query", "latest news about ISRO"),
        ("Search the web for tomorrow's weather in Malappuram.", "weather", "location", "Malappuram"),
        ("What is the weather in Kerala today?", "weather", "location", "Kerala"),
        ("Tell me the weather in Malappuram tomorrow.", "weather", "location", "Malappuram"),
        ("What will the weather be like in Kerala tomorrow?", "weather", "location", "Kerala"),
        ("How hot is it in Kerala?", "weather", "location", "Kerala"),
        ("A pen costs 18 rupees. What do 7 pens cost?", "calculator", "expression", "18 * 7"),
        ("What is the current date and time?", "get_datetime", "timezone", ""),
        ("What time is it in Kerala right now?", "get_datetime", "timezone", "Asia/Kolkata"),
        ("Calculate 12 × 3, then divide the result by 4.", "calculator", "expression", "(12 * 3) / 4"),
        ("Remember that my favourite colour is blue.", "remember", "text", "favourite colour is blue"),
        ("What do you remember about my favourite colour?", "recall", "query", "favourite colour"),
        ("Forget my favourite colour.", "forget", "text", "favourite colour"),
        ("Summarize https://example.com/page", "fetch_url", "url", "https://example.com/page"),
    ]
    for question, tool_name, key, value in planner_cases:
        plans = plan_tool_calls(question)
        check(len(plans) == 1 and plans[0][0] == tool_name,
              f"planner failed for {question!r}: {plans!r}")
        if len(plans) == 1:
            check(value.lower() in str(plans[0][1].get(key, "")).lower(),
                  f"planner arg mismatch for {question!r}: {plans!r}")
    check(plan_tool_calls("What is the capital of Kerala?") == [],
          "planner should not trigger a tool for a direct known question")
    check(plan_tool_calls("What is the time complexity of quicksort?") == [],
          "planner should not mistake time complexity for get_datetime")
    check(plan_tool_calls("Who created you?") == [],
          "planner should not trigger tools for identity questions")
    check(plan_tool_calls("What is a good way to remember new words?") == [],
          "planner should not trigger memory tools for ordinary questions")

    # Screenshot 155640: casual statements must never trigger tools.
    for q in ["I have a pet", "I have 2 cats", "My dog is 5 years old"]:
        check(plan_tool_calls(q) == [],
              f"planner wrongly routed casual statement {q!r}: {plan_tool_calls(q)!r}")
        for tool_name, args in [
            ("python", {"code": "from math import sqrt; print(sqrt(12))"}),
            ("calculator", {"expression": "2 + 3 * 2"}),
            ("web_search", {"query": "pet"}),
        ]:
            check(not is_tool_call_justified(q, tool_name, args),
                  f"model-initiated {tool_name} must be rejected for {q!r}")
    check(is_tool_call_justified(
              "Write Python code to print 1+2", "python", {"code": "print(3)"}),
          "explicit Python request should allow a python call")
    check(is_tool_call_justified(
              "A pen costs 18 rupees. What do 7 pens cost?", "calculator",
              {"expression": "18 * 7"}),
          "word problem should allow a calculator call")

    # Screenshot 155338/160111: current/factual lookups must search.
    for q in [
        "Which mobile phone is newly released on 2026",
        "Who is the richest man in India",
        "Who is the best cricketer in India",
        "Search about who is the biggest richest man in India",
    ]:
        plans = plan_tool_calls(q)
        check([p[0] for p in plans] == ["web_search"],
              f"planner failed factual lookup {q!r}: {plans!r}")
    check(plan_tool_calls("Who are you?") == [],
          "planner should not trigger tools for identity question")
    # Screenshot 155449: search prefixes must be removed from the query.
    cleaned = clean_search_query("Search in online which is the best chemobile phone in 2026")
    check("online" not in cleaned.lower() and "search" not in cleaned.lower()
          and "2026" in cleaned,
          f"search query cleaning failed: {cleaned!r}")
    check("richest" in clean_search_query("Search about who is the biggest richest man in India").lower(),
          "search query cleaning dropped the key term")

    # Coding curriculum: complete runnable programs, data structures built from
    # scratch, debugging drills and expert problem-solving workflow lessons.
    python_rows = load_jsonl("python.jsonl")
    python_text = "\n".join((r["user"] + " " + r["assistant"]).lower() for r in python_rows)
    for topic in ["bankaccount", "expense tracker", "linked list", "dijkstra",
                  "binary search tree", "gradebook", "mutable", "late binding" ,
                  "password", "time complexity", "edge cases", "refactor",
                  "lrucache", "trie", "quicksort", "dynamic programming"]:
        check(topic in python_text, f"python.jsonl missing coding lesson topic: {topic}")
    check(sum("```python" in r["assistant"] for r in python_rows) >= 300,
          "python.jsonl has too few complete-code lessons")
    coding_rows = load_jsonl("coding.jsonl")
    coding_text = "\n".join((r["user"] + " " + r["assistant"]).lower() for r in coding_rows)
    for topic in ["javac", "bankaccount", "hashmap", "hashset", "interface",
                  "generics", "try-catch" ,"enum"]:
        check(topic in coding_text, f"coding.jsonl missing Java lesson topic: {topic}")
    check(sum("```java" in r["assistant"] for r in coding_rows) >= 25,
          "coding.jsonl has too few complete Java programs")
    reasoning_rows = load_jsonl("reasoning.jsonl")
    reasoning_text = "\n".join((r["user"] + " " + r["assistant"]).lower() for r in reasoning_rows)
    for topic in ["counterexample", "piano tuner", "inclusion", "harmonic",
                  "work backwards", "confounder", "brute force"]:
        check(topic in reasoning_text, f"reasoning.jsonl missing lesson topic: {topic}")
    check(sum("```python" in r["assistant"] for r in reasoning_rows) >= 2,
          "reasoning.jsonl missing code-verified lessons")
    check(all(len(r["assistant"]) <= 1500 for r in reasoning_rows),
          "reasoning lesson too long for the 512-token replay budget")

    prompt_text = open("agent/prompt.py", encoding="utf-8").read()
    check("runnable snippet" in prompt_text and "python tool only when the user asks" in prompt_text,
          "agent/prompt.py missing the coding-quality rule")
    multi_plan = plan_tool_calls("Fetch https://example.com and also calculate 12 * 3.")
    check([p[0] for p in multi_plan] == ["fetch_url", "calculator"],
          f"planner failed multi-tool plan: {multi_plan!r}")

    array_call = parse_tool_call('<tool_call>[{"name": "search", "arguments": {"query": "ISRO"}}]</tool_call>')
    check(array_call == ("web_search", {"query": "ISRO"}),
          f"parser failed array/alias tool call: {array_call!r}")
    weather_call = parse_tool_call('{"name": "weather", "arguments": {"state": "Kerala"}}')
    check(weather_call is not None and weather_call[0] == "weather",
          f"parser failed weather alias: {weather_call!r}")
    check(parse_tool_call('TOOL: {"name": "fetch", "arguments": {"url": "https://example.com"}}') ==
          ("fetch_url", {"url": "https://example.com"}), "parser failed fetch_url alias")
    check(parse_tool_call('TOOL: {"name": "remember", "arguments": {"text": "my name is Ilhan"}}') ==
          ("remember", {"text": "my name is Ilhan"}), "parser failed remember alias")
    check(parse_tool_call('TOOL: {"name": "recall", "arguments": {"query": "name"}}') ==
          ("recall", {"query": "name"}), "parser failed recall alias")
    check(parse_tool_call('TOOL: {"name": "forget", "arguments": {"query": "name"}}') ==
          ("forget", {"query": "name"}), "parser failed forget alias")
    check(parse_tool_call('TOOL: {"name": "tool_name", "arguments": {"tool": "system"}}') is None,
          "placeholder tool_name must be rejected as a parse error")
    cleaned = strip_tool_markup('Hello\n<tool_call>[{"name": "calculator", "arguments": {}}]</tool_call>\nTOOL: {"bad": 1}')
    check(cleaned == "Hello", f"strip_tool_markup leaked markup: {cleaned!r}")

    import tempfile
    from agent.tools import execute_tool
    check(execute_tool("calculator", {"expression": "17 * 6"}) == "102",
          "calculator tool failed")
    check(execute_tool("weather", {}, allow_web=False).startswith("Error:"),
          "weather tool should return an error without a location or web access")
    check(execute_tool("fetch_url", {"url": "not-a-url"}, allow_web=False).startswith("Error:"),
          "fetch_url should reject invalid URLs")
    with tempfile.TemporaryDirectory() as tmp:
        mem = os.path.join(tmp, "memory.json")
        check(execute_tool("remember", {"text": "my name is Ilhan"}, memory_path=mem).startswith("Remembered:"),
              "remember tool failed")
        recalled = execute_tool("recall", {"query": "name"}, memory_path=mem)
        check("my name is Ilhan" in recalled, f"recall tool failed: {recalled!r}")
        forgot = execute_tool("forget", {"text": "name"}, memory_path=mem)
        check("Forgot" in forgot, f"forget tool failed: {forgot!r}")
        check("No memories" in execute_tool("recall", {"query": ""}, memory_path=mem),
              "forget did not remove the memory")
        execute_tool("remember", {"text": "fact one"}, memory_path=mem)
        execute_tool("remember", {"text": "fact two"}, memory_path=mem)
        execute_tool("forget", {"text": "everything"}, memory_path=mem)
        check("No memories" in execute_tool("recall", {"query": ""}, memory_path=mem),
              "forget everything did not clear all memories")
    for name in ("weather", "fetch_url", "remember", "recall", "forget"):
        check(name in open("agent/prompt.py", encoding="utf-8").read(),
              f"agent/prompt.py missing new tool {name!r}")
    kerala_time = execute_tool("get_datetime", {"timezone": "Kerala"})
    check(not kerala_time.startswith("Error:") and "IST" in kerala_time,
          f"get_datetime should accept friendly timezone names like Kerala: {kerala_time!r}")
    from agent.core import _finalize_answer, _is_generic_answer, IlyanAgent
    from agent.tools import is_known_tool, TOOL_NAMES
    from agent.webgen import (
        HTML_RULES, HTML_SYSTEM, auto_fix_html, extract_html,
        is_html_generation_request, validate_html,
    )

    # Capability/meta questions and web-app generation must never trigger a tool.
    for q in [
        "Do you have a web search tool?",
        "Do you have a web search tool",
        "Can you search the web?",
        "What tools do you have?",
        "What can you do?",
        "Build a phone design in HTML.",
        "Create a black-and-white notes app.",
    ]:
        check(plan_tool_calls(q) == [], f"planner wrongly routed meta/HTML request {q!r}: {plan_tool_calls(q)!r}")
    check([p[0] for p in plan_tool_calls("Search about who is Narendra Modi")] == ["web_search"],
          "planner failed explicit 'search about' lookup")
    check(is_html_generation_request("Build a phone design in HTML."),
          "HTML generation request not detected")
    check(not is_html_generation_request("How do I make a button in HTML?"),
          "HTML how-to question wrongly treated as generation request")
    check(not is_html_generation_request("Write a Python script to sort numbers"),
          "Python request wrongly treated as HTML generation request")

    check(not is_known_tool("phone") and is_known_tool("web_search"),
          "is_known_tool must accept real tools and reject invented tools")
    check(execute_tool("phone", {"size": 50}).startswith("Error:"),
          "unknown tool must return an error instead of executing")

    check(_is_generic_answer("Do you need further assistance?"),
          "generic filler answer not detected")

    # A failed web lookup must never become a confident made-up answer.
    failed_search_trace = [{
        "type": "tool", "name": "web_search", "arguments": {},
        "result": "No web results found for 'x' (web search may be offline).", "round": 1,
    }]
    invented = _finalize_answer(
        "The Pixel 5 is the newly released phone in 2026.",
        failed_search_trace,
        "Which mobile phone is newly released on 2026",
    )
    check("Pixel 5" not in invented and ("not sure" in invented.lower() or "don't" in invented.lower()),
          f"failed search was not replaced with an honest unknown: {invented!r}")
    # Names/numbers absent from the observation must not be asserted.
    grounded = _finalize_answer(
        "Muhammed Salih is the richest man in India.",
        [{"type": "tool", "name": "web_search", "arguments": {},
          "result": "- Top 10 richest person in India: Mukesh Ambani, Gautam Adani lead.",
          "round": 1}],
        "Who is the richest man in India",
    )
    check("Muhammed Salih" not in grounded,
          f"ungrounded web answer was not rejected: {grounded!r}")
    from agent.prompt import ASK_ME_RULES, ask_me_system
    check("Ask Anything mode" in ASK_ME_RULES,
          "agent/prompt.py missing Ask Anything rules")
    ask_systems = []
    def fake_ask_chat(messages, **kwargs):
        ask_systems.append(str(messages[0].get("content") or ""))
        return "What's something you've been curious about lately?"
    ask_answer, _ = IlyanAgent(fake_ask_chat, ask_me=True).run("Ask me anything")
    check(ask_answer == "What's something you've been curious about lately?"
          and ask_systems and "Ask Anything mode" in ask_systems[0]
          and ask_systems[0] == ask_me_system(),
          f"Ask Anything mode did not use its question-leading prompt: {ask_systems[:1]!r}")

    check(_finalize_answer(
              "Mukesh Ambani is the richest man in India.",
              [{"type": "tool", "name": "web_search", "arguments": {},
                "result": "- Top 10 richest person in India: Mukesh Ambani, Gautam Adani lead.",
                "round": 1}],
              "Who is the richest man in India",
          ).startswith("Mukesh Ambani"),
          "grounded web answer was wrongly rejected")

    # Uncertainty on a factual question triggers an automatic web fallback.
    check(should_search_after_answer("Who is the president of France?", "I'm not sure."),
          "uncertain factual answer should trigger web fallback")
    check(not should_search_after_answer("I have a pet", "I'm not sure."),
          "casual statement must not trigger the uncertainty fallback")

    fallback_queries = []
    import agent.core as agent_core
    original_execute = agent_core.execute_tool
    def fake_execute(name, args, **kwargs):
        fallback_queries.append((name, args))
        return "- Emmanuel Macron is the President of France."
    fallback_replies = iter([
        "I am not sure who the president of France is.",
        "Emmanuel Macron is the president of France.",
    ])
    agent_core.execute_tool = fake_execute
    try:
        fallback_answer, fallback_trace = IlyanAgent(
            lambda messages, **kwargs: next(fallback_replies)
        ).run("Who is the president of France?")
    finally:
        agent_core.execute_tool = original_execute
    check(fallback_queries and fallback_queries[0][0] == "web_search",
          f"uncertain answer did not run web_search: {fallback_queries!r}")
    check("Macron" in fallback_answer and any(t.get("fallback") for t in fallback_trace),
          f"web fallback answer/trace wrong: {fallback_answer!r}, {fallback_trace!r}")
    tool_trace = [{"type": "tool", "name": "web_search", "arguments": {},
                   "result": "- Narendra Modi is the Prime Minister of India.", "round": 1}]
    filled = _finalize_answer("Do you need further assistance?", tool_trace)
    check("Narendra Modi" in filled and "further assistance" not in filled.lower(),
          f"filler answer was not replaced by tool observation: {filled!r}")

    good_html = (
        '<!DOCTYPE html><html lang="en"><head><meta charset="UTF-8">'
        '<meta name="viewport" content="width=device-width,initial-scale=1">'
        '<title>Hi</title><style>body{font-family:sans-serif}.card{padding:12px}</style>'
        '</head><body><div class="card">Hi</div></body></html>'
    )
    bad_html = '<!DOCTYPE html><html><head></head><body><div class="missing">Hi</div></body>'
    errs = validate_html(bad_html)
    check(any("viewport" in e for e in errs)
          and any("</html>" in e for e in errs)
          and any("undefined CSS" in e and "missing" in e for e in errs),
          f"HTML validation missed expected errors: {errs!r}")
    check(validate_html(good_html) == [], f"valid HTML reported errors: {validate_html(good_html)!r}")
    check(extract_html("Here you go:\n```html\n" + good_html + "\n```\nDone.") == good_html,
          "extract_html failed on fenced HTML document")
    fixed_html = auto_fix_html("<html><head><title>Hi</title></head><body><p>Hi</p></body>")
    check(fixed_html.startswith("<!DOCTYPE html>") and "viewport" in fixed_html
          and fixed_html.endswith("</html>") and validate_html(fixed_html) == [],
          f"HTML auto-fix did not repair minor omissions: {fixed_html[:120]!r}")

    # HTML generation uses a compact system prompt, a generous budget and one repair pass.
    html_calls = []
    html_systems = []
    html_replies = iter(["<html><body>broken", good_html])
    def fake_html_chat(messages, **kwargs):
        html_calls.append(kwargs)
        html_systems.append(str(messages[0].get("content") or ""))
        return next(html_replies)
    html_agent = IlyanAgent(fake_html_chat)
    html_answer, html_trace = html_agent.run("Build a phone design in HTML.")
    check(html_answer == good_html and html_trace == [],
          f"HTML generation/repair returned wrong result: {html_answer[:80]!r}")
    check(len(html_calls) == 2 and html_calls[0].get("max_tokens", 0) >= 1280,
          f"HTML generation should use >=1280 tokens and one repair pass: {html_calls!r}")
    check(all(0 < len(s) < 1500 for s in html_systems) and len(HTML_SYSTEM) < 1500,
          f"HTML generation should use the compact HTML system prompt: {[len(s) for s in html_systems]!r}")

    # Tool-markup cleanup must not corrupt page text/JS containing TOOL: or JSON-like objects.
    toolish_html = good_html.replace("Hi</div>", "TOOL: {\"name\": \"x\", \"arguments\": {}} Hi</div>")
    toolish_answer, toolish_trace = IlyanAgent(
        lambda messages, **kwargs: toolish_html
    ).run("Build a phone design in HTML.")
    check(toolish_answer == toolish_html and toolish_trace == [],
          f"HTML generation corrupted page text during tool cleanup: {toolish_answer[:120]!r}")

    # Trimming an over-long system prompt must terminate and leave a valid turn.
    from agent.core import LlamaChat
    fake_llama = object.__new__(LlamaChat)
    fake_llama.n_ctx = 2048
    fitted = fake_llama._fit_messages(
        [{"role": "system", "content": "S" * 5000}, {"role": "user", "content": "U" * 3000}],
        512,
    )
    check(fitted and fitted[0]["role"] == "system"
          and len(fitted[-1]["content"]) < 3000,
          "over-long prompt trimming did not shrink the user turn safely")

    # Invented tools must never be executed and never loop error cards.
    unknown_calls = []
    def fake_unknown_chat(messages, **kwargs):
        unknown_calls.append(messages)
        return 'TOOL: {"name": "phone", "arguments": {"size": 50}}'
    unknown_answer, unknown_trace = IlyanAgent(fake_unknown_chat).run("Tell me about classic phones.")
    check(len(unknown_calls) == 2 and unknown_trace == []
          and unknown_answer.strip() and "Error:" not in unknown_answer,
          f"unknown tool guard failed: calls={len(unknown_calls)}, trace={unknown_trace!r}, ans={unknown_answer!r}")

    recover_calls = []
    recover_replies = iter([
        'TOOL: {"name": "phone", "arguments": {"size": 50}}',
        "I can answer that directly without a tool.",
    ])
    def fake_recover_chat(messages, **kwargs):
        recover_calls.append(messages)
        return next(recover_replies)
    recover_answer, recover_trace = IlyanAgent(fake_recover_chat).run("Tell me about classic phones.")
    check(recover_answer == "I can answer that directly without a tool."
          and recover_trace == [] and len(recover_calls) == 2,
          f"unknown tool recovery failed: {recover_answer!r}, {recover_trace!r}")
except Exception as exc:
    check(False, f"python agent planner/parser self-test crashed: {type(exc).__name__}: {exc}")

android_dir = os.path.join("android", "app", "src", "main", "java", "com", "ilyan", "agent")
for filename, needles in {
    "AgentPlanner.kt": ["object AgentPlanner", "get_datetime", "web_search", "calculator",
                        "weather", "fetch_url", "remember", "recall", "forget",
                        "isCapabilityOrMeta", "isHtmlGenerationRequest",
                        "isToolCallJustified", "shouldSearchAfterAnswer", "FACT_LOOKUP"],
    "AgentParser.kt": ["fun cleanFinalText", "JSONArray", "canonicalToolName", "web_search",
                       "fetch_url", "weather", "remember", "recall", "forget",
                       "KNOWN_TOOLS", "isKnownTool"],
    "IlyanAgent.kt": ["AgentPlanner.plan", "cleanFinalText", "finalizeAnswer", "memoryPath",
                      "isKnownTool", "unknownToolReply", "HTML_SYSTEM", "autoFix",
                      "isToolCallJustified", "shouldSearchAfterAnswer",
                      "UNKNOWN_WEB_ANSWER", "SEARCH_FALLBACK_SUFFIX",
                      "onUpdate(firstHtml", "onUpdate(text, emptyList())", "MAX_HTML_TOKENS = 1280",
                      "isGenericAnswer"],
    "Tools.kt": ["fetchUrl", "getWeather", "remember", "recall", "forget", "memoryPath",
                 "PythonBridge.run", "isWebSearchFailure", "duckduckgoLiteSearch"],
    "AgentPrompt.kt": ["weather", "fetch_url", "remember", "recall", "forget",
                       "HTML_RULES", "HTML_SYSTEM", "unknownToolReply",
                       "ASK_ME_RULES", "askMeSystem", "For coding requests", "runnable snippet"],
    "Persistence.kt": ["theme_mode"],
    "ui/Theme.kt": ["ThemeMode", "ClaudeColors", "IlyanTheme"],
    "HtmlQuality.kt": ["isHtmlGenerationRequest", "isHtmlDocument", "validate", "extractHtml",
                       "autoFix"],
    "LlamaEngine.kt": ["withCachePrompt(true)", "withSlotId(0)", "STREAM_EMIT_INTERVAL_NS",
                       "TRUNCATION_MARKER", "fitMessages", "defaultThreads"],
    "MainViewModel.kt": ["@Immutable", "data class UiState", "STREAM_UPDATE_INTERVAL_MS",
                         "SystemClock.uptimeMillis", "updateAssistant", "freeBytes",
                         "cancelImport", "importJob", "askTurns", "askPending",
                         "answerAsk", "askNextQuestion", "extractAskQuestion",
                         "regenerateLast"],
    "ChatModels.kt": ["@Immutable", "data class ChatMessage", "data class ToolTrace",
                      "data class AppSettings", "data class AskTurn", "ThemeMode",
                      "themeMode", "ASK"],
    "PythonBridge.kt": ["run_code", "chaquo"],
    "IlyanApplication.kt": ["class IlyanApplication", "instance"],
}.items():
    path = os.path.join(android_dir, filename)
    check(os.path.exists(path), f"missing Android agent fix file: {filename}")
    if os.path.exists(path):
        text = open(path, encoding="utf-8").read()
        for needle in needles:
            check(needle in text, f"{filename} missing expected fix token: {needle!r}")

# Android embedded Python + Chaquopy setup and app enrollment wiring
py_path = os.path.join("android", "app", "src", "main", "python", "ilyan_python.py")
check(os.path.exists(py_path), "missing Android on-device Python module ilyan_python.py")
if os.path.exists(py_path):
    py_text = open(py_path, encoding="utf-8").read()
    for needle in ["def run_code", "TimeoutError", "settrace", "MAX_OUTPUT_CHARS"]:
        check(needle in py_text, f"ilyan_python.py missing {needle!r}")
for path, needles in {
    "android/app/build.gradle.kts": ['id("com.chaquo.python")', 'version = "3.12"',
                                     'buildPython("python3")', "arm64-v8a", "x86_64"],
    "android/build.gradle.kts": ['id("com.chaquo.python") version "17.2.0"'],
    "android/app/src/main/AndroidManifest.xml": [
        'android:name=".IlyanApplication"', 'android.permission.RECORD_AUDIO',
        "android.speech.RecognitionService", "android.intent.action.TTS_SERVICE",
    ],
    "android/app/src/main/java/com/ilyan/agent/ui/IlyanApp.kt": [
        "HtmlQuality", "HtmlPreviewView", "AssistantContent", "CopyButton", "onCancelImport",
        "splitContentBlocks", "WebView", "VoiceModeDialog", "HtmlBuildingCard",
        "isHtmlStreamingContent", "remember(message.content)",
        "Ask Anything", "onAskAnything", "AskAnythingScreen", "ThemeOptionRow",
        "Screen.ASK", "contentType", "Search chats", "Regenerate", "Jump to latest",
        "derivedStateOf", "KeyboardArrowDown",
    ],
    "android/app/src/main/java/com/ilyan/agent/ui/VoiceMode.kt": [
        "SpeechRecognizer", "TextToSpeech", "RECORD_AUDIO", "EXTRA_PREFER_OFFLINE",
        "VoiceModeDialog", "UtteranceProgressListener", "createOnDeviceSpeechRecognizer",
        "forSpeech", "VoiceOrb", "Brush.sweepGradient", "drawArc",
    ],
    "android/app/src/main/java/com/ilyan/agent/MainViewModel.kt": [
        "freeBytes", "cancelImport", "importJob", "STREAM_UPDATE_INTERVAL_MS",
    ],
    "android/app/src/main/java/com/ilyan/agent/MainActivity.kt": [
        "themeMode", "isAppearanceLightStatusBars", "IlyanTheme",
    ],
}.items():
    check(os.path.exists(path), f"missing Android wiring file: {path}")
    if os.path.exists(path):
        text = open(path, encoding="utf-8").read()
        for needle in needles:
            check(needle in text, f"{path} missing expected token: {needle!r}")

# ------------------------------------------------------- pipeline safeguards
src = open("train_llm.py", encoding="utf-8").read()
for needle in [
    "EWC_LAMBDA", "fisher", "ewc_reg", "2.0 * L2",
    "2.0 * EWC_LAMBDA",
    "probe_history.jsonl", "probe_fixes.jsonl", "failure_rehearsal",
    "failure_rehearsal_users", "run_probe_record.json",
    "web_lessons.jsonl", "MAX_LEN_APP",
    "SmallayallmSFT", "vaishaks/smallayallm-sft-v0",
    "UltraChatFullJSONL", "FableReasoningJSONL",
    "MoreThought/Fable-5.1-Max-Reasoning-Filtered-10000x",
    "encode_fable_row", "MAX_LEN_APP",
    "agent_lessons.jsonl", "AGENT_SYSTEM", "encode_agent_dialogue",
    "MAX_LEN_AGENT", "agent/prompt.py",
    "EVAL_EVERY = int(os.environ.get(\"EVAL_EVERY\", \"250\"))",
    "probe score after restore", "restoring best probe checkpoint",
    "no_forgetting = after_ok >= before_ok",
]:
    check(needle in src, f"train_llm.py missing safeguard: {needle!r}")
check("web_lessons.jsonl" in src and "(web_lessons, 0.06)" in src,
      "web_lessons pool should stay a modest, balanced share")
check("failure_rehearsal" in src and "(failure_rehearsal, 0.05)" in src,
      "failure rehearsal pool missing from batch mix")
check("(fable, 0.04)" in src,
      "Fable 5.1 reasoning dataset missing from batch mix")
check("(agent_lessons, 0.04)" in src,
      "agent behaviour dataset missing from batch mix")
check("agent_lessons" in src and "core = [replay, kerala, maths, arith, ilhanmade, python_lessons" in src
      and "web_lessons, agent_lessons]" in src,
      "agent lessons should be included in EWC protection")
check("The base GGUF/chat model keeps its normal general-purpose behaviour" in src
      or "so the GGUF stays a normal general LLM" in src,
      "train_llm.py should document that agent abilities stay in the interface, not the base model")
check("encode_agent_dialogue(turns, system_prompt=AGENT_SYSTEM" in src,
      "agent lessons must be trained with the explicit interface agent system prompt")
check("AGENT_SYSTEM = None" in src and "AGENT_SYSTEM = SYSTEM" not in src,
      "agent lessons must be skipped (not trained with the base prompt) if agent/prompt.py is unavailable")
check("system_prompt=None" in src and "system = system_prompt if system_prompt is not None else SYSTEM" in src,
      "encode_agent_dialogue should allow an explicit interface system prompt without changing the base prompt")
check("MAX_LEN_AGENT" in src and "agent_lessons" in src and "0.04" in src,
      "agent lessons need a dedicated length limit and modest 4% share")

flow = open(".github/workflows/ilyan.yml", encoding="utf-8").read()
check("TIME_BUDGET_SECONDS: \"13200\"" in flow,
      "workflow time budget must cap the Qwen3 run inside the 6-hour job limit")
for needle in [
    "default: \"800\"", "tools/regression_tests.py", "tools/update_probe_history.py",
    "probe_history.jsonl", "failure_report.md", "[skip ci]", "run_probe_record.json",
]:
    check(needle in flow, f"workflow missing regression/history step: {needle!r}")
check("probe_fixes.jsonl" in flow and "web_lessons.jsonl" in flow and "agent_lessons.jsonl" in flow,
      "workflow cache key should include probe_fixes, web_lessons and agent_lessons")

# Qwen3-1.7B-Base migration: fresh SFT every run, manual dispatch only, bounded CPU knobs.
train_src = open("train_llm.py", encoding="utf-8").read()
_old_model = "Smol" + "LM2"
_state_name = "ilyan-" + "state"
check("Qwen/Qwen3-1.7B-Base" in train_src, "train_llm.py must default to Qwen/Qwen3-1.7B-Base")
check(_old_model not in train_src and _old_model not in flow,
      "old base model references must be removed from trainer and workflow")
check(("PREV_" + "ADAPTER") not in train_src and ("PREV_" + "ADAPTER") not in flow,
      "trainer/workflow must never restore a previous adapter")
check(_state_name not in flow, "workflow must not depend on the archived continual-state release")
check("\n  push:" not in flow and "workflow_dispatch" in flow,
      "training workflow must be manual-only (no push trigger)")
check("gradient_checkpointing_enable" in train_src,
      "Qwen3 CPU training needs gradient checkpointing for memory")
check('tok.eos_token = "<|im_end|>"' in train_src,
      "Qwen3 chat EOS must be <|im_end|> for labels/generation/GGUF agreement")
check('os.environ.get("MAX_LEN", "384")' in train_src,
      "MAX_LEN must stay bounded for the 151936-token Qwen3 vocab on CPU")
check('os.environ.get("EWC_LAMBDA", "0.0")' in train_src,
      "EWC must default off for fresh-base training (no prior adapter to protect)")
check('os.environ.get("STEPS", "800")' in train_src,
      "default STEPS must fit the Qwen3 CPU time budget")
check("--outtype q8_0" in flow and "llama-quantize" in flow and "Q4_K_M" in flow,
      "GGUF export must use the converter (q8_0) + llama-quantize (Q4_K_M) path")
check("--outtype q4_k_m" not in flow,
      "convert_hf_to_gguf.py rejects K-quant outtypes; Q4_K_M must come from llama-quantize")
_ad = flow.find("Upload adapter")
_cn = flow.find("Convert to GGUF")
check(_ad > 0 and _cn > _ad and "if: always()" in flow[_ad:_ad + 200],
      "adapter artifact must upload (always) BEFORE GGUF conversion so a convert failure cannot lose the model")

# failure report exists and mentions recurring failures when history is nonempty
if os.path.exists("failure_report.md"):
    rep = open("failure_report.md", encoding="utf-8").read()
    check("Probe checkpoints" in rep or "Run history" in rep, "failure_report.md looks incomplete")
    if history_failures:
        check("What is 27 x 4?" in rep or any(q in rep for q in history_failures),
              "failure_report.md does not list recorded failed probes")

if ERRORS:
    print(f"REGRESSION CHECKS FAILED ({len(ERRORS)}):")
    for e in ERRORS[:50]:
        print(" -", e)
    sys.exit(1)
print(f"regression checks passed: {len(probes)} probes, {len(web)} web lessons "
      f"({len(full_pages)} full apps), {len(history)} history run(s), "
      f"{len(history_failures)} tracked probe failure(s)")
