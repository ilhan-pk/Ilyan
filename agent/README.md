# Ilyan Agent setup

A small, dependency-light tool-calling agent around the local Ilyan GGUF.

## Architecture: one model, two ways to use it

The **GGUF stays a normal, general-purpose LLM**. Its general system prompt is
still the plain Ilyan assistant prompt, so another app can load `ilyan-q4.gguf`
with its own prompt and chat template and use it like any standard chat model.

The **agent capabilities live in the interface**:

- `agent_chat.py` (Python Gradio/CLI) sends `agent/prompt.py`'s `SYSTEM_PROMPT`
  and runs the `IlyanAgent` tool loop around the model.
- The Android app in `android/` sends the same agent prompt when **Use tools in
  chat** is enabled and shows tool traces in the chat UI. With tools disabled it
  uses the normal base prompt (`AgentPrompt.BASE_SYSTEM`).
- During training, `agent_lessons.jsonl` rows are tokenised with the explicit
  agent system prompt and every assistant turn (tool calls and final answers) is
  labelled, while ordinary lessons keep the normal general system prompt. This
  teaches the model to follow the `TOOL:` protocol *when the interface asks for
  it*, without baking agent-only instructions into the base chat template.

So: integrate the GGUF into any app → standard LLM; talk through Ilyan's app or
`agent_chat.py` → tool-using agent.

## Files

| File | Purpose |
| --- | --- |
| `agent/prompt.py` | Ilyan identity + short one-line tool protocol system prompt |
| `agent/tools.py` | `calculator`, `python`, `get_datetime`, `web_search` + call parser |
| `agent/core.py` | `LlamaChat` (manual ChatML, context trimming) + `IlyanAgent` loop |
| `agent_chat.py` | Gradio chat UI and `--cli` terminal mode |
| `agent/requirements.txt` | `llama-cpp-python` and `gradio` |

## Install and run

```bash
pip install -r agent/requirements.txt

# From the folder containing your GGUF (default looks for ./ilyan-q4.gguf)
python agent_chat.py --gguf ilyan-q4.gguf

# Optional: terminal UI, no Gradio needed
python agent_chat.py --gguf ilyan-q4.gguf --cli

# Optional: expose to phone/another device on your LAN
python agent_chat.py --gguf ilyan-q4.gguf --host 0.0.0.0 --port 7860
```

On Termux/Android, if there is no prebuilt wheel for `llama-cpp-python`:

```bash
pkg install cmake clang make python
CMAKE_ARGS="-DGGML_NATIVE=OFF -DLLAMA_BUILD_TESTS=OFF" pip install llama-cpp-python
pip install "gradio>=4.44"
```

Recommended settings (same as LM Playground): **ChatML** template, temp **0.7**,
repeat penalty **1.1**, context **2048**, max new tokens **384**, max tool calls **3**.
The wrapper formats ChatML manually (`<|im_start|>role ... <|im_end|>`), so it
does not depend on llama.cpp chat-handler auto-detection.

## Tool protocol

The model replies with one line:

```text
TOOL: {"name": "calculator", "arguments": {"expression": "17 * 6"}}
```

The agent executes the tool and continues the conversation with:

```text
OBSERVATION (calculator):
102
```

The parser also accepts `<tool_call>{...}</tool_call>`, a bare JSON object, or
`TOOL: calculator(17 * 6)`. If the format is malformed, the model gets one
retry with a fixed example; after two failures it answers directly instead of
looping. Invalid tool names or errors are returned as `Error: ...` text.

Tools:

- `calculator` — safe AST arithmetic (`+ - * / // % **`, `sqrt`, `sin`, `log`,
  `pi`, etc.); no `eval`.
- `python` — short Python 3 code in a subprocess with a timeout, temp cwd,
  isolated mode (`-I`) and no inherited user site. **Not a security sandbox** —
  leave the UI checkbox off for untrusted users.
- `get_datetime` — current date/time, optional IANA timezone.
- `web_search` — no-key DuckDuckGo Instant Answer + Wikipedia search extracts.
  Works offline with a clear error message.

Identity rules from training are preserved in the system prompt (Ilyan created
and owned by Ilhan PK / Ilhan Payyanakkadavan, student developer from
Malappuram, Kerala, India; Muhammed Salih owns JDC Community Clinic, Wayanad,
but did not create Ilyan; never say Jacinto Diakos/Diakos created or owns him).

## Notes for a small on-device model

- Tool calling is a hard format for a small model. The UI shows a **Tool trace**
  panel so you can see every parse/tool step. Keeping prompts short and using
  the retry-to-final path matters more than adding many tools.
- If you later fine-tune for agent mode, teach the exact `TOOL:` line format
  rather than only generic JSON function calling; format mismatch is the main
  cause of failed tool calls on small models.

## External datasets to improve agent behavior

All IDs below were verified on the Hugging Face Hub. Check each dataset card
and license before adding it to Ilyan's training mix.

| Dataset | Size / license | Why it helps | How to use for Ilyan |
| --- | --- | --- | --- |
| `Salesforce/xlam-function-calling-60k` | 60k, CC-BY-4.0 | High-quality function-calling queries, tools and arguments | Keep single-call examples; convert function name/args into Ilyan's one-line `TOOL:` protocol; filter prompts/responses to fit 512–1536 tokens |
| `glaiveai/glaive-function-calling-v2` | ~112k dialogues, Apache-2.0 | Simple, clean function-calling chats, good for small models | Filter to short 1–3 turn examples; trim long system prompts; align to `TOOL:` format |
| `Team-ACE/ToolACE` | ~11k, Apache-2.0 | Compact, diverse API/tool-use demonstrations | Sample short multi-turn calls; good for teaching argument selection without huge context |
| `NousResearch/hermes-function-calling-v1` | ~10k+, Apache-2.0 | Structured JSON tool calls and multi-turn tool results | Use as a tool-schema variety source, but rewrite to Ilyan's simple line protocol |
| `nvidia/When2Call` | CC-BY-4.0 | Focuses on *whether* to call a tool vs answer directly | Very useful: include both "call tool" and "answer directly without tool" examples to stop unnecessary calls |
| `microsoft/orca-agentinstruct-1M-v1` | 1M+, CDLA-Permissive-2.0 | Large multi-task agentic instruction data (reasoning, coding, web, etc.) | Too big to train raw; sample a small balanced slice, keep only short clean pairs and drop web-only skew |
| `zai-org/AgentInstruct` | Agentic trajectories | OS/DB/web/knowledge-graph style multi-step trajectories | Use a tiny filtered subset of short trajectories for planning/step-by-step behavior; avoid long tool logs |

### Highest-value step for Ilyan

External datasets mostly use a different tool-call schema. For a small model the
best data is **aligned synthetic agent lessons** for our exact prompt:

- 300–600 examples of `user -> TOOL: {...}`, `OBSERVATION -> final answer`,
  plus 100–200 examples of **not** calling a tool (simple chat, identity,
  Kerala facts, explanations) to prevent tool spam.
- Include calculator chains, Python one-liners, datetime, and web-search
  fallback examples, including one malformed-call → corrected-call example.
- Keep every lesson within `MAX_LEN_WEB`/`MAX_LEN_APP`, exclude Manglish, and
  add them to a small `agent_lessons.jsonl` pool (e.g. 3–5% batch share) with
  replay/EWC protection during the next retrain.

Also consider `Salesforce/xlam-function-calling-60k` + `nvidia/When2Call` as
the first external additions: one improves tool-call construction, the other
improves the decision of when not to call a tool.
