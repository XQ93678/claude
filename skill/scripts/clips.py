"""Find NON-Moroccan YouTube videos about a story, to react to.

Usage: python -I clips.py "query 1" "query 2" ... [--when today|week|month] [--max 25]
Give 4-8 short queries: Arabic, French, English, Spanish; names of the people involved.
Reads public YouTube search pages: no key, no login, no download.
"""
import argparse, json, re, sys, urllib.parse, urllib.request
from concurrent.futures import ThreadPoolExecutor

sys.stdout.reconfigure(encoding="utf-8")
SP = {"today": "EgQIAhAB", "week": "EgQIAxAB", "month": "EgQIBBAB"}
H = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/130 Safari/537.36", "Accept-Language": "en-US,en"}


def get(u):
    return urllib.request.urlopen(urllib.request.Request(u, headers=H), timeout=25).read().decode("utf-8", "replace")


def walk(o):
    if isinstance(o, dict):
        if "videoRenderer" in o:
            yield o["videoRenderer"]
        for v in o.values():
            yield from walk(v)
    elif isinstance(o, list):
        for v in o:
            yield from walk(v)


def search(q, when):
    h = get("https://www.youtube.com/results?hl=en&search_query=" + urllib.parse.quote(q) + "&sp=" + SP[when])
    m = re.search(r"var ytInitialData = (\{.*?\});</script>", h, re.S)
    if not m:
        raise RuntimeError("no results data in the page")
    out = []
    for v in walk(json.loads(m[1])):
        own = (v.get("ownerText") or {}).get("runs") or [{}]
        out.append({"id": v["videoId"], "title": "".join(r["text"] for r in v["title"]["runs"]), "channel": own[0].get("text", "?"),
                    "cid": own[0].get("navigationEndpoint", {}).get("browseEndpoint", {}).get("browseId", ""),
                    "when": (v.get("publishedTimeText") or {}).get("simpleText", "live?"), "len": (v.get("lengthText") or {}).get("simpleText", ""),
                    "views": (v.get("viewCountText") or {}).get("simpleText", "")})
    return out


def country(cid):
    try:
        m = re.search(r'"country":"([^"]+)"', get(f"https://www.youtube.com/channel/{cid}/about?hl=en"))
        return m[1] if m else "unknown"
    except Exception:
        return "unknown"


ap = argparse.ArgumentParser()
ap.add_argument("queries", nargs="+")
ap.add_argument("--when", choices=SP, default="week")
ap.add_argument("--max", type=int, default=25)
ap.add_argument("--json", action="store_true", help="machine output, used by whattheysay/radar/app.py")
a = ap.parse_args()
found, errors = {}, []
with ThreadPoolExecutor(8) as ex:
    for q, f in [(q, ex.submit(search, q, a.when)) for q in a.queries]:
        try:
            for v in f.result():
                found.setdefault(v["id"], {**v, "hits": 0})["hits"] += 1
        except Exception as e:
            errors.append(f"{q}: {e}")
    # keep videos whose title shares a word with a query (YouTube pads results with unrelated videos)
    words = {w.lower() for q in a.queries for w in re.findall(r"\w{4,}", q)}
    vids = [v for v in found.values() if v["hits"] > 1 or any(w in v["title"].lower() for w in words)]
    cs = {c: ex.submit(country, c) for c in {v["cid"] for v in vids if v["cid"]}}
    for v in vids:
        v["country"] = cs[v["cid"]].result() if v["cid"] else "unknown"
ABOUT = re.compile("المغرب|مغربي|المغاربة|الصحراء|البوليساريو|maroc|marruecos|marroqu|morocc|sahara|sáhara|polisario", re.I)
for v in vids:      # best match first: shared words, then a title that names Morocco or the Sahara
    v["rel"] = sum(w in v["title"].lower() for w in words) + 2 * bool(ABOUT.search(v["title"]))
keep = sorted((v for v in vids if v["country"] != "Morocco"), key=lambda v: (-v["rel"], -v["hits"]))
if a.json:
    print(json.dumps({"videos": keep[: a.max], "removed": len(vids) - len(keep), "errors": errors}, ensure_ascii=False))
    sys.exit()
print(f"{len(keep)} non-Moroccan videos ({len(vids) - len(keep)} Moroccan ones removed)")
for v in keep[: a.max]:
    print(f"[{v['country']}] {v['channel']} | {v['when']} | {v['len']} | {v['views']}\n   {v['title']}\n   https://youtu.be/{v['id']}")
print("'unknown' = the channel doesn't state its country: check that it isn't Moroccan.")
if errors:
    print("FAILED:", "; ".join(errors))
