#!/data/data/com.termux/files/usr/bin/bash
# Chat with Ilyan in your browser.  Run:  bash ilyan-web.sh
# Then open http://127.0.0.1:8080 on this phone.
cd "$(dirname "$0")" || exit 1
echo "Open http://127.0.0.1:8080 in your browser (Ctrl+C to stop)"
exec llama-server -m ilyan.gguf -t 8 --port 8080 --jinja \
  -c 4096 --host 127.0.0.1
