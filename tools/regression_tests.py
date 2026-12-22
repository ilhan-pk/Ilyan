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
    ("arith.jsonl", 200), ("ilhanmade.jsonl", 2060), ("python.jsonl", 200),
    ("python_advanced.jsonl", 100), ("web_lessons.jsonl", 30),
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

# ------------------------------------------------------------ agent lessons
agent_rows = load_jsonl("agent_lessons.jsonl")
agent_tools = {"calculator", "python", "get_datetime", "web_search"}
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
    "EVAL_EVERY = int(os.environ.get(\"EVAL_EVERY\", \"500\"))",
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
check("TIME_BUDGET_SECONDS: \"18800\"" in flow,
      "workflow time budget should allow the full 1600 steps")
for needle in [
    "default: \"1600\"", "tools/regression_tests.py", "tools/update_probe_history.py",
    "probe_history.jsonl", "failure_report.md", "[skip ci]", "run_probe_record.json",
    "probe_ok.txt",
]:
    check(needle in flow, f"workflow missing regression/history step: {needle!r}")
check("probe_fixes.jsonl" in flow and "web_lessons.jsonl" in flow and "agent_lessons.jsonl" in flow,
      "workflow push paths should include probe_fixes, web_lessons and agent_lessons")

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
