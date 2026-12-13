# Ilyan

A small language model trained by GitHub Actions. Ilyan is a LoRA fine-tune of
`HuggingFaceTB/SmolLM2-360M-Instruct` that learns its own identity and how to
talk from a small custom dataset plus public instruction data.

## How it works

- `data.jsonl` — Ilyan's own lessons (one JSON object per line: `user` + `assistant`)
- `train_llm.py` — builds the training mix, fine-tunes a LoRA, merges it into `merged/`
- `.github/workflows/ilyan.yml` — the **Ilyan** workflow: trains on a CPU runner, converts
  the model to GGUF (`ilyan.gguf`) and uploads it as the `ilyan-llm` artifact
- `chat.py` — talk to the downloaded model locally with `llama-cpp-python`

## Train

Push a change to `data.jsonl` (or edit `train_llm.py`), or run the workflow manually:

```sh
gh workflow run ilyan.yml
```

Training takes roughly an hour on a free GitHub runner.

## Use

```sh
gh run download -n ilyan-llm      # fetches ilyan.gguf
pip install llama-cpp-python
python chat.py
```

## Teach it

Add lines to `data.jsonl`:

```json
{"user": "question here", "assistant": "answer here"}
```

Commit and push — the workflow retrains Ilyan automatically.
