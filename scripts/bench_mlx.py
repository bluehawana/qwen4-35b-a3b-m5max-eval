"""Speed and memory benchmark for the Unsloth MLX quant with mlx-lm.

Same prompts as bench_llamacpp.py: llama.cpp source code cut to a fixed token count, 256 tokens
generated, thinking off. Numbers come from mlx-lm's own counters.
"""
import argparse
import glob
import json
import pathlib
import statistics
import time

from mlx_qwen4_moe import patch_qwen4_moe

patched = patch_qwen4_moe()

import mlx.core as mx  # noqa: E402
import mlx_lm  # noqa: E402
from mlx_lm import load, stream_generate  # noqa: E402
from mlx_lm.sample_utils import make_sampler  # noqa: E402

HERE = pathlib.Path(__file__).resolve().parent.parent
QUESTION = "\n\nExplain in detail what the code above does, function by function."


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", default="unsloth/Qwen4-35B-A3B-MLX-4bit")
    ap.add_argument("--label", default="mlx-4bit")
    ap.add_argument("--sizes", default="512,4096,32768")
    ap.add_argument("--reps", type=int, default=3)
    ap.add_argument("--gen", type=int, default=256)
    ap.add_argument("--corpus", default=str(HERE.parent.parent / "repos/llama.cpp-qwen4/src/*.cpp"))
    a = ap.parse_args()
    t0 = time.time()
    model, tok = load(a.repo)
    mx.eval(model.parameters())
    result = dict(label=a.label, repo=a.repo, mlx=mx.__version__, mlx_lm=mlx_lm.__version__, patched=patched,
                  load_s=round(time.time() - t0, 1), active_after_load_gb=round(mx.get_active_memory() / 1e9, 2),
                  rows=[])
    print("loaded", result["load_s"], "s", result["active_after_load_gb"], "GB active", flush=True)
    text = "\n".join(pathlib.Path(p).read_text(errors="ignore") for p in sorted(glob.glob(a.corpus)))
    ids = tok.encode(text[:6_000_000], add_special_tokens=False)
    sampler = make_sampler(temp=0.7, top_p=0.8, top_k=20, min_p=0.0)
    for size in [int(s) for s in a.sizes.split(",")]:
        body = tok.decode(ids[:size])
        prompt = tok.apply_chat_template([{"role": "user", "content": body + QUESTION}],
                                         add_generation_prompt=True, enable_thinking=False)
        runs = []
        for _ in range(a.reps if size <= 40000 else 1):
            mx.clear_cache()
            mx.reset_peak_memory()
            last = None
            for last in stream_generate(model, tok, prompt, max_tokens=a.gen, sampler=sampler):
                pass
            runs.append(dict(prompt_n=last.prompt_tokens, prompt_tps=last.prompt_tps, gen_n=last.generation_tokens,
                             gen_tps=last.generation_tps, peak_gb=last.peak_memory))
        row = dict(target=size, prompt_n=runs[0]["prompt_n"],
                   prompt_tps=round(statistics.median(x["prompt_tps"] for x in runs), 1),
                   gen_tps=round(statistics.median(x["gen_tps"] for x in runs), 2),
                   gen_tps_all=[round(x["gen_tps"], 2) for x in runs], gen_n=[x["gen_n"] for x in runs],
                   peak_gb=round(max(x["peak_gb"] for x in runs), 2))
        result["rows"].append(row)
        print(json.dumps(row), flush=True)
    (HERE / "results" / f"speed-{a.label}.json").write_text(json.dumps(result, indent=1))


if __name__ == "__main__":
    main()
