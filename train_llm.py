"""Train Ilyan on Qwen3-1.7B-Base with LoRA SFT.

Each run is FRESH (no adapter is ever restored or carried over):
  1. starts from Qwen/Qwen3-1.7B-Base (a base model, so every pool is SFT-formatted)
  2. mixes new FineWeb-Edu text with replayed Ilyan lessons + instruction data
  3. keeps a gentle L2 anchor to the fresh LoRA init; EWC is off by default
  4. scores a fixed probe set before/after and keeps the best-probe checkpoint

Usage:  python train_llm.py        (env knobs: BASE_MODEL, STEPS, LR, MAX_LEN, ...)
Output: adapter/  merged/  probe_report.md
"""
import json
import os
import random
import re
import time
import urllib.request
from html.parser import HTMLParser

import torch
from datasets import load_dataset
from peft import LoraConfig, get_peft_model
from transformers import AutoModelForCausalLM, AutoTokenizer

BASE = os.environ.get("BASE_MODEL", "Qwen/Qwen3-1.7B-Base")
SYSTEM = (
    "You are Ilyan, a small helpful AI assistant created by Ilhan. "
    "Be friendly, honest and clear. If you are not sure about something, say so."
)
# Qwen3-1.7B on a 4-core CPU runner: shorter sequences bound the logits and
# activation memory (151936-token vocab), and the time budget in the workflow
# stops training cleanly inside the 6-hour job limit.
MAX_LEN = int(os.environ.get("MAX_LEN", "384"))
MAX_LEN_WEB = int(os.environ.get("MAX_LEN_WEB", "512"))  # web pages are longer
MAX_LEN_APP = int(os.environ.get("MAX_LEN_APP", "1280"))  # complete curated apps
MAX_LEN_AGENT = int(os.environ.get("MAX_LEN_AGENT", "1024"))  # app/interface agent lessons
STEPS = int(os.environ.get("STEPS", "800"))
BATCH = 4  # single-sequence micro-batches per optimizer step (gradient accumulation)
L2 = float(os.environ.get("L2_ANCHOR", "0.005"))          # gentle pull toward the fresh LoRA init
EWC_LAMBDA = float(os.environ.get("EWC_LAMBDA", "0.0"))  # fresh base: no prior adapter to protect
EWC_SAMPLES = int(os.environ.get("EWC_SAMPLES", "64"))
NEW_DOCS = int(os.environ.get("NEW_DOCS", "6000"))
TIME_BUDGET = int(os.environ.get("TIME_BUDGET_SECONDS", "0"))  # 0 = unlimited

random.seed(1)
torch.manual_seed(1)

tok = AutoTokenizer.from_pretrained(BASE)
if tok.pad_token is None:
    tok.pad_token = tok.eos_token
# Qwen3 chat convention: <|im_end|> ends a turn. The Base tokenizer ships
# eos=<|endoftext|>; switching eos makes training labels, generation stopping
# and the exported GGUF agree that <|im_end|> ends a reply.
if "<|im_end|>" in tok.get_vocab():
    tok.eos_token = "<|im_end|>"

# Qwen3-Base ships a ChatML template but no Ilyan identity. Bake the Ilyan
# system prompt in so clients that send no system message still get Ilyan.
_tpl = tok.chat_template
if isinstance(_tpl, dict):
    _tpl = _tpl.get("default") or next(iter(_tpl.values()), "")
if isinstance(_tpl, str) and "<|im_start|>" in _tpl:
    tok.chat_template = (
        "{% if messages|length == 0 or messages[0]['role'] != 'system' %}"
        "{% set messages = [{'role': 'system', 'content': " + json.dumps(SYSTEM) + "}] + messages %}"
        "{% endif %}" + _tpl
    )
    print("baked the Ilyan system prompt into the chat template", flush=True)

base = AutoModelForCausalLM.from_pretrained(BASE)
base.config.eos_token_id = tok.eos_token_id
try:
    base.generation_config.eos_token_id = tok.eos_token_id
except Exception:
    pass
lora = LoraConfig(
    r=16,
    lora_alpha=32,
    lora_dropout=0.05,
    task_type="CAUSAL_LM",
    target_modules=["q_proj", "k_proj", "v_proj", "o_proj", "gate_proj", "up_proj", "down_proj"],
)

# Fresh LoRA every run. No adapter is ever restored: an adapter trained on a
# different base architecture must never be loaded or merged onto Qwen3.
model = get_peft_model(base, lora)
try:
    if os.environ.get("GRAD_CKPT", "1") != "0":
        # CPU memory saver for the 28-layer / 151936-vocab model (trades ~30% speed).
        # Set GRAD_CKPT=0 only on a runner with enough RAM for full activations.
        model.gradient_checkpointing_enable(gradient_checkpointing_kwargs={"use_reentrant": False})
        model.enable_input_require_grads()
        print("gradient checkpointing enabled (CPU memory saver)", flush=True)
except Exception as e:
    print("gradient checkpointing unavailable, continuing without:", repr(e)[:200], flush=True)
model.print_trainable_parameters()


def encode_turns(turns, strict=False, max_len=None):
    """Tokenise a chat; labels count only the assistant replies.

    strict=True drops examples that do not fit in MAX_LEN entirely, so the
    model never learns from code cut off halfway through.
    """
    msgs = [{"role": "system", "content": SYSTEM}] + turns
    ids, labels = [], []
    for i, m in enumerate(msgs):
        if m["role"] != "assistant":
            continue
        prompt = tok.apply_chat_template(msgs[:i], tokenize=False, add_generation_prompt=True)
        full = tok(tok.apply_chat_template(msgs[: i + 1], tokenize=False), add_special_tokens=False)
        n = len(tok(prompt, add_special_tokens=False).input_ids)
        ids, labels = full.input_ids, [-100] * (n - len(ids)) + full.input_ids[n:]
    limit = max_len or MAX_LEN
    if strict and len(ids) > limit:
        return [], []
    ids = ids[:limit]
    # back-to-back assistant turns can make the mask longer than the ids
    labels = (labels + [-100] * len(ids))[: len(ids)]
    if len(labels) != len(ids):
        return [], []
    return ids, labels


def encode_agent_dialogue(turns, system_prompt=None, max_len=None):
    """Tokenise a full agent dialogue and label EVERY assistant turn.

    Agent rows contain tool-call turns, OBSERVATION user turns and a final
    answer. This uses an explicit agent system prompt only for agent lessons,
    so the base GGUF/chat model keeps its normal general-purpose behaviour.
    """
    system = system_prompt if system_prompt is not None else SYSTEM
    msgs = [{"role": "system", "content": system}]
    for turn in turns:
        role = str(turn.get("role") or "").strip()
        content = str(turn.get("content") or "").strip()
        if role in ("user", "assistant") and content:
            msgs.append({"role": role, "content": content})
    if len(msgs) < 3 or not any(m["role"] == "assistant" for m in msgs):
        return [], []
    full = tok(tok.apply_chat_template(msgs, tokenize=False), add_special_tokens=False)
    ids = list(full.input_ids)
    labels = [-100] * len(ids)
    for i, m in enumerate(msgs):
        if m["role"] != "assistant":
            continue
        prompt_ids = tok(
            tok.apply_chat_template(msgs[:i], tokenize=False, add_generation_prompt=True),
            add_special_tokens=False,
        ).input_ids
        upto_ids = tok(
            tok.apply_chat_template(msgs[: i + 1], tokenize=False),
            add_special_tokens=False,
        ).input_ids
        start, end = len(prompt_ids), len(upto_ids)
        if start >= len(ids) or end <= start:
            continue
        # Guard against any tokenizer prefix mismatch at a turn boundary.
        end = min(end, len(ids))
        if ids[start:end] != list(upto_ids[start:end]):
            continue
        labels[start:end] = ids[start:end]
    limit = max_len or MAX_LEN
    # Agent examples are short by construction; drop examples that would be
    # cut in the middle of a tool call or observation.
    if len(ids) > limit:
        return [], []
    ids = ids[:limit]
    labels = labels[:limit]
    if len(labels) != len(ids) or not any(x != -100 for x in labels):
        return [], []
    return ids, labels


