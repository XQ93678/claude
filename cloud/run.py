"""One online round: collect every channel (or those named), then write the static page into site/."""
import collections, json, os, sys, time
from pathlib import Path
R = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(R / "radar"))
import app

SHIM = """async function api(p,b){const q=p.split("channel=")[1]||(b&&b.channel);if(p.startsWith("/api/clips"))throw Error("البحث خدام غير فالحاسوب");
const r=await fetch("state-"+(q||"anastube")+".json?t="+Date.now());if(!r.ok)throw Error(r.status);return r.json()}"""

bad, log = 0, [time.strftime("%Y-%m-%d %H:%M UTC", time.gmtime()) + " started by " + os.environ.get("GITHUB_EVENT_NAME", "laptop")]
for ch in sys.argv[1:] or app.CHANNELS:
    start = time.time()
    try:
        s = app.refresh(ch, app.load(app.meta(ch), {}).get("hours", 24 if ch == app.FIRST else 48))
        sites = collections.Counter(v.get("site", "YouTube") for v in s["tv"])
        log.append(f"{ch}: {len(s['stories'])} stories, {len(s['tv'])} clips {dict(sites)}, {time.time() - start:.0f}s, failed: {s.get('failed') or 'none'}")
        print(log[-1], flush=True)
    except Exception as e:
        bad += 1
        log.append(f"{ch}: FAILED {e}")
        print(log[-1], flush=True)
site = R / "site"
site.mkdir(exist_ok=True)
for ch in app.CHANNELS:
    (site / f"state-{ch}.json").write_text(json.dumps(app.state(ch), ensure_ascii=False), encoding="utf-8")
lines = (R / "radar" / "index.html").read_text(encoding="utf-8").split("\n")
at = [n for n, l in enumerate(lines) if l.startswith("async function api(")]
assert len(at) == 1, "index.html changed: update SHIM"
lines[at[0]] = SHIM
(site / "index.html").write_text("\n".join(lines), encoding="utf-8")
(site / "log.txt").write_text("\n".join(log), encoding="utf-8")
sys.exit(1 if bad else 0)
