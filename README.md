# Qwen4-35B-A3B on a MacBook Pro M5 Max (128 GB): day-one numbers, against Qwen3.8-27B

Qwen4-35B-A3B was released on 2026-12-04. These are measurements from the day of release (llama.cpp)
and the morning after (MLX), on one laptop:
Unsloth's `UD-Q4_K_XL` GGUF on llama.cpp and Unsloth's MLX 4-bit quant on mlx-lm, compared with
Qwen3.8-27B on the same machine, same builds, same prompts and same coding-agent tasks.

Every number here is a real run on this machine. Nothing is estimated.

![Qwen4 advantage over Qwen3.8-27B per measure](charts/qwen4-vs-qwen38.png)

A one-page visual summary is in [`report.html`](report.html), and the charts alone in
[`charts/qwen4-m5max-charts.pdf`](charts/qwen4-m5max-charts.pdf)
([view it rendered](https://htmlpreview.github.io/?https://github.com/bluehawana/qwen4-35b-a3b-m5max-eval/blob/main/report.html)).

## Short version

- **Qwen4-35B-A3B decodes at 88 tok/s** at a 512-token prompt and 79 tok/s at 32k. Qwen3.8-27B at
  4-bit does 28 and 21 tok/s. That is 3.1x to 3.7x faster.
- **With the built-in MTP head (speculative decoding) it reaches 97 tok/s**, and still 78 tok/s
  with a 131k-token prompt in context.
- **On MLX (4-bit) it decodes at 74 tok/s** at 512 tokens and 68 at 4k, which matches Unsloth's
  published 75 and 69 for this machine. MLX decodes slower than llama.cpp here but reads prompts
  about twice as fast (2,700 to 3,800 tok/s).
- **Prefill on llama.cpp is 1,300 to 1,800 tok/s**, so a 131k-token prompt is read in about 100 seconds.
- **12 coding-agent tasks, twice each: 24/24 passed**, in 9.5 minutes total. With MTP: 24/24 in
  8.3 minutes. Qwen3.8-27B at 4-bit passed 23/24 in 81 minutes; unquantized it passed 22/24 in
  155 minutes.
- It loads in 2 to 4 seconds and holds about 29 to 35 GB resident, depending on context.

## Machine and software

| | |
|---|---|
| Machine | MacBook Pro, Apple M5 Max (18 CPU cores, 40 GPU cores), 128 GB unified memory, 8 TB SSD |
| OS | macOS 27.2.1, on AC power |
| Engine | llama.cpp `master` at `c59af87` (build 174), Metal, built from source. Includes the Qwen4 PR (#33626) |
| Qwen4 | `unsloth/Qwen4-35B-A3B-GGUF`, `UD-Q4_K_XL` (2 files, 36.2 GB, SHA-256 verified) |
| MLX | mlx 0.32.5, mlx-lm `main` at `3c5fda5` (0.32.3.dev26) with Unsloth's `mlx_qwen4_moe.py` patch |
| Qwen4 (MLX) | `unsloth/Qwen4-35B-A3B-MLX-4bit` (34.9 GB, SHA-256 verified) |
| Qwen3.8 (MLX) | `mlx-community/Qwen3.8-27B-4bit` |
| Qwen3.8 | `unsloth/Qwen3.8-27B-GGUF` BF16 (54.7 GB), and a `Q4_K_M` (16.8 GB) made from it with `llama-quantize` |

Qwen4 was run with the flags from Unsloth's guide:
`--load-mode mmap --lazy-mode on -ot per_layer_token_embd=CPU`, one slot.

## Speed

Prompts are llama.cpp source code cut to a fixed token count, followed by a request to explain
it. 256 tokens are generated, thinking off, Unsloth's non-thinking sampling settings. Numbers are
llama-server's own timings, median of 3 runs. The 131k row is a single run.

![Decode speed on llama.cpp](charts/decode-llamacpp.png)

### Decode, tokens per second

| Prompt tokens | Qwen4 `UD-Q4_K_XL` | Qwen4 + MTP | Qwen3.8-27B `Q4_K_M` | Qwen3.8-27B + MTP |
|---:|---:|---:|---:|---:|
| 512 | 87.9 | 96.9 | 28.5 | 35.1 |
| 4,096 | 85.2 | 96.4 | 26.9 | 35.5 |
| 32,768 | 78.8 | 91.7 | 21.2 | 27.4 |
| 131,072 | 62.1 | 77.7 | not run | not run |

### Prefill (prompt reading), tokens per second

| Prompt tokens | Qwen4 `UD-Q4_K_XL` | Qwen4 + MTP | Qwen3.8-27B `Q4_K_M` | Qwen3.8-27B + MTP |
|---:|---:|---:|---:|---:|
| 512 | 1,557 | 1,118 | 429 | 394 |
| 4,096 | 1,842 | 1,281 | 595 | 499 |
| 32,768 | 1,603 | 1,296 | 478 | 434 |
| 131,072 | 1,325 | 1,180 | not run | not run |

### What the speed runs show

- **MTP gives 1.10x to 1.25x on decode** for Qwen4 here (60 to 66% of drafted tokens accepted,
  `--spec-type draft-mtp --spec-draft-n-max 2`). Unsloth's guide quotes about 1.3x. The gain grows
  with context: 1.10x at 512 tokens, 1.25x at 131k.
- **MTP costs prefill speed**: 11 to 30% slower prompt reading with it on.
- **Keeping the n-gram table in RAM is slower on this machine.** With `--lazy-mode off` decode
  dropped to 72 to 82 tok/s and resident memory rose to 37 GB. Unsloth's default (read rows from
  the SSD on demand) is the better setting even with 128 GB.
- **Long context is cheap.** Going from 512 to 131k prompt tokens costs 29% of decode speed
  (20% with MTP).

## MLX

Same prompts and sizes, run with mlx-lm (`stream_generate`, thinking off, temp 0.7, top-p 0.8,
top-k 20). Numbers are mlx-lm's own counters, median of 3 runs; the 131k row is a single run.
No MTP on this path.

![Qwen4 on llama.cpp, llama.cpp with MTP, and MLX](charts/qwen4-engines.png)

| Prompt tokens | Qwen4 MLX 4-bit decode | Qwen4 prefill | Qwen4 peak memory | Qwen3.8-27B MLX 4-bit decode | Qwen3.8 prefill | Qwen3.8 peak memory |
|---:|---:|---:|---:|---:|---:|---:|
| 512 | 74.5 | 2,656 | 35.0 GB | 31.8 | 655 | 16.4 GB |
| 4,096 | 68.0 | 3,810 | 36.2 GB | 29.8 | 651 | 18.3 GB |
| 32,768 | 64.8 | 3,441 | 37.3 GB | 24.8 | 651 | 20.1 GB |
| 131,072 | 60.4 | 2,892 | 40.3 GB | not run | not run | not run |

- **Unsloth's MLX numbers for this machine reproduce**: 74.5 tok/s against their 75 at a
  512-token prompt, 68.0 against their 69 at 4,096.
- **For Qwen4, llama.cpp decodes faster than MLX** (87.9 against 74.5 tok/s at 512 tokens, and
  96.9 with MTP), while **MLX reads prompts 1.7x to 2.2x faster**. At 131k tokens the two decode
  at nearly the same speed (62.1 and 60.4).
- **For Qwen3.8-27B it is the other way round on decode**: MLX 31.8 against llama.cpp 28.5 tok/s.
- **MLX holds the whole model in memory**: 34.0 GB active after load, 35 to 40 GB peak. This is
  Metal memory, not reclaimable file cache, unlike the llama.cpp numbers below. Load time was
  about 2 s with the files in the OS cache.
- On MLX, Qwen4 is 2.3x to 2.6x faster than Qwen3.8-27B at decode.

## Memory, disk, load time

| | Qwen4 `UD-Q4_K_XL` | Qwen3.8-27B `Q4_K_M` |
|---|---:|---:|
| On disk | 36.2 GB | 16.8 GB |
| Load time (files in the OS cache) | 2 to 4 s | 1.5 s |
| Resident memory, 512 to 32k prompt | 28.7 to 30.6 GB | 19.8 GB |
| Resident memory, 131k prompt | 34.2 GB | not run |
| Resident memory after the agent runs (65k context window) | 39 to 41 GB | 29 GB |

Resident memory is the process RSS. The model file is memory-mapped, so most of it is file cache
that macOS can take back; the non-reclaimable part (`phys_footprint`) was 4 to 5 GB in the speed
runs and 11 to 12 GB after the agent runs (12 GB for Qwen3.8-27B `Q4_K_M`). RSS figures are
`ps` kilobytes (1,024 bytes each) divided by 10^6, so multiply by 1.024 for decimal GB.

## Coding-agent tasks

12 small Python tasks (bug fixes and implementations), each run twice. The model gets four tools
(`list_files`, `read_file`, `write_file`, `run_tests`) and a project folder, thinking on, Unsloth's
thinking sampling settings, 65k context, 15 minutes per run. A run passes if the original tests
pass at the end. Tests run in a sandbox with no network.

![Agent tasks: total time and passes](charts/agent-tasks.png)

| Model | Passed | Hit the time limit | Tool calls per run | Median time per run | Total time | Decode tok/s |
|---|---:|---:|---:|---:|---:|---:|
| Qwen4 `UD-Q4_K_XL` | 24/24 | 0 | 5.4 | 19 s | 9.5 min | 79.3 |
| Qwen4 `UD-Q4_K_XL` + MTP | 24/24 | 0 | 5.4 | 15 s | 8.3 min | 102.5 |
| Qwen3.8-27B `Q4_K_M` | 23/24 | 0 | 5.5 | 135 s | 80.9 min | 21.7 |
| Qwen3.8-27B BF16 | 22/24 | 3 | 5.4 | 303 s | 155 min | 10.0 |

### How to read this

- **This task set does not rank quality between the two models.** Qwen4 passed all 48 runs and
  Qwen3.8-27B passed 45 of 48, so the tasks are too easy to show a quality gap. What they show is
  that the Qwen4 4-bit quant made no mistakes on them and finished 8.5x faster than Qwen3.8-27B at
  4-bit (16x faster than unquantized).
- **All three Qwen3.8-27B failures are one task** (`json-path-bugfix-extend`). At BF16 the model
  spent the whole 15 minutes on a single response in both runs; at 10 tok/s that limit allows
  about 9,000 tokens. At 4-bit it passed once (578 s) and failed once by reaching the
  16,384-token cap on one response without writing a file. Qwen4 solved the same task in about
  5,000 tokens. So these failures are a mix of speed and how long the model thinks, not a clean
  capability result.
- **Qwen3.8-27B writes more per task**: 4,255 output tokens per run at 4-bit against 1,773 for
  Qwen4. Tool calls per run are about the same (5.4 to 5.5), so Qwen4's time advantage comes
  from decode speed and shorter answers, not from fewer steps.
- Decode during the agent runs (thinking on, growing context) was 79 tok/s for Qwen4 and
  22 tok/s for Qwen3.8-27B `Q4_K_M`, in line with the speed table.

## Claims checked

| Claim | Source | Result here |
|---|---|---|
| MTP gives about 1.3x decode | Unsloth guide | 1.10x to 1.25x on M5 Max |
| Outperforms Qwen3.8-27B | Qwen announcement | Not separable on these tasks (48/48 against 45/48, all misses on one task); 3.1x to 3.7x faster at 4-bit |
| Native long context is usable | Qwen / Unsloth | 131k-token prompt read at 1,325 tok/s, then 62 tok/s decode |
| 75 tok/s decode on M5 Max 128 GB with MLX 4-bit | Unsloth guide | Confirmed: 74.5 tok/s at 512 prompt tokens, 68.0 at 4,096 (Unsloth: 75 and 69) |
| Runs on 18 GB RAM with a 3-bit quant | Unsloth post | Not tested (this is a 128 GB machine) |

## Not tested

- Agent tasks and MTP on the MLX path (speed and memory only).
- Vision input, and quants other than `UD-Q4_K_XL`.
- Strata. Its main branch does not run Qwen4-35B-A3B yet (support is in an open pull request).
- Harder agent benchmarks. These 12 tasks are a smoke test, not SWE-bench.

## Reproduce

```bash
# llama.cpp master, Metal
cmake -B build -DCMAKE_BUILD_TYPE=Release && cmake --build build -j --target llama-server

# weights
hf download unsloth/Qwen4-35B-A3B-GGUF --include "UD-Q4_K_XL/*" --local-dir models

# speed and memory
python scripts/bench_llamacpp.py --server build/bin/llama-server \
  --model models/UD-Q4_K_XL/Qwen4-35B-A3B-UD-Q4_K_XL-00001-of-00002.gguf \
  --label q4kxl-base --sizes 512,4096,32768,131072 --ctx 140000 -- \
  --load-mode mmap --lazy-mode on -ot per_layer_token_embd=CPU --reasoning off \
  --temp 0.7 --top-p 0.8 --top-k 20 --min-p 0.0 --presence-penalty 1.5

# agent tasks: start llama-server on port 8089 with the thinking settings, then
python scripts/agent_tasks.py            # self-check: tests fail on starters, pass on solutions
python scripts/agent_eval.py --label qwen4-q4kxl --runs 2
python scripts/summarize.py

# MLX: needs mlx-lm from GitHub main, and Unsloth's mlx_qwen4_moe.py copied into scripts/
# (from the Unsloth repo, studio/backend/core/inference/; AGPL-3.0, so it is not included here)
python scripts/bench_mlx.py --repo unsloth/Qwen4-35B-A3B-MLX-4bit --label mlx-4bit
```

## Files

| Path | Contents |
|---|---|
| `results/speed-*.json` | Every speed run: per-run tok/s, prompt sizes, memory |
| `results/agent-*.jsonl` | One line per agent run: pass/fail, turns, tool calls, tokens, time |
| `scripts/bench_llamacpp.py` | Speed and memory benchmark |
| `scripts/bench_mlx.py` | The same benchmark on mlx-lm |
| `scripts/agent_tasks.py` | The 12 tasks with starters, tests and reference solutions |
| `scripts/agent_eval.py` | Tool-calling agent loop and sandboxed test runner |
| `scripts/summarize.py` | Builds the tables above from `results/` |
| `scripts/make_report.py` | Builds `charts/*.png` and `report.html` from `results/` |
| `logs/` | Per-run agent logs, MLX benchmark output, memory footprint after the agent runs |

## Credits

- Model: [Qwen/Qwen4-35B-A3B](https://huggingface.co/Qwen/Qwen4-35B-A3B) (Apache 2.0).
- Quants and guide: [unsloth/Qwen4-35B-A3B-GGUF](https://huggingface.co/unsloth/Qwen4-35B-A3B-GGUF),
  [Unsloth's Qwen4 guide](https://unsloth.ai/docs/models/qwen4).
- The benchmark shape (tok/s at short and long context, memory, 12 agent tasks run twice) follows
  [@pratikg's Qwen3.8-27B post](https://x.com/pratikg/status/2125121045652976115).

## Where this lives

- GitHub: https://github.com/bluehawana/qwen4-35b-a3b-m5max-eval
- Hugging Face: https://huggingface.co/datasets/bluehawana/qwen4-35b-a3b-m5max-eval

Scripts and results are MIT licensed. Local paths in the result files were shortened to relative
paths; nothing else was changed.
