"""Fourth turn: ask Qwen4 to put the far-side leg behind the bicycle."""
import json, pathlib, re, time, urllib.request
HERE = pathlib.Path(__file__).resolve().parent.parent
BASE = "http://127.0.0.1:8089"
out = HERE / "pelican"
v3 = (out / "pelican-bicycle-v3.html").read_text()
PROMPT = ("Here is an HTML canvas animation of a pelican riding a bicycle:\n\n```html\n" + v3 + "```\n\n"
          "Problem: the depth order of the two legs is wrong. Both legs are painted in front of the bicycle. "
          "The leg on the far side of the bicycle (with its crank arm and pedal) must be partly hidden by the "
          "bicycle: paint it before the wheels and the frame, so that the frame, the chainring and the rear wheel "
          "cover it where they overlap. The near-side leg stays in front of the bicycle. "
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
(out / "raw-response-4.json").write_text(json.dumps(d, indent=1))
if m:
    (out / "pelican-bicycle-v4.html").write_text(m.group(1))
print(json.dumps(dict(wall_s=round(time.time() - t0, 1), finish=d["choices"][0]["finish_reason"], usage=d.get("usage"),
                      decode_tps=d.get("timings", {}).get("predicted_per_second"), html_found=bool(m))))
