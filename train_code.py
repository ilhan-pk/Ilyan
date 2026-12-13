"""Fine-tune a code model (StarCoder2 / Qwen-Coder / any causal LM) with LoRA.

Env knobs:
  BASE_MODEL  bigcode/starcoder2-3b
  STEPS       120        optimizer steps
  ACCUM       4          gradient accumulation (micro-batches per step)
  MAX_LEN     384        tokens per sample
  LR          2e-4
  OUT_DIR     merged_code

Format:  ### Instruction:\\n...\\n### Response:\\n...
"""
import json
import os
import random

import torch
from datasets import load_dataset
from peft import LoraConfig, get_peft_model
from transformers import AutoModelForCausalLM, AutoTokenizer

BASE = os.environ.get("BASE_MODEL", "bigcode/starcoder2-3b")
STEPS = int(os.environ.get("STEPS", "120"))
ACCUM = int(os.environ.get("ACCUM", "4"))
MAX_LEN = int(os.environ.get("MAX_LEN", "384"))
LR = float(os.environ.get("LR", "2e-4"))
OUT_DIR = os.environ.get("OUT_DIR", "merged_code")
DATA = os.environ.get("DATA", "bigcode/self-oss-instruct-sc2-exec-filter-50k")

torch.set_num_threads(max(1, os.cpu_count() or 4))
torch.manual_seed(1)
random.seed(1)

print(f"base model: {BASE}", flush=True)
tok = AutoTokenizer.from_pretrained(BASE)
if tok.pad_token is None:
    tok.pad_token = tok.eos_token

model = AutoModelForCausalLM.from_pretrained(BASE, low_cpu_mem_usage=True)
model.gradient_checkpointing_enable()
model.enable_input_require_grads()          # checkpointing needs inputs to require grad

names = {n.split(".")[-1] for n, _ in model.named_modules()}
targets = [m for m in ("q_proj", "k_proj", "v_proj", "o_proj", "gate_proj", "up_proj",
                       "down_proj", "c_fc", "c_proj") if m in names]
print("LoRA target modules:", targets, flush=True)

model = get_peft_model(
    model,
    LoraConfig(r=8, lora_alpha=16, lora_dropout=0.05, task_type="CAUSAL_LM", target_modules=targets),
)
model.print_trainable_parameters()


def make_example(question, answer):
    prompt = f"### Instruction:\n{question.strip()}\n### Response:\n"
    reply = answer.strip() + "\n"
    p = tok(prompt, add_special_tokens=False).input_ids
    a = tok(reply, add_special_tokens=False).input_ids + [tok.eos_token_id]
    ids = p + a
    labels = [-100] * len(p) + a
    ids, labels = ids[:MAX_LEN], labels[:MAX_LEN]
    if all(x == -100 for x in labels):
        return None
    return ids, labels


examples = []
try:
    ds = load_dataset(DATA, split="train").shuffle(seed=1)
    for row in ds:
        q = row.get("instruction") or row.get("question") or row.get("prompt")
        a = row.get("response") or row.get("answer") or row.get("output")
        if not q or not a or not 10 <= len(a) <= 1500:
            continue
        ex = make_example(q, a)
        if ex:
            examples.append(ex)
        if len(examples) >= 8000:
            break
except Exception as e:
    print("SKIPPED dataset", repr(e)[:200], flush=True)

if not examples:
    raise SystemExit("no training examples loaded")

print("examples:", len(examples), flush=True)

model.train()
opt = torch.optim.AdamW([p for p in model.parameters() if p.requires_grad], lr=LR)
running = 0.0
for step in range(1, STEPS + 1):
    opt.zero_grad()
    loss_val = 0.0
    for _ in range(ACCUM):
        ids, labels = random.choice(examples)
        loss = model(input_ids=torch.tensor([ids]), labels=torch.tensor([labels])).loss
        (loss / ACCUM).backward()
        loss_val += loss.item() / ACCUM
    torch.nn.utils.clip_grad_norm_([p for p in model.parameters() if p.requires_grad], 1.0)
    opt.step()
    running = loss_val if step == 1 else 0.95 * running + 0.05 * loss_val
    if step % 5 == 0 or step == STEPS:
        print(f"step {step}/{STEPS} loss {loss_val:.3f} avg {running:.3f}", flush=True)

model.save_pretrained("adapter_code")
merged = model.merge_and_unload()
merged.save_pretrained(OUT_DIR)
tok.save_pretrained(OUT_DIR)
print("saved", OUT_DIR, flush=True)
