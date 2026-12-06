"""Third turn: the saddle Qwen4 added is hidden behind the pelican's body; ask it to make it visible."""
import json, pathlib, re, time, urllib.request
HERE = pathlib.Path(__file__).resolve().parent.parent
BASE = "http://127.0.0.1:8089"
out = HERE / "pelican"
v2 = (out / "pelican-bicycle-v2.html").read_text()
PROMPT = ("Here is an HTML canvas animation of a pelican riding a bicycle:\n\n```html\n" + v2 + "```\n\n"
          "Problem: the saddle is drawn, but it cannot be seen because the pelican's body is painted over it. "
          "Fix it so the saddle and the seat post are clearly visible under the pelican: raise the pelican so its "
          "body rests on top of the saddle, and the legs go down from the body to the pedals at the crank. "
          "Keep everything else. Reply with the complete HTML file in one ```html code block.")
for _ in range(300):
    try:
        if urllib.request.urlopen(BASE + "/health", timeout=2).status == 200:
            break
    except Exception:
        time.sleep(2)
body = json.dumps(dict(messages=[dict(role="user", content=PROMPT)], max_tokens=24000)).encode()
t0 = time.time()
d = json.loads(urllib.request.urlopen(urllib.request.Request(BASE + "/v1/chat/completions", body,
               {"Content-Type": "application/json"}), timeout=1800).read())
m = re.search(r"```html\s*\n(.*?)```", d["choices"][0]["message"].get("content") or "", re.S)
(out / "raw-response-3.json").write_text(json.dumps(d, indent=1))
if m:
    (out / "pelican-bicycle-v3.html").write_text(m.group(1))
print(json.dumps(dict(wall_s=round(time.time() - t0, 1), finish=d["choices"][0]["finish_reason"], usage=d.get("usage"),
                      decode_tps=d.get("timings", {}).get("predicted_per_second"), html_found=bool(m))))
