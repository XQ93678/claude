"""Watches the TV channels Anas Tube takes his clips from, and rates each upload as "something to answer".

Built 20 Dec 2026 from the screens and captions of his 114 videos of 5-19 Dec. Public YouTube feeds only: no key, no login, no download.
"""
import json, math, re, statistics, subprocess, sys, time, urllib.parse, urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone

# name: (channel id, country). MA = Moroccan: good for the news, not a "foreign clip" to answer
CHANNELS = {
    "El Bilad TV": ("UCfF6CkUvCBleM19CkgNyrYw", "DZ"), "El Bilad Officiel": ("UCqc0fhJa6_Rbk9DVDN9NRHw", "DZ"), "Dzair Tube": ("UCpn-w7_eBQ0kfXREao2iN7Q", "DZ"),
    "AL24": ("UC2TJu-b6OCHIxW-TvoF5NSQ", "DZ"), "Ennahar TV": ("UC57OCoLoU6zAtBdJOmwg2vA", "DZ"), "Echorouk News": ("UCI1x-9TX2eCgrBzZGJLeyNQ", "DZ"),
    "EPTV": ("UCoAqxtPwSGstLWHo4ANgujQ", "DZ"), "DZ News": ("UCfdTVq5jIJNBuvaQYc0Sslw", "DZ"), "Elwatania TV": ("UCrlNcuh-u3CLh_0xIVLz90A", "DZ"),
    "El Hayat TV": ("UCfOU7pvD66X5yVTNIbOhILw", "DZ"), "Elheddaf TV": ("UC9x5Chj61xxpXWgZ376pwjg", "DZ"), "Echamila": ("UC-nIjQhiWbg4Z6V0TlHarXQ", "DZ"),
    "Bounif": ("UCPbjiWaIwWTULeJ1_ljbKpw", "DZ"), "Anouar Malek": ("UCYdLYrneJ2YAwbt3ZewllVw", "DZ"),
    "Mosaique FM": ("UC6y8T-vG9SeQ-FKOCt_o8MA", "TN"), "Sport Mosaique": ("UC0tFnCOms-BMn_GW23O_9Rw", "TN"),
    "i24 Arabic": ("UC4LYR3v6kOIgEjrVARODP3w", "IL"), "Qualita": ("UC4ZNntU3CyEIH8RGH0n_5bw", "IL"),
    "Assahifa (YT)": ("UC3h8RlG2J1vznswTBY07FLw", "MA"), "Hespress (YT)": ("UCvyivffb2WwNKonKiLwVAEQ", "MA"), "Alyaoum24": ("UCPzevQHoZvT3jEfvOXEValw", "MA"),
    "Aldar": ("UCC1pl0Lv6dtncHSXH_P7CRw", "MA"), "Medi1": ("UCfXlL8avQjg74WbRyksr9bQ", "MA"),
    # other creators who had the same clip hours before him (found by searching YouTube for the videos we missed, 20 Dec 2026)
    'تمغربيت 360': ("UCcvYj2YdfXkK3PAsxvGQPhw", "PEER"),
    'SS SPORTS': ("UC0fbpY66jBS7d0TmfjiFQFg", "PEER"),
    'أخبار دزيرية': ("UCakV6c1vqEehan8ZXmLRlQQ", "PEER"),
    'بنالتي سبورت - penalty Sport': ("UCn_Ia0hppkfRaFkT3-UAm8Q", "PEER"),
    'Oualid KEBIR - وليد كبير': ("UCkjUXhhhlqSZUj0F3DAG8sw", "PEER"),
    'SNRTnews': ("UCvtQeUIfmelyvCDMbEPw9vw", "PEER"),
    'العمق المغربي': ("UC67nmHAaEmYiLHjQQm1SXdw", "PEER"),
    'Maghrib Vibes': ("UCIXOkZ0kcYActIIXPLvS4pA", "PEER"),
    'ريفي عياشي ميديا': ("UCCgvZH3n4_eptTy4mm6Fucw", "PEER"),
    'Al Aoula TV': ("UCuSyI3P8JZOD1nPa_pqjutg", "PEER"),
    'الدبلوماسية الوطنية TV': ("UChPz9ltP0dsTknxDEwm12kg", "PEER"),
    'basma tv': ("UC0HdPALT3l-Ue5urkefgq9g", "PEER"),
    'CAP TV': ("UC60oFA4VVcBpLyn5G_CVaFg", "PEER"),
    'ChoufTV Live': ("UCfnCCPHhYZS8SlWiUMI5LHg", "PEER"),
}
FEED = "https://www.youtube.com/feeds/videos.xml?playlist_id="
KEEP = timedelta(days=4)
READ_TEXT = False                # a profile can also look for Morocco in the description (chapters of long shows)
KINDS = ("UULF", "UUSH")      # long videos, shorts; a profile can add UULV = finished live shows

