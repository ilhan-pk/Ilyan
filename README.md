# Ilyan

A small language model trained by GitHub Actions. Ilyan is a LoRA fine-tune of
`HuggingFaceTB/SmolLM2-360M-Instruct` that keeps learning new material from
[FineWeb-Edu](https://huggingface.co/datasets/HuggingFaceFW/fineweb-edu) without
losing what it already knows.

## How it works

- `data.jsonl` — Ilyan's own lessons (one JSON object per line: `user` + `assistant`)
- `manglish.jsonl` — Manglish (Malayalam-English) lessons, kept in their own training pool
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

The trainer also rewrites the tokenizer's chat template so the **Ilyan system prompt is
baked into the GGUF**. Without it, SmolLM2's template falls back to its default
"named SmolLM, trained by Hugging Face" message whenever a client such as
`llama-server` sends no system prompt.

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

### Test on Android with LM Playground

[LM Playground](https://play.google.com/store/apps/details?id=com.druk.lmplayground)
loads GGUF files directly, so no server is needed:

1. Open LM Playground → **Models** → **Load from file**.
2. Pick `/sdcard/Documents/ilyan-llm/ilyan-q4.gguf` (259 MB, fastest) or
   `ilyan.gguf` (369 MB, Q8, a little sharper).
3. Keep the template on **Auto** — the Ilyan system prompt is baked into the
   GGUF's chat template, so the model introduces itself as Ilyan even if the app
   sends no system message.
4. Set temperature ≈ 0.7 and repeat penalty ≈ 1.1; context 2048 is plenty.

If the app shows "Merged" as the model name on older builds, that is only the
metadata label — it is still Ilyan.

## Android app

The `android/` folder is a Jetpack Compose chat app that runs GGUF models on the
phone with llama.cpp. It is built by `.github/workflows/android.yml`.

**Install (no PC needed):** open
<https://github.com/ilhan-pk/Ilyan/releases/tag/ilyan-app> on the phone and
download `ilyan-chat.apk` (12 MB, arm64).

In the app: **Choose GGUF file** -> pick `ilyan-q4.gguf`. The file is copied into
app storage once so it memory-maps quickly, then the model stays loaded until you
unload it.

What it does:

| | |
|---|---|
| streaming | tokens appear as they are generated, with a live tokens/second readout |
| stop | the **Stop** button interrupts native generation, not just the UI |
| full screen | edge-to-edge layout with the status and navigation bars hidden |
| chat template | read from the GGUF (`llama_chat_apply_template`), with Ilyan's system prompt sent explicitly |
| end of turn | stops on `<|im_end|>` and other ChatML/end-of-turn markers, so replies never loop |
| settings | temperature, top-p, top-k, repeat penalty, max reply length, context size (1024/2048/4096), editable system prompt |
| history | a drawer of saved conversations with automatic titles, switching and delete; the old single history is migrated |
| design | Apple-inspired frosted-glass light theme (dark mode toggle), animated aurora, gradient bubbles, suggestion cards |
| actions | copy an answer, retry the last one, live typing dots and a floating glass composer |
| rendering | code fences shown in a monospace panel, text selectable |

Local build (needs Android SDK + NDK 26.1.10909125 and CMake 3.22.1):

```sh
git clone --depth 1 --branch b4000 https://github.com/ggml-org/llama.cpp android/llama.cpp
cd android && gradle :app:assembleDebug
```

The app only builds `arm64-v8a` (every modern phone) and needs no network
permission, so it works fully offline.

## Build a dataset in the browser

Open `tools/dataset-builder.html` in Chrome (file:///sdcard/Documents/ilyan-llm/tools/dataset-builder.html).
It saves pairs in the browser, imports/exports `data.jsonl` and works offline.

## Where the data comes from

| pool | share | source |
|---|---|---|
| Ilyan's own lessons | 29% | `data.jsonl` (replay) |
| instruction chats | 21% | smoltalk |
| Manglish lessons | 14% | `manglish.jsonl` (with typo variants) |
| web text | 14% | FineWeb-Edu |
| full front-end pages | 12% | [`xlelords/vulcan`](https://huggingface.co/datasets/xlelords/vulcan) — answers containing `<body` |
| CSS snippets | 5% | [`xlelords/vulcan`](https://huggingface.co/datasets/xlelords/vulcan) — the rest |
| section specs | 3% | [`InstateLabs/website-code-dataset`](https://huggingface.co/datasets/InstateLabs/website-code-dataset) |
| real web pages | 4% | [`Reubencf/webui-react-htmlcssjs-8740`](https://huggingface.co/datasets/Reubencf/webui-react-htmlcssjs-8740) |
| anti-loop examples | 2% | [`gamansai/Alpha-WebDesign-LoopFix`](https://huggingface.co/datasets/gamansai/Alpha-WebDesign-LoopFix) |
| website designs | 2% | [`CodeByBB/1000s-websites`](https://huggingface.co/datasets/CodeByBB/1000s-websites) — gated, needs `HF_TOKEN` |

Long pages (those two datasets average ~90,000 characters per page) are not
copied whole. Every page is cut into **complete top-level sections** with any
unclosed tags repaired, and its stylesheet into **whole CSS rule groups**, so
each training target is a finished piece that fits the 1024-token budget and
cannot end mid-rule or mid-element.

`CodeByBB/1000s-websites` is gated. To use it: request access on Hugging Face,
create a **read** token, then `gh secret set HF_TOKEN`. Until then the run logs
`SKIPPED CodeByBB/1000s-websites` and trains on the other pools.

## Teach it

Add lines to `data.jsonl`:

```json
{"user": "question here", "assistant": "answer here"}
```

Commit and push — the workflow retrains Ilyan automatically.

For Manglish replies, add lines to `manglish.jsonl` in the same format. It is
its own pool in `train_llm.py`, so every batch rehearses it, and pushing a
change to it triggers the workflow.
