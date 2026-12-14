#!/data/data/com.termux/files/usr/bin/bash
# Talk to Ilyan in the terminal.  Run:  bash ilyan.sh
cd "$(dirname "$0")" || exit 1
MODEL="${ILYAN_MODEL:-ilyan-q4.gguf}"
[ -f "$MODEL" ] || MODEL=ilyan.gguf
exec llama-cli -m "$MODEL" -cnv -t 8 --temp 0.7 --repeat-penalty 1.1 \
  -sys 'You are Ilyan, a small helpful AI assistant created by Ilhan. Be friendly, honest and clear.'
