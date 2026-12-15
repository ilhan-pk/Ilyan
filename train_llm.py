"""Train Ilyan with continual learning.

Each run:
  1. optionally restores the previous LoRA adapter (continual state)
  2. mixes new FineWeb-Edu text with replayed Ilyan lessons + instruction data
  3. optimises with an L2 anchor so the model does not drift from what it knew
  4. scores a fixed probe set before/after and prints a forgetting report

Usage:  PREV_ADAPTER=/path/to/adapter python train_llm.py
Output: adapter/  merged/  probe_report.md
"""
import json
import os
import random

import torch
from datasets import load_dataset
from peft import LoraConfig, PeftModel, get_peft_model
from transformers import AutoModelForCausalLM, AutoTokenizer

BASE = os.environ.get("BASE_MODEL", "HuggingFaceTB/SmolLM2-360M-Instruct")
SYSTEM = (
    "You are Ilyan, a small helpful AI assistant created by Ilhan. "
    "Be friendly, honest and clear. If you are not sure about something, say so."
)
MAX_LEN = 512
MAX_LEN_WEB = int(os.environ.get("MAX_LEN_WEB", "1024"))  # web pages are longer
STEPS = int(os.environ.get("STEPS", "500"))
BATCH = 4
L2 = float(os.environ.get("L2_ANCHOR", "0.02"))          # keeps new weights near the old ones
NEW_DOCS = int(os.environ.get("NEW_DOCS", "6000"))

random.seed(1)
torch.manual_seed(1)

tok = AutoTokenizer.from_pretrained(BASE)
if tok.pad_token is None:
    tok.pad_token = tok.eos_token

# The SmolLM2 template injects "You are a helpful AI assistant named SmolLM,
# trained by Hugging Face" when no system message is present. Bake Ilyan in.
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
lora = LoraConfig(
    r=16,
    lora_alpha=32,
    lora_dropout=0.05,
    task_type="CAUSAL_LM",
    target_modules=["q_proj", "k_proj", "v_proj", "o_proj", "gate_proj", "up_proj", "down_proj"],
)

prev = os.environ.get("PREV_ADAPTER", "")
model = None
if prev and os.path.isdir(prev) and os.path.exists(os.path.join(prev, "adapter_config.json")):
    try:
        model = PeftModel.from_pretrained(base, prev, is_trainable=True)
        print("restored continual adapter from", prev, flush=True)
    except Exception as e:                       # shape/config mismatch -> start clean, never crash
        print("could not restore adapter, starting fresh:", repr(e)[:200], flush=True)
if model is None:
    model = get_peft_model(base, lora)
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
        if len(text) < 300 or row.get("score", 5) < 3.0:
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


def load_web(name, limit, max_len=None, **kw):
    pool = []
    try:
        ds = load_dataset(name, split="train", **kw).shuffle(seed=1)
        for row in ds:
            m = msgs_from_row(row)
            if not m or not 20 <= len(m[-1]["content"]) <= 6000:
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


web = load_web("xlelords/vulcan", 4000)
web2 = load_web("InstateLabs/website-code-dataset", 600)
web3 = load_web("Reubencf/webui-react-htmlcssjs-8740", 2000)
webfix = load_web("gamansai/Alpha-WebDesign-LoopFix", 200)
sites = load_web("CodeByBB/1000s-websites", 6000, token=os.environ.get("HF_TOKEN") or None)

# each batch draws from every pool so old knowledge is always rehearsed
pools = [(replay, 0.28), (chats, 0.26), (new_docs, 0.18),
         (web, 0.12), (web2, 0.05), (web3, 0.06), (webfix, 0.03), (sites, 0.03)]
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
before_ok, before_n, _ = probe_score(probes)
print(f"probe score before: {before_ok}/{before_n}", flush=True)

# ------------------------------------------------------------------ training
anchor = {n: p.detach().clone() for n, p in model.named_parameters() if p.requires_grad}
model.train()
opt = torch.optim.AdamW([p for p in model.parameters() if p.requires_grad], lr=4e-4)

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

    # L2-SP: stay close to the weights we started this run with
    reg = sum(((p - anchor[n]) ** 2).mean() for n, p in model.named_parameters() if p.requires_grad)
    (L2 * reg).backward()

    opt.step()
    opt.zero_grad()
    if step % 25 == 0:
        print(f"step {step}/{STEPS} loss {loss_total / BATCH:.3f} l2 {reg.item():.5f}", flush=True)

after_ok, after_n, after_failed = probe_score(probes)
print(f"probe score after: {after_ok}/{after_n}", flush=True)

report = [
    "# Ilyan continual-learning report",
    "",
    f"- FineWeb-Edu documents: **{len(new_docs)}**",
    f"- Vulcan front-end examples: **{len(web)}**",
    f"- Website-code examples: **{len(web2)}**",
    f"- Real web pages (html/css/js): **{len(web3)}**",
    f"- Loop-fix examples: **{len(webfix)}**",
    f"- 1000s-websites examples: **{len(sites)}**",
    f"- Batch mix (size, share): **{[(len(p), round(w, 2)) for p, w in pools]}**",
    f"- Training steps: **{STEPS}**",
    f"- Probe score before: **{before_ok}/{before_n}**",
    f"- Probe score after: **{after_ok}/{after_n}**",
    f"- Failed probes after: **{', '.join(after_failed) if after_failed else 'none'}**",
    "",
    "Probes are held out and never trained on. A lower score after training means forgetting "
    "happened; the workflow prints a warning in that case.",
]
with open("probe_report.md", "w", encoding="utf-8") as f:
    f.write("\n".join(report) + "\n")
try:
    with open(os.environ["GITHUB_STEP_SUMMARY"], "a", encoding="utf-8") as f:
        f.write("\n".join(report) + "\n")
except (KeyError, OSError):
    pass
with open("probe_ok.txt", "w", encoding="utf-8") as f:
    f.write("1" if after_ok >= before_ok else "0")
if after_ok < before_ok:
    print(f"::warning::Ilyan forgot some knowledge ({before_ok} -> {after_ok} of {before_n} probes)")
    print(f"WARNING: forgetting detected ({before_ok} -> {after_ok})", flush=True)

# ------------------------------------------------- save adapter then merge it
model.save_pretrained("adapter")
print("saved adapter", flush=True)
merged = model.merge_and_unload()
merged.save_pretrained("merged")
tok.save_pretrained("merged")
print("saved merged model", flush=True)
