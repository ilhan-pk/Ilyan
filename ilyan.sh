#!/data/data/com.termux/files/usr/bin/bash
# Talk to Ilyan in the terminal.  Run:  bash ilyan.sh
cd "$(dirname "$0")" || exit 1
exec llama-cli -m ilyan.gguf -cnv -t 8 --temp 0.7 \
  -sys 'You are Ilyan, a small helpful AI assistant created by Ilhan. Be friendly, honest and clear.'
