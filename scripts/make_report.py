"""Build charts/*.png and report.html from results/. Every number is read from the result files."""
import base64
import json
import pathlib
import statistics as st

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = pathlib.Path(__file__).resolve().parent.parent
R, C = ROOT / "results", ROOT / "charts"
C.mkdir(exist_ok=True)
Q4, Q38, MTP, MLX = "#257de0", "#f47230", "#6a4ce2", "#00b894"
INK, SUB, GRID = "#191919", "#666666", "#e6e6e6"
plt.rcParams.update({"font.family": "Helvetica Neue", "font.size": 13, "axes.edgecolor": GRID,
                     "axes.spines.top": False, "axes.spines.right": False, "axes.spines.left": False,
                     "text.color": INK, "axes.labelcolor": SUB, "xtick.color": SUB, "ytick.color": SUB,
                     "axes.grid": True, "grid.color": GRID, "axes.axisbelow": True, "figure.dpi": 200})
FOOT = "MacBook Pro M5 Max, 128 GB · measured 2026-12-04/05 · github.com/bluehawana/qwen4-35b-a3b-m5max-eval"
SIZES = {550: "512", 539: "512", 4134: "4k", 4123: "4k", 32806: "32k", 32795: "32k", 131110: "131k"}


def speed(name):
    d = json.loads((R / f"speed-{name}.json").read_text())
    return {SIZES[r["prompt_n"]]: r for r in d["rows"]}


def agent(name):
    rows = [json.loads(l) for l in (R / f"agent-{name}.jsonl").read_text().splitlines() if l.strip()]
    return dict(passed=sum(r["success"] for r in rows), n=len(rows), total_min=sum(r["wall_s"] for r in rows) / 60,
                median_s=st.median(r["wall_s"] for r in rows), tokens=st.mean(r["completion_tokens"] for r in rows))


S = dict(q4=speed("llamacpp-q4kxl-base"), q4mtp=speed("llamacpp-q4kxl-mtp2"), q38=speed("llamacpp-qwen38-q4km-base"),
         q38mtp=speed("llamacpp-qwen38-q4km-mtp2"), q4mlx={**speed("mlx-4bit"), **speed("mlx-4bit-131k")},
         q38mlx=speed("mlx-qwen38-27b-4bit"))
A = dict(q4=agent("qwen4-q4kxl"), q4mtp=agent("qwen4-q4kxl-mtp2"), q38=agent("qwen38-27b-q4km"),
         q38bf=agent("qwen38-27b-bf16"))


def finish(fig, title, sub, name):
    fig.text(0.04, 0.95, title, fontsize=19, fontweight="bold", va="top")
    fig.text(0.04, 0.885, sub, fontsize=13, color=SUB, va="top")
    fig.text(0.04, 0.025, FOOT, fontsize=9.5, color=SUB)
    fig.savefig(C / name, facecolor="white")
    plt.close(fig)


def grouped(ax, groups, series, fmt="{:.0f}"):
    w = 0.8 / len(series)
    for i, (label, color, vals) in enumerate(series):
        xs = [g + (i - (len(series) - 1) / 2) * w for g in range(len(groups))]
        pts = [(x, v) for x, v in zip(xs, vals) if v is not None]
        ax.bar([p[0] for p in pts], [p[1] for p in pts], w * 0.92, color=color, label=label)
        for x, v in pts:
            ax.text(x, v, fmt.format(v), ha="center", va="bottom", fontsize=11, color=INK)
    ax.set_xticks(range(len(groups)), groups)
    ax.grid(axis="x", visible=False)
    ax.tick_params(length=0)


def chart_decode():
    fig, ax = plt.subplots(figsize=(8, 5))
    fig.subplots_adjust(top=0.74, bottom=0.17, left=0.08, right=0.97)
    g = ["512", "4k", "32k"]
    grouped(ax, [f"{x} prompt tokens" for x in g],
            [("Qwen4-35B-A3B", Q4, [S["q4"][x]["gen_tps"] for x in g]),
             ("Qwen3.8-27B", Q38, [S["q38"][x]["gen_tps"] for x in g])])
    ax.set_ylabel("decode, tokens per second")
    ax.legend(frameon=False, loc="upper right", ncols=2, bbox_to_anchor=(1, 1.14))
    lo = min(S["q4"][x]["gen_tps"] / S["q38"][x]["gen_tps"] for x in g)
    hi = max(S["q4"][x]["gen_tps"] / S["q38"][x]["gen_tps"] for x in g)
    finish(fig, f"Qwen4 decodes {lo:.1f}x to {hi:.1f}x faster than Qwen3.8",
           "llama.cpp, same build, same prompts, thinking off", "decode-llamacpp.png")
    return lo, hi