# what his own clips are about (read on his screen, 5-19 Dec 2026): (points, label, pattern)
CLIP = [
 (40, "كيهضرو على المغرب", r"مغرب|مغارب|المخزن|المخازني|مخزن|مروك|المراركة|محمد السادس|السادس|لقجع|بوريطة|الرباط|الصحراء|صحراوي|المينورسو|بوليساريو|maroc|morocc|marrue|lekjaa|mohamm?ed vi"),
 (25, "التراث والزليج", r"زليج|زليدج|قفطان|اليونسكو|اليونيسكو|zellige|caftan"),
 (25, "تبون والنظام", r"تبون|رئيس الجمهورية|شنقريحة|عطاف|العصابة|النظام الجزائري|tebboune"),
 (25, "أزمة أو ندرة", r"حليب|ندرة|طوابير|طابور|قارور|قنين|بوتان|البطاطا|غلاء|الأسعار|أزمة|الدفع الإلكتروني|الدفع الالكتروني|البطاقة الذهبية|طبق شعبي|السيولة|انقطاع|pénurie"),
 (25, "فوضى أو فضيحة", r"فضيحة|فضائح|تسريب|فوضى|شغب|اشتباك|اقتحام|توقيف|احتجاز|اعتداء|طرد|خطير|خطيرة|كارثة|مهزلة|يؤدب|تأديب|غضب|سرقة|إهانة"),
 (25, "إعلام أجنبي على المغرب", r"(?:إعلام|اعلام|صحفي|إعلامي|قناة)\w* ?(?:ال)?(?:مصري|جزائري|تونسي|سنغالي|إسباني|اسباني|فرنسي)|الإعلام المصري|الاعلام المصري|جوائز الكاف"),
 (20, "خصوم المغرب", r"هناوي|بنكيران|ويحمان|الكوفي|بن ?سديرة|أمير ديزاد|أنور مالك|ركاش|راسد"),
 (12, "كورة برا الجزائر", r"موزمبيق|رادس|تونس|تنزانيا|الكاف\b|كأس إفريقيا|كأس أفريقيا|كأس أمم|الفنك الذهبي|مولودية الجزائر|اتحاد العاصمة|لياسما|صيانة"),
 (8, "تصريح", r"شاهد|يرد|رد |قال|صرح|علق|علّق|كيف|عاجل|مباشر من|حصري"),
]
DULL = re.compile(r"أهداف|ملخص|نشرة|أحوال الطقس|وصفة|طبخ|كلمات أغنية|مواقيت|حلقة كاملة|البث المباشر|بث مباشر|الإحماء|تشكيلة|ندوة صحفية|برنامج|التسخينات|highlights|résumé", re.I)

def plain(t):
    """تـ..بون / مغ.رب / الكـ..يان: they break words to avoid filters."""
    t = re.sub(r"[\u064b-\u0652\u0640#_]", lambda m: " " if m[0] in "#_" else "", t)
    return re.sub(r"(?<=[\u0621-\u064a])\.{1,3}\s?(?=[\u0621-\u064a])", "", t)

