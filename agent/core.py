"""Agent loop and llama.cpp chat wrapper for Ilyan.

Prompt formatting is done manually in SmolLM2's ChatML format so behaviour is
identical to Ilyan's training data regardless of llama.cpp chat-handler
auto-detection.
"""

from __future__ import annotations

from typing import Any, Callable

from .prompt import SYSTEM_PROMPT
from .tools import execute_tool, parse_tool_call

DEFAULT_STOP = ["<|im_end|>", "<|endoftext|>"]


def format_chatml(messages: list[dict[str, str]]) -> str:
    """Format messages with the SmolLM2/Ilyan ChatML chat template."""
    parts: list[str] = []
    for message in messages:
        role = str(message.get("role") or "user").strip()
        content = str(message.get("content") or "")
        parts.append(f"<|im_start|>{role}\n{content}<|im_end|>\n")
    parts.append("<|im_start|>assistant\n")
    return "".join(parts)


class LlamaChat:
    """Thin synchronous wrapper around a local GGUF model via llama-cpp-python."""

    def __init__(
        self,
        model_path: str,
        *,
        n_ctx: int = 2048,
        n_threads: int = 0,
        n_gpu_layers: int = 0,
        verbose: bool = False,
    ) -> None:
        try:
            from llama_cpp import Llama
        except ImportError as exc:  # pragma: no cover - depends on user env
            raise RuntimeError(
                "llama-cpp-python is not installed. Run: "
                "pip install -r agent/requirements.txt"
            ) from exc

        kwargs: dict[str, Any] = {
            "model_path": model_path,
            "n_ctx": int(n_ctx),
            "n_gpu_layers": int(n_gpu_layers),
            "verbose": verbose,
        }
        if int(n_threads) > 0:
            kwargs["n_threads"] = int(n_threads)
        self.llm = Llama(**kwargs)
        self.model_path = model_path
        self.n_ctx = int(n_ctx)

    def _fit_messages(
        self, messages: list[dict[str, str]], max_tokens: int
    ) -> list[dict[str, str]]:
        """Drop oldest non-system messages (and shrink huge ones) to fit n_ctx."""
        msgs = [dict(m) for m in messages]
        # ~2.5 chars/token is conservative for code/markdown-heavy answers.
        budget = max(1200, int(max(256, self.n_ctx - max_tokens) * 2.5))

        def total_chars() -> int:
            return len(format_chatml(msgs))

        while total_chars() > budget and len(msgs) > 2:
            drop_idx = next(
                (i for i, m in enumerate(msgs) if m.get("role") != "system"), None
            )
            if drop_idx is None or drop_idx >= len(msgs) - 1:
                break
            msgs.pop(drop_idx)

        # If the remaining single turn is still too big, trim its content.
        while total_chars() > budget:
            candidates = [
                (len(str(m.get("content") or "")), i)
                for i, m in enumerate(msgs)
                if m.get("role") != "system"
            ]
            if not candidates:
                break
            length, idx = max(candidates)
            if length <= 200:
                break
            content = str(msgs[idx].get("content") or "")
            msgs[idx]["content"] = content[: max(200, length // 2)] + "\n...[truncated]"
        return msgs

    def __call__(
        self,
        messages: list[dict[str, str]],
        *,
        temperature: float = 0.7,
        top_p: float = 0.9,
        max_tokens: int = 384,
        repeat_penalty: float = 1.1,
        stop: list[str] | None = None,
    ) -> str:
        msgs = self._fit_messages(messages, max_tokens)
        prompt = format_chatml(msgs)
        out = self.llm(
            prompt,
            max_tokens=int(max_tokens),
            temperature=float(temperature),
            top_p=float(top_p),
            repeat_penalty=float(repeat_penalty),
            stop=stop or DEFAULT_STOP,
            echo=False,
        )
        try:
            text = out["choices"][0]["text"]
        except (KeyError, IndexError, TypeError):
            text = ""
        return str(text or "").strip()

    def close(self) -> None:
        closer = getattr(self.llm, "close", None)
        if callable(closer):
            try:
                closer()
            except Exception:
                pass


class IlyanAgent:
    """Small tool-calling agent loop around any chat function."""

    def __init__(
        self,
        chat_fn: Callable[..., str],
        *,
        system_prompt: str = SYSTEM_PROMPT,
        max_tool_rounds: int = 3,
        max_history_messages: int = 6,
        max_observation_chars: int = 1600,
        temperature: float = 0.7,
        top_p: float = 0.9,
        max_tokens: int = 384,
        repeat_penalty: float = 1.1,
        allow_python: bool = True,
        allow_web: bool = True,
    ) -> None:
        self.chat_fn = chat_fn
        self.system_prompt = system_prompt
        self.max_tool_rounds = max(0, int(max_tool_rounds))
        self.max_history_messages = max(0, int(max_history_messages))
        self.max_observation_chars = max(200, int(max_observation_chars))
        self.temperature = float(temperature)
        self.top_p = float(top_p)
        self.max_tokens = int(max_tokens)
        self.repeat_penalty = float(repeat_penalty)
        self.allow_python = bool(allow_python)
        self.allow_web = bool(allow_web)

    def _complete(
        self, messages: list[dict[str, str]], temperature: float | None = None
    ) -> str:
        return self.chat_fn(
            messages,
            temperature=self.temperature if temperature is None else temperature,
            top_p=self.top_p,
            max_tokens=self.max_tokens,
            repeat_penalty=self.repeat_penalty,
        )

    def run(
        self, user_message: str, history: list[dict[str, Any]] | None = None
    ) -> tuple[str, list[dict[str, Any]]]:
        """Run one user turn and return (final_answer, tool_trace)."""
        user_message = str(user_message or "").strip()
        if not user_message:
            return "Please type a message.", []

        messages: list[dict[str, str]] = [
            {"role": "system", "content": self.system_prompt}
        ]
        history_items = (history or [])[-self.max_history_messages :] if self.max_history_messages else []
        for item in history_items:
            if not isinstance(item, dict):
                continue
            role = item.get("role")
            content = str(item.get("content") or "").strip()
            if role in ("user", "assistant") and content:
                messages.append({"role": role, "content": content[:2000]})
        messages.append({"role": "user", "content": user_message})

        trace: list[dict[str, Any]] = []
        tool_calls = 0
        parse_failures = 0

        while True:
            reply = self._complete(messages)
            call = parse_tool_call(reply)
            looks_like_tool = bool(call) or "TOOL:" in reply.upper() or "<tool_call" in reply.lower()

            if call is not None:
                if tool_calls >= self.max_tool_rounds:
                    messages.append({"role": "assistant", "content": reply})
                    messages.append(
                        {
                            "role": "user",
                            "content": (
                                "SYSTEM: Tool limit reached. Answer the user now in plain "
                                "text using the observations you already have. Do not call any tool."
                            ),
                        }
                    )
                    final = self._complete(messages, temperature=0.0)
                    return final.strip() or "I could not complete the request.", trace

                tool_calls += 1
                name, args = call
                result = execute_tool(
                    name,
                    args,
                    allow_python=self.allow_python,
                    allow_web=self.allow_web,
                )
                trace.append(
                    {
                        "type": "tool",
                        "round": tool_calls,
                        "name": name,
                        "arguments": args,
                        "result": result,
                    }
                )
                observation = result[: self.max_observation_chars]
                if len(result) > self.max_observation_chars:
                    observation += "\n[truncated]"
                messages.append({"role": "assistant", "content": reply})
                messages.append(
                    {
                        "role": "user",
                        "content": (
                            f"OBSERVATION ({name}):\n{observation}\n\n"
                            "If more tool work is needed, call one more tool with a single "
                            "TOOL line. Otherwise answer the user now."
                        ),
                    }
                )
                continue

            if looks_like_tool:
                parse_failures += 1
                trace.append(
                    {
                        "type": "parse_error",
                        "round": tool_calls + 1,
                        "name": "parse_error",
                        "arguments": {},
                        "result": reply[:400],
                    }
                )
                if parse_failures >= 2:
                    lines = [
                        ln
                        for ln in reply.splitlines()
                        if not ln.strip().upper().startswith(("TOOL:", "ACTION:"))
                    ]
                    final = "\n".join(lines).strip()
                    return final or "Sorry, I could not format that tool call correctly.", trace
                messages.append({"role": "assistant", "content": reply})
                messages.append(
                    {
                        "role": "user",
                        "content": (
                            "SYSTEM: That tool call was invalid. Reply with ONLY one line "
                            'exactly like: TOOL: {"name": "calculator", "arguments": '
                            '{"expression": "17 * 6"}} — or answer directly without tools.'
                        ),
                    }
                )
                continue

            answer = reply.strip()
            return answer or "Sorry, I could not generate an answer.", trace
