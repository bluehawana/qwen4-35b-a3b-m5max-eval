"""Second turn: ask the local Qwen4 server to add the missing saddle to its own pelican animation."""
import json
import pathlib
import re
import time
import urllib.request

HERE = pathlib.Path(__file__).resolve().parent.parent
BASE = "http://127.0.0.1:8089"
out = HERE / "pelican"
first = json.loads((out / "raw-response.json").read_text())["choices"][0]["message"]["content"]
PROMPT1 = ("Create a single self-contained HTML file with an animation of a pelican riding a bicycle, "
           "written in JavaScript on a <canvas> (no external libraries, no images). The wheels must spin, "
           "the pedals and the pelican's legs must move, and the background must scroll. "
           "Reply with the complete HTML file in one ```html code block.")
PROMPT2 = ("The bicycle has no saddle. Add a seat post and a saddle to the bicycle and make the pelican sit on "
           "the saddle. Keep everything else. Reply with the complete HTML file in one ```html code block.")

for _ in range(300):
    try:
        if urllib.request.urlopen(BASE + "/health", timeout=2).status == 200:
            break
    except Exception:
        time.sleep(2)

msgs = [dict(role="user", content=PROMPT1), dict(role="assistant", content=first), dict(role="user", content=PROMPT2)]
body = json.dumps(dict(messages=msgs, max_tokens=24000)).encode()
t0 = time.time()
req = urllib.request.Request(BASE + "/v1/chat/completions", body, {"Content-Type": "application/json"})
d = json.loads(urllib.request.urlopen(req, timeout=1800).read())
wall = time.time() - t0
msg = d["choices"][0]["message"]
m = re.search(r"```html\s*\n(.*?)```", msg.get("content") or "", re.S)
(out / "raw-response-2.json").write_text(json.dumps(d, indent=1))
if m:
    (out / "pelican-bicycle-v2.html").write_text(m.group(1))
print(json.dumps(dict(wall_s=round(wall, 1), finish=d["choices"][0]["finish_reason"], usage=d.get("usage"),
                      decode_tps=d.get("timings", {}).get("predicted_per_second"), html_found=bool(m)), indent=1))