def topic(title, text=""):
    """(points, labels): what the clip is about. Three best subjects count. text: the description (chapters), read only for the first subject: Morocco."""
    t = plain(title)
    if READ_TEXT and re.search(CLIP[0][2], plain(text), re.I):
        t += " المغرب"
    hit = [(p, l) for p, l, r in CLIP if re.search(r, t, re.I)]
    return sum(sorted((p for p, _ in hit), reverse=True)[:3]) - (20 if DULL.search(t) else 0), [l for _, l in hit]


SOCIAL = {}      # their TikTok and Instagram: {name: (country, tiktok user, instagram user)}, read by social.py
ABROAD, BUSY = {}, ()      # foreign media that cover the whole world: {name: (channel id, country)}; BUSY ones post more than a feed (15 videos) can hold
NAMES_MOROCCO = re.compile(r"$^")


def latest(cid, n=60):
    """The last n uploads of a busy newsroom from its public videos page (no download). Dates are YouTube's own rounding ("3 hours ago")."""
    p = subprocess.run([sys.executable, "-X", "utf8", "-m", "yt_dlp", "--flat-playlist", "--playlist-end", str(n), "--extractor-args", "youtubetab:approximate_date", "--print", "%(id)s|%(timestamp)s|%(view_count)s|%(title)s",
                        f"https://www.youtube.com/channel/{cid}/videos"], capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=60)
    rows = [x.split("|", 3) for x in p.stdout.splitlines() if x.count("|") >= 3]
    if not rows:
        raise RuntimeError("videos page empty")
    return [{"id": i, "title": t, "views": int(v) if v.isdigit() else 0, "published": datetime.fromtimestamp(float(d), timezone.utc).isoformat()} for i, d, v, t in rows if re.fullmatch(r"[\d.]+", d)]


def latest_shorts(cid, seen, n=25):
    """Shorts that name Morocco, from the channel's Shorts page. That page has no dates: read them on the Short itself, only for the new ones."""
    p = subprocess.run([sys.executable, "-X", "utf8", "-m", "yt_dlp", "--flat-playlist", "--playlist-end", str(n), "--print", "%(id)s|%(view_count)s|%(title)s", f"https://www.youtube.com/channel/{cid}/shorts"],
                       capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=60)
    out = []
    for i, v, t in [x.split("|", 2) for x in p.stdout.splitlines() if x.count("|") >= 2]:
        if not NAMES_MOROCCO.search(plain(t)):
            continue
        if i in seen:
            day = seen[i]
        else:
            h = urllib.request.urlopen(urllib.request.Request("https://www.youtube.com/watch?v=" + i, headers={"User-Agent": "Mozilla/5.0"}), timeout=20).read().decode("utf-8", "replace")
            m = re.search(r'"(?:uploadDate|publishDate)":"([^"]+)"', h) or re.search(r'itemprop="(?:uploadDate|datePublished)" content="([^"]+)"', h)
            if not m:
                continue
            d = datetime.fromisoformat(m[1])
            day = seen[i] = (d if d.tzinfo else d.replace(tzinfo=timezone.utc)).isoformat()
        out.append({"id": i, "title": t, "views": int(v) if v.isdigit() else 0, "published": day})
    return out


