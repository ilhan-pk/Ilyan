#!/usr/bin/env python3
"""Persist probe results across training runs and rebuild failure_report.md.

After each training run train_llm.py writes run_probe_record.json. The workflow
passes it to this script, which appends it to probe_history.jsonl and rebuilds
failure_report.md. The trainer reads probe_history.jsonl on the next run and
rehearses corrections for every probe that failed before.

Usage:
  python3 tools/update_probe_history.py --record run_probe_record.json \
      --run-id 123 --commit abcdef1
  python3 tools/update_probe_history.py --rebuild-report
"""
import argparse
import json
import os
import re
from collections import Counter, defaultdict

HISTORY = "probe_history.jsonl"
REPORT = "failure_report.md"

CAUSES = {
    "math": (
        "Arithmetic method or table drifted under competing answer formats.",
        "Rehearse the worked decomposition and repeated-addition variants from probe_fixes.jsonl.",
    ),
    "kerala": (
        "A low-frequency Kerala fact was diluted by broad web, chat and Malayalam batches.",
        "Rehearse the short factual answer and paraphrased variants every batch.",
    ),
    "python": (
        "A practical Python answer lost its canonical concise code pattern.",
        "Rehearse the exact working example with imports/open()/try-except intact.",
    ),
    "web": (
        "Canvas or web-debugging checklist was not recalled clearly enough.",
        "Rehearse the debugging checklist and a minimal working canvas example.",
    ),
    "identity": (
        "Identity answer or negation drifted away from the Ilhan/Ilyan anchor.",
        "Keep identity lessons in the replay pool and failure rehearsal.",
    ),
    "general": (
        "General knowledge answer drifted under new-material updates.",
        "Rehearse the concise correct answer next run.",
    ),
}


def classify(question):
    q = question.lower()
    if any(k in q for k in ("kerala", "onam", "thrissur", "periyar", "anamudi", "hornbill")):
        return "kerala"
    if any(k in q for k in ("python", "read a text file", "swap two variables", "len()",
                            "list of squares", "is even", "catch an error")):
        return "python"
    if any(k in q for k in ("canvas", "getcontext", "blank")):
        return "web"
    if any(k in q for k in ("who are you", "your name", "made you", "created you",
                            "trained you", "smollm", "about yourself", "ilhan",
                            "jdc", "jacinto", "diakos", "ilhan")):
        return "identity"
    if any(k in q for k in (
        "groups of", "added to itself", "multiplied", "times", "divided", "squared",
        "derivative", "interest", " lcm", "area of", "decimal", "solve ", "per cent",
        "percent")) or (re.search(r"\d", q) and any(k in q for k in (
        "what is", "solve", "multiply", "carry", " + ", " - ", " x ", " * ", "/", "%"))):
        return "math"
    return "general"


