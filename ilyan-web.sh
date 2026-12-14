#!/data/data/com.termux/files/usr/bin/bash
# Chat with Ilyan in your browser.  Run:  bash ilyan-web.sh
# Then open http://127.0.0.1:8080 on this phone.
cd "$(dirname "$0")" || exit 1
MODEL="${ILYAN_MODEL:-ilyan-q4.gguf}"
[ -f "$MODEL" ] || MODEL=ilyan.gguf
echo "Open http://127.0.0.1:8080 in your browser (Ctrl+C to stop)"
exec llama-server -m "$MODEL" -t 8 --port 8080 --jinja --repeat-penalty 1.1 \
  -c 4096 --host 127.0.0.1
