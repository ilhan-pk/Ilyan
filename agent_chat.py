#!/usr/bin/env python3
"""Ilyan agent chat UI (Gradio) + terminal CLI.

Usage:
    python agent_chat.py --gguf ilyan-q4.gguf
    python agent_chat.py --gguf ilyan-q4.gguf --cli

The UI loads the GGUF with llama-cpp-python and runs the tool-calling agent
loop from agent/core.py. Nothing is downloaded at runtime.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import threading
from pathlib import Path

ROOT = Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from agent.core import IlyanAgent, LlamaChat
from agent.prompt import SYSTEM_PROMPT

DEFAULT_GGUF = os.environ.get("ILYAN_GGUF") or str(ROOT / "ilyan-q4.gguf")
_STATE: dict[str, object] = {"chat": None, "path": "", "ctx": 0, "threads": 0}
_LOCK = threading.Lock()


def load_chat(model_path: str, n_ctx: int, n_threads: int, force: bool = False) -> LlamaChat:
    """Load (or reuse) the GGUF model. Pass force=True to reload."""
    path = os.path.expanduser((model_path or "").strip() or DEFAULT_GGUF)
    if not os.path.isfile(path):
        raise FileNotFoundError(
            f"GGUF file not found: {path}\n"
            "Put ilyan-q4.gguf next to agent_chat.py, pass --gguf, or set ILYAN_GGUF."
        )
    with _LOCK:
        cached = _STATE.get("chat")
        if (
            not force
            and isinstance(cached, LlamaChat)
            and _STATE.get("path") == path
            and _STATE.get("ctx") == int(n_ctx)
            and _STATE.get("threads") == int(n_threads)
        ):
            return cached
        if isinstance(cached, LlamaChat):
            cached.close()
        _STATE["chat"] = None
        chat = LlamaChat(path, n_ctx=int(n_ctx), n_threads=int(n_threads))
        _STATE.update({"chat": chat, "path": path, "ctx": int(n_ctx), "threads": int(n_threads)})
        return chat


def trace_to_markdown(trace: list[dict]) -> str:
    if not trace:
        return "_No tool calls this turn._"
    blocks: list[str] = []
    for step in trace:
        if step.get("type") == "tool":
            title = f"**Step {step.get('round')}** — `{step.get('name')}`"
        else:
            title = f"**Step {step.get('round')}** — ⚠️ invalid tool-call format (retrying)"
        args_text = json.dumps(step.get("arguments") or {}, ensure_ascii=False)[:600]
        result_text = str(step.get("result") or "")[:900].replace("```", "'''")
        blocks.append(
            f"{title}\n\nArguments:\n```json\n{args_text}\n```\n"
            f"Result:\n```text\n{result_text}\n```"
        )
    return "\n\n".join(blocks)


def build_gradio_app(args: argparse.Namespace):
    try:
        import gradio as gr
    except ImportError as exc:  # pragma: no cover - depends on user env
        raise RuntimeError(
            "Gradio is not installed. Run: pip install -r agent/requirements.txt "
            "or use --cli on a minimal install."
        ) from exc

    def load_model_ui(model_path, n_ctx, n_threads):
        try:
            chat = load_chat(model_path, n_ctx, n_threads, force=True)
            return f"✅ Loaded `{os.path.basename(chat.model_path)}` • ctx **{chat.n_ctx}**"
        except Exception as exc:
            return f"❌ {exc}"

    def respond(
        message,
        chat_history,
        model_path,
        n_ctx,
        n_threads,
        temperature,
        top_p,
        max_tokens,
        max_rounds,
        allow_python,
        allow_web,
        status_text,
    ):
        message = (message or "").strip()
        history = list(chat_history or [])
        if not message:
            return "", history, "_No tool calls this turn._", status_text

        try:
            chat = load_chat(model_path, n_ctx, n_threads, force=False)
        except Exception as exc:
            history.append({"role": "user", "content": message})
            history.append(
                {
                    "role": "assistant",
                    "content": "The local model is not loaded yet. Check the model path and press **Load model**.",
                }
            )
            return "", history, "_No tool calls this turn._", f"❌ {exc}"

        agent = IlyanAgent(
            chat,
            system_prompt=SYSTEM_PROMPT,
            max_tool_rounds=int(max_rounds),
            temperature=float(temperature),
            top_p=float(top_p),
            max_tokens=int(max_tokens),
            allow_python=bool(allow_python),
            allow_web=bool(allow_web),
        )
        prior = [
            {"role": m.get("role"), "content": m.get("content")}
            for m in history
            if isinstance(m, dict)
            and m.get("role") in ("user", "assistant")
            and isinstance(m.get("content"), str)
        ]
        try:
            answer, trace = agent.run(message, history=prior)
        except Exception as exc:
            answer = f"Agent error: {type(exc).__name__}: {exc}"
            trace = []

        history.append({"role": "user", "content": message})
        history.append({"role": "assistant", "content": answer})
        status = (
            f"✅ `{os.path.basename(chat.model_path)}` • ctx **{chat.n_ctx}** • "
            f"**{len(trace)}** tool step(s)"
        )
        return "", history, trace_to_markdown(trace), status

    with gr.Blocks(title="Ilyan Agent") as demo:
        gr.Markdown(
            "# Ilyan Agent\n"
            "Local GGUF chat with tools (`calculator`, `python`, `get_datetime`, `web_search`, `fetch_url`, `weather`, `remember`, `recall`, `forget`). "
            "Recommended: template **ChatML**, temp **0.7**, repeat penalty **1.1**, context **2048**."
        )
        with gr.Row():
            with gr.Column(scale=3):
                chatbot = gr.Chatbot(label="Chat", type="messages", height=520)
                message_box = gr.Textbox(
                    label="Message",
                    placeholder="Ask Ilyan something… e.g. What is 17 * 6? or write a Python snippet to reverse a string.",
                    lines=2,
                )
                with gr.Row():
                    send_btn = gr.Button("Send", variant="primary")
                    clear_btn = gr.Button("Clear chat")
            with gr.Column(scale=2):
                model_path = gr.Textbox(label="GGUF model path", value=args.gguf)
                with gr.Row():
                    n_ctx = gr.Slider(512, 4096, value=args.ctx, step=256, label="Context (n_ctx)")
                    n_threads = gr.Slider(0, 16, value=args.threads, step=1, label="CPU threads (0 = auto)")
                load_btn = gr.Button("Load / Reload model")
                status_box = gr.Markdown("⏳ Model not loaded yet — press **Load model** or just send a message.")
                with gr.Accordion("Generation settings", open=False):
                    temperature = gr.Slider(0.0, 1.5, value=args.temp, step=0.05, label="Temperature")
                    top_p = gr.Slider(0.1, 1.0, value=args.top_p, step=0.05, label="Top-p")
                    max_tokens = gr.Slider(64, 768, value=args.max_tokens, step=32, label="Max new tokens")
                    max_rounds = gr.Slider(0, 5, value=4, step=1, label="Max tool calls per turn")
                    allow_python = gr.Checkbox(value=True, label="Allow Python tool (runs subprocess)")
                    allow_web = gr.Checkbox(value=True, label="Allow web tools: search, URL fetch and weather (needs internet)")
                with gr.Accordion("System prompt", open=False):
                    gr.Textbox(value=SYSTEM_PROMPT, lines=14, interactive=False, show_copy_button=True)
                with gr.Accordion("Tool trace", open=True):
                    trace_box = gr.Markdown("_No tool calls this turn._")

        inputs = [
            message_box,
            chatbot,
            model_path,
            n_ctx,
            n_threads,
            temperature,
            top_p,
            max_tokens,
            max_rounds,
            allow_python,
            allow_web,
            status_box,
        ]
        outputs = [message_box, chatbot, trace_box, status_box]

        send_btn.click(respond, inputs=inputs, outputs=outputs)
        message_box.submit(respond, inputs=inputs, outputs=outputs)
        load_btn.click(
            load_model_ui,
            inputs=[model_path, n_ctx, n_threads],
            outputs=[status_box],
        )
        clear_btn.click(
            lambda: ([], "", "_No tool calls this turn._"),
            outputs=[chatbot, message_box, trace_box],
        )
    return demo


def run_cli(args: argparse.Namespace) -> None:
    print(f"Loading {args.gguf} (n_ctx={args.ctx})…", flush=True)
    chat = LlamaChat(os.path.expanduser(args.gguf), n_ctx=args.ctx, n_threads=args.threads)
    agent = IlyanAgent(
        chat,
        system_prompt=SYSTEM_PROMPT,
        max_tool_rounds=4,
        temperature=args.temp,
        top_p=args.top_p,
        max_tokens=args.max_tokens,
    )
    history: list[dict] = []
    print("Ilyan agent CLI — type 'exit' to quit, '/clear' to reset history.\n")
    while True:
        try:
            message = input("You: ").strip()
        except (EOFError, KeyboardInterrupt):
            print()
            break
        if not message:
            continue
        if message.lower() in {"exit", "quit"}:
            break
        if message == "/clear":
            history.clear()
            print("(history cleared)\n")
            continue
        answer, trace = agent.run(message, history=history)
        for step in trace:
            args_preview = json.dumps(step.get("arguments") or {}, ensure_ascii=False)[:160]
            result_preview = str(step.get("result") or "")[:300].replace("\n", " | ")
            print(f"  ↳ {step.get('name')}({args_preview}) -> {result_preview}")
        print(f"Ilyan: {answer}\n")
        history.extend(
            [{"role": "user", "content": message}, {"role": "assistant", "content": answer}]
        )


def main() -> None:
    parser = argparse.ArgumentParser(description="Ilyan local GGUF agent chat")
    parser.add_argument("--gguf", default=DEFAULT_GGUF, help="path to the GGUF model")
    parser.add_argument("--ctx", type=int, default=2048, help="context size")
    parser.add_argument("--threads", type=int, default=0, help="CPU threads (0 = auto)")
    parser.add_argument("--temp", type=float, default=0.7, help="temperature")
    parser.add_argument("--top-p", dest="top_p", type=float, default=0.9, help="top-p")
    parser.add_argument("--max-tokens", dest="max_tokens", type=int, default=384, help="max new tokens")
    parser.add_argument("--host", default="127.0.0.1", help="Gradio host")
    parser.add_argument("--port", type=int, default=7860, help="Gradio port")
    parser.add_argument("--share", action="store_true", help="create a public Gradio link")
    parser.add_argument("--cli", action="store_true", help="use the terminal chat instead of Gradio")
    args = parser.parse_args()

    if args.cli:
        run_cli(args)
        return
    demo = build_gradio_app(args)
    demo.queue()
    demo.launch(server_name=args.host, server_port=args.port, share=args.share, show_error=True)


if __name__ == "__main__":
    main()
