"""Channel radar: rated Morocco news + foreign YouTube clips to answer, one page per channel we want to beat.
A channel = one file in the skill's scripts/profiles/ (name, sources, subjects). Add a file, restart, and it gets its page.

Start:  python radar/app.py      → opens http://localhost:8766   (--no-browser, --port 9000)
It runs the two scripts of the anastube-scout skill. While the window is open it collects the news every 15 minutes,
because many feeds only keep the last few hours. Closing the window stops everything. --no-collect turns that off.
"""
import argparse, importlib, json, re, subprocess, sys, threading, time, webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
HERE = Path(__file__).resolve().parent
SKILL = Path(__file__).resolve().parent.parent / "skill"
sys.path.insert(0, str(SKILL / "scripts"))
CHANNELS = {f.stem: importlib.import_module("profiles." + f.stem) for f in sorted((SKILL / "scripts" / "profiles").glob("[a-z]*.py"))}
FIRST = "anastube"
LOCK = threading.Lock()
HOURS = (6, 12, 24, 48)


def load(p, default):
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return default


def run(script, *args, timeout=1200):
    p = subprocess.run([sys.executable, "-I", str(SKILL / "scripts" / script), *args], capture_output=True, text=True, encoding="utf-8", timeout=timeout)
    if p.returncode:
        raise RuntimeError((p.stderr.strip().splitlines() or ["script error"])[-1][:300])
    return p.stdout


def data(ch):
    return SKILL / "data" if ch == FIRST else SKILL / "data" / ch


def meta(ch):      # hours and failed feeds of the last refresh
    return HERE / ("meta.json" if ch == FIRST else f"meta_{ch}.json")


def state(ch):
    DATA = data(ch)
    ears = load(DATA / "ears.json", {}) if CHANNELS[ch].EARS else None
    f = DATA / "last_run.json"
    chans = {c: sorted(v.values(), key=lambda x: x["published"], reverse=True)[:8] for c, v in load(DATA / "history.json", {}).items()}
    return {"stories": load(f, []), "tv": load(DATA / "last_clips.json", []), "exam": {k: v for k, v in load(DATA / "scorecard.json", {}).items() if k in ("since", "videos")}, "channels": chans, "channel": ch, "me": CHANNELS[ch].NAME, "short": CHANNELS[ch].SHORT, "pages": {k: v.NAME for k, v in CHANNELS.items()},
            "ears": ears and {"heard": len(ears.get("done", {})), "until": ears.get("until", 0), "his": ears.get("his", {}), "plan": ears.get("plan")}, "updated": f.stat().st_mtime if f.exists() else None, **load(meta(ch), {})}


def collector():
    """Keep every channel's archive complete while the window is open, with the hours last chosen on its page."""
    while True:
        for ch in CHANNELS:
            f = data(ch) / "last_run.json"
            if f.exists() and time.time() - f.stat().st_mtime < 900:
                continue
            try:
                with LOCK:
                    refresh(ch, load(meta(ch), {}).get("hours", 24 if ch == FIRST else 48))
            except Exception as e:
                print("collect:", ch, e, flush=True)
                time.sleep(120)
        time.sleep(60)


def refresh(ch, hours):
    out = run("scout.py", "--channel", ch, "--hours", str(hours), "--top", "0")
    m = re.search(r"FEEDS THAT FAILED: (.*)", out)
    meta(ch).write_text(json.dumps({"hours": hours, "failed": m[1] if m else ""}, ensure_ascii=False), encoding="utf-8")
    return state(ch)


class H(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def send(self, code, obj=None, body=None, ctype="application/json; charset=utf-8"):
        data = body if body is not None else json.dumps(obj, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def local(self):
        """Only this PC's own page may use the server."""
        ok = {f"localhost:{self.server.server_port}", f"127.0.0.1:{self.server.server_port}"}
        origin = self.headers.get("Origin")
        return self.headers.get("Host") in ok and (not origin or origin.removeprefix("http://") in ok)

    def do_GET(self):
        if not self.local():
            return self.send(403, {"error": "local only"})
        p, _, q = self.path.partition("?")
        ch = q.removeprefix("channel=") if q else FIRST
        if p == "/":
            return self.send(200, body=(HERE / "index.html").read_bytes(), ctype="text/html; charset=utf-8")
        if p == "/api/state":
            return self.send(200, state(ch)) if ch in CHANNELS else self.send(404, {"error": "unknown channel"})
        self.send(404, {"error": "not found"})

    def do_POST(self):
        if not self.local():
            return self.send(403, {"error": "local only"})
        try:
            b = json.loads(self.rfile.read(int(self.headers.get("Content-Length") or 0)) or b"{}")
            if self.path == "/api/refresh":
                ch = b.get("channel") or FIRST
                if ch not in CHANNELS:
                    return self.send(400, {"error": "unknown channel"})
                if not LOCK.acquire(timeout=150):
                    return self.send(409, {"error": "التحديث خدام دابا"})
                try:
                    h = int(b.get("hours") or 24)
                    return self.send(200, refresh(ch, h if h in HOURS else 24))
                finally:
                    LOCK.release()
            if self.path == "/api/clips":
                qs = [q.strip()[:120] for q in b.get("queries", []) if q.strip()][:8]
                when = b.get("when") if b.get("when") in ("today", "week", "month") else "week"
                if not qs:
                    return self.send(400, {"error": "كتب شي كلمة للبحث"})
                return self.send(200, json.loads(run("clips.py", "--json", "--when", when, "--", *qs)))
            self.send(404, {"error": "not found"})
        except Exception as e:
            self.send(500, {"error": str(e)})


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=8766)
    ap.add_argument("--no-browser", action="store_true")
    ap.add_argument("--no-collect", action="store_true")
    a = ap.parse_args()
    if not (SKILL / "scripts" / "scout.py").exists():
        sys.exit(f"Missing: {SKILL}")
    srv = ThreadingHTTPServer(("127.0.0.1", a.port), H)
    url = f"http://localhost:{a.port}"
    print("Radar:", url, flush=True)
    if not a.no_browser:
        threading.Timer(0.5, webbrowser.open, (url,)).start()
    if not a.no_collect:
        threading.Thread(target=collector, daemon=True).start()
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass
