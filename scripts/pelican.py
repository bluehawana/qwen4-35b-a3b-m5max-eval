"""Ask the local Qwen4 server for an animated pelican riding a bicycle (one HTML file with JS)."""
import json
import pathlib
import re
import time
import urllib.request

HERE = pathlib.Path(__file__).resolve().parent.parent
BASE = "http://127.0.0.1:8089"
PROMPT = ("Create a single self-contained HTML file with an animation of a pelican riding a bicycle, "
          "written in JavaScript on a <canvas> (no external libraries, no images). The wheels must spin, "
          "the pedals and the pelican's legs must move, and the background must scroll. "
          "Reply with the complete HTML file in one ```html code block.")

for _ in range(300):
    try:
        if urllib.request.urlopen(BASE + "/health", timeout=2).status == 200:
            break
    except Exception:
        time.sleep(2)

body = json.dumps(dict(messages=[dict(role="user", content=PROMPT)], max_tokens=24000)).encode()
t0 = time.time()
req = urllib.request.Request(BASE + "/v1/chat/completions", body, {"Content-Type": "application/json"})
d = json.loads(urllib.request.urlopen(req, timeout=1800).read())
wall = time.time() - t0
msg = d["choices"][0]["message"]
text = msg.get("content") or ""
m = re.search(r"```html\s*\n(.*?)```", text, re.S)
out = HERE / "pelican"
out.mkdir(exist_ok=True)
(out / "raw-response.json").write_text(json.dumps(d, indent=1))
if m:
    (out / "pelican-bicycle.html").write_text(m.group(1))
print(json.dumps(dict(prompt=PROMPT, wall_s=round(wall, 1), finish=d["choices"][0]["finish_reason"],
                      usage=d.get("usage"), timings=d.get("timings"), html_found=bool(m),
                      html_bytes=len(m.group(1)) if m else 0,
                      reasoning_chars=len(msg.get("reasoning_content") or "")), indent=1))