def load_history(path=HISTORY):
    rows = []
    if not os.path.exists(path):
        return rows
    with open(path, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                rows.append(json.loads(line))
    return rows


def observed_failures(record):
    """All probes that failed during a run, including intermediate checks."""
    out = []
    out.extend(record.get("before_failures") or [])
    for chk in record.get("checks") or []:
        out.extend(chk.get("failures") or [])
    out.extend(record.get("raw_after_failures") or [])
    if not record.get("raw_after_failures"):
        out.extend(record.get("after_failures") or [])
    out.extend(record.get("final_failures") or [])
    return out


def failure_counts(history):
    counts = Counter()
    weighted = Counter()
    last_seen = {}
    total_runs = defaultdict(int)
    for i, rec in enumerate(history):
        fails = observed_failures(rec)
        # Recent runs matter slightly more when choosing rehearsal emphasis.
        recency = 2 if i >= max(0, len(history) - 2) else 1
        for q in fails:
            counts[q] += 1
            weighted[q] += recency
            last_seen[q] = rec.get("date") or rec.get("run_id") or f"run {i + 1}"
            total_runs[q] += 1
    return counts, weighted, last_seen


def build_report(history):
    counts, weighted, last_seen = failure_counts(history)
    lines = [
        "# Ilyan failure history and regression report",
        "",
        "Probes are scored before training, every 500 steps and after training; the best",
        "non-forgetting checkpoint is restored. Every failure seen in history is carried",
        "into the next run as targeted corrective rehearsal from `probe_fixes.jsonl`.",
        "",
        "## Recurring and recent failures",
        "",
    ]
    if counts:
        lines += ["| probe | failures | last seen | category | likely cause | correction |",
                  "|---|---|---|---|---|---|"]
        for q, count in sorted(counts.items(), key=lambda kv: (-kv[1], kv[0])):
            cat = classify(q)
            cause, fix = CAUSES[cat]
            lines.append(
                f"| {q} | {count} | {last_seen[q]} | {cat} | {cause} | {fix} |"
            )
    else:
        lines.append("No probe failures recorded yet.")
    cats = Counter()
    for q, count in counts.items():
        cats[classify(q)] += count
    lines += ["", "## Failure categories", ""]
    if cats:
        for cat, count in sorted(cats.items(), key=lambda kv: (-kv[1], kv[0])):
            cause, fix = CAUSES[cat]
            lines.append(f"- **{cat}** — {count} failure(s): {cause} Fix: {fix}")
    else:
        lines.append("- none")
    lines += ["", "## Run history", "",
              "| run | commit | steps | before | checks | after (raw) | best checkpoint | final | failures |",
              "|---|---|---|---|---|---|---|---|---|"]
    for rec in history:
        checks = rec.get("checks") or []
        check_txt = ", ".join(
            f"{c.get('step')}:{c.get('score')}" + (f" ({'; '.join(c.get('failures') or [])})" if c.get("failures") else "")
            for c in checks
        ) or "—"
        raw_after = rec.get("raw_after_score", rec.get("after_score"))
        final = rec.get("final_score", rec.get("after_score"))
        best = f"step {rec.get('best_step', 0)} — {rec.get('best_score', '?')}"
        fails = sorted(set(observed_failures(rec)))
        lines.append(
            f"| {rec.get('run_id', '?')} | {(rec.get('commit') or '?')[:7]} | "
            f"{rec.get('steps_done', '?')}/{rec.get('steps_requested', '?')} | "
            f"{rec.get('before_score', '?')} | {check_txt} | {raw_after} | {best} | {final} | "
            f"{'; '.join(fails) if fails else 'none'} |"
        )
    lines += [
        "",
        "## Regression rules",
        "",
        "- Any probe that fails in a run is added to the next run's failure-rehearsal pool.",
        "- `tools/regression_tests.py` verifies probe coverage, fix coverage, web-app validity and the EWC/replay gate.",
        "- The best in-run probe checkpoint is selected; no adapter state is carried between runs (fresh Qwen3-1.7B training).",
        "",
    ]
    return "\n".join(lines), counts


def append_record(record, run_id=None, commit=None, history=HISTORY, report=REPORT):
    if run_id:
        record.setdefault("run_id", run_id)
    if commit:
        record.setdefault("commit", commit)
    record.setdefault("run_id", "local")
    rows = [r for r in load_history(history) if str(r.get("run_id")) != str(record["run_id"])]
    rows.append(record)
    with open(history, "w", encoding="utf-8") as f:
        for row in rows:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")
    text, counts = build_report(rows)
    with open(report, "w", encoding="utf-8") as f:
        f.write(text)
    print(f"probe_history.jsonl: {len(rows)} run(s); {len(counts)} distinct failed probe(s)")
    return rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--record")
    ap.add_argument("--run-id")
    ap.add_argument("--commit")
    ap.add_argument("--history", default=HISTORY)
    ap.add_argument("--report", default=REPORT)
    ap.add_argument("--rebuild-report", action="store_true")
    args = ap.parse_args()
    if args.record:
        with open(args.record, encoding="utf-8") as f:
            record = json.load(f)
        append_record(record, args.run_id, args.commit, args.history, args.report)
    elif args.rebuild_report or True:
        rows = load_history(args.history)
        text, counts = build_report(rows)
        with open(args.report, "w", encoding="utf-8") as f:
            f.write(text)
        print(f"rebuilt {args.report}: {len(rows)} run(s); {len(counts)} distinct failed probe(s)")


if __name__ == "__main__":
    main()