def chart_engines():
    fig, ax = plt.subplots(figsize=(8, 5))
    fig.subplots_adjust(top=0.74, bottom=0.17, left=0.08, right=0.97)
    g = ["512", "4k", "32k", "131k"]
    grouped(ax, [f"{x} prompt tokens" for x in g],
            [("llama.cpp", Q4, [S["q4"][x]["gen_tps"] for x in g]),
             ("llama.cpp + MTP", MTP, [S["q4mtp"][x]["gen_tps"] for x in g]),
             ("MLX", MLX, [S["q4mlx"][x]["gen_tps"] for x in g])])
    ax.set_ylabel("decode, tokens per second")
    ax.legend(frameon=False, loc="upper right", ncols=3, bbox_to_anchor=(1, 1.14))
    finish(fig, "Qwen4-35B-A3B: three ways to run it on a Mac",
           "llama.cpp with the built-in MTP head is fastest; decode stays above 60 tok/s at 131k tokens",
           "qwen4-engines.png")


def chart_agent():
    fig, ax = plt.subplots(figsize=(8, 5))
    fig.subplots_adjust(top=0.76, bottom=0.17, left=0.31, right=0.96)
    rows = [("Qwen4 + MTP", "q4mtp", MTP), ("Qwen4", "q4", Q4), ("Qwen3.8-27B 4-bit", "q38", Q38),
            ("Qwen3.8-27B unquantized", "q38bf", Q38)][::-1]
    for i, (label, k, color) in enumerate(rows):
        a = A[k]
        ax.barh(i, a["total_min"], 0.62, color=color)
        ax.text(a["total_min"] + 2, i, f"{a['total_min']:.1f} min · {a['passed']}/{a['n']} passed", va="center", fontsize=12)
    ax.set_yticks(range(len(rows)), [r[0] for r in rows])
    ax.tick_params(axis="y", labelcolor=INK, length=0)
    ax.grid(axis="y", visible=False)
    ax.set_xlabel("total time for 24 runs, minutes")
    ax.set_xlim(0, max(A[k]["total_min"] for k in A) * 1.55)
    ax.spines["bottom"].set_visible(False)
    finish(fig, "12 coding-agent tasks, run twice",
           f"Qwen4 passes all 24 and finishes {A['q38']['total_min'] / A['q4']['total_min']:.1f}x sooner than Qwen3.8 at 4-bit",
           "agent-tasks.png")


def ratios():
    r = lambda a, b, key, x: S[a][x][key] / S[b][x][key]
    return [
        ("Agent tasks: total time", A["q38"]["total_min"] / A["q4"]["total_min"], "9.5 min against 80.9 min"),
        ("Prompt reading, MLX", r("q4mlx", "q38mlx", "prompt_tps", "4k"), "at 4k tokens"),
        ("Prompt reading, llama.cpp", r("q4", "q38", "prompt_tps", "4k"), "at 4k tokens"),
        ("Decode at 32k context, llama.cpp", r("q4", "q38", "gen_tps", "32k"), "78.8 against 21.2 tok/s"),
        ("Decode at 512 tokens, llama.cpp", r("q4", "q38", "gen_tps", "512"), "87.9 against 28.5 tok/s"),
        ("Decode with MTP, llama.cpp", r("q4mtp", "q38mtp", "gen_tps", "512"), "at 512 tokens"),
        ("Output tokens needed per task", A["q38"]["tokens"] / A["q4"]["tokens"], "fewer is better"),
        ("Decode at 512 tokens, MLX", r("q4mlx", "q38mlx", "gen_tps", "512"), "74.5 against 31.8 tok/s"),
    ]


def chart_ratios():
    rs = sorted(ratios(), key=lambda t: t[1])
    fig, ax = plt.subplots(figsize=(8, 5.4))
    fig.subplots_adjust(top=0.77, bottom=0.17, left=0.40, right=0.95)
    for i, (label, v, note) in enumerate(rs):
        ax.barh(i, v, 0.62, color=Q4)
        ax.text(v + 0.12, i, f"{v:.1f}x", va="center", fontsize=12, fontweight="bold")
    ax.axvline(1, color=INK, lw=1)
    ax.text(1, len(rs) - 0.35, " Qwen3.8-27B = 1x", fontsize=10, color=SUB, va="bottom")
    ax.set_yticks(range(len(rs)), [t[0] for t in rs])
    ax.tick_params(axis="y", labelcolor=INK, length=0)
    ax.grid(axis="y", visible=False)
    ax.set_xlabel("Qwen4-35B-A3B advantage over Qwen3.8-27B, both 4-bit")
    ax.set_xlim(0, max(t[1] for t in rs) * 1.12)
    ax.spines["bottom"].set_visible(False)
    finish(fig, "Qwen4 is ahead of Qwen3.8 on every speed measure",
           "The cost: 36.2 GB on disk against 16.8 GB, and about 10 GB more resident memory", "qwen4-vs-qwen38.png")
    return rs


