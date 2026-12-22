"""Listens to station uploads and keeps the minutes where they talk about Morocco.

First choice: Google's Gemini API, which opens public YouTube links itself (free key in ANALYSE/graphics/.env.local; free tier = 8 h of video a day).
A light model listens to everything, a stronger one checks the shows where it heard Morocco. Without the key, or when the free quota is used up: captions, as below.

YouTube refuses a computer that asks for many captions. So: a few per run, slowly, best candidates first, and at the first refusal we stop and wait (2 h, then longer).
Never log in or change address when it refuses. The only other source is Supadata, the caption service the user has a key for (tracker/transcript_service.json):
free plan = a few reads a day while YouTube refuses; paid plan = every good show, several at once, YouTube not asked at all.
"""
import json, re, threading, time, urllib.error, urllib.parse, urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta
from pathlib import Path

PER_RUN, PAUSE, WAIT_H = 2, 15, (2, 5, 12, 24)
MOROCCO = re.compile(r"(?<!صلاة )(?<!أذان )(?<!اذان )(?<!بعد )(?<!قبل )(?<!النادي )(?<!الفجر )(?<!حتى )المغرب(?! العربي| الكبير| الفاسي| التطواني| والعشاء)|مغربي|المغاربه|المغاربة|المغربيه|مراكش|كازا|لقجع|الركراكي|(?<!ال)حكيمي|بوعدي|محمد السادس", re.I)
TRACKER = Path.home() / "Desktop/CLAUDE/whattheysay/tracker/data/transcripts.json"      # read only: what the other tool already has


KEY_FILE = TRACKER.parent.parent / "transcript_service.json"
API = "https://api.supadata.ai/v1/"
FREE_DAY, KEEP, PAID_DAY, PAID_RUN = 4, 20, 90, 40      # free plan: reads a day, and reads left for the tracker. Paid: a day, a run


WHOLE = re.compile(r"\d{1,2}[-/ ](?:\d{1,2}|d[ée]cembre|janvier|f[ée]vrier|mars|avril|mai|juin|juillet|ao[uû]t|septembre|octobre|novembre|ديسمبر|جانفي|فيفري)[-/ ]20\d\d|\bEP ?\d|برنامج", re.I)


def turn(c):
    """Who is listened to first: good titles, Extra Time and Attessia's farm and Sunday shows (seen in his videos, titles say nothing), other short clips and episode parts, whole shows last."""
    if c.get("followed"):         # their title already names Morocco; short ones first, they are cut ready
        return 0 if c.get("short") else 2
    if re.search(r"agri ?9|dimanche attessia", c["title"], re.I):
        return 1
    if re.search(r"\bEP ?\d+ P\d", c["title"]):
        return 2
    return 1 if re.search("extra ?time", c["title"], re.I) else 3 if c.get("live") or WHOLE.search(c["title"]) else 2 if c.get("rest") else 0


class Service:
    """Reads captions through the user's Supadata plan. 1 credit a show, existing captions only (no paid speech recognition)."""

    def __init__(self):
        self.gate = threading.Lock()
        self.key, self.left, self.paid, self.why = "", 0, False, ""
        self.key = (load(KEY_FILE, {}).get("api_key") or "").strip()
        if self.key:
            code, d = self.get("me")
            self.left, self.paid = (d.get("maxCredits", 0) - d.get("usedCredits", 0), d.get("maxCredits", 0) > 100) if code == 200 else (0, False)

    def get(self, path, tries=3):
        with self.gate:
            time.sleep(.2 if self.paid else 1.3)       # free plan: 1 request a second
        q = urllib.request.Request(API + path, headers={"x-api-key": self.key, "Accept": "application/json", "User-Agent": "radar/1.0"})
        try:
            with urllib.request.urlopen(q, timeout=60) as a:
                return a.status, json.loads(a.read() or b"{}")
        except urllib.error.HTTPError as e:
            if e.code == 429 and tries > 1:
                time.sleep(4)
                return self.get(path, tries - 1)
            return e.code, {}
        except (OSError, ValueError):
            return 0, {}

    def budget(self, used):
        """Reads allowed in this run. used: reads already made today."""
        return max(0, min(PAID_RUN, PAID_DAY - used, self.left) if self.paid else min(FREE_DAY - used, self.left - KEEP))

    def read(self, vid):
        """-> [[second, text]], [] when YouTube has no captions (yet), None when the service failed."""
        code, d = self.get("transcript?" + urllib.parse.urlencode({"url": "https://www.youtube.com/watch?v=" + vid, "lang": "ar", "mode": "native"}))
        job = d.get("jobId")
        for _ in range(20 if code == 202 and job else 0):       # long show: the answer comes a bit later
            time.sleep(3)
            code, d = self.get("transcript/" + job)
            if code != 202 and d.get("status") not in ("queued", "active"):
                break
        if code in (200, 206, 404):
            c = d.get("content")
            return [[round((x.get("offset") or 0) / 1000), (x.get("text") or "").replace("\n", " ")] for x in c] if isinstance(c, list) else []
        self.why = f"service error {code}"
        return None