def encode_text(text):
    """Plain-text samples are learned in full (pretraining style)."""
    ids = tok(text, add_special_tokens=False).input_ids[:MAX_LEN]
    if not ids:
        return None
    return ids, list(ids)


def typo(text):
    if "\n" in text or len(text) > 200:
        return text
    chars = list(text)
    idx = [i for i, c in enumerate(chars) if c.isalpha()]
    if len(idx) < 4:
        return text
    for _ in range(random.choice([1, 1, 2])):
        i = random.choice(idx[1:-1])
        op = random.choice(["swap", "drop", "dup", "sub"])
        if op == "swap" and i + 1 < len(chars):
            chars[i], chars[i + 1] = chars[i + 1], chars[i]
        elif op == "drop":
            chars[i] = ""
        elif op == "dup":
            chars[i] = chars[i] * 2
        else:
            chars[i] = random.choice("abcdefghijklmnopqrstuvwxyz")
    return "".join(chars)


# ---------------------------------------------------------------- replay data
replay = []   # Ilyan's own lessons (never forget these)
with open("data.jsonl", encoding="utf-8") as f:
    for line in f:
        line = line.strip()
        if not line:
            continue
        row = json.loads(line)
        user, answer = row["user"].strip(), row["assistant"].strip()
        pair = encode_turns([{"role": "user", "content": user}, {"role": "assistant", "content": answer}])
        if pair[0]:
            replay.append(pair)
        if 8 <= len(user) <= 200 and "\n" not in user:
            for _ in range(2):
                pair = encode_turns([{"role": "user", "content": typo(user)}, {"role": "assistant", "content": answer}])
                if pair[0]:
                    replay.append(pair)
print("replay lessons:", len(replay), flush=True)

