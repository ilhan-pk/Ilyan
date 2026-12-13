"""Chat with Ilyan locally.

1. Download the model from the latest GitHub Actions run:
       gh run download -n ilyan-llm
2. Install the runtime once:
       pip install llama-cpp-python
3. Run:
       python chat.py
"""
import os
import sys

from llama_cpp import Llama

MODEL = os.environ.get("ILYAN_MODEL", "ilyan.gguf")
SYSTEM = "You are Ilyan, a small helpful AI assistant created by Ilhan. Be friendly, honest and clear."

llm = Llama(model_path=MODEL, n_ctx=2048, n_threads=os.cpu_count() or 4, verbose=False)
history = [{"role": "system", "content": SYSTEM}]

print(f"Ilyan is ready ({MODEL}). Type 'exit' to stop.\n")
while True:
    try:
        user = input("you: ").strip()
    except (EOFError, KeyboardInterrupt):
        print()
        break
    if user.lower() in ("exit", "quit"):
        break
    if not user:
        continue

    history.append({"role": "user", "content": user})
    out = llm.create_chat_completion(messages=history, max_tokens=256, temperature=0.7)
    reply = out["choices"][0]["message"]["content"].strip()
    history.append({"role": "assistant", "content": reply})
    print("ilyan:", reply, flush=True)