GEM_FILE = TRACKER.parents[3] / "ANALYSE/graphics/.env.local"
GEM_API = "https://generativelanguage.googleapis.com/v1beta/models/"
LIGHT, STRONG = ("gemini-3.5-flash-lite", "gemini-3.1-flash-lite"), ("gemini-3.7-flash", "gemini-3.6-flash", "gemini-3-flash-preview")
GEM_RUN, GEM_SECONDS, GEM_DAY = 10, 400, 7.5 * 3600       # shows a run, seconds a run, seconds of video a day
ASK = """This is an Arabic (mostly Tunisian) radio or TV programme. Listen to the speech only. Find every passage where the speakers talk about Morocco (المغرب, المغاربة, Moroccan cities, people, teams, institutions, companies). Do not count المغرب meaning the sunset prayer, nor المغرب العربي as a region, nor people whose family name only sounds Moroccan. If nothing is said about Morocco return an empty list; never guess.
For each passage: start and end (MM:SS or H:MM:SS from the start of the video); quote (the exact words spoken, in Arabic letters, up to 40 words); about (what they say about Morocco, one short simple sentence in Arabic); talk (true when Morocco is a subject of the passage, false when it is only named in passing)."""
SHAPE = {"type": "ARRAY", "items": {"type": "OBJECT", "properties": {**{k: {"type": "STRING"} for k in ("start", "end", "quote", "about")}, "talk": {"type": "BOOLEAN"}},
                                    "required": ["start", "end", "quote", "about", "talk"]}}