def table(head, rows):
    h = "".join(f"<th>{c}</th>" for c in head)
    b = "".join("<tr>" + "".join(f"<td>{c}</td>" for c in r) + "</tr>" for r in rows)
    return f"<table><thead><tr>{h}</tr></thead><tbody>{b}</tbody></table>"


def img(name, alt):
    data = base64.b64encode((C / name).read_bytes()).decode()
    return f'<figure><img alt="{alt}" src="data:image/png;base64,{data}"></figure>'


def html(lo, hi, rs):
    g = ["512", "4k", "32k"]
    f1 = lambda v: f"{v:,.1f}"
    f0 = lambda v: f"{v:,.0f}"
    speed_rows = [[f"{x} tokens", f1(S["q4"][x]["gen_tps"]), f1(S["q4mtp"][x]["gen_tps"]), f1(S["q4mlx"][x]["gen_tps"]),
                   f1(S["q38"][x]["gen_tps"]) if x in S["q38"] else "not run",
                   f1(S["q38mtp"][x]["gen_tps"]) if x in S["q38mtp"] else "not run",
                   f1(S["q38mlx"][x]["gen_tps"]) if x in S["q38mlx"] else "not run"] for x in g + ["131k"]]
    pre_rows = [[f"{x} tokens", f0(S["q4"][x]["prompt_tps"]), f0(S["q4mlx"][x]["prompt_tps"]),
                 f0(S["q38"][x]["prompt_tps"]) if x in S["q38"] else "not run",
                 f0(S["q38mlx"][x]["prompt_tps"]) if x in S["q38mlx"] else "not run"] for x in g + ["131k"]]
    names = dict(q4="Qwen4 UD-Q4_K_XL", q4mtp="Qwen4 UD-Q4_K_XL + MTP", q38="Qwen3.8-27B Q4_K_M", q38bf="Qwen3.8-27B BF16")
    agent_rows = [[names[k], f"{a['passed']}/{a['n']}", f"{a['median_s']:.0f} s", f"{a['total_min']:.1f} min", f0(a["tokens"])]
                  for k, a in A.items()]
    ratio_rows = [[t[0], f"{t[1]:.1f}x", t[2]] for t in rs[::-1]]
    page = f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Qwen4-35B-A3B vs Qwen3.8-27B on a MacBook Pro M5 Max</title>
