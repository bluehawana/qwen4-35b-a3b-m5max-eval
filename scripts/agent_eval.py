"""Run the 12 coding-agent tasks against an OpenAI-compatible endpoint (llama-server).

The model gets four tools (list_files, read_file, write_file, run_tests) and a project directory.
A run passes if the original tests pass at the end. Tests run under sandbox-exec with no network
and no writes outside the run directory.
"""
import argparse
import json
import os
import pathlib
import shutil
import subprocess
import sys
import time
import urllib.request

from agent_tasks import TASKS, materialize

SYSTEM = (
    "You are a coding agent working in a small Python project directory. Use the tools to inspect "
    "files, edit them and run the tests. Paths are relative to the project root. write_file replaces "
    "the whole file. Keep working until run_tests reports that all tests pass, then reply with a "
    "one-line summary and no tool call."
)

TOOLS = [
    {"type": "function", "function": {"name": "list_files", "description": "List all files in the project.",
                                      "parameters": {"type": "object", "properties": {}}}},
    {"type": "function", "function": {"name": "read_file", "description": "Read a text file.",
                                      "parameters": {"type": "object", "properties": {"path": {"type": "string"}},
                                                     "required": ["path"]}}},
    {"type": "function", "function": {"name": "write_file", "description": "Create or overwrite a text file.",
                                      "parameters": {"type": "object",
                                                     "properties": {"path": {"type": "string"},
                                                                    "content": {"type": "string"}},
                                                     "required": ["path", "content"]}}},
    {"type": "function", "function": {"name": "run_tests", "description": "Run pytest on the tests directory.",
                                      "parameters": {"type": "object", "properties": {}}}},
]


def sandboxed_pytest(root, timeout=120):
    root = os.path.realpath(root)
    profile = (
        '(version 1)(allow default)(deny network*)(deny file-write*)'
        f'(allow file-write* (subpath "{root}") (subpath "/private/tmp") (subpath "/private/var/folders") (subpath "/dev"))'
    )
    cmd = ["sandbox-exec", "-p", profile, sys.executable, "-m", "pytest", "-q", "-x", "-p", "no:cacheprovider", "tests"]
    try:
        r = subprocess.run(cmd, cwd=root, capture_output=True, text=True, timeout=timeout)
        return r.returncode == 0, (r.stdout + r.stderr)[-3000:]
    except subprocess.TimeoutExpired:
        return False, f"pytest timed out after {timeout}s"


def safe_path(root, rel):
    root = pathlib.Path(os.path.realpath(root))
    p = pathlib.Path(os.path.realpath(root / rel))
    if p != root and root not in p.parents:
        raise ValueError("path outside the project")
    return p


def call_tool(root, name, args):
    try:
        if name == "list_files":
            base = pathlib.Path(root)
            return "\n".join(sorted(str(p.relative_to(base)) for p in base.rglob("*")
                                    if p.is_file() and "__pycache__" not in p.parts))
        if name == "read_file":
            return safe_path(root, args["path"]).read_text()
        if name == "write_file":
            p = safe_path(root, args["path"])
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(args["content"])
            return f"wrote {len(args['content'])} characters to {args['path']}"
        if name == "run_tests":
            ok, out = sandboxed_pytest(root)
            return ("ALL TESTS PASSED\n" if ok else "TESTS FAILED\n") + out
        return f"error: unknown tool {name}"
    except Exception as e:  # tool errors go back to the model
        return f"error: {type(e).__name__}: {e}"


def chat(base_url, payload, timeout):
    req = urllib.request.Request(base_url.rstrip("/") + "/v1/chat/completions",
                                 data=json.dumps(payload).encode(), headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read())