def collect(read_feed, path):
    """Every channel's last 15 videos and last 15 shorts -> {id: clip}, kept 4 days. Returns (clips, channels that failed)."""
    try:
        old = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        old = {}
    now, bad = datetime.now(timezone.utc), set()
    jobs = [(n, kind, cid) for n, (cid, _) in CHANNELS.items() for kind in KINDS if n not in ABROAD or kind == "UUSH" or (kind == "UULF" and n not in BUSY)]
    for wait, workers in ((0, 8), (4, 4)):       # YouTube answers "503 busy" at random: ask again only for those
        time.sleep(wait if jobs else 0)
        again = []
        with ThreadPoolExecutor(workers) as ex:
            for (n, kind, cid), f in [(j, ex.submit(read_feed, FEED + j[1] + j[2][2:])) for j in jobs]:
                try:
                    for v in f.result():
                        old[v["id"]] = {**v, "text": v.get("text", "") if READ_TEXT else "", "channel": n, "short": kind == "UUSH", **({"live": True} if kind == "UULV" else {})}
                except Exception as e:
                    if "404" not in str(e):
                        again.append((n, kind, cid))
                    elif kind == "UULF":       # a channel without shorts has no shorts feed
                        bad.add(n)
        jobs = again
    dates = path.with_name("short_dates.json")
    try:
        seen = json.loads(dates.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        seen = {}
    with ThreadPoolExecutor(4) as ex:       # feed still refused: read the channel's own page instead
        tries = [(n, kind, ex.submit(latest, cid, 15) if kind == "UULF" else ex.submit(latest_shorts, cid, seen)) for n, kind, cid in jobs if kind == "UULF" or (kind == "UUSH" and n in ABROAD)]
        for n, kind, f in tries:
            try:
                for v in f.result():
                    old[v["id"]] = {"channel": n, "short": kind == "UUSH", "text": "", **v, **{k: x for k, x in old.get(v["id"], {}).items() if k != "views"}}
            except Exception:
                bad.add(n)
    dates.write_text(json.dumps(seen), encoding="utf-8")
    with ThreadPoolExecutor(4) as ex:
        for n, f in [(n, ex.submit(latest, ABROAD[n][0])) for n in BUSY]:
            try:
                for v in f.result():
                    old[v["id"]] = {"channel": n, "short": False, "text": "", **v, **{k: x for k, x in old.get(v["id"], {}).items() if k != "views"}}
            except Exception:
                bad.add(n)
    if SOCIAL:
        import social
        more, lost = social.collect(SOCIAL)
        bad |= set(lost)
        for v in more:
            if NAMES_MOROCCO.search(plain(v["title"])):
                old[v["id"]] = {**v, "views": max(v["views"], old.get(v["id"], {}).get("views", 0))}
    known = {n for n in (*CHANNELS, *SOCIAL)}
    old = {k: v for k, v in old.items() if now - datetime.fromisoformat(v["published"]) < KEEP and v["channel"] in known}
    for n in ABROAD:            # keep only what names Morocco, but remember the channel's normal speed first
        mine = [v for v in old.values() if v["channel"] == n and not v.get("site")]
        speed = [v["views"] / max(1, (now - datetime.fromisoformat(v["published"])).total_seconds() / 3600) for v in mine]
        for v in mine:
            if not NAMES_MOROCCO.search(plain(v["title"])):
                del old[v["id"]]
            elif len(speed) >= 8:
                v["base"] = round(max(1, statistics.median(speed)), 1)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(old, ensure_ascii=False), encoding="utf-8")
    tmp.replace(path)
    return old, sorted(bad)


