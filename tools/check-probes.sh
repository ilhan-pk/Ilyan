#!/data/data/com.termux/files/usr/bin/bash
# check-probes.sh [model.gguf] - run probe.jsonl through a local GGUF and score it.
# Usage:  tools/check-probes.sh ilyan-q4.gguf
set -u
cd "$(dirname "$0")/.." || exit 1
MODEL="${1:-ilyan-q4.gguf}"
SYS='You are Ilyan, a small helpful AI assistant created by Ilhan. Be friendly, honest and clear. If you are not sure about something, say so.'
ok=0; n=0
while IFS= read -r line; do
  [ -z "$line" ] && continue
  n=$((n + 1))
  prompt=$(printf '%s' "$line" | python3 -c 'import json,sys;print(json.load(sys.stdin)["user"])')
  answer=$(llama-cli -m "$MODEL" --jinja -sys "$SYS" -p "$prompt" -n 96 \
             --temp 0 -t "${ILYAN_THREADS:-8}" --no-warmup 2>/dev/null | tr '\n' ' ')
  verdict=$(printf '%s\n%s' "$line" "$answer" | python3 -c '
import json, sys
lines = sys.stdin.read().split("\n", 1)
row, answer = json.loads(lines[0]), lines[1].lower()
hits = [w for w in row["expect"] if w.lower() in answer]
print("PASS" if hits else "FAIL")
print(answer.strip()[:110])
')
  status=$(printf '%s' "$verdict" | head -n 1)
  shown=$(printf '%s' "$verdict" | tail -n +2)
  [ "$status" = "PASS" ] && ok=$((ok + 1))
  printf '%s  %-40s %s\n' "$status" "${prompt:0:40}" "$shown"
done < probe.jsonl
echo "---- $ok/$n probes passed with $MODEL"