class Gemini:
    """Free tier only. used = {day, seconds, shows, off: {model: until}}, kept in ears.json."""

    def __init__(self, used):
        m = re.search(r"^[ \t]*GEMINI_API_KEY[ \t]*=[ \t]*[\"']?([^\"'\s]+)", GEM_FILE.read_text(encoding="utf-8-sig"), re.M) if GEM_FILE.exists() else None
        self.key, self.used, self.why = m[1] if m else "", used, ""

    def ready(self):
        return bool(self.key) and self.used["seconds"] < GEM_DAY and any(self.free(m) for m in LIGHT)

    def free(self, m):
        return self.used["off"].get(m, 0) < time.time()

    def post(self, model, body):
        q = urllib.request.Request(f"{GEM_API}{model}:generateContent", data=json.dumps(body).encode(), headers={"x-goog-api-key": self.key, "Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(q, timeout=180) as a:
                return a.status, json.loads(a.read() or b"{}")
        except urllib.error.HTTPError as e:
            try:
                return e.code, json.loads(e.read() or b"{}")
            except (OSError, ValueError):
                return e.code, {}
        except (OSError, ValueError):
            return 0, {}

    def ask(self, vid, models):
        """-> list of passages, "bad" when this video cannot be read, None when no model answers now."""
        body = {"contents": [{"parts": [{"fileData": {"fileUri": "https://www.youtube.com/watch?v=" + vid}, "videoMetadata": {"fps": 0.1}}, {"text": ASK}]}],
                "generationConfig": {"temperature": 0, "mediaResolution": "MEDIA_RESOLUTION_LOW", "responseMimeType": "application/json", "responseSchema": SHAPE}}
        for m in models:
            if not self.free(m):
                continue
            code, d = self.post(m, body)
            if code == 200:
                self.used["seconds"] += d.get("usageMetadata", {}).get("promptTokenCount", 0) // 32       # about 32 tokens a second of video
                try:
                    return [x for x in json.loads(d["candidates"][0]["content"]["parts"][-1]["text"]) if x.get("quote")]
                except (KeyError, IndexError, ValueError, TypeError):
                    self.why = "unreadable answer"
                    continue
            msg = json.dumps(d.get("error", {}))
            if code == 429:
                self.used["off"][m] = time.time() + (6 * 3600 if "PerDay" in msg else 90)
            elif code in (401, 403) and "API key" in msg:
                self.why, self.key = "key refused", ""
                return None
            elif code in (400, 403, 404) and "model" not in msg.lower():
                self.why = f"video refused {code}"
                return "bad"
            else:
                self.used["off"][m] = time.time() + 600         # busy or slow: the next model
            self.why = f"{m} {code}"
        return None

    def read(self, vid):
        x = self.ask(vid, LIGHT)
        if x and x != "bad" and any(p["talk"] for p in x):
            y = self.ask(vid, STRONG)
            if isinstance(y, list):
                x = y
        return x


NAMED = re.compile(r"مغرب|مغارب|مروك|مراكش|الدار البيضاء|كازا|الرباط|فاس|طنجة|أكادير|لقجع|الركراكي|حكيمي|الرجاء|الوداد|نهضة بركان|الجيش الملكي|محمد السادس|لارام")


def spoken(found, gap=75):
    """Gemini's passages -> the same shape as passages(). n: 1 for a passing word, 3 and more for a talk, by its length."""
    def sec(t):
        n = 0
        for x in re.findall(r"\d+", str(t)):
            n = n * 60 + int(x)
        return n
    out = []
    # the light model sometimes returns a passage about something else, or one saying "no mention of Morocco"
    found = [p for p in found if NAMED.search(p["quote"] + " " + p.get("about", "")) and not re.search("لا يوجد|لا يذكر|لم يذكر|لا ذكر|دون ذكر", p.get("about", ""))]
    for p in sorted(found, key=lambda p: sec(p["start"])):
        a, b, talk = sec(p["start"]), max(sec(p["start"]), sec(p["end"])), bool(p.get("talk"))
        if out and a - out[-1]["end"] <= gap:
            o = out[-1]
            if talk and not o["talk"]:
                o.update(at=a, quote=p["quote"][:260], about=p.get("about", ""))
            o.update(end=max(o["end"], b), talk=o["talk"] or talk)
        else:
            out.append({"at": a, "end": b, "talk": talk, "quote": p["quote"][:260], "about": p.get("about", "")})
    for o in out:
        o["n"] = min(12, 3 + (o["end"] - o["at"]) // 15) if o["talk"] else 1
    return sorted(out, key=lambda p: -p["n"])[:4]


def load(p, d):
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return d


def grams(text):
    """Every run of 4 words, spelling evened out: two captions of the same speech share dozens, different talks share almost none."""
    t = re.sub("[\u064b-\u0652\u0640]", "", re.sub("[أإآ]", "ا", text)).replace("ة", "ه").replace("ى", "ي")
    w = re.findall(r"\w+", t)
    return {tuple(w[k:k + 4]) for k in range(len(w) - 3)}


def trace(videos, folder, s, now, fetch, refused, pause=PAUSE):
    """The exact exam. videos: his new ones {id: {title, published}}. Is his clip cut from a show we had already listened to? Fills s['his']."""
    his = s.setdefault("his", {})
    shows = None
    for i, v in sorted(videos.items(), key=lambda x: x[1]["published"], reverse=True)[:4]:
        if i in his or v["published"] < s["since"] or time.time() < s["until"]:
            continue
        try:
            g = grams(" ".join(x for _, x in fetch(i)))
        except Exception as e:
            refused(e)
            continue                # his captions can come hours after the video
        if not g:
            continue
        shows = shows or {f.stem: grams(f.read_text(encoding="utf-8")) for f in folder.glob("*.txt")}
        n, k = max(((len(g & w), k) for k, w in shows.items()), default=(0, ""))
        hit = n >= 40
        if not hit:         # shows Gemini heard: we hold only the quotes. Tested: the right show shares 5 to 80, any other 0 or 1
            q = max(((len(g & w), k) for k, w in shows.items() if s["done"].get(k, {}).get("by") == "gemini" and len(g & w) >= max(5, .2 * len(w))), default=None)
            if q:
                (n, k), hit = q, True
        his[i] = {"title": v["title"], "published": v["published"], "words": len(g), "shared": n, "show": k if hit else "", "show_title": s["done"].get(k, {}).get("title", "") if hit else "",
                  "before": bool(hit and s["done"].get(k, {}).get("asked", "9") < v["published"])}
        time.sleep(pause)


def passages(snips, gap=75):
    """[[second, text], ...] -> the moments where Morocco is named, longest talk first: [{at, n, quote}]"""
    out = []
    for k, (t, x) in enumerate(snips):
        n = len(MOROCCO.findall(x))
        if not n:
            continue
        if out and t - out[-1]["end"] <= gap:
            out[-1]["n"] += n
            out[-1]["end"] = t
        else:
            out.append({"at": int(snips[max(0, k - 2)][0]), "end": t, "n": n, "quote": " ".join(y for _, y in snips[max(0, k - 1):k + 5])[:260]})
    return sorted(({**p, "end": int(p["end"])} for p in out), key=lambda p: -p["n"])[:4]


def captions(vid):
    """Arabic captions of one video -> [[second, text]], [] when it has none. Raises when YouTube refuses."""
    from youtube_transcript_api import YouTubeTranscriptApi
    tracks = list(YouTubeTranscriptApi().list(vid))
    pick = [t for t in tracks if t.language_code.startswith("ar")] or tracks
    return [[round(s.start), s.text.replace("\n", " ")] for s in pick[0].fetch().snippets] if pick else []


def listen(best, his, path, now, fetch=captions, service=None, gemini=None):
    """Adds 'heard' to the clips we listened to, and moves them up or down. Returns one line for the log."""
    s = load(path, {"done": {}, "until": 0, "strikes": 0})
    other = load(TRACKER, {})
    folder = path.parent / "heard"
    folder.mkdir(exist_ok=True)

    def keep(c, snips):
        s["done"][c["id"]] = {"asked": now.isoformat(), "title": f"{c['channel']}: {c['title']}", "found": passages(snips), "words": bool(snips)}
        (folder / (c["id"] + ".txt")).write_text(" ".join(x for _, x in snips), encoding="utf-8")

    def refused(e):
        if not re.search("Block|TooMany|Request|HTTP|Connection", type(e).__name__):
            return False
        s["until"] = time.time() + WAIT_H[min(s["strikes"], len(WAIT_H) - 1)] * 3600
        s["strikes"] += 1
        return True
    todo = []
    for c in best:
        if c.get("site") or c["country"] in ("WEB", "PEER", "MA") or c["id"] in s["done"] or c.get("age_h", 0) > 48:
            continue
        t = other.get(c["id"])
        if isinstance(t, dict) and t.get("snips"):
            keep(c, t["snips"])
        else:
            todo.append(c)
    new = 0
    s.setdefault("since", now.isoformat())
    later = s["later"] = {k: t for k, t in s.get("later", {}).items() if t > time.time()}      # no captions yet: YouTube needs an hour or more after the upload
    # few free reads: short clips first (3 of his 4 proven sources), then Extra Time (the 4th), whole shows last
    todo = sorted((c for c in todo if c["id"] not in later), key=turn)

    def empty(c):
        if c.get("age_h", 99) < 10:
            later[c["id"]] = time.time() + 5400
        else:
            s["done"][c["id"]] = {"asked": now.isoformat(), "title": c["title"], "found": [], "words": False}
    sv, day = service or Service(), f"{now:%Y-%m-%d}"
    gday = f"{now - timedelta(hours=8):%Y-%m-%d}"        # Google's free day starts at midnight in California
    if s.get("gemini", {}).get("day") != gday:
        s["gemini"] = {"day": gday, "seconds": 0, "shows": 0, "off": {}}
    gem, start = gemini or Gemini(s["gemini"]), time.time()
    on = gem.ready()
    for c in todo[:GEM_RUN] if on else []:
        if time.time() - start > GEM_SECONDS or not gem.ready():
            break
        if c.get("live") and c.get("age_h", 99) < 3:
            continue                                     # may still be on air
        x = gem.read(c["id"])
        if x is None:
            break
        if x == "bad":
            empty(c)
            continue
        s["done"][c["id"]] = {"asked": now.isoformat(), "title": f"{c['channel']}: {c['title']}", "found": spoken(x), "words": True, "by": "gemini"}
        (folder / (c["id"] + ".txt")).write_text(" ".join(p["quote"] for p in x), encoding="utf-8")
        s["gemini"]["shows"] += 1
        new += 1
        path.write_text(json.dumps(s, ensure_ascii=False), encoding="utf-8")       # nothing lost if the window closes
    todo = [c for c in todo if c["id"] not in s["done"] and c["id"] not in later]
    used = s["service"] = s["service"] if s.get("service", {}).get("day") == day else {"day": day, "n": 0}
    if sv.paid or time.time() < s["until"]:
        ours = [i for i, v in his.items() if v["published"] >= s["since"] and i not in s.get("his", {}) and i not in later][:4] if sv.paid or on else []
        n = sv.budget(used["n"])
        ours = ours[:n]
        pick = [] if on and not sv.paid else [c for c in todo if sv.paid or not c.get("rest")][:n - len(ours)]       # Gemini listens: keep the few free reads for his own videos, the exam
        with ThreadPoolExecutor(4) as ex:
            got = dict(zip(ours + [c["id"] for c in pick], ex.map(sv.read, ours + [c["id"] for c in pick])))
        used["n"] += len(got)
        for c in pick:
            x = got[c["id"]]
            if x:
                keep(c, x)
                new += 1
            elif x is not None:
                empty(c)
        for i in ours:
            if not got[i]:
                later[i] = time.time() + 5400
        until, s["until"] = s["until"], 0
        trace({i: his[i] for i in ours if got[i]}, folder, s, now, got.get, refused, 0)
        s["until"] = until
        todo = [c for c in todo if c["id"] not in s["done"] and c["id"] not in later]
    if not sv.paid:
        trace(his, folder, s, now, fetch, refused)
    s["plan"] = {"paid": sv.paid, "left": sv.left, "today": used["n"], "why": sv.why, "waiting": len(todo), "gemini": bool(gem.key), "gem_today": s["gemini"]["shows"], "gem_h": round(s["gemini"]["seconds"] / 3600, 1), "gem_why": gem.why}
    for c in [] if sv.paid or on else [c for c in todo if not c.get("rest")][:PER_RUN]:
        if time.time() < s["until"]:
            break
        try:
            x = fetch(c["id"])
            if x:
                keep(c, x)
            else:
                empty(c)
            s["strikes"], new = 0, new + bool(x)
        except Exception as e:
            if refused(e):
                break
            empty(c)
        time.sleep(PAUSE)
    for c in best:
        d = s["done"].get(c["id"])
        if not d:
            continue
        n = max((p["n"] for p in d["found"]), default=0)      # names in one go: a passing word is not a talk about Morocco
        c["heard"] = {"n": n, "words": d.get("words", True), "found": d["found"]}
        if d.get("words", True):
            c["score"] = max(0, min(100, c["score"] + (min(45, 12 + 4 * n) if n >= 3 else 5 if n == 2 else -20)))
    best.sort(key=lambda c: -c["score"])
    s["done"] = {k: v for k, v in s["done"].items() if (now - datetime.fromisoformat(v["asked"])).days < 6}
    for f in folder.glob("*.txt"):
        if f.stem not in s["done"]:
            f.unlink()
    path.write_text(json.dumps(s, ensure_ascii=False), encoding="utf-8")
    left = max(0, (s["until"] - time.time()) / 3600)
    return f"{new} new shows read, {len(s['done'])} in memory, {len([c for c in todo if c['id'] not in s['done']])} waiting; Gemini: {s['gemini']['shows'] if gem.key else 'no key'} shows, {s['gemini']['seconds'] / 3600:.1f} h today {gem.why}; service: {'paid' if sv.paid else 'free'} plan, {sv.left} credits left, {used['n']} used today {sv.why}" + (f"; YouTube refused, next try in {left:.1f} h" if left else "")
