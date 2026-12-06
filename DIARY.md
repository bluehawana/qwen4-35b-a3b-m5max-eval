# Diary

## 2026-12-05

**Done**
- Qwen3.8-27B `Q4_K_M` agent run finished overnight: 23/24 passed, 80.9 minutes. The one failure
  (`json-path-bugfix-extend`, run 2) reached the 16,384-token cap on a single response.
- Downloaded `unsloth/Qwen4-35B-A3B-MLX-4bit` (34.9 GB, SHA-256 verified) and ran the MLX speed
  benchmark on Qwen4 and on `mlx-community/Qwen3.8-27B-4bit`. Qwen4: 74.5 / 68.0 / 64.8 / 60.4 tok/s
  at 512 / 4k / 32k / 131k prompt tokens, which matches Unsloth's published 75 and 69.
- Published the results: this repo, the Hugging Face dataset of the same name, and a LinkedIn post.
- Added `scripts/make_report.py`, four charts, `charts/qwen4-m5max-charts.pdf` and `report.html`.
- Pelican test: asked Qwen4 (`UD-Q4_K_XL`, llama.cpp, thinking on) for a canvas animation of a pelican
  riding a bicycle. Four requests, all code written by the model: first version in 67.9 s (5,802 output
  tokens, 86.7 tok/s), then three fixes of 59 to 82 s each at 79 to 87 tok/s. Files are in `pelican/`,
  prompts in `scripts/pelican*.py`.

**Went wrong**
- The first overnight MLX download never started. The shell loop read into a variable named
  `path`, which in zsh is tied to `PATH`, so `curl` could not be found. Renamed the variable and
  restarted; about one hour lost. The download then averaged about 1.5 MB/s through the proxy.
- GitHub Pages was switched on to host `report.html` and switched off again: the account's custom
  domain does not serve project pages. The README links through htmlpreview.github.io instead.
- The first LinkedIn post was text only. It was replaced by one with the charts PDF attached.
- Pelican: the first version had no saddle. Asked to add one, Qwen4 drew it but painted the pelican's
  body over it, so it could not be seen; a second request fixed that. Both legs were also painted in
  front of the bicycle until a fourth request moved the far leg behind it.

**Still open**
- Agent tasks and MTP on the MLX path are not measured.
- The 12-task suite is too easy to rank Qwen4 against Qwen3.8 on quality (48/48 against 45/48).
- Strata is untested: its main branch cannot run Qwen4-35B-A3B yet.
- Pelican: only still frames were checked (headless Chrome), not the motion. The wing is still a
  straight grey bar to the handlebar.

## 2026-12-04

**Done**
- Qwen4-35B-A3B was released. Built llama.cpp `master` at `c59af87` with the Qwen4 PR (#33626).
- Downloaded Unsloth's `UD-Q4_K_XL` GGUF (36.2 GB, SHA-256 verified).
- Speed and memory runs for Qwen4 on llama.cpp: base, MTP, and `--lazy-mode off`.
- Made a Qwen3.8-27B `Q4_K_M` with `llama-quantize` and ran the same speed runs on it.
- Wrote the 12-task agent harness and ran it: Qwen4 24/24 (9.5 min), Qwen4 + MTP 24/24 (8.3 min),
  Qwen3.8-27B BF16 22/24 (155 min).

**Went wrong**
- `hf download` stalled at 7.4 GB and lost all progress on restart. Switched to a resumable
  `curl -C -` loop (`scripts/dl_curl.sh`).
- One test in `expr-evaluator` banned the string `compile(`, which wrongly failed solutions that
  used `re.compile`. Removed the ban.
