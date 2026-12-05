"""Speed and memory benchmark for a GGUF on llama-server.

Starts the server with the given extra flags, sends prompts of fixed token counts built from
llama.cpp source code, and records the server's own timings (prompt tok/s, decode tok/s),
load time and memory footprint.
"""
import argparse
import glob
import json
import pathlib
import re
import statistics
import subprocess
import time
import urllib.request

HERE = pathlib.Path(__file__).resolve().parent.parent
QUESTION = "\n\nExplain in detail what the code above does, function by function."


def http(url, payload=None, timeout=3600):
    data = json.dumps(payload).encode() if payload is not None else None
    req = urllib.request.Request(url, data=data, headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read())


def footprint(pid):
    out = subprocess.run(["footprint", str(pid)], capture_output=True, text=True).stdout
    res = {}
    for key in ("phys_footprint", "phys_footprint_peak"):
        m = re.search(rf"{key}:\s+([\d.]+)\s+(\w+)", out)
        if m:
            res[key + "_gb"] = round(float(m.group(1)) * {"KB": 1e-6, "MB": 1e-3, "GB": 1}[m.group(2)], 2)
    rss = subprocess.run(["ps", "-o", "rss=", "-p", str(pid)], capture_output=True, text=True).stdout.strip()
    res["rss_gb"] = round(int(rss) / 1e6, 2) if rss else None
    return res


def corpus(src_glob):
    return "\n".join(pathlib.Path(p).read_text(errors="ignore") for p in sorted(glob.glob(src_glob)))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--server", required=True)
    ap.add_argument("--model", required=True)
    ap.add_argument("--label", required=True)
    ap.add_argument("--sizes", default="512,4096,32768")
    ap.add_argument("--reps", type=int, default=3)
    ap.add_argument("--gen", type=int, default=256)
    ap.add_argument("--ctx", type=int, default=40000)
    ap.add_argument("--port", type=int, default=8089)
    ap.add_argument("--corpus", default=str(HERE.parent.parent / "repos/llama.cpp-qwen4/src/*.cpp"))
    ap.add_argument("extra", nargs=argparse.REMAINDER, help="extra llama-server flags after --")
    a = ap.parse_args()
    extra = [x for x in a.extra if x != "--"]
    cmd = [a.server, "-m", a.model, "--host", "127.0.0.1", "--port", str(a.port), "-c", str(a.ctx),
           "-np", "1", "--no-webui"] + extra
    log = open(HERE / "logs" / f"server-{a.label}.log", "w")
    t0 = time.time()
    proc = subprocess.Popen(cmd, stdout=log, stderr=subprocess.STDOUT)
    base = f"http://127.0.0.1:{a.port}"
    result = dict(label=a.label, cmd=" ".join(cmd), rows=[])
    try:
        while True:
            if proc.poll() is not None:
                raise SystemExit(f"server exited with {proc.returncode}; see logs/server-{a.label}.log")
            try:
                if http(base + "/health", timeout=2).get("status") == "ok":
                    break
            except Exception:
                time.sleep(0.5)
        result["load_s"] = round(time.time() - t0, 1)
        result["mem_after_load"] = footprint(proc.pid)
        print("loaded in", result["load_s"], "s", result["mem_after_load"], flush=True)
        text = corpus(a.corpus)
        toks = http(base + "/tokenize", {"content": text[:6_000_000]})["tokens"]
        http(base + "/v1/chat/completions", {"messages": [{"role": "user", "content": "hi"}], "max_tokens": 8})
        for size in [int(s) for s in a.sizes.split(",")]:
            body = http(base + "/detokenize", {"tokens": toks[:size]})["content"]
            reps = a.reps if size <= 40000 else 1
            runs = []
            for _ in range(reps):
                r = http(base + "/v1/chat/completions", {
                    "messages": [{"role": "user", "content": body + QUESTION}],
                    "max_tokens": a.gen, "cache_prompt": False})
                tm = r["timings"]
                runs.append(dict(prompt_n=tm["prompt_n"], prompt_tps=tm["prompt_per_second"],
                                 gen_n=tm["predicted_n"], gen_tps=tm["predicted_per_second"],
                                 draft_n=tm.get("draft_n"), draft_accepted=tm.get("draft_n_accepted")))
            row = dict(target=size, prompt_n=runs[0]["prompt_n"],
                       prompt_tps=round(statistics.median(x["prompt_tps"] for x in runs), 1),
                       gen_tps=round(statistics.median(x["gen_tps"] for x in runs), 2),
                       gen_tps_all=[round(x["gen_tps"], 2) for x in runs],
                       gen_n=[x["gen_n"] for x in runs],
                       draft=[(x["draft_n"], x["draft_accepted"]) for x in runs],
                       mem=footprint(proc.pid))
            result["rows"].append(row)
            print(json.dumps(row), flush=True)
    finally:
        proc.terminate()
        try:
            proc.wait(20)
        except subprocess.TimeoutExpired:
            proc.kill()
    (HERE / "results" / f"speed-llamacpp-{a.label}.json").write_text(json.dumps(result, indent=1))


if __name__ == "__main__":
    main()