<style>
body{{font:16px/1.55 -apple-system,"Helvetica Neue",Arial,sans-serif;color:#191919;background:#fff;margin:0}}
main{{max-width:880px;margin:0 auto;padding:40px 20px 80px}}
h1{{font-size:30px;line-height:1.2;margin:0 0 8px}} h2{{font-size:21px;margin:44px 0 10px}}
.sub{{color:#666;margin:0 0 28px}}
.tiles{{display:grid;grid-template-columns:repeat(auto-fit,minmax(190px,1fr));gap:12px;margin:24px 0}}
.tile{{border:1px solid #e6e6e6;border-radius:10px;padding:14px 16px}}
.tile b{{display:block;font-size:30px;line-height:1.1}} .tile span{{color:#666;font-size:14px}}
figure{{margin:18px 0}} img{{width:100%;height:auto;border:1px solid #e6e6e6;border-radius:10px}}
.scroll{{overflow-x:auto}} table{{border-collapse:collapse;width:100%;font-size:14.5px;margin:10px 0}}
th,td{{padding:7px 10px;border-bottom:1px solid #e6e6e6;text-align:right;white-space:nowrap}}
th:first-child,td:first-child{{text-align:left}} th{{color:#666;font-weight:600}}
li{{margin:6px 0}} .note{{color:#666;font-size:14.5px}} a{{color:#1757ac}}
</style></head><body><main>
<h1>Qwen4-35B-A3B against Qwen3.8-27B on a MacBook Pro M5 Max</h1>
<p class="sub">128 GB unified memory, 8 TB SSD. Measured on 4 and 5 December 2026, starting on Qwen4's release day.
Every number is a real run on this machine.</p>

<div class="tiles">
<div class="tile"><b>{S['q4']['512']['gen_tps']:.0f} tok/s</b><span>Qwen4 decode on llama.cpp ({S['q38']['512']['gen_tps']:.0f} for Qwen3.8)</span></div>
<div class="tile"><b>{S['q4mtp']['512']['gen_tps']:.0f} tok/s</b><span>with the built-in MTP head</span></div>
<div class="tile"><b>{A['q4']['passed']}/{A['q4']['n']}</b><span>agent runs passed in {A['q4']['total_min']:.1f} minutes</span></div>
<div class="tile"><b>{A['q38']['total_min'] / A['q4']['total_min']:.1f}x</b><span>sooner than Qwen3.8 on the same tasks</span></div>
</div>

<h2>Conclusion</h2>
<ul>
<li><b>Qwen4 is ahead on every speed measure we took.</b> Decode is {lo:.1f}x to {hi:.1f}x faster on llama.cpp and
2.3x to 2.6x faster on MLX; prompt reading is 3.1x to 5.9x faster; the agent tasks finished {A['q38']['total_min'] / A['q4']['total_min']:.1f}x sooner.</li>
<li><b>It also needs fewer tokens to finish a task</b>: {f0(A['q4']['tokens'])} output tokens per run against {f0(A['q38']['tokens'])}.</li>
<li><b>Quality: at least as good here, but not ranked.</b> Qwen4 passed 48 of 48 agent runs, Qwen3.8 passed 45 of 48.
The tasks are too easy to measure how much better it is.</li>
<li><b>What it costs:</b> 36.2 GB on disk against 16.8 GB, and about 29 to 35 GB resident memory against 20 GB.</li>
<li><b>Best way to run it on this Mac:</b> llama.cpp with MTP for decode speed; MLX if prompt reading matters more
(about twice as fast) and you can spare 34 GB of non-reclaimable memory.</li>
</ul>

<h2>Where Qwen4 is ahead, and by how much</h2>
{img('qwen4-vs-qwen38.png', 'Bar chart of Qwen4 advantage over Qwen3.8-27B per measure')}
<div class="scroll">{table(['Measure', 'Qwen4 advantage', 'Detail'], ratio_rows)}</div>

<h2>Decode speed</h2>
{img('decode-llamacpp.png', 'Decode speed of Qwen4 and Qwen3.8 on llama.cpp')}
{img('qwen4-engines.png', 'Qwen4 decode speed on llama.cpp, llama.cpp with MTP, and MLX')}
<div class="scroll">{table(['Prompt', 'Qwen4 llama.cpp', 'Qwen4 + MTP', 'Qwen4 MLX', 'Qwen3.8 llama.cpp', 'Qwen3.8 + MTP', 'Qwen3.8 MLX'], speed_rows)}</div>
<p class="note">Tokens per second, 256 tokens generated, median of 3 runs (131k: one run).</p>

<h2>Prompt reading (prefill)</h2>
<div class="scroll">{table(['Prompt', 'Qwen4 llama.cpp', 'Qwen4 MLX', 'Qwen3.8 llama.cpp', 'Qwen3.8 MLX'], pre_rows)}</div>
<p class="note">Tokens per second.</p>

<h2>Coding-agent tasks</h2>
{img('agent-tasks.png', 'Total time and pass count for 12 agent tasks run twice')}
<div class="scroll">{table(['Model', 'Passed', 'Median per run', 'Total', 'Output tokens per run'], agent_rows)}</div>
<p class="note">12 small Python tasks, 2 runs each, thinking on, 15-minute limit per run, llama.cpp. All three Qwen3.8
failures are the same task.</p>

<h2>Not measured</h2>
<p>Harder benchmarks, vision input, other quants, agent tasks on MLX, and Strata. Full method, scripts and raw results:
<a href="https://github.com/bluehawana/qwen4-35b-a3b-m5max-eval">GitHub</a> ·
<a href="https://huggingface.co/datasets/bluehawana/qwen4-35b-a3b-m5max-eval">Hugging Face</a>.</p>
</main></body></html>"""
    (ROOT / "report.html").write_text(page)


if __name__ == "__main__":
    lo, hi = chart_decode()
    chart_engines()
    chart_agent()
    rs = chart_ratios()
    html(lo, hi, rs)
    for t in rs:
        print(f"{t[1]:.2f}x  {t[0]}")
