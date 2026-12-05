"""Print markdown tables from results/*.json and results/agent-*.jsonl."""
import json
import pathlib
import statistics as st

R = pathlib.Path(__file__).resolve().parent.parent / "results"


def speed():
    print("### Speed (llama-server timings, 256 tokens generated, thinking off)\n")
    print("| run | prompt tokens | prefill tok/s | decode tok/s (median) | all runs | MTP drafts accepted | RSS GB |")
    print("|---|---:|---:|---:|---|---:|---:|")
    for p in sorted(R.glob("speed-*.json")):
        d = json.loads(p.read_text())
        for row in d["rows"]:
            acc = ""
            if row.get("draft") and row["draft"][0][0]:
                acc = "%.0f%%" % (100 * sum(x[1] for x in row["draft"]) / sum(x[0] for x in row["draft"]))
            mem = row.get("mem", {}).get("rss_gb", row.get("peak_gb", ""))
            print(f"| {d['label']} | {row['prompt_n']} | {row['prompt_tps']} | {row['gen_tps']} | "
                  f"{row['gen_tps_all']} | {acc} | {mem} |")
    print()


def agent():
    print("### Agent tasks (12 tasks x 2 runs, 15 min limit per run)\n")
    print("| run | passed | hit time limit | mean tool calls | median s/run | mean s/run | total min | "
          "mean output tokens | decode tok/s |")
    print("|---|---:|---:|---:|---:|---:|---:|---:|---:|")
    per_task = {}
    for p in sorted(R.glob("agent-*.jsonl")):
        label = p.stem[len("agent-"):]
        if label.startswith("smoke"):
            continue
        rows = [json.loads(line) for line in p.read_text().splitlines() if line.strip()]
        gen_s = sum(r["gen_ms"] for r in rows) / 1000
        print(f"| {label} | {sum(r['success'] for r in rows)}/{len(rows)} | {sum(r['timed_out'] for r in rows)} | "
              f"{st.mean(r['tool_calls'] for r in rows):.1f} | {st.median(r['wall_s'] for r in rows):.0f} | "
              f"{st.mean(r['wall_s'] for r in rows):.0f} | {sum(r['wall_s'] for r in rows) / 60:.1f} | "
              f"{st.mean(r['completion_tokens'] for r in rows):.0f} | "
              f"{sum(r['completion_tokens'] for r in rows) / gen_s:.1f} |")
        for r in rows:
            per_task.setdefault(r["task"], {}).setdefault(label, []).append(r)
    print("\n### Per task: passes, mean seconds, mean tool calls\n")
    labels = sorted({l for v in per_task.values() for l in v})
    print("| task | " + " | ".join(labels) + " |")
    print("|---|" + "---|" * len(labels))
    for task, by in per_task.items():
        cells = []
        for l in labels:
            rs = by.get(l, [])
            cells.append(f"{sum(r['success'] for r in rs)}/{len(rs)}, {st.mean(r['wall_s'] for r in rs):.0f} s, "
                         f"{st.mean(r['tool_calls'] for r in rs):.1f} calls" if rs else "")
        print(f"| {task} | " + " | ".join(cells) + " |")


if __name__ == "__main__":
    speed()
    agent()