def rank(clips, brain, toks, his, hours=48, now=None, floor=20):
    """Best clips to answer first. `his`: [(title, date)] of Anas Tube's videos, to flag what he already did."""
    now = now or datetime.now(timezone.utc)
    age = lambda v: max(1, (now - datetime.fromisoformat(v["published"])).total_seconds() / 3600)
    usual = {}
    for v in clips.values():
        usual.setdefault(v["channel"] + v.get("site", ""), []).append(v["views"] / age(v))
    usual = {c: max(statistics.median(x), 1) for c, x in usual.items()}
    rows = []
    for v in clips.values():
        h = age(v)
        pts, labels = topic(v["title"], v.get("text", ""))
        if h > hours or pts < floor:
            continue
        vph = v["views"] / h
        heat = min(25, round(8 * math.log10(1 + vph / 30))) if v.get("found") else max(0, min(25, round(7 * math.log2(vph / (v.get("base") or usual[v["channel"] + v.get("site", "")]) + .01))))
        rows.append({"id": v["id"], "title": v["title"], "channel": v["channel"], "country": "WEB" if v.get("found") else CHANNELS[v["channel"]][1] if v["channel"] in CHANNELS else SOCIAL.get(v["channel"], ("?",))[0], "short": v["short"], "live": v.get("live", False), "followed": v["channel"] in ABROAD or bool(v.get("site")), **{k: v[k] for k in ("site", "url", "thumb") if k in v},
                     "views": v["views"], "vph": round(vph), "age_h": round(h, 1), "heat": heat, "score": min(100, pts + heat), "labels": labels, "keys": toks(plain(v["title"])), "same": []})
    rows.sort(key=lambda r: (-r["score"], r["age_h"]))
    out = []
    for r in rows:      # the same moment on another channel: keep the best one, list the others under it
        twin = next((o for o in out if brain.sim(r["keys"], o["keys"]) >= .5), None)
        if twin:
            twin["same"].append({k: r[k] for k in ("id", "title", "channel", "views", "url", "site") if k in r})
            continue
        s, t = max(((brain.covers(toks(t), [r["keys"]]), t) for t, d in his if d > now - timedelta(hours=r["age_h"] + 2)), default=(0, ""))
        r["his"] = t if s >= .35 else ""
        out.append(r)
    for r in out:
        del r["keys"]
    return out


# ---------- what is going around on YouTube today: most of his clips come from small pages, never the same one twice
VIRAL = ["الجزائريين المغرب", "الزليج الجزائري", "الزليج المغربي", "فضيحة الجزائر", "الجزائر طوابير", "قارورة الغاز الجزائر", "البطاطا الجزائر", "الحليب الجزائر", "تبون تصريح",
         "أمير ديزاد", "بن سديرة", "الإعلام الجزائري المغرب", "الإعلام المصري المغرب", "الإعلام الإسباني المغرب", "هناوي بنكيران", "البوليساريو تندوف", "المينورسو",
         "رياض مزور", "الصناعة العسكرية المغرب", "لقجع", "بوريطة", "عمر هلال", "عطاف المغرب", "الجيش المغربي", "مونديال 2030 المغرب", "جزائري مغربي مضحك", "القفطان المغربي", "الجزائر النيجر موريتانيا"]
NUM = {"ألف": 1e3, "آلاف": 1e3, "مليون": 1e6, "ملايين": 1e6}


def _walk(o, key):
    if isinstance(o, dict):
        if key in o:
            yield o[key]
        for v in o.values():
            yield from _walk(v, key)
    elif isinstance(o, list):
        for v in o:
            yield from _walk(v, key)


def _hours(when):
    n = int((re.findall(r"\d+", when) or ["2" if re.search("ساعتين|دقيقتين|يومين", when) else "1"])[0])
    return n / 60 if "دقيق" in when or "دقائق" in when else n if "ساع" in when else n * 24 if re.search("يوم|أيام", when) else .1


def _views(t):
    m = re.search(r"([\d.,٫]+)\s*(ألف|آلاف|مليون|ملايين)?", t)
    if not m:
        return 0
    return int(float(m[1].replace(",", "").replace("٫", ".")) * NUM[m[2]]) if m[2] else int(re.sub(r"\D", "", m[1]) or 0)


