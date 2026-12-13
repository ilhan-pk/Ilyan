"""Train Ilyan: a small LoRA fine-tune, designed to run on a GitHub Actions CPU runner.

Usage:  python train_llm.py
Output: merged/  (Hugging Face format, ready for convert_hf_to_gguf.py)
"""
import json
import os
import random

import torch
from datasets import load_dataset
from peft import LoraConfig, get_peft_model
from transformers import AutoModelForCausalLM, AutoTokenizer

BASE = os.environ.get("BASE_MODEL", "HuggingFaceTB/SmolLM2-360M-Instruct")
SYSTEM = "You are Ilyan, a small helpful AI assistant created by Ilhan. Be friendly, honest and clear. If you are not sure about something, say so."
MAX_LEN = 512
STEPS = int(os.environ.get("STEPS", "700"))
BATCH = 4

random.seed(1)
torch.manual_seed(1)

tok = AutoTokenizer.from_pretrained(BASE)
if tok.pad_token is None:
    tok.pad_token = tok.eos_token

model = get_peft_model(
    AutoModelForCausalLM.from_pretrained(BASE),
    LoraConfig(
        r=16,
        lora_alpha=32,
        lora_dropout=0.05,
        task_type="CAUSAL_LM",
        target_modules=["q_proj", "k_proj", "v_proj", "o_proj", "gate_proj", "up_proj", "down_proj"],
    ),
)
model.print_trainable_parameters()


def encode(turns):
    """Tokenise a conversation and only learn the assistant replies."""
    msgs = [{"role": "system", "content": SYSTEM}] + turns
    ids, labels = [], []
    for i, m in enumerate(msgs):
        if m["role"] != "assistant":
            continue
        prompt = tok.apply_chat_template(msgs[:i], tokenize=False, add_generation_prompt=True)
        full = tok(tok.apply_chat_template(msgs[: i + 1], tokenize=False), add_special_tokens=False)
        n = len(tok(prompt, add_special_tokens=False).input_ids)
        ids, labels = full.input_ids, [-100] * (n - len(ids)) + full.input_ids[n:]
    return ids[:MAX_LEN], labels[:MAX_LEN]


def typo(text):
    """Light noise so the model copes with typos from real users."""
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


core = []  # Ilyan's own lessons
with open("data.jsonl", encoding="utf-8") as f:
    for line in f:
        line = line.strip()
        if not line:
            continue
        row = json.loads(line)
        user, answer = row["user"].strip(), row["assistant"].strip()
        core.append(encode([{"role": "user", "content": user}, {"role": "assistant", "content": answer}]))
        if 8 <= len(user) <= 200 and "\n" not in user:
            for _ in range(2):
                core.append(encode([{"role": "user", "content": typo(user)}, {"role": "assistant", "content": answer}]))
print("own lessons:", len(core), flush=True)

public = []
try:
    ds = load_dataset("HuggingFaceTB/smoltalk", split="train").shuffle(seed=1).select(range(4000))
    for row in ds:
        msgs = row["messages"]
        if msgs and msgs[0]["role"] == "system":
            msgs = msgs[1:]
        if len(msgs) < 2 or msgs[-1]["role"] != "assistant":
            continue
        if not 25 <= len(msgs[-1]["content"]) <= 1200:
            continue
        ids, labels = encode(msgs)
        if any(x != -100 for x in labels):
            public.append((ids, labels))
except Exception as e:
    print("SKIPPED smoltalk", repr(e)[:200], flush=True)

try:
    dolly = load_dataset("databricks/databricks-dolly-15k", split="train")
    dolly = dolly.filter(lambda r: not r["context"] and 25 <= len(r["response"]) <= 1000)
    for row in dolly.shuffle(seed=1).select(range(min(2000, len(dolly)))):
        ids, labels = encode(
            [{"role": "user", "content": row["instruction"]}, {"role": "assistant", "content": row["response"]}]
        )
        if any(x != -100 for x in labels):
            public.append((ids, labels))
except Exception as e:
    print("SKIPPED dolly", repr(e)[:200], flush=True)

if not public:
    raise SystemExit("no public data loaded, refusing to train on too little data")
print("public lessons:", len(public), flush=True)

model.train()
opt = torch.optim.AdamW([p for p in model.parameters() if p.requires_grad], lr=5e-4)
for step in range(1, STEPS + 1):
    loss = None
    for _ in range(BATCH):
        ids, labels = random.choice(core if random.random() < 0.3 else public)
        loss = model(input_ids=torch.tensor([ids]), labels=torch.tensor([labels])).loss
        (loss / BATCH).backward()
    opt.step()
    opt.zero_grad()
    if step % 25 == 0:
        print("step", step, "/", STEPS, "loss", round(loss.item(), 3), flush=True)

model = model.merge_and_unload()
model.save_pretrained("merged")
tok.save_pretrained("merged")
print("saved merged model", flush=True)