def run_one(t, run_idx, a):
    root = pathlib.Path(a.workdir) / f"{t['name']}-run{run_idx}"
    shutil.rmtree(root, ignore_errors=True)
    materialize(t, root, "starter")
    messages = [{"role": "system", "content": SYSTEM}, {"role": "user", "content": t["prompt"]}]
    rec = dict(task=t["name"], run=run_idx, turns=0, tool_calls=0, completion_tokens=0, max_prompt_tokens=0,
               gen_ms=0.0, prompt_ms=0.0, timed_out=False, hit_max_turns=False, error=None, tools_used={})
    t0 = time.time()
    while True:
        left = a.timeout - (time.time() - t0)
        if left <= 0:
            rec["timed_out"] = True
            break
        if rec["turns"] >= a.max_turns:
            rec["hit_max_turns"] = True
            break
        payload = dict(model=a.model, messages=messages, tools=TOOLS, max_tokens=a.max_tokens, **a.sampling)
        try:
            resp = chat(a.base_url, payload, timeout=left)
        except Exception as e:
            if time.time() - t0 >= a.timeout - 1:
                rec["timed_out"] = True
            else:
                rec["error"] = f"{type(e).__name__}: {e}"[:500]
            break
        rec["turns"] += 1
        usage, timings = resp.get("usage", {}), resp.get("timings", {})
        rec["completion_tokens"] += usage.get("completion_tokens", 0)
        rec["max_prompt_tokens"] = max(rec["max_prompt_tokens"], usage.get("prompt_tokens", 0))
        rec["gen_ms"] += timings.get("predicted_ms", 0.0)
        rec["prompt_ms"] += timings.get("prompt_ms", 0.0)
        msg = resp["choices"][0]["message"]
        calls = msg.get("tool_calls") or []
        keep = {k: msg[k] for k in ("role", "content", "reasoning_content", "tool_calls") if msg.get(k) is not None}
        keep.setdefault("role", "assistant")
        keep.setdefault("content", "")
        messages.append(keep)
        if not calls:
            rec["finish_reason"] = resp["choices"][0].get("finish_reason")
            break
        for c in calls:
            name = c["function"]["name"]
            try:
                args = json.loads(c["function"].get("arguments") or "{}")
                out = call_tool(root, name, args)
            except json.JSONDecodeError as e:
                out = f"error: arguments are not valid JSON: {e}"
            rec["tool_calls"] += 1
            rec["tools_used"][name] = rec["tools_used"].get(name, 0) + 1
            messages.append({"role": "tool", "tool_call_id": c.get("id", ""), "content": out[:12000]})
    rec["wall_s"] = round(time.time() - t0, 1)
    # verdict: restore the original tests, then run them
    edited = any((root / rel).read_text() != content.lstrip("\n") if (root / rel).exists() else True
                 for rel, content in t["tests"].items())
    for rel, content in t["tests"].items():
        (root / rel).parent.mkdir(parents=True, exist_ok=True)
        (root / rel).write_text(content.lstrip("\n"))
    ok, out = sandboxed_pytest(root)
    rec.update(success=ok, tests_edited=edited, final_pytest=out[-600:])
    (root / "transcript.json").write_text(json.dumps(messages, indent=1))
    return rec


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--base-url", default="http://127.0.0.1:8089")
    ap.add_argument("--model", default="qwen4")
    ap.add_argument("--label", required=True)
    ap.add_argument("--runs", type=int, default=2)
    ap.add_argument("--timeout", type=int, default=900, help="wall seconds per run")
    ap.add_argument("--max-turns", type=int, default=40)
    ap.add_argument("--max-tokens", type=int, default=16384)
    ap.add_argument("--tasks", default="")
    ap.add_argument("--sampling", default='{"temperature":1.0,"top_p":0.95,"top_k":20,"min_p":0.0}')
    a = ap.parse_args()
    a.sampling = json.loads(a.sampling)
    here = pathlib.Path(__file__).resolve().parent.parent
    a.workdir = here / "results" / "agent_runs" / a.label
    out = here / "results" / f"agent-{a.label}.jsonl"
    wanted = [x for x in a.tasks.split(",") if x]
    with open(out, "a") as f:
        for run_idx in range(1, a.runs + 1):
            for t in TASKS:
                if wanted and t["name"] not in wanted:
                    continue
                rec = run_one(t, run_idx, a)
                f.write(json.dumps(rec) + "\n")
                f.flush()
                print(f"{rec['task']:28s} run{run_idx} success={rec['success']} turns={rec['turns']} "
                      f"tools={rec['tool_calls']} wall={rec['wall_s']}s tok={rec['completion_tokens']} "
                      f"timeout={rec['timed_out']} err={rec['error']}", flush=True)


if __name__ == "__main__":
    main()