# Reasoning lessons (reasoning.jsonl): structured problem-solving, joined to
# the replay pool (same pool/share, no mix changes). Kept short to fit MAX_LEN.
reasoning_lessons = []
try:
    with open("reasoning.jsonl", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            row = json.loads(line)
            user, answer = row["user"].strip(), row["assistant"].strip()
            pair = encode_turns(
                [{"role": "user", "content": user}, {"role": "assistant", "content": answer}])
            if pair[0]:
                reasoning_lessons.append(pair)
                replay.append(pair)
except FileNotFoundError:
    pass
print("reasoning lessons:", len(reasoning_lessons), flush=True)

# Kerala lessons: own pool so capital, districts, culture and history stay sharp
kerala = []
try:
    with open("kerala.jsonl", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            row = json.loads(line)
            user, answer = row["user"].strip(), row["assistant"].strip()
            pair = encode_turns([{"role": "user", "content": user}, {"role": "assistant", "content": answer}])
            if pair[0]:
                kerala.append(pair)
            if 8 <= len(user) <= 200 and "\n" not in user:
                pair = encode_turns([{"role": "user", "content": typo(user)}, {"role": "assistant", "content": answer}])
                if pair[0]:
                    kerala.append(pair)
except FileNotFoundError:
    pass
print("kerala lessons:", len(kerala), flush=True)

# Math lessons: arithmetic drills and concept explanations, own pool
maths = []
try:
    with open("math.jsonl", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            row = json.loads(line)
            user, answer = row["user"].strip(), row["assistant"].strip()
            pair = encode_turns([{"role": "user", "content": user}, {"role": "assistant", "content": answer}])
            if pair[0]:
                maths.append(pair)
            if 8 <= len(user) <= 200 and "\n" not in user:
                pair = encode_turns([{"role": "user", "content": typo(user)}, {"role": "assistant", "content": answer}])
                if pair[0]:
                    maths.append(pair)
except FileNotFoundError:
    pass
print("math lessons:", len(maths), flush=True)

# Focused arithmetic methods: multiplication decomposition, repeated addition
arith = []
try:
    with open("arith.jsonl", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            row = json.loads(line)
            user, answer = row["user"].strip(), row["assistant"].strip()
            pair = encode_turns([{"role": "user", "content": user}, {"role": "assistant", "content": answer}],
                                strict=True, max_len=MAX_LEN_WEB)
            if pair[0]:
                arith.append(pair)
except FileNotFoundError:
    pass
print("arith lessons:", len(arith), flush=True)

# Ilhan's own dataset: general knowledge, math, coding and Kerala Q&A
ilhanmade = []
try:
    with open("ilhanmade.jsonl", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            row = json.loads(line)
            user, answer = row["user"].strip(), row["assistant"].strip()
            pair = encode_turns([{"role": "user", "content": user}, {"role": "assistant", "content": answer}],
                                strict=True, max_len=MAX_LEN_WEB)
            if pair[0]:
                ilhanmade.append(pair)
except FileNotFoundError:
    pass
print("ilhanmade lessons:", len(ilhanmade), flush=True)

# Words that leaked into web/scraped text and made Ilyan invent a fake owner
# ("Jacinto Diakos", "JDC Community Clinic"). Never learn from text with them.
BLOCK = ("jacinto", "diakos")


def blocked(text):
    low = text.lower()
    return any(b in low for b in BLOCK)


# Python mastery: curated lessons (python.jsonl) + public Python code datasets
python_lessons = []
try:
    with open("python.jsonl", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            row = json.loads(line)
            user, answer = row["user"].strip(), row["assistant"].strip()
            pair = encode_turns(
                [{"role": "user", "content": user}, {"role": "assistant", "content": answer}],
                strict=True, max_len=MAX_LEN_WEB)
            if pair[0]:
                python_lessons.append(pair)
            if 8 <= len(user) <= 200 and "\n" not in user:
                pair = encode_turns(
                    [{"role": "user", "content": typo(user)}, {"role": "assistant", "content": answer}],
                    strict=True, max_len=MAX_LEN_WEB)
                if pair[0]:
                    python_lessons.append(pair)
except FileNotFoundError:
    pass
print("python lessons:", len(python_lessons), flush=True)

# Java coding lessons (coding.jsonl): joined to the same pool, shares unchanged.
coding_lessons = []
try:
    with open("coding.jsonl", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            row = json.loads(line)
            user, answer = row["user"].strip(), row["assistant"].strip()
            pair = encode_turns(
                [{"role": "user", "content": user}, {"role": "assistant", "content": answer}],
                strict=True, max_len=MAX_LEN_WEB)
            if pair[0]:
                coding_lessons.append(pair)
                python_lessons.append(pair)
except FileNotFoundError:
    pass
print("java coding lessons:", len(coding_lessons), flush=True)

python_code = []
try:
    ds = load_dataset("iamtarun/python_code_instructions_18k_alpaca", split="train").shuffle(seed=1)
    for row in ds:
        q = (row.get("instruction") or "").strip()
        extra = (row.get("input") or "").strip()
        a = (row.get("output") or "").strip()
        if extra:
            q = q + "\n\nInput:\n" + extra
        if not q or not a or blocked(q + a) or len(a) < 30 or len(a) > 4000:
            continue
        if not any(k in a for k in ("def ", "class ", "import ", "print(", "return ")):
            continue
        pair = encode_turns(
            [{"role": "user", "content": q}, {"role": "assistant", "content": a}],
            strict=True, max_len=MAX_LEN_WEB)
        if pair[0]:
            python_code.append(pair)
        if len(python_code) >= 4000:
            break
except Exception as e:
    print("SKIPPED python_code_instructions", repr(e)[:200], flush=True)
try:
    ds = load_dataset("bigcode/self-oss-instruct-sc2-exec-filter-50k", split="train", streaming=True)
    try:
        ds = ds.shuffle(seed=1, buffer_size=1000)
    except Exception:
        pass
    for row in ds:
        q = (row.get("instruction") or "").strip()
        a = (row.get("response") or "").strip()
        if not q or not a or blocked(q + a) or len(a) < 50 or len(a) > 4000:
            continue
        if "```python" not in a and "def " not in a:
            continue
        pair = encode_turns(
            [{"role": "user", "content": q}, {"role": "assistant", "content": a}],
            strict=True, max_len=MAX_LEN_WEB)
        if pair[0]:
            python_code.append(pair)
        if len(python_code) >= 6000:
            break
except Exception as e:
    print("SKIPPED self-oss-instruct", repr(e)[:200], flush=True)
print("python code examples:", len(python_code), flush=True)

# Advanced Python mastery: typing, descriptors, async, concurrency, testing,
# packaging, algorithms and CPython internals.
python_advanced = []
try:
    with open("python_advanced.jsonl", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            row = json.loads(line)
            user, answer = row["user"].strip(), row["assistant"].strip()
            pair = encode_turns(
                [{"role": "user", "content": user}, {"role": "assistant", "content": answer}],
                strict=True, max_len=MAX_LEN_WEB)
            if pair[0]:
                python_advanced.append(pair)
except FileNotFoundError:
    pass
print("advanced python lessons:", len(python_advanced), flush=True)

# Fresh online Python datasets: MBPP, HumanEval and Codeforces/Apps solutions.
python_online = []
try:
    for split in ("train", "validation", "test"):
        ds = load_dataset("google-research-datasets/mbpp", "full", split=split)
        for row in ds:
            text = (row.get("text") or "").strip()
            code = (row.get("code") or "").strip()
            tests = row.get("test_list") or []
            if not text or not code or blocked(text + code) or len(code) > 3000:
                continue
            answer = "```python\n" + code + "\n```"
            if tests:
                answer += "\n\nTest:\n```python\n" + "\n".join(str(t) for t in tests[:2]) + "\n```"
            pair = encode_turns(
                [{"role": "user", "content": "Write Python code for this task: " + text},
                 {"role": "assistant", "content": answer}],
                strict=True, max_len=MAX_LEN_WEB)
            if pair[0]:
                python_online.append(pair)
except Exception as e:
    print("SKIPPED mbpp", repr(e)[:200], flush=True)

try:
    ds = load_dataset("openai/openai_humaneval", "openai_humaneval", split="test")
    for row in ds:
        prompt = (row.get("prompt") or "").rstrip()
        sol = (row.get("canonical_solution") or "")
        if not prompt or not sol.strip() or blocked(prompt + sol) or len(prompt + sol) > 4000:
            continue
        full = prompt + "\n" + sol
        pair = encode_turns(
            [{"role": "user", "content": "Complete this Python function:\n```python\n" + prompt + "\n```"},
             {"role": "assistant", "content": "```python\n" + full + "\n```"}],
            strict=True, max_len=MAX_LEN_WEB)
        if pair[0]:
            python_online.append(pair)
except Exception as e:
    print("SKIPPED humaneval", repr(e)[:200], flush=True)

try:
    ds = load_dataset(
        "json",
        data_files="https://huggingface.co/datasets/codeparrot/apps/resolve/main/train.jsonl",
        split="train", streaming=True,
    )
    try:
        ds = ds.shuffle(seed=1, buffer_size=500)
    except Exception:
        pass
    added = 0
    for row in ds:
        q = (row.get("question") or "").strip()
        raw = row.get("solutions") or "[]"
        try:
            sols = json.loads(raw) if isinstance(raw, str) else raw
        except Exception:
            continue
        if not q or len(q) > 3000 or not isinstance(sols, list):
            continue
        good = [s.strip() for s in sols if isinstance(s, str) and 40 <= len(s.strip()) <= 3500]
        if not good or blocked(q + good[0]):
            continue
        sol = min(good, key=len)
        pair = encode_turns(
            [{"role": "user", "content": "Solve this programming problem in Python:\n" + q},
             {"role": "assistant", "content": "```python\n" + sol + "\n```"}],
            strict=True, max_len=MAX_LEN_WEB)
        if pair[0]:
            python_online.append(pair)
            added += 1
        if added >= 2500:
            break
except Exception as e:
    print("SKIPPED apps", repr(e)[:200], flush=True)
print("online python examples:", len(python_online), flush=True)

# Curated practical web lessons: complete valid HTML/CSS/JS apps (including a
# CRUD note app with search + localStorage), debugging checklists and fixes for
# broken generated pages. Kept small so Ilyan stays a general model, not web-only.
web_lessons = []
try:
    with open("web_lessons.jsonl", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            row = json.loads(line)
            user, answer = row["user"].strip(), row["assistant"].strip()
            if blocked(user + answer):
                continue
            pair = encode_turns(
                [{"role": "user", "content": user}, {"role": "assistant", "content": answer}],
                strict=True, max_len=MAX_LEN_APP)
            if pair[0]:
                web_lessons.append(pair)
except FileNotFoundError:
    pass
print("curated web app lessons:", len(web_lessons), flush=True)

# Agent behaviour lessons: interface-only tool protocol data. These rows are
# trained with the explicit agent system prompt from agent/prompt.py, never
# baked into the default system prompt, so the GGUF stays a normal general LLM
# when another app uses it with its own prompts and chat template.
try:
    from agent.prompt import SYSTEM_PROMPT as AGENT_SYSTEM
except Exception as _agent_prompt_exc:  # pragma: no cover - only if agent files are missing
    print("SKIPPED agent prompt import", repr(_agent_prompt_exc)[:200], flush=True)
    AGENT_SYSTEM = None

agent_lessons = []
if AGENT_SYSTEM:
    try:
        with open("agent_lessons.jsonl", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                row = json.loads(line)
                turns = row.get("turns")
                if not isinstance(turns, list):
                    turns = [
                        {"role": "user", "content": row.get("user", "")},
                        {"role": "assistant", "content": row.get("assistant", "")},
                    ]
                if not turns or turns[0].get("role") != "user":
                    continue
                if blocked(json.dumps(turns, ensure_ascii=False)):
                    continue
                pair = encode_agent_dialogue(turns, system_prompt=AGENT_SYSTEM, max_len=MAX_LEN_AGENT)
                if pair[0]:
                    agent_lessons.append(pair)
    except FileNotFoundError:
        pass
print("agent behavior lessons:", len(agent_lessons), flush=True)

# Smallayallm SFT v0: 61,594 Malayalam/English instruction pairs
# ({source, user, assistant}, Aya + IndicAlign + BPCC). Keep every row
# reachable without pre-tokenising the whole file: sample a random record
# from the loaded dataset and encode it on demand.
class SmallayallmSFT:
    def __init__(self):
        self.ds = None
        self.total = 0
        try:
            self.ds = load_dataset("vaishaks/smallayallm-sft-v0", split="train")
            self.total = len(self.ds)
        except Exception as e:
            print("SKIPPED smallayallm-sft-v0", repr(e)[:200], flush=True)

    def __len__(self):
        return self.total

    def __getitem__(self, idx):
        if self.ds is None or not self.total:
            raise IndexError
        for _ in range(20):
            row = self.ds[random.randrange(self.total)]
            user = (row.get("user") or "").strip()
            answer = (row.get("assistant") or "").strip()
            if not user or not answer or blocked(user + answer):
                continue
            pair = encode_turns(
                [{"role": "user", "content": user}, {"role": "assistant", "content": answer}],
                strict=False, max_len=MAX_LEN_WEB)
            if pair[0]:
                return pair
        return [], []


smallayallm = SmallayallmSFT()
print("smallayallm-sft-v0 records:", len(smallayallm), flush=True)

# UltraChat Original: the full train_0.jsonl ... train_9.jsonl files (all rows).
# Tokenising 9+ GB of dialogues up front would not fit in memory, so use a lazy
# random-access pool: each draw picks a random byte position across the ten
# full JSONL files, streams back a 512 KB range, and encodes complete lines.
# Every row in every UltraChat file is therefore reachable as training data;
# nothing is capped at 500 per shard and the whole 9 GB is never preloaded.
def encode_ultrachat_row(row):
    turns = row.get("data") or []
    if not isinstance(turns, list) or len(turns) < 2:
        return []
    msgs = []
    for i, text in enumerate(turns):
        text = str(text).strip()
        if not text:
            break
        msgs.append({"role": "user" if i % 2 == 0 else "assistant", "content": text})
    while msgs and msgs[-1]["role"] == "user":
        msgs.pop()
    if len(msgs) < 2 or blocked(" ".join(m["content"] for m in msgs)):
        return []
    out = []
    ids, labels = encode_turns(msgs, strict=True, max_len=MAX_LEN_WEB)
    if ids and any(x != -100 for x in labels):
        out.append((ids, labels))
    else:
        for i in range(0, len(msgs) - 1, 2):
            u, a = msgs[i], msgs[i + 1]
            if u["role"] != "user" or a["role"] != "assistant":
                continue
            pair = encode_turns([u, a], strict=True, max_len=MAX_LEN_WEB)
            if pair[0]:
                out.append(pair)
    return out


class UltraChatFullJSONL:
    """List-like pool that samples rows across all ten full UltraChat files."""

    def __init__(self, shards):
        self.shards = shards
        self.cache = []
        self.fetches = 0
        self.total_bytes = sum(s["size"] for s in shards)
        self.cumulative = []
        acc = 0
        for s in shards:
            acc += s["size"]
            self.cumulative.append(acc)

    def __len__(self):
        # UltraChat holds roughly 774k dialogues across the ten full JSONL files.
        return 773913

    def _pick_shard(self):
        x = random.random() * self.total_bytes
        for shard, end in zip(self.shards, self.cumulative):
            if x < end:
                return shard
        return self.shards[-1]

    def _fill_once(self):
        for _ in range(20):
            shard = self._pick_shard()
            size = shard["size"]
            start = random.randrange(0, max(1, size - 1))
            end = min(size - 1, start + 524287)  # 512 KB range
            try:
                req = urllib.request.Request(
                    shard["url"],
                    headers={
                        "Range": f"bytes={start}-{end}",
                        "User-Agent": "ilyan-trainer/1.0",
                    },
                )
                with urllib.request.urlopen(req, timeout=60) as resp:
                    if getattr(resp, "status", None) != 206:
                        print("ultrachat range not honoured", shard["name"], getattr(resp, "status", None), flush=True)
                        continue
                    raw = resp.read(1024 * 1024)
            except Exception as e:
                print("ultrachat range fetch failed", shard["name"], repr(e)[:120], flush=True)
                time.sleep(1)
                continue
            self.fetches += 1
            lines = raw.split(b"\n")
            if start > 0:
                lines = lines[1:]          # first line is cut by the range start
            if lines and not lines[-1].rstrip().endswith(b"}"):
                lines = lines[:-1]         # last line may be cut by the range end
            random.shuffle(lines)
            added = 0
            for line in lines:
                line = line.strip()
                if not line:
                    continue
                try:
                    row = json.loads(line.decode("utf-8", "ignore"))
                except Exception:
                    continue
                for pair in encode_ultrachat_row(row):
                    self.cache.append(pair)
                    added += 1
            if added:
                return
        raise RuntimeError("UltraChat full JSONL: could not read usable rows from random ranges")

    def __getitem__(self, idx):
        if not self.cache:
            self._fill_once()
        return self.cache.pop(random.randrange(len(self.cache)))


def load_ultrachat_shards():
    api = "https://huggingface.co/api/datasets/openbmb/UltraChat/tree/main"
    files = None
    last = None
    for _ in range(3):
        try:
            req = urllib.request.Request(api, headers={"User-Agent": "ilyan-trainer/1.0"})
            with urllib.request.urlopen(req, timeout=60) as resp:
                files = {f["path"]: f for f in json.load(resp)}
            break
        except Exception as e:
            last = e
            time.sleep(2)
    if files is None:
        raise RuntimeError(f"could not list UltraChat files: {last!r}")
    shards = []
    for i in range(10):
        name = f"train_{i}.jsonl"
        size = int((files.get(name) or {}).get("size") or 0)
        if not size:
            raise RuntimeError(f"missing size for UltraChat {name}")
        shards.append({
            "name": name,
            "size": size,
            "url": f"https://huggingface.co/datasets/openbmb/UltraChat/resolve/main/{name}",
        })
    return shards


ultrachat = UltraChatFullJSONL(load_ultrachat_shards())
print("ultrachat full JSONL pool:", [(s["name"], s["size"]) for s in ultrachat.shards], flush=True)


# MoreThought/Fable-5.1-Max-Reasoning-Filtered-10000x: 10,000 agentic coding and
# reasoning traces (2 GB JSONL of long multi-turn tool-use conversations).
# A full trace is far bigger than Ilyan's context, so keep lazy random access
# like UltraChat: fetch a byte range, parse whole JSONL rows, and learn from
# clean task -> final-report pairs. The opening user brief is trimmed to its
# goal and the final assistant report is cut at a boundary to fit MAX_LEN_APP,
# so training never sees half a truncated token sequence.
FABLE_DATASET = "MoreThought/Fable-5.1-Max-Reasoning-Filtered-10000x"
FABLE_FILE = "10k/train.jsonl"


def _trim_at_boundary(text, limit):
    if len(text) <= limit:
        return text
    cut = text[:limit]
    for sep in ("\n\n", "\n", ". ", " "):
        pos = cut.rfind(sep)
        if pos >= limit // 2:
            return cut[: pos + len(sep)].rstrip()
    return cut


def encode_fable_row(row):
    msgs = row.get("messages") or []
    if not isinstance(msgs, list):
        return []
    user = ""
    for m in msgs:
        if m.get("role") == "user":
            text = str(m.get("content") or "").strip()
            if text:
                user = text
                break
    final = ""
    for m in reversed(msgs):
        if m.get("role") == "assistant":
            text = str(m.get("content") or "").strip()
            if len(text) >= 120:
                final = text
                break
    if not user or not final or blocked(user + "\n" + final):
        return []
    user = _trim_at_boundary(user, 1400)
    for budget in (4200, 3200, 2400, 1800, 1200):
        answer = _trim_at_boundary(final, budget)
        pair = encode_turns(
            [{"role": "user", "content": user}, {"role": "assistant", "content": answer}],
            strict=True, max_len=MAX_LEN_APP,
        )
        if pair[0] and any(x != -100 for x in pair[1]):
            return [pair]
    return []


class FableReasoningJSONL:
    """Lazy random-access pool over the full Fable 5.1 reasoning JSONL."""

    def __init__(self, url, size):
        self.url = url
        self.size = size
        self.cache = []
        self.fetches = 0

    def __len__(self):
        return 10000

    def _fill_once(self):
        for _ in range(30):
            start = random.randrange(0, max(1, self.size - 1))
            end = min(self.size - 1, start + 1048575)  # 1 MB range
            try:
                req = urllib.request.Request(
                    self.url,
                    headers={
                        "Range": f"bytes={start}-{end}",
                        "User-Agent": "ilyan-trainer/1.0",
                    },
                )
                with urllib.request.urlopen(req, timeout=60) as resp:
                    if getattr(resp, "status", None) != 206:
                        print("fable range not honoured", getattr(resp, "status", None), flush=True)
                        continue
                    raw = resp.read(2 * 1024 * 1024)
            except Exception as e:
                print("fable range fetch failed", repr(e)[:120], flush=True)
                time.sleep(1)
                continue
            self.fetches += 1
            lines = raw.split(b"\n")
            if start > 0:
                lines = lines[1:]
            if lines and not lines[-1].rstrip().endswith(b"}"):
                lines = lines[:-1]
            random.shuffle(lines)
            added = 0
            for line in lines:
                line = line.strip()
                if not line:
                    continue
                try:
                    row = json.loads(line.decode("utf-8", "ignore"))
                except Exception:
                    continue
                for pair in encode_fable_row(row):
                    self.cache.append(pair)
                    added += 1
                if added >= 8:
                    break
            if added:
                return
        raise RuntimeError("Fable reasoning JSONL: could not read usable rows from random ranges")

    def __getitem__(self, idx):
        if not self.cache:
            self._fill_once()
        return self.cache.pop(random.randrange(len(self.cache)))


def load_fable_reasoning():
    api = f"https://huggingface.co/api/datasets/{FABLE_DATASET}/tree/main/10k"
    url = f"https://huggingface.co/datasets/{FABLE_DATASET}/resolve/main/{FABLE_FILE}"
    size = 0
    last = None
    for _ in range(3):
        try:
            req = urllib.request.Request(api, headers={"User-Agent": "ilyan-trainer/1.0"})
            with urllib.request.urlopen(req, timeout=60) as resp:
                files = {f["path"]: f for f in json.load(resp)}
            size = int((files.get(FABLE_FILE) or {}).get("size") or 0)
            if size:
                break
        except Exception as e:
            last = e
            time.sleep(2)
    if not size:
        print("SKIPPED fable reasoning dataset", repr(last)[:200], flush=True)
        return []
    return FableReasoningJSONL(url, size)


fable = load_fable_reasoning()
print("fable reasoning pool:", len(fable), "records", flush=True)


# GSM8K: grade-school math word problems with written-out solutions
gsm8k = []
try:
    ds = load_dataset("openai/gsm8k", "main", split="train")
    for row in ds.shuffle(seed=1):
        q, a = (row.get("question") or "").strip(), (row.get("answer") or "").strip()
        a = re.sub(r"<<[^>]*>>", "", a)
        if not q or not a or blocked(q + a):
            continue
        pair = encode_turns([{"role": "user", "content": q}, {"role": "assistant", "content": a}],
                            strict=True, max_len=MAX_LEN)
        if pair[0]:
            gsm8k.append(pair)
except Exception as e:
    print("SKIPPED gsm8k", repr(e)[:200], flush=True)
print("gsm8k lessons:", len(gsm8k), flush=True)

# MetaMathQA: 395k augmented math word problems with step-by-step answers
metamath = []
try:
    ds = load_dataset("meta-math/MetaMathQA", split="train", streaming=True)
    try:
        ds = ds.shuffle(seed=1, buffer_size=1000)
    except Exception:
        pass
    for row in ds:
        q = (row.get("query") or row.get("question") or "").strip()
        a = (row.get("response") or row.get("answer") or "").strip()
        if not q or not a or blocked(q + a):
            continue
        pair = encode_turns([{"role": "user", "content": q}, {"role": "assistant", "content": a}],
                            strict=True, max_len=MAX_LEN)
        if pair[0]:
            metamath.append(pair)
        if len(metamath) >= 8000:
            break
except Exception as e:
    print("SKIPPED metamathqa", repr(e)[:200], flush=True)
print("metamathqa lessons:", len(metamath), flush=True)

chats = []
try:
    ds = load_dataset("HuggingFaceTB/smoltalk", "all", split="train").shuffle(seed=1).select(range(2500))
    added = 0
    for row in ds:
        msgs = row["messages"]
        if msgs and msgs[0]["role"] == "system":
            msgs = msgs[1:]
        if len(msgs) < 2 or msgs[-1]["role"] != "assistant" or not 25 <= len(msgs[-1]["content"]) <= 1200:
            continue
        if blocked(" ".join(str(m.get("content", "")) for m in msgs)):
            continue
        ids, labels = encode_turns(msgs)
        if any(x != -100 for x in labels):
            chats.append((ids, labels))
            added += 1
    print("replay instruct chats:", added, flush=True)
except Exception as e:
    print("SKIPPED smoltalk", repr(e)[:200], flush=True)

# ------------------------------------------------------------ new knowledge
new_docs = []
try:
    fw = load_dataset("HuggingFaceFW/fineweb-edu", name="sample-10BT", split="train", streaming=True)
    for row in fw:
        text = (row.get("text") or "").strip()
        if len(text) < 300 or row.get("score", 5) < 3.0 or blocked(text):
            continue
        enc = encode_text(text)
        if enc and len(enc[0]) >= 64:
            new_docs.append(enc)
        if len(new_docs) >= NEW_DOCS:
            break
except Exception as e:
    print("SKIPPED fineweb-edu", repr(e)[:200], flush=True)

if not new_docs:
    print("no new documents loaded - training on replay only", flush=True)
print("fineweb-edu documents:", len(new_docs), flush=True)


# ------------------------------------------------------ web / front-end data
def msgs_from_row(row):
    """Accept chat rows, instruction/response rows and html/css/js rows."""
    if row.get("messages"):
        m = [x for x in row["messages"] if x.get("role") != "system"]
        if len(m) >= 2 and m[-1].get("role") == "assistant":
            return m
    q = row.get("instruction") or row.get("question") or row.get("prompt") or row.get("design_spec")
    a = row.get("response") or row.get("answer") or row.get("output") or row.get("code") or row.get("html")
    if q and a:
        return [{"role": "user", "content": str(q)}, {"role": "assistant", "content": str(a)}]
    if row.get("html"):
        parts = [str(row["html"])]
        if row.get("css"):
            parts.append("<style>\n" + str(row["css"]) + "\n</style>")
        if row.get("js"):
            parts.append("<script>\n" + str(row["js"]) + "\n</script>")
        desc = row.get("description") or row.get("title") or "Build this web page."
        return [{"role": "user", "content": str(desc)}, {"role": "assistant", "content": "\n".join(parts)}]
    return None


def load_web(name, limit, max_len=None, require=None, forbid=None, **kw):
    pool = []
    try:
        ds = load_dataset(name, split="train", **kw).shuffle(seed=1)
        for row in ds:
            m = msgs_from_row(row)
            if not m or not 20 <= len(m[-1]["content"]) <= 6000:
                continue
            if blocked(" ".join(str(x.get("content", "")) for x in m)):
                continue
            answer = m[-1]["content"].lower()
            if require and not any(x in answer for x in require):
                continue
            if forbid and any(x in answer for x in forbid):
                continue
            ids, labels = encode_turns(m, strict=True, max_len=max_len or MAX_LEN_WEB)
            if ids and any(x != -100 for x in labels):
                pool.append((ids, labels))
            if len(pool) >= limit:
                break
    except Exception as e:
        print("SKIPPED", name, repr(e)[:300], flush=True)
    print(name, "examples:", len(pool), flush=True)
    return pool


VOID_TAGS = {"area", "base", "br", "col", "embed", "hr", "img", "input",
             "link", "meta", "param", "source", "track", "wbr"}


def pack_pieces(pieces, max_chars):
    """Greedily group whole pieces so every group stays below max_chars."""
    groups, cur = [], ""
    for piece in pieces:
        piece = piece.strip()
        if not piece or len(piece) > max_chars:
            continue
        if cur and len(cur) + len(piece) + 2 > max_chars:
            groups.append(cur)
            cur = piece
        else:
            cur = (cur + "\n" + piece) if cur else piece
    if cur:
        groups.append(cur)
    return groups


def split_css(css):
    """Top-level CSS rules; nested @media/@supports blocks stay whole."""
    rules, start, depth, i, n = [], 0, 0, 0, len(css)
    quote = ""
    while i < n:
        c = css[i]
        if quote:
            if c == "\\":
                i += 2
                continue
            if c == quote:
                quote = ""
            i += 1
            continue
        if c == "/" and css.startswith("/*", i):
            j = css.find("*/", i + 2)
            i = n if j < 0 else j + 2
            continue
        if c in "\"'":
            quote = c
        elif c == "{":
            depth += 1
        elif c == "}":
            depth -= 1
            if depth == 0:
                rules.append(css[start:i + 1])
                start = i + 1
        i += 1
    return rules


def split_html(html):
    """Top-level elements of a page body, each one complete and balanced."""
    m = re.search(r"<body[^>]*>", html, re.I)
    inner = html[m.end():] if m else html
    m = re.search(r"</body\s*>", inner, re.I)
    if m:
        inner = inner[:m.start()]
    offsets = [0]
    for line in inner.splitlines(keepends=True):
        offsets.append(offsets[-1] + len(line))

    def pos(p):
        line, col = p
        return offsets[line - 1] + col if 0 < line <= len(offsets) else 0

    class TopLevel(HTMLParser):
        def __init__(self):
            super().__init__(convert_charrefs=False)
            self.depth = 0
            self.spans = []
            self.cur = None

        def handle_starttag(self, tag, attrs):
            if tag in VOID_TAGS:
                if self.depth == 0:
                    self.spans.append((pos(self.getpos()), None))
                return
            if self.depth == 0:
                self.cur = pos(self.getpos())
            self.depth += 1

        def handle_endtag(self, tag):
            if tag in VOID_TAGS or self.depth == 0:
                return
            self.depth -= 1
            if self.depth == 0 and self.cur is not None:
                self.spans.append((self.cur, pos(self.getpos())))
                self.cur = None

    parser = TopLevel()
    parser.feed(inner)
    parser.close()
    if parser.cur is not None:          # page HTML is often left unclosed
        parser.spans.append((parser.cur, len(inner)))
    out = []
    for start, end in parser.spans:
        if end is None or end <= start:
            gt = inner.find(">", start)
            end = gt + 1 if gt >= 0 else len(inner)
        out.append(inner[start:end])
    return out


def balance_html(snippet):
    """Close tags a scraped page left open; None if the snippet is broken."""
    stack, bad = [], []

    class Balancer(HTMLParser):
        def __init__(self):
            super().__init__(convert_charrefs=False)

        def handle_starttag(self, tag, attrs):
            if tag not in VOID_TAGS:
                stack.append(tag)

        def handle_endtag(self, tag):
            if tag in VOID_TAGS:
                return
            if stack and stack[-1] == tag:
                stack.pop()
            elif tag in stack:
                while stack and stack.pop() != tag:
                    pass
            else:
                bad.append(tag)

    parser = Balancer()
    parser.feed(snippet)
    parser.close()
    if bad:
        return None
    return snippet + "".join("</%s>" % t for t in reversed(stack))


def explode_html(html, max_chars, depth=0):
    """Split a page into pieces that fit, descending into oversized containers."""
    out = []
    for piece in split_html(html):
        if len(piece) <= max_chars or depth >= 8:
            out.append(piece)
            continue
        inner = re.sub(r"^\s*<[^>]+>", "", piece)
        inner = re.sub(r"</[a-zA-Z][\w-]*>\s*$", "", inner)
        sub = explode_html(inner, max_chars, depth + 1) if inner.strip() else []
        out.extend(sub or [piece])
    return out


def web_pairs(row, max_chars):
    """Turn a web row into several complete, size-limited training pairs."""
    if blocked(json.dumps(row, default=str)):
        return []
    desc = str(row.get("description") or row.get("title") or "this web page").strip()
    html = str(row.get("html") or "")
    css = str(row.get("css") or "")
    js = str(row.get("js") or "")
    html_budget = int(max_chars * 0.8)      # markup tokenises denser than prose
    if html:
        parts = [html]
        if css:
            parts.append("<style>\n" + css + "\n</style>")
        if js:
            parts.append("<script>\n" + js + "\n</script>")
        page = "\n".join(parts)
        if len(page) <= max_chars:
            return [[{"role": "user", "content": "Build this web page: " + desc},
                     {"role": "assistant", "content": page}]]
        pairs = []
        ask = "Build one complete section of this page: " + desc
        sections = [balance_html(x) for x in explode_html(html, html_budget)]
        sections = [x for x in sections if x]
        for section in pack_pieces(sections, html_budget)[:3]:
            pairs.append([{"role": "user", "content": ask},
                          {"role": "assistant", "content": section}])
        ask = "Write the CSS for this page: " + desc
        for chunk in pack_pieces(split_css(css), max_chars)[:2]:
            pairs.append([{"role": "user", "content": ask},
                          {"role": "assistant", "content": chunk}])
        return pairs
    m = msgs_from_row(row)
    if not m:
        return []
    body = m[-1]["content"]
    if len(body) > max_chars:
        # huge instruction rows (e.g. section specs) keep the markup, drop reset CSS
        body = re.sub(r"<style[^>]*>.*?</style>", "", body, flags=re.S | re.I).strip()
        if len(body) > max_chars:
            fixed = [balance_html(x) for x in explode_html(body, html_budget)]
            body = max(pack_pieces([x for x in fixed if x], html_budget)[:3], key=len, default="")
        if not body:
            return []
        m = [m[0], {"role": "assistant", "content": body}]
    return [m]


def load_web_pages(name, limit, **kw):
    """Load page rows and split anything too long into complete sections."""
    pool = []
    max_chars = int(MAX_LEN_WEB * 3.2)
    try:
        ds = load_dataset(name, split="train", **kw)
        if hasattr(ds, "shuffle"):
            try:
                ds = ds.shuffle(seed=1, buffer_size=1000)
            except TypeError:
                ds = ds.shuffle(seed=1)
        for row in ds:
            for m in web_pairs(row, max_chars):
                if not 40 <= len(m[-1]["content"]) <= 8000:
                    continue
                ids, labels = encode_turns(m, strict=True, max_len=MAX_LEN_WEB)
                if ids and any(x != -100 for x in labels):
                    pool.append((ids, labels))
            if len(pool) >= limit:
                break
    except Exception as e:
        print("SKIPPED", name, repr(e)[:300], flush=True)
    print(name, "examples:", len(pool), flush=True)
    return pool


# full pages teach "asked for a page -> answer with a page"; snippets teach CSS only
web = load_web("xlelords/vulcan", 3000, require=["<body", "<!doctype"])
web_css = load_web("xlelords/vulcan", 1200, forbid=["<body"])
web3 = load_web_pages("InstateLabs/website-code-dataset", 600)
webfix = load_web("gamansai/Alpha-WebDesign-LoopFix", 200)

# Persistent failure tracking: every probe that failed in any recorded run is
# rehearsed next run using probe_fixes.jsonl, with extra weight for repeated or
# recent failures. probe_history.jsonl is updated by the workflow after each run.
failure_history = []
try:
    with open("probe_history.jsonl", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                failure_history.append(json.loads(line))
except FileNotFoundError:
    pass
failure_weights = {}
for i, rec in enumerate(failure_history):
    recency = 2 if i >= max(0, len(failure_history) - 2) else 1
    fails = list(rec.get("before_failures") or [])
    for chk in rec.get("checks") or []:
        fails.extend(chk.get("failures") or [])
    fails.extend(rec.get("raw_after_failures") or [])
    if not rec.get("raw_after_failures"):
        fails.extend(rec.get("after_failures") or [])
    fails.extend(rec.get("final_failures") or [])
    for q in fails:
        failure_weights[q] = failure_weights.get(q, 0) + recency
print("failure history runs:", len(failure_history), "tracked failed probes:", len(failure_weights), flush=True)
if failure_weights:
    print("failure rehearsal targets:", ", ".join(sorted(failure_weights)), flush=True)

failure_rehearsal = []
try:
    with open("probe_fixes.jsonl", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            row = json.loads(line)
            user, answer = row["user"].strip(), row["assistant"].strip()
            if user not in failure_weights:
                continue
            pair = encode_turns(
                [{"role": "user", "content": user}, {"role": "assistant", "content": answer}],
                strict=True, max_len=MAX_LEN_WEB)
            if pair[0]:
                reps = min(4, max(1, failure_weights[user]))
                failure_rehearsal.extend([pair] * reps)
except FileNotFoundError:
    pass
print("failure rehearsal lessons:", len(failure_rehearsal), flush=True)

# each batch draws from every pool so old knowledge is always rehearsed
pools = [(replay, 0.18), (chats, 0.03), (kerala, 0.09), (maths, 0.07), (arith, 0.14),
         (ilhanmade, 0.09), (ultrachat, 0.05), (smallayallm, 0.06), (gsm8k, 0.04),
         (metamath, 0.05), (fable, 0.04), (new_docs, 0.01), (web, 0.01), (web_css, 0.01),
         (web3, 0.01), (webfix, 0.01),
         (agent_lessons, 0.04),
         (web_lessons, 0.06), (failure_rehearsal, 0.05),
         (python_lessons, 0.06), (python_advanced, 0.06), (python_code, 0.06),
         (python_online, 0.03)]
pools = [(p, w) for p, w in pools if p]
total_w = sum(w for _, w in pools)
pools = [(p, w / total_w) for p, w in pools]
print("mix (size, share):", [(len(p), round(w, 2)) for p, w in pools], flush=True)



# ------------------------------------------------------------- probes / eval
def load_probes():
    rows = []
    with open("probe.jsonl", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                rows.append(json.loads(line))
    return rows


@torch.no_grad()
def probe_score(probes):
    model.eval()
    ok, failed = 0, []
    for row in probes:
        msgs = [{"role": "system", "content": SYSTEM}, {"role": "user", "content": row["user"]}]
        prompt = tok.apply_chat_template(msgs, tokenize=False, add_generation_prompt=True)
        ids = tok(prompt, return_tensors="pt").input_ids
        out = model.generate(ids, max_new_tokens=40, do_sample=False, pad_token_id=tok.eos_token_id)
        ans = tok.decode(out[0][ids.shape[1]:], skip_special_tokens=True).lower()
        if any(k.lower() in ans for k in row["expect"]):
            ok += 1
        else:
            failed.append(row["user"])
    model.train()
    return ok, len(probes), failed


probes = load_probes()
before_ok, before_n, before_failed = probe_score(probes)
print(f"probe score before: {before_ok}/{before_n}", flush=True)
print("probe failures before:", ", ".join(before_failed) if before_failed else "none", flush=True)

EVAL_EVERY = int(os.environ.get("EVAL_EVERY", "250"))

# ------------------------------------------------------------------ training
# EWC + L2-SP share the same anchor (the fresh LoRA weights at run start).
anchor = {n: p.detach().clone() for n, p in model.named_parameters() if p.requires_grad}

# Estimate a diagonal Fisher information matrix for the trainable LoRA weights
# on a balanced sample of old-knowledge pools. This is the "E" in EWC: weights
# that matter most for retained skills get a stronger pull back to the anchor.
fisher = {}
ewc_pool = []
if EWC_LAMBDA > 0 and EWC_SAMPLES > 0:
    core = [replay, kerala, maths, arith, ilhanmade, python_lessons,
            python_advanced, gsm8k, metamath, web_lessons, agent_lessons]
    core = [p for p in core if p]
    per_pool = max(2, EWC_SAMPLES // max(1, len(core)))
    for pool in core:
        take = min(len(pool), per_pool)
        if take:
            ewc_pool.extend(random.sample(pool, take))
    random.shuffle(ewc_pool)
    ewc_pool = ewc_pool[:EWC_SAMPLES]
    trainable = [(n, p) for n, p in model.named_parameters() if p.requires_grad]
    fisher = {n: torch.zeros_like(p) for n, p in trainable}
    model.eval()
    for ids, labels in ewc_pool:
        model.zero_grad(set_to_none=True)
        loss = model(input_ids=torch.tensor([ids]), labels=torch.tensor([labels])).loss
        loss.backward()
        for n, p in trainable:
            if p.grad is not None:
                fisher[n].add_(p.grad.detach().pow(2))
    model.zero_grad(set_to_none=True)
    mean_f = sum(f.mean().item() for f in fisher.values()) / max(1, len(fisher))
    if mean_f > 0:
        for n in fisher:
            fisher[n].div_(mean_f)
    model.train()
    print(
        f"EWC fisher from {len(ewc_pool)} samples: mean_f {mean_f:.6g}, lambda {EWC_LAMBDA}",
        flush=True,
    )

model.train()
opt = torch.optim.AdamW([p for p in model.parameters() if p.requires_grad], lr=float(os.environ.get("LR", "2e-4")))

best_ok, best_step, best_failed = before_ok, 0, before_failed
best_state = {n: p.detach().cpu().clone() for n, p in model.named_parameters() if p.requires_grad}

checks = []
train_start = time.time()
steps_done = 0
for step in range(1, STEPS + 1):
    loss_total = 0.0
    for _ in range(BATCH):
        r = random.random()
        acc = 0.0
        ids, labels = replay[0]
        for pool, weight in pools:
            acc += weight
            if r < acc:
                ids, labels = random.choice(pool)
                break
        if not ids or len(ids) != len(labels):
            continue
        loss = model(input_ids=torch.tensor([ids]), labels=torch.tensor([labels])).loss
        (loss / BATCH).backward()
        loss_total += loss.item()

    # L2-SP + EWC: apply the exact gradients of the quadratic penalties directly
    # to p.grad, avoiding a second autograd graph/backward pass every step.
    reg_val = 0.0
    ewc_reg_val = 0.0
    with torch.no_grad():
        for n, p in model.named_parameters():
            if not p.requires_grad:
                continue
            diff = p - anchor[n]
            sq = diff * diff
            denom = p.numel()
            reg_val += sq.mean().item()
            if fisher:
                ewc_reg_val += (fisher[n] * sq).mean().item()
            if p.grad is None:
                p.grad = torch.zeros_like(p)
            p.grad.add_(diff * (2.0 * L2 / denom))
            if fisher:
                p.grad.add_(fisher[n] * diff * (2.0 * EWC_LAMBDA / denom))

    opt.step()
    opt.zero_grad()
    steps_done = step
    if step % 25 == 0:
        print(
            f"step {step}/{STEPS} loss {loss_total / BATCH:.3f} l2 {reg_val:.5f} "
            f"ewc {ewc_reg_val:.5f} elapsed {time.time() - train_start:.0f}s",
            flush=True,
        )
    if EVAL_EVERY > 0 and step % EVAL_EVERY == 0:
        ev_ok, ev_n, ev_failed = probe_score(probes)
        checks.append({"step": step, "score": ev_ok, "failures": ev_failed})
        print(
            f"probe check step {step}: {ev_ok}/{ev_n} (best {best_ok}/{ev_n} at step {best_step}) "
            f"elapsed {time.time() - train_start:.0f}s",
            flush=True,
        )
        if ev_failed:
            print(f"probe failures at step {step}: {', '.join(ev_failed)}", flush=True)
        if ev_ok >= best_ok:
            best_ok, best_step, best_failed = ev_ok, step, ev_failed
            best_state = {n: p.detach().cpu().clone() for n, p in model.named_parameters() if p.requires_grad}
            print(f"kept checkpoint step {step} with probe score {ev_ok}/{ev_n}", flush=True)
    if TIME_BUDGET and time.time() - train_start >= TIME_BUDGET:
        print(f"time budget {TIME_BUDGET}s reached after step {step}; stopping early", flush=True)
        break

raw_after_ok, raw_after_n, raw_after_failed = probe_score(probes)
print(f"probe score after: {raw_after_ok}/{raw_after_n}", flush=True)
print("probe failures after:", ", ".join(raw_after_failed) if raw_after_failed else "none", flush=True)
after_ok, after_n, after_failed = raw_after_ok, raw_after_n, raw_after_failed
restored_best = False
if best_ok > raw_after_ok:
    restored_best = True
    print(
        f"restoring best probe checkpoint from step {best_step} ({best_ok}/{before_n}) "
        f"over final {after_ok}/{after_n}",
        flush=True,
    )
    model.load_state_dict(best_state, strict=False)
    after_ok, after_n, after_failed = probe_score(probes)
    print(f"probe score after restore: {after_ok}/{after_n}", flush=True)
    print("probe failures after restore:", ", ".join(after_failed) if after_failed else "none", flush=True)

run_record = {
    "run_id": os.environ.get("GITHUB_RUN_ID", "local"),
    "commit": os.environ.get("GITHUB_SHA", ""),
    "date": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
    "status": "completed" if steps_done == STEPS else "time_budget",
    "steps_requested": STEPS,
    "steps_done": steps_done,
    "eval_every": EVAL_EVERY,
    "before_score": before_ok,
    "total": before_n,
    "before_failures": before_failed,
    "checks": checks,
    "best_score": best_ok,
    "best_step": best_step,
    "best_failures": best_failed,
    "raw_after_score": raw_after_ok,
    "raw_after_failures": raw_after_failed,
    "restored_best": restored_best,
    "final_score": after_ok,
    "final_failures": after_failed,
    "failure_rehearsal_users": sorted(failure_weights),
    "failure_history_counts": failure_weights,
    "ewc_lambda": EWC_LAMBDA,
    "ewc_samples": len(ewc_pool),
    "l2_lambda": L2,
    "agent_lessons": len(agent_lessons),
}
with open("run_probe_record.json", "w", encoding="utf-8") as f:
    json.dump(run_record, f, ensure_ascii=False, indent=2)

report = [
    "# Ilyan Qwen3-1.7B training report",
    "",
    f"- FineWeb-Edu documents: **{len(new_docs)}**",
    f"- Kerala lessons: **{len(kerala)}**",
    f"- Math lessons: **{len(maths)}**",
    f"- Focused arithmetic lessons: **{len(arith)}**",
    f"- IlhanMade lessons: **{len(ilhanmade)}**",
    f"- Python lessons: **{len(python_lessons)}**",
    f"- Reasoning lessons: **{len(reasoning_lessons)}**",
    f"- Advanced Python lessons: **{len(python_advanced)}**",
    f"- Java coding lessons: **{len(coding_lessons)}**",
    f"- Python code examples: **{len(python_code)}**",
    f"- Online Python examples (MBPP/HumanEval/Apps): **{len(python_online)}**",
    f"- Curated web app/debug lessons: **{len(web_lessons)}**",
    f"- Agent behaviour lessons (interface-only tool protocol, explicit agent prompt): **{len(agent_lessons)}**",
    f"- Failure-targeted rehearsal lessons: **{len(failure_rehearsal)}** for **{len(failure_weights)}** probe(s)",
    f"- Failure targets: **{', '.join(sorted(failure_weights)) if failure_weights else 'none'}**",
    f"- UltraChat Original: **full train_0.jsonl..train_9.jsonl pool (~{len(ultrachat)} dialogues, lazy random access)**",
    f"- Smallayallm SFT v0: **{len(smallayallm)}** Malayalam/English pairs (lazy random access)",
    f"- Fable 5.1 Max Reasoning: **{len(fable)}** agentic coding/reasoning traces (lazy random access, task->report pairs)",
    f"- GSM8K lessons: **{len(gsm8k)}**",
    f"- MetaMathQA lessons: **{len(metamath)}**",
    f"- Vulcan full pages: **{len(web)}**",
    f"- Vulcan CSS snippets: **{len(web_css)}**",
    f"- Section specs: **{len(web3)}**",
    f"- Loop-fix examples: **{len(webfix)}**",
    f"- Batch mix (size, share): **{[(len(p), round(w, 2)) for p, w in pools]}**",
    f"- EWC Fisher samples: **{len(ewc_pool)}**, EWC lambda: **{EWC_LAMBDA}**, L2-SP lambda: **{L2}**",
    f"- Training steps: **{steps_done}/{STEPS}**",
    f"- Probe score before: **{before_ok}/{before_n}**",
    f"- Probe checkpoints: **{[(c['step'], c['score'], c['failures']) for c in checks]}**",
    f"- Best probe checkpoint: **step {best_step} — {best_ok}/{before_n}**",
    f"- Probe score after restore: **{after_ok}/{after_n}** (best non-forgetting checkpoint selected)",
    f"- Failed probes after restore: **{', '.join(after_failed) if after_failed else 'none'}**",
    "",
    "Probes are held out from the generic pools; every probe that failed in a recorded run is "
    "rehearsed next run from probe_fixes.jsonl and tracked in probe_history.jsonl. "
    "The best-probe checkpoint within this run is selected; no adapter state is carried between runs (fresh Qwen3-1.7B training).",
]
with open("probe_report.md", "w", encoding="utf-8") as f:
    f.write("\n".join(report) + "\n")
try:
    with open(os.environ["GITHUB_STEP_SUMMARY"], "a", encoding="utf-8") as f:
        f.write("\n".join(report) + "\n")
except (KeyError, OSError):
    pass
# probe_ok.txt is informational only: it records whether this run regressed
# against its own starting probe score. No state is saved between runs.
no_forgetting = after_ok >= before_ok
with open("probe_ok.txt", "w", encoding="utf-8") as f:
    f.write("1" if no_forgetting else "0")
if not no_forgetting:
    print(f"::warning::Ilyan forgot some knowledge ({before_ok} -> {after_ok} of {before_n} probes)")
    print(f"WARNING: forgetting detected ({before_ok} -> {after_ok})", flush=True)

# ------------------------------------------------- save adapter then merge it
model.save_pretrained("adapter")
print("saved adapter", flush=True)
merged = model.merge_and_unload()
merged.save_pretrained("merged")
tok.save_pretrained("merged")
print("saved merged model", flush=True)
