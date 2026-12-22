"""Short clips of followed people and outlets on TikTok and Instagram. Reads only the public "embed" pages both sites offer for showing a profile
on another website: no login, no key, no cookies, no download. TikTok shows about the last 10 videos, Instagram the last 6 posts.
When yt-dlp and curl_cffi are installed, TikTok gives the last 30 videos instead; the embed page stays as the fallback."""
import json, re, threading, time, urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path

UA = {"User-Agent": "Mozilla/5.0"}
IDS = Path(__file__).resolve().parent.parent / "data" / "tiktok_ids.json"      # account name -> the id yt-dlp lists videos by
LOCK = threading.Lock()


def page(u):
    return urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=20).read().decode("utf-8", "replace")


def tiktok(user, h=None):
    h = h or page(f"https://www.tiktok.com/embed/@{user}")
    m = re.search(r'<script id="__FRONTITY_CONNECT_STATE__"[^>]*>(.*?)</script>', h, re.S)
    if not m:
        raise RuntimeError("no embed data")
    data = json.loads(m[1])["source"]["data"]
    box = next((v for k, v in data.items() if k.startswith("/embed/@") and isinstance(v, dict)), {})
    out = []
    for v in box.get("videoList") or []:
        out.append({"id": "tt_" + v["id"], "title": v.get("desc") or "", "views": int(v.get("playCount") or 0), "published": datetime.fromtimestamp(int(v["id"]) >> 32, timezone.utc).isoformat(),      # the id holds the upload time
                    "url": f"https://www.tiktok.com/@{user}/video/{v['id']}", "thumb": v.get("coverUrl") or "", "site": "TikTok"})
    return out


def ytdlp(**extra):
    from yt_dlp import YoutubeDL
    from yt_dlp.networking.impersonate import ImpersonateTarget
    return YoutubeDL({"quiet": True, "no_warnings": True, "noprogress": True, "socket_timeout": 20, "impersonate": ImpersonateTarget("chrome"), "logger": Quiet(), **extra})


class Quiet:
    def debug(self, m): pass
    warning = error = debug


def tiktok_long(user, recent):
    """The last 30 videos through yt-dlp. `recent`: the embed page's videos, used once to learn the account's id."""
    with LOCK:
        ids = json.loads(IDS.read_text(encoding="utf-8")) if IDS.exists() else {}
    sec = ids.get(user)
    if not sec:
        sec = ytdlp().extract_info(max(recent, key=lambda v: v["id"])["url"], download=False)["channel_id"]      # newest: old pinned videos are often refused
        with LOCK:
            ids = json.loads(IDS.read_text(encoding="utf-8")) if IDS.exists() else {}
            IDS.parent.mkdir(parents=True, exist_ok=True)
            IDS.write_text(json.dumps({**ids, user: sec}, indent=1), encoding="utf-8")
    info = ytdlp(extract_flat=True, playlistend=30).extract_info("tiktokuser:" + sec, download=False)
    return [{"id": "tt_" + v["id"], "title": v.get("title") or v.get("description") or "", "views": int(v.get("view_count") or 0), "published": datetime.fromtimestamp(int(v["id"]) >> 32, timezone.utc).isoformat(),
             "url": f"https://www.tiktok.com/@{user}/video/{v['id']}", "thumb": (v.get("thumbnails") or [{}])[-1].get("url", ""), "site": "TikTok"} for v in info["entries"]]


def tiktok_best(user):
    recent = tiktok(user)
    try:
        longer = tiktok_long(user, recent) if recent else []
    except Exception:       # not installed, or TikTok refused: the embed page is enough
        longer = []
    seen = {v["id"] for v in longer}
    return longer + [v for v in recent if v["id"] not in seen]


def instagram(user, h=None):
    h = h or page(f"https://www.instagram.com/{user}/embed/")
    m = re.search(r'"contextJSON":"((?:[^"\\]|\\.)*)"', h)
    if not m:
        raise RuntimeError("no embed data")
    out, d = [], json.loads(json.loads('"' + m[1] + '"'))

    def walk(o):
        if isinstance(o, dict):
            if "shortcode" in o and "taken_at_timestamp" in o:
                return out.append(o)
            o = list(o.values())
        for x in o if isinstance(o, list) else ():
            walk(x)
    walk(d)
    return [{"id": "ig_" + v["shortcode"], "title": " ".join((((v.get("edge_media_to_caption") or {}).get("edges") or [{}])[0].get("node") or {}).get("text", "").split()), "views": int(v.get("video_view_count") or 0),
             "published": datetime.fromtimestamp(v["taken_at_timestamp"], timezone.utc).isoformat(), "url": f"https://www.instagram.com/{'reel' if v.get('is_video') else 'p'}/{v['shortcode']}/", "thumb": v.get("thumbnail_src") or v.get("display_url") or "",
             "site": "Instagram", "video": bool(v.get("is_video"))} for v in out]


def collect(people):
    """people: {name: (country, tiktok user or "", instagram user or "")} -> ([clips], [failed])"""
    jobs = [(n, f, u) for n, (_, t, i) in people.items() for f, u in ((tiktok_best, t), (instagram, i)) if u]
    out, bad = [], []
    with ThreadPoolExecutor(3) as ex:
        for (n, f, u), r in [(j, ex.submit(j[1], j[2])) for j in jobs]:
            try:
                out += [{**v, "channel": n, "short": True, "text": ""} for v in r.result() if v.get("video", True)]
            except Exception as e:
                bad.append(f"{n} {f.__name__.removesuffix('_best')}")
    return out, bad
