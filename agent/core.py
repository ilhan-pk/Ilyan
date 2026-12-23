"""Agent loop and llama.cpp chat wrapper for Ilyan.

Prompt formatting is done manually in SmolLM2's ChatML format so behaviour is
identical to Ilyan's training data regardless of llama.cpp chat-handler
auto-detection.
"""

from __future__ import annotations

import json
import re
from typing import Any, Callable

from .planner import (
    clean_search_query,
    is_tool_call_justified,
    plan_tool_calls,
    should_search_after_answer,
)
from .prompt import IDENTITY, SYSTEM_PROMPT, ask_anything_system
from .tools import (
    TOOL_NAMES,
    execute_tool,
    is_known_tool,
    is_web_search_failure,
    parse_tool_call,
    strip_tool_markup,
)
from .webgen import (
    HTML_RULES,
    HTML_SYSTEM,
    REPAIR_PREFIX,
    auto_fix_html,
    extract_html,
    is_html_generation_request,
    validate_html,
)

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
        """Drop oldest non-system messages (and shrink huge ones) to fit n_ctx.

        Truncation keeps both the start and the end of a long turn and always
        makes strict progress, so an over-long system prompt can never cause
        the trimming loop to spin forever.
        """
        msgs = [dict(m) for m in messages]
        chars_per_token = 2.3
        marker = "\n...[truncated]"
        min_keep = 200
        budget = max(512, int(max(192, self.n_ctx - max_tokens - 32) * chars_per_token))

        def total_chars() -> int:
            return len(format_chatml(msgs))

        while total_chars() > budget and len(msgs) > 2:
            drop_idx = next(
                (i for i, m in enumerate(msgs) if m.get("role") != "system"), None
            )
            if drop_idx is None or drop_idx >= len(msgs) - 1:
                break
            msgs.pop(drop_idx)

        # If the remaining turn is still too big, trim its content.
        while total_chars() > budget:
            candidates = [
                (len(str(m.get("content") or "")), i)
                for i, m in enumerate(msgs)
                if m.get("role") != "system"
            ]
            if not candidates:
                break
            length, idx = max(candidates)
            if length <= min_keep + len(marker):
                break
            content = str(msgs[idx].get("content") or "")
            target = max(min_keep, length // 2)
            if target >= length:
                break
            head = (target * 2) // 3
            tail = target - head
            truncated = content[:head] + marker + (content[-tail:] if tail > 0 else "")
            if len(truncated) >= length:
                break
            msgs[idx]["content"] = truncated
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
        system_chars = sum(
            len(str(m.get("content") or ""))
            for m in messages
            if m.get("role") == "system"
        )
        reserve = int((system_chars + 1) / 2.3) + 160
        max_tokens = min(int(max_tokens), max(128, min(1536, self.n_ctx - reserve)))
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


def _answer_mentions(text: str, value: str) -> bool:
    if value in text:
        return True
    if "." not in value:
        return False
    short = value.split(".", 1)[0][:4] + "."
    return len(short) > 1 and short in text


def _tool_result_answer(name: str, result: str) -> str:
    if name == "get_datetime":
        return f"The current date and time is {result}."
    if name == "web_search":
        return f"Here is what I found:\n{result}"
    if name == "weather":
        return f"Here is the weather:\n{result}"
    if name == "fetch_url":
        return f"Here is what the page says:\n{result}"
    if name == "calculator":
        return f"The answer is {result}."
    return result

UNKNOWN_WEB_ANSWER = (
    "I'm not sure about that — I couldn't find reliable web results to verify it, "
    "so I don't want to guess."
)
_UNNECESSARY_TOOL_REPLY = (
    "SYSTEM: That tool is not needed for this message. Do not call any tool. "
    "Answer the user directly in a short, friendly reply."
)
_SEARCH_FALLBACK_SUFFIX = (
    "Answer the user's question now using the web results above. "
    "If the results do not clearly answer it, say clearly that you are not sure "
    "and do not guess or invent names, numbers or sources."
)
_PROPER_TOKEN_STOP = {
    "the", "this", "that", "these", "those", "here", "there", "according", "based",
    "from", "in", "on", "at", "as", "it", "he", "she", "they", "we", "you", "i",
    "a", "an", "but", "and", "however", "unfortunately", "yes", "no", "maybe",
    "answer", "source", "sources", "note", "overall", "also", "so", "if", "when",
    "while", "for", "to", "of", "is", "are", "was", "were", "be", "been", "being",
    "has", "have", "had", "do", "does", "did", "can", "could", "should", "would",
    "will", "may", "might", "must", "not", "only", "just", "very", "more", "most",
    "many", "much", "some", "any", "all", "each", "every", "other", "such", "than",
    "then", "their", "its", "his", "her", "our", "your", "my", "me", "him", "them",
    "us", "dont", "im", "ive", "thats", "whats", "whos", "theres", "using", "use",
    "result", "results", "web", "search", "found", "question", "user", "says",
}


def _answer_tokens(text: str) -> list[str]:
    tokens: list[str] = []
    source = str(text or "")
    for match in re.finditer(r"(?<![A-Za-z0-9])[A-Z][A-Za-z0-9'-]{1,}", source):
        before = source[: match.start()].rstrip()
        # Sentence-initial capitals may be ordinary words ("New", "Yes"), so
        # only mid-sentence proper nouns are treated as required claims.
        if not before or before[-1] in ".!?:\n":
            continue
        token = match.group(0).lower().strip("'-")
        token = re.sub(r"['’]s$", "", token)
        if len(token) > 1 and token not in _PROPER_TOKEN_STOP:
            tokens.append(token)
    for match in re.finditer(r"\d+(?:[.,]\d+)*", str(text or "")):
        token = match.group(0).replace(",", "")
        tokens.append(token)
    return tokens


def _text_tokens(text: str) -> set[str]:
    raw = re.findall(r"[a-z0-9]+(?:['’][a-z0-9]+)?", str(text or "").lower())
    out = set(raw)
    out.update(re.sub(r"['’]s$", "", token) for token in raw)
    return out


def _web_answer_grounded(answer: str, question: str, observation: str) -> bool:
    """Reject named claims/numbers that do not occur in the web observation."""
    combined = f"{question}\n{observation}"
    low_combined = combined.lower()
    tokens = _text_tokens(combined)
    for token in _answer_tokens(answer):
        if re.fullmatch(r"\d+(?:\.\d+)?", token):
            if not re.search(rf"(?<![\w]){re.escape(token)}(?![\w])", low_combined):
                return False
        elif token not in tokens:
            return False
    return True


def _grounded_web_fallback(observation: str) -> str:
    for line in str(observation or "").splitlines():
        stripped = line.strip()
        if stripped.startswith("- "):
            first = stripped[2:].strip()
            if first:
                return (
                    "I'm not sure — the web results don't clearly answer that. "
                    f"The top result says: {first[:420]}"
                )
    return UNKNOWN_WEB_ANSWER




_REFUSAL_PHRASES = (
    "no live", "no internet", "no real-time", "no real time",
    "cannot access the internet", "can't access the internet",
    "cannot access live", "can't access live",
    "cannot provide real-time", "can't provide real-time",
    "cannot provide real time", "can't provide real time",
    "do not have access", "don't have access",
    "do not have real-time", "don't have real-time",
    "do not have live", "don't have live",
    "i am offline", "i'm offline", "unable to access live",
    "unable to access real-time", "unable to browse",
    "i don't know", "i do not know", "i couldn't find", "i could not find",
    "i'm not sure", "i am not sure",
)
_GENERIC_FILLERS = (
    "do you need further assistance", "do you need any further assistance",
    "is there anything else", "anything else i can help",
    "how can i help you", "how may i help you", "how can i assist you",
    "let me know if you need anything else", "let me know if you need more help",
    "i hope this helps", "hope this helps", "feel free to ask",
)


def _is_generic_answer(text: str) -> bool:
    normalized = " ".join(text.lower().split()).strip(" .!?,:;-")
    if not normalized:
        return True
    if normalized in {"ok", "okay", "sure", "yes", "no", "done"} and len(normalized) <= 20:
        return True
    if len(normalized) <= 140 and any(normalized == p or normalized.startswith(p) for p in _GENERIC_FILLERS):
        return True
    return False


def _finalize_answer(
    raw: str,
    trace: list[dict[str, Any]],
    user_message: str = "",
) -> str:
    """Sanitise final text and guard against ignoring/faking tool results."""
    text = strip_tool_markup(raw)
    tool_traces = [t for t in trace if t.get("type") == "tool"]
    failed_web = [
        t for t in tool_traces
        if t.get("name") == "web_search"
        and is_web_search_failure(str(t.get("result", "")))
    ]
    successful_web = [
        t for t in tool_traces
        if t.get("name") == "web_search"
        and not is_web_search_failure(str(t.get("result", "")))
        and not str(t.get("result", "")).startswith("Error:")
    ]
    success = [
        t for t in tool_traces
        if not str(t.get("result", "")).startswith("Error:")
        and not (t.get("name") == "web_search"
                 and is_web_search_failure(str(t.get("result", ""))))
    ]

    # A failed lookup must never become a confident made-up answer.
    if failed_web and not successful_web:
        other_success = [t for t in success if t.get("name") != "web_search"]
        if other_success:
            return "\n\n".join(
                _tool_result_answer(str(t.get("name", "")), str(t.get("result", "")))
                for t in other_success
            ) + "\n\n" + UNKNOWN_WEB_ANSWER
        return UNKNOWN_WEB_ANSWER

    lower = text.lower()
    refusal = (
        not text
        or any(phrase in lower for phrase in _REFUSAL_PHRASES)
        or _is_generic_answer(text)
    )
    if refusal and success:
        if len(success) == 1:
            last = success[0]
            return _tool_result_answer(str(last.get("name", "")), str(last.get("result", "")))
        return "\n\n".join(
            _tool_result_answer(str(t.get("name", "")), str(t.get("result", "")))
            for t in success
        )

    calc = next((t for t in reversed(success) if t.get("name") == "calculator"), None)
    if calc is not None:
        value = str(calc.get("result", "")).strip()
        if value and len(value) <= 80 and not _answer_mentions(text, value):
            calc_answer = f"The answer is {value}."
            if len(success) <= 1 or not text:
                return calc_answer
            return text + "\n\n" + calc_answer

    web_success = [t for t in success if t.get("name") == "web_search"]
    if web_success and text:
        observation = "\n".join(str(t.get("result", "")) for t in web_success)
        if not _web_answer_grounded(text, user_message, observation):
            return _grounded_web_fallback(observation)
    return text


class IlyanAgent:
    """Small tool-calling agent loop around any chat function."""

    def __init__(
        self,
        chat_fn: Callable[..., str],
        *,
        system_prompt: str = SYSTEM_PROMPT,
        max_tool_rounds: int = 4,
        max_history_messages: int = 6,
        max_observation_chars: int = 1600,
        temperature: float = 0.7,
        top_p: float = 0.9,
        max_tokens: int = 384,
        repeat_penalty: float = 1.1,
        allow_python: bool = True,
        allow_web: bool = True,
        memory_path: str | None = None,
        ask_anything: bool = False,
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
        self.memory_path = memory_path
        self.ask_anything = bool(ask_anything)

    def _complete(
        self,
        messages: list[dict[str, str]],
        temperature: float | None = None,
        max_tokens: int | None = None,
    ) -> str:
        return self.chat_fn(
            messages,
            temperature=self.temperature if temperature is None else temperature,
            top_p=self.top_p,
            max_tokens=int(max_tokens or self.max_tokens),
            repeat_penalty=self.repeat_penalty,
        )

    def _complete_without_tools(
        self,
        history: list[dict[str, Any]] | None,
        user_message: str,
    ) -> str:
        """Last-resort direct reply if a small model keeps calling tools."""
        chat: list[dict[str, str]] = [{"role": "system", "content": IDENTITY}]
        for item in (history or [])[-self.max_history_messages :]:
            if not isinstance(item, dict):
                continue
            role = item.get("role")
            content = str(item.get("content") or "").strip()
            if role in ("user", "assistant") and content:
                chat.append({"role": role, "content": content[:2000]})
        chat.append({"role": "user", "content": user_message})
        try:
            return strip_tool_markup(self._complete(chat, temperature=0.2))
        except Exception:
            return ""

    def _run_html_generation(self, messages: list[dict[str, str]]) -> str:
        """Generate, validate and (if needed) repair a complete HTML document."""
        user_message = str(messages[-1].get("content") or "") if messages else ""
        recent: list[dict[str, str]] = []
        for item in messages[:-1]:
            role = item.get("role")
            content = str(item.get("content") or "").strip()
            if role not in ("user", "assistant") or not content:
                continue
            if role == "assistant" and extract_html(content):
                continue
            recent.append({"role": role, "content": content[:400]})
        recent = recent[-2:]
        max_tokens = max(self.max_tokens, 1280)
        base = [{"role": "system", "content": HTML_SYSTEM}] + recent

        first_ctx = base + [{"role": "user", "content": user_message[:1000]}]
        first_reply = self._complete(first_ctx, temperature=0.2, max_tokens=max_tokens)
        # Do not run tool-markup cleanup on HTML output: regexes intended for
        # tool calls can corrupt page text or JavaScript objects.
        first_clean = str(first_reply or "").strip()
        first_html = auto_fix_html(extract_html(first_clean) or first_clean)
        first_errors = (
            validate_html(first_html) if first_html.strip() else ["no HTML document was returned"]
        )
        if not first_errors:
            return first_html

        best_html, best_errors = first_html, first_errors
        repair_ctx = base + [
            {
                "role": "user",
                "content": (
                    "The previous attempt had these problems: "
                    + "; ".join(first_errors)
                    + ". Write the corrected complete HTML page from scratch, compact, "
                    + "with every CSS class defined, ending with </html>.\n\n"
                    + "User request: "
                    + user_message[:550]
                ),
            }
        ]
        try:
            second_reply = self._complete(repair_ctx, temperature=0.0, max_tokens=max_tokens)
            second_clean = str(second_reply or "").strip()
            second_html = auto_fix_html(extract_html(second_clean) or second_clean)
            if second_html.strip():
                second_errors = validate_html(second_html)
                if not second_errors or len(second_errors) < len(best_errors):
                    best_html, best_errors = second_html, second_errors
        except Exception:
            # Keep the first attempt if the repair pass fails.
            pass
        return best_html.strip() or "Sorry, I could not generate valid HTML. Please try again."

    def run(
        self, user_message: str, history: list[dict[str, Any]] | None = None
    ) -> tuple[str, list[dict[str, Any]]]:
        """Run one user turn and return (final_answer, tool_trace)."""
        user_message = str(user_message or "").strip()
        if not user_message:
            return "Please type a message.", []

        messages: list[dict[str, str]] = [
            {
                "role": "system",
                "content": ask_anything_system() if self.ask_anything else self.system_prompt,
            }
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
        unnecessary_failures = 0
        fallback_used = False

        # Web-app / UI generation is a direct-output task, not a tool task.
        if is_html_generation_request(user_message):
            return self._run_html_generation(messages), trace

        # Deterministic pre-routing for clear tool intents (small models
        # sometimes invent names like "search", "weather" or "tool_name").
        planned = plan_tool_calls(user_message) if self.max_tool_rounds > 0 else []
        for name, args in planned[: self.max_tool_rounds]:
            tool_calls += 1
            result = execute_tool(
                name,
                args,
                allow_python=self.allow_python,
                allow_web=self.allow_web,
                memory_path=self.memory_path,
            )
            trace.append(
                {
                    "type": "tool",
                    "round": tool_calls,
                    "name": name,
                    "arguments": args,
                    "result": result,
                    "planned": True,
                }
            )
            observation = result[: self.max_observation_chars]
            if len(result) > self.max_observation_chars:
                observation += "\n[truncated]"
            payload = json.dumps({"name": name, "arguments": args}, ensure_ascii=False)
            messages.append({"role": "assistant", "content": "TOOL: " + payload})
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

        while True:
            reply = self._complete(messages)
            call = parse_tool_call(reply)
            upper_reply = reply.upper()
            lowered_reply = reply.lstrip().lower()
            looks_like_tool = (
                bool(call)
                or "TOOL:" in upper_reply
                or "ACTION:" in upper_reply
                or "<tool_call" in reply.lower()
                or (lowered_reply.startswith(("{", "[")) and '"name"' in reply and '"arguments"' in reply)
            )

            if call is not None and not is_known_tool(call[0]):
                # Never execute invented tools or show an error-loop card.
                # Ask the model once to answer directly, then stop.
                parse_failures += 1
                if parse_failures >= 2:
                    final = _finalize_answer(reply, trace, user_message)
                    return (
                        final
                        or "Sorry, I could not select a valid tool. Please try rephrasing your request."
                    ), trace
                messages.append({"role": "assistant", "content": reply})
                messages.append(
                    {
                        "role": "user",
                        "content": (
                            f"SYSTEM: The tool {call[0]!r} does not exist. Use only these tools: "
                            + ", ".join(TOOL_NAMES)
                            + " — or answer the user directly without any tool."
                        ),
                    }
                )
                continue

            if call is not None:
                if planned or fallback_used:
                    # The interface already ran the required tool(s); never
                    # loop on echoed/extra model calls.
                    final = _finalize_answer(reply, trace, user_message)
                    return final or "Sorry, I could not complete that request.", trace

                if not is_tool_call_justified(user_message, call[0], call[1]):
                    # Casual statements like "I have a pet" must never trigger
                    # python/calculator/web tools the small model invents.
                    unnecessary_failures += 1
                    if unnecessary_failures >= 2:
                        direct = self._complete_without_tools(history, user_message)
                        final = _finalize_answer(direct, trace, user_message)
                        return (
                            final
                            or "I'm here to chat. What would you like help with?"
                        ), trace
                    messages.append({"role": "assistant", "content": reply})
                    messages.append({"role": "user", "content": _UNNECESSARY_TOOL_REPLY})
                    continue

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
                    final = _finalize_answer(
                        self._complete(messages, temperature=0.0), trace, user_message
                    )
                    return final or "I could not complete the request.", trace

                tool_calls += 1
                name, args = call
                result = execute_tool(
                    name,
                    args,
                    allow_python=self.allow_python,
                    allow_web=self.allow_web,
                    memory_path=self.memory_path,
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
                        "result": "Malformed tool call — asking the model to retry.",
                    }
                )
                if parse_failures >= 2:
                    final = _finalize_answer(reply, trace, user_message)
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

            answer = _finalize_answer(reply, trace, user_message)

            # Automatic web fallback when a factual answer admits uncertainty.
            if (
                not fallback_used
                and not planned
                and self.max_tool_rounds > 0
                and self.allow_web
                and should_search_after_answer(user_message, answer)
            ):
                fallback_used = True
                tool_calls += 1
                query = clean_search_query(user_message)
                result = execute_tool(
                    "web_search",
                    {"query": query},
                    allow_python=self.allow_python,
                    allow_web=self.allow_web,
                    memory_path=self.memory_path,
                )
                trace.append(
                    {
                        "type": "tool",
                        "round": tool_calls,
                        "name": "web_search",
                        "arguments": {"query": query},
                        "result": result,
                        "fallback": True,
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
                            f"OBSERVATION (web_search):\n{observation}\n\n"
                            f"{_SEARCH_FALLBACK_SUFFIX}"
                        ),
                    }
                )
                continue

            return answer or "Sorry, I could not generate an answer.", trace
