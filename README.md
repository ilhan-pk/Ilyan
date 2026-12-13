# Ilyan

A small language model trained by GitHub Actions. Ilyan is a LoRA fine-tune of
`HuggingFaceTB/SmolLM2-360M-Instruct` that keeps learning new material from
[FineWeb-Edu](https://huggingface.co/datasets/HuggingFaceFW/fineweb-edu) without
losing what it already knows.

## How it works

- `data.jsonl` — Ilyan's own lessons (one JSON object per line: `user` + `assistant`)
- `probe.jsonl` — held-out checks used to measure forgetting; never trained on
- `train_llm.py` — continual-learning trainer (see below)
- `.github/workflows/ilyan.yml` — the **Ilyan** workflow: trains on a CPU runner,
  exports `ilyan.gguf` (Q8) + `ilyan-q4.gguf` (fast phone build) and a probe report
- `chat.py`, `ilyan.sh`, `ilyan-web.sh` — local chat clients

## Continual learning, without forgetting

Every run starts from the **previous adapter** (stored in the `ilyan-state` release)
and mixes four safeguards into training:

| safeguard | effect |
|---|---|
| frozen base model | the 360M base weights never change; general knowledge cannot be overwritten |
| replay (~50%) | old lessons and instruction chats are rehearsed in every batch |
| L2-SP anchor | new adapter weights are pulled toward the previous ones |
| probe gate | `probe.jsonl` is scored before *and* after; a drop is reported as a warning |

Nothing can *prove* zero forgetting, but the probe report makes any regression visible
instead of silent.

## Train

Push a change to `data.jsonl` (or `train_llm.py`), or run the workflow manually:

```sh
gh workflow run ilyan.yml
```

Roughly an hour on a free GitHub runner. Knobs: `STEPS`, `NEW_SHARE`
(share of FineWeb-Edu per batch), `NEW_DOCS`, `L2_ANCHOR`.

## Use

```sh
gh run download -n ilyan-llm      # fetches ilyan.gguf, ilyan-q4.gguf
bash ilyan.sh                     # terminal chat
bash ilyan-web.sh                 # browser chat on http://127.0.0.1:8080
```

## Build a dataset in the browser

Open `tools/dataset-builder.html` in Chrome (file:///sdcard/Documents/ilyan-llm/tools/dataset-builder.html).
It saves pairs in the browser, imports/exports `data.jsonl` and works offline.

## Code model (StarCoder2 / Qwen-Coder)

`train_code.py` + the **Ilyan Code** workflow fine-tune a code model and export
`code.gguf` / `code-q4.gguf`:

```sh
gh workflow run ilyan-code.yml -f base_model=bigcode/starcoder2-3b -f steps=20 -f accum=2
gh run download -n ilyan-code
```

CPU reality check: a 3B model needs ~12 GB RAM and several minutes per step on a
free runner, so keep `steps` low. `Qwen/Qwen2.5-Coder-0.5B-Instruct` trains much
faster and fits comfortably.

## Teach it

Add lines to `data.jsonl`:

```json
{"user": "question here", "assistant": "answer here"}
```

Commit and push — the workflow retrains Ilyan automatically.