def viral_search(get, q, kind):
    """Uploads of the last 24 h for these words. kind: 'AB' = videos, 'AJ' = Shorts."""
    h = get("https://www.youtube.com/results?hl=ar&gl=MA&search_query=" + urllib.parse.quote(q) + "&sp=EgQIAh" + kind)
    m = re.search(r"var ytInitialData = (\{.*?\});</script>", h, re.S)
    if not m:
        raise RuntimeError("no results page")
    d, out = json.loads(m[1]), []
    for v in _walk(d, "videoRenderer"):
        own = (v.get("ownerText") or {}).get("runs") or [{}]
        when = (v.get("publishedTimeText") or {}).get("simpleText", "")
        if when:
            out.append({"id": v["videoId"], "title": "".join(x["text"] for x in v["title"]["runs"]), "channel": own[0].get("text", "?"), "views": _views((v.get("viewCountText") or {}).get("simpleText", "")),
                        "hours": _hours(when), "short": "/shorts/" in json.dumps(v),
                        **({"cid": own[0].get("navigationEndpoint", {}).get("browseEndpoint", {}).get("browseId", "")} if NOT_FROM else {})})
    for v in _walk(d, "shortsLockupViewModel"):
        i, a = re.search(r'"videoId": "([\w-]{11})"', json.dumps(v)), v.get("accessibilityText", "")
        m = re.match(r"(.*), ([^,]*مشاهد[^,]*), ([^,]*?)(?: - .*)?$", a, re.S)
        if i and m:
            out.append({"id": i[1], "title": m[1], "channel": "شورت", "views": _views(m[2]), "hours": _hours(m[3]), "short": True})
    return out


NOT_TALK = re.compile(r"$^")   # and by its title or channel name: the dialect of that country (Shorts give no channel)
NOT_FROM = ""          # a profile can drop found videos whose channel says it is from this country
HOME_NAMES = re.compile(r"مغرب|مغاربة|maroc|morocco|maghrib|maghreb", re.I)      # unknown country but a name like this: theirs, not foreign


def _foreign(get, clips, path):
    """Drop found videos of NOT_FROM channels. Each channel's country is read once from its about page and kept."""
    try:
        known = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        known = {}

    def country(cid):
        try:
            m = re.search(r'"country":"([^"]+)"', get(f"https://www.youtube.com/channel/{cid}/about?hl=en"))
            return m[1] if m else ""
        except Exception:
            return None

    ask = list({v["cid"] for v in clips.values() if v.get("cid") and v["cid"] not in known})[:150]
    with ThreadPoolExecutor(6) as ex:
        known.update({c: r for c, r in zip(ask, ex.map(country, ask)) if r is not None})
    path.write_text(json.dumps(known), encoding="utf-8")
    return {k: v for k, v in clips.items() if known.get(v.get("cid")) != NOT_FROM and not (not known.get(v.get("cid")) and HOME_NAMES.search(v.get("channel", "")))
            and not NOT_TALK.search(v.get("channel", "")) and not NOT_TALK.search(v["title"])}


def viral(get, path, every=1500):
    """All VIRAL searches, at most once per 25 minutes, 4 at a time -> {id: clip}. Returns (clips, failed searches)."""
    now = datetime.now(timezone.utc)
    try:
        old = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        old = {"asked": "2000-01-01T00:00:00+00:00", "clips": {}}
    bad = 0
    if (now - datetime.fromisoformat(old["asked"])).total_seconds() > every:
        with ThreadPoolExecutor(4) as ex:
            for f in [ex.submit(viral_search, get, q, k) for q in VIRAL for k in ("AB", "AJ")]:
                try:
                    for v in f.result():
                        o = old["clips"].get(v["id"])
                        pub = o["published"] if o else (now - timedelta(hours=v.pop("hours"))).isoformat()
                        v.pop("hours", None)
                        old["clips"][v["id"]] = {**v, "published": pub, "found": (o or {}).get("found") or now.isoformat()}
                except Exception:
                    bad += 1
        old["asked"] = now.isoformat()
        old["clips"] = {k: v for k, v in old["clips"].items() if now - datetime.fromisoformat(v["published"]) < timedelta(days=2)}
        path.write_text(json.dumps(old, ensure_ascii=False), encoding="utf-8")
    if NOT_FROM:
        return _foreign(get, old["clips"], path.with_name("countries.json")), bad
    return old["clips"], bad
