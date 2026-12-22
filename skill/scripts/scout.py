"""News radar of one channel (Anas Tube, or any file in profiles/): fetch dated headlines, rate them 0-100, check who already covered them.

Usage: python -I scout.py [--channel anastube|globalspo] [--hours 24] [--top 25] [--find "word word"]
Public RSS feeds only: no API key, no login. Takes about 10-20 s.
Scores are a FIRST SORT from headlines. Read the article before trusting a story.
"""
import argparse, email.utils, html, importlib, json, math, re, sys, threading, time, urllib.error, urllib.parse, urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import clipwatch

sys.stdout.reconfigure(encoding="utf-8")
DATA = Path(__file__).resolve().parent.parent / "data"
MA = timezone(timedelta(hours=1))
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"}


def gnews(q, lang, country):
    return ("https://news.google.com/rss/search?q=" + urllib.parse.quote(q + " when:3d")
            + f"&hl={lang}&gl={country}&ceid={country}:{lang}")


YT = "https://www.youtube.com/feeds/videos.xml?channel_id="
# name: (url, side)   side: MA = Moroccan, DZ = Algerian, ES/FR/INT = foreign
FEEDS = {
    "Assahifa": ("https://assahifa.com/feed", "MA"),
    "Hespress": ("https://www.hespress.com/feed", "MA"),
    "Al3omk": ("https://al3omk.com/feed", "MA"),
    "Barlamane": ("https://www.barlamane.com/feed/", "MA"),
    "Akhbarona": ("https://www.akhbarona.com/feed/index.rss", "MA"),
    "Yabiladi": ("https://www.yabiladi.com/rss/news.xml", "MA"),
    "Medias24": ("https://www.medias24.com/feed", "MA"),
    "Echorouk": ("https://www.echoroukonline.com/feed", "DZ"),
    "Ennahar": ("https://www.ennaharonline.com/feed/", "DZ"),
    "El Bilad": ("https://www.elbilad.net/feed", "DZ"),
    "TSA": ("https://www.tsa-algerie.com/feed/", "DZ"),
    "GN Polisario": (gnews("البوليساريو", "ar", "MA"), "INT"),
    "GN Sahara": (gnews("الصحراء المغربية", "ar", "MA"), "INT"),
    "GN Army": (gnews("الجيش المغربي OR القوات المسلحة الملكية", "ar", "MA"), "INT"),
    "GN King": (gnews("الملك محمد السادس", "ar", "MA"), "INT"),
    "GN Tebboune": (gnews("تبون المغرب", "ar", "MA"), "INT"),
    "GN Bourita": (gnews("بوريطة", "ar", "MA"), "INT"),
    "GN Zellij": (gnews("الزليج المغربي", "ar", "MA"), "INT"),
    "GN Israel": (gnews("المغرب إسرائيل", "ar", "MA"), "INT"),
    "GN Algerian media": (gnews("الإعلام الجزائري المغرب", "ar", "MA"), "INT"),
    "GN Algerian army": (gnews("شنقريحة OR الجيش الجزائري", "ar", "MA"), "INT"),
    "GN Algeria crisis": (gnews("الجزائر أزمة OR ندرة OR فضيحة OR غضب", "ar", "MA"), "INT"),
    "GN Algeria football": (gnews("المنتخب الجزائري OR جماهير الجزائر OR الكاف الجزائر", "ar", "MA"), "INT"),
    "GN World Cup": (gnews("المغرب مونديال 2030", "ar", "MA"), "INT"),
    "GN France (ar)": (gnews("المغرب فرنسا", "ar", "MA"), "INT"),
    "GN Spain (ar)": (gnews("المغرب إسبانيا", "ar", "MA"), "INT"),
    "GN Mauritania": (gnews("موريتانيا البوليساريو OR الجزائر OR المغرب", "ar", "MA"), "INT"),
    # blind spots found by checking his 114 videos of 5-19 Dec 2026
    "GN Arms": (gnews("المغرب غواصات OR هيمارس OR أباتشي OR مقاتلات OR صواريخ OR درون", "ar", "MA"), "INT"),
    "GN Algeria allies": (gnews("كوبا OR الصومال OR فنزويلا OR موزمبيق", "ar", "MA"), "INT"),
    "GN Gibraltar Ceuta": (gnews("جبل طارق OR سبتة OR مليلية", "ar", "MA"), "INT"),
    "GN Spanish football": (gnews("لوزان OR الاتحاد الإسباني لكرة القدم OR نهائي مونديال 2030 OR رئاسة الفيفا", "ar", "MA"), "INT"),
    "GN F-35": (gnews("إف-35 OR إس-400", "ar", "MA"), "INT"),
    "GN Industry": (gnews("رياض مزور OR الصناعة المغربية OR الصناعة الدفاعية المغرب", "ar", "MA"), "INT"),
    "GN Ghali": (gnews("إبراهيم غالي OR زعيم البوليساريو OR قيادات البوليساريو", "ar", "MA"), "INT"),
    "GN Algeria projects": (gnews("غار جبيلات OR الفنك الذهبي OR وكالة الاستثمار الجزائرية OR فضيحة الجزائر OR طوابير الجزائر", "ar", "MA"), "INT"),
    "GN Morocco pride": (gnews("المغرب اليونسكو OR ملعب الرباط OR جائزة عالمية المغرب OR القوات الخاصة المغربية", "ar", "MA"), "INT"),
    "GN Spain army": (gnews("Marruecos Robles OR submarinos OR HIMARS OR Corea OR armamento", "es", "ES"), "ES"),
    "GN Spain": (gnews("Marruecos", "es", "ES"), "ES"),
    "GN France": (gnews("Maroc Algérie", "fr", "FR"), "FR"),
}
# his subjects, one plain search each: long OR searches drop most headlines. Half of the videos we missed had a headline in one of these (20 Dec 2026)
BEATS = {n: gnews(n, "ar", "MA") for n in (
    "عمر هلال", "عطاف", "المينورسو", "لقجع", "رياض مزور", "الحموشي", "بنكيران", "الفيفا المغرب ملعب", "موريتانيا المغرب", "موريتانيا الجزائر", "أزواد الجزائر", "النيجر الجزائر",
    "الصناعة الدفاعية المغرب", "كوريا الجنوبية المغرب", "المغرب إسرائيل تعاون عسكري", "القوات المسلحة الملكية", "هيمارس المغرب", "صفقة أسلحة المغرب", "الزليج الجزائر", "الجزائر شركات انسحاب",
    "البطاطا الجزائر", "قارورات الغاز الجزائر", "فضيحة الجزائر", "مدرب المنتخب الجزائري", "الإمارات الجزائر", "الصحافة الإسبانية المغرب", "كتالونيا", "البرتغال المغرب")}
# what people watch on YouTube right now: the same stories, with views
YTQ = ["المغرب", "المغرب الجزائر", "البوليساريو", "تبون", "الاعلام الجزائري المغرب", "المغرب اسرائيل", "الصحراء المغربية", "الجيش المغربي",
       "الملك محمد السادس", "المغرب فرنسا", "المغرب اسبانيا", "المنتخب الجزائري", "الجزائر فضيحة", "المخزن"]
ME = "Anas Tube"      # the channel we want to beat; use() changes it
WATCHED = {"Anas Tube": "UCC74MjISiZNJOFzEOnKq7RQ", "Nawfal (almo9awil521)": "UCZCP8X9CMaeWMTGR-7EcsjQ"}

# (category, points /25, pattern). Order matters: first match wins. Points come from references/channel-profile.md
CATS = [
    ("football", 11, r"كأس|منتخب|الكاف\b|لاعب|مدرب|مباراة|فيفا|مونديال|كرة القدم|لقجع|mundial|fútbol|futbol|fifa|\bcan 20|coupe|football|selección"),
    ("zellij / heritage", 11, r"زليج|يونيسكو|قفطان|التراث|zellige|caftan|unesco"),
    ("UN / MINURSO / Sahara file", 19, r"مينورسو|مجلس الأمن|فيتو|ميستورا|مسعد بولس|بولس|اللجنة الرابعة|الحكم الذاتي|ملف الصحراء|قضية الصحراء|الصحراء المغربية|الصحراء الغربية|minurso|sáhara|sahara|consejo de seguridad"),
    ("Polisario", 25, r"بوليساريو|بوليزاريو|المنطقة العازلة|إبراهيم غالي|ابراهيم غالي|تندوف|الكركرات|polisario|tinduf|tindouf"),
    ("King / palace", 23, r"الملك محمد|جلالة الملك|الديوان الملكي|ولي العهد|مولاي الحسن|mohamed vi|mohammed vi|rey de marruecos"),
    ("Israel / Hamas", 18, r"إسرائيل|اسرائيل|حماس|التطبيع|israel|hamas"),
    ("army / arms", 16, r"الجيش المغربي|القوات المسلحة الملكية|أباتشي|\b(?:ال)?درون(?:ات)?\b|غواص|صواريخ|أسلحة|مسيرات|البحرية الملكية|هيمارس|راجمات|مدرعات|صفقات عسكرية|الصناعة العسكرية|الدفاعية|himars|défense|ejército|submarin|misil|drones|armement|armée|rearme"),
    ("Algeria shortages", 13, r"البطاطا|قارورات الغاز|قنينات الغاز|أزمة الحليب|ندرة|طوابير|pénurie"),
    ("Spain / Europe", 17, r"إسبانيا|اسبانيا|إسباني|مدريد|سبتة|مليلية|فرنسا|الاتحاد الأوروبي|البرتغال|españa|ceuta|melilla|espagne|made in europe"),
    ("Algeria regime / media", 19, r"الجزائر|جزائري|تبون|شنقريحة|عطاف|القبايل|argelia|algérie|algeria|tebboune"),
    ("Sahel / Libya / Mauritania", 15, r"موريتانيا|ليبيا|حفتر|النيجر|\bمالي\b|الساحل|mauritan|libye|libia"),
    ("Morocco domestic / economy", 14, r"المغرب|مغربي|المغاربة|marruecos|marroqu|maroc"),
]
MOROCCO = re.compile(r"المغرب|مغربي|المغاربة|الرباط|بوريطة|الملك محمد|لقجع|المملكة|marruecos|marroqu|maroc|rabat|mohamed vi|mohammed vi", re.I)
RIVAL = re.compile(r"الجزائر|جزائري|تبون|شنقريحة|عطاف|بوليساريو|إسباني|اسباني|مدريد|argelia|algérie|algeria|tebboune|españa|espagne|polisario|ceuta|melilla", re.I)
STRONG = re.compile(r"هجوم|قصف|رعب|يهدد|تهديد|تسريب|فضيحة|اشتباك|طرد|سحب|انسحاب|يعترف|اعتراف|يهاجم|صدمة|غضب|توتر|أزمة|الحرب|اعتقال|يرد|ترد على|يتهم|تتهم|بلاغ|يلغي|إلغاء|شغب|فوضى|عقوبات|ataca|amenaza|crisis|tensión|guerra|quita|quitar|acusa|menace|crise|tension", re.I)
RISKY = [(8, "graphic / deaths", r"مقتل|جثة|انتحار|اغتصاب|وفاة|muert|mort\b|viol"),
         (6, "religion", r"القرآن|الكعبة|الإسلام|المسجد|iglesia|islam"),
         (6, "health of a leader / unproven leak", r"مستشفى|مرض تبون|لا أخلاقي|فيديو مسرب"),
         (5, "court case", r"المحكمة|محاكمة|قاضي|juicio|tribunal")]

STOP = set("صحراء قضيه غربيه مغربيه ملف في من على الى عن مع بعد قبل بسبب هذا هذه التي الذي او ان حول بين ضد خلال عند كل ما لا لم لن قد هل كيف لماذا اليوم عاجل جديد هام رسميا فيديو خطير فضيحة مغرب مغربي مغربيه مغاربه جزاير جزايري جزايريه اسباني اسبانيه اسبانيا".split())


def norm(t):
    t = re.sub(r"[\u064b-\u0652\u0640\u200e\u200f\u200b]", "", html.unescape(t).lower())
    t = re.sub("[أإآ]", "ا", t).replace("ة", "ه").replace("ى", "ي").replace("ئ", "ي").replace("ؤ", "و")
    out = set()
    for w in re.findall(r"[\w]+", t):
        if len(w) > 5 and w[:3] in ("وال", "بال", "فال", "كال"):
            w = w[3:]
        elif len(w) > 4 and w.startswith("لل"):
            w = w[2:]
        elif len(w) > 4 and w.startswith("ال"):
            w = w[2:]
        if len(w) > 2 and w not in STOP:
            out.add(w)
    return out


def parse_date(s):
    s = s.strip()
    m = re.match(r"(\d\d):(\d\d) \| (\d\d)-(\d\d)-(\d{4})", s)  # El Bilad, local time (UTC+1)
    if m:
        h, mi, d, mo, y = map(int, m.groups())
        return datetime(y, mo, d, h, mi, tzinfo=MA)
    for f in (datetime.fromisoformat, email.utils.parsedate_to_datetime):
        try:
            d = f(s)
            return d if d.tzinfo else d.replace(tzinfo=timezone.utc)
        except Exception:
            pass
    return None


GOOGLE = threading.Semaphore(3)      # go easy on Google News: 3 requests at a time, no retry when it says "too many"


def get(url):
    if "news.google.com" in url:
        with GOOGLE:                  # one at a time; it refuses bursts, mostly from shared servers
            for wait in (1, 8):
                time.sleep(wait)
                try:
                    return urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=20).read().decode("utf-8", "replace")
                except urllib.error.HTTPError as e:
                    if e.code != 429 or wait > 1:
                        raise
    err = None
    for _ in range(2):
        try:
            return urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=20).read().decode("utf-8", "replace")
        except Exception as ex:
            err = ex
            time.sleep(1)
    raise err


def tag(block, name):
    m = re.search(rf"<{name}[^>]*>(.*?)</{name}>", block, re.S)
    return html.unescape(re.sub(r"<!\[CDATA\[|\]\]>", "", m[1])).strip() if m else ""


def yt_feed(cid):
    """cid: a channel id, or a full feed address."""
    out = []
    for b in re.findall(r"<entry>(.*?)</entry>", get(cid if "://" in cid else YT + cid), re.S):
        v = re.search(r'views="(\d+)"', b)
        out.append({"id": tag(b, "yt:videoId"), "title": tag(b, "title"), "published": tag(b, "published"), "views": int(v[1]) if v else 0, "text": tag(b, "media:description")[:1500]})
    return out


def telegram(page, name, side):
    """Posts of a public channel's web page (t.me/s/<channel>): no login. The first 200 characters count as the headline."""
    out = []
    for b in re.split(r'(?=<div class="tgme_widget_message_wrap)', page)[1:]:
        link = re.search(r'data-post="([^"]+/\d+)"', b)
        when = re.search(r'<time datetime="([^"]+)" class="time"', b)
        text = re.search(r'class="tgme_widget_message_text js-message_text[^"]*"[^>]*>(.*?)</div>', b, re.S)
        if link and when and text:
            t = " ".join(html.unescape(re.sub(r"<[^>]+>", " ", text[1])).split())
            t = re.sub(r"^\W*(?:عاجل|#عاجل)\s*[|:ا-]?\s*(?=\S)", "", t)[:200]
            if len(t) > 25:
                out.append({"title": t, "link": "https://t.me/" + link[1], "date": parse_date(when[1]), "src": name, "side": side, "clip": False})
    return out


def telegram_recent(url, name, side, hours=6):
    """A public page holds ~20 posts, about 3 hours of a busy channel: page back so that nothing falls between two runs."""
    out, before = [], ""
    for _ in range(10):
        got = telegram(get(url + before), name, side)
        out += got
        if not got or min(p["date"] for p in got) < datetime.now(timezone.utc) - timedelta(hours=hours):
            break
        before = "?before=" + str(min(int(p["link"].rsplit("/", 1)[1]) for p in got))
    return out


def feed(name):
    url, side = FEEDS[name] if name in FEEDS else (BEATS[name[3:]], "INT")
    if url.startswith(YT):
        return [{"title": v["title"], "link": "https://youtu.be/" + v["id"], "date": parse_date(v["published"]), "src": name, "side": side, "clip": True}
                for v in yt_feed(url[len(YT):])]
    if url.startswith("https://t.me/s/"):
        return telegram_recent(url, "TG " + url.rsplit("/", 1)[1], side)
    out = []
    for b in re.findall(r"<item>(.*?)</item>", get(url), re.S):
        t, src = tag(b, "title"), name
        if name.startswith("GN "):
            src = tag(b, "source") or name
            t = re.sub(r"\s+-\s+[^-]{2,40}$", "", t)
        out.append({"title": t.removesuffix(" - " + src), "link": tag(b, "link"), "date": parse_date(tag(b, "pubDate")), "src": src, "side": side, "clip": False, **({} if name in FEEDS else {"beat": True})})
    return out


def category(t):
    return next(((n, p) for n, p, pat in CATS if re.search(pat, t, re.I)), (None, 0))


def yt_search(q):
    """Today's YouTube videos for a query, with views per hour."""
    h = get("https://www.youtube.com/results?hl=ar&gl=MA&search_query=" + urllib.parse.quote(q) + "&sp=EgQIAhAB")
    m = re.search(r"var ytInitialData = (\{.*?\});</script>", h, re.S)
    if not m:
        raise RuntimeError("no results")
    out, now = [], datetime.now(timezone.utc)

    def walk(o):
        if isinstance(o, dict):
            if "videoRenderer" in o:
                yield o["videoRenderer"]
            for v in o.values():
                yield from walk(v)
        elif isinstance(o, list):
            for v in o:
                yield from walk(v)
    for v in walk(json.loads(m[1])):
        own = (v.get("ownerText") or {}).get("runs") or [{}]
        cid = own[0].get("navigationEndpoint", {}).get("browseEndpoint", {}).get("browseId", "")
        when = (v.get("publishedTimeText") or {}).get("simpleText", "")
        if cid in WATCHED.values() or not when:
            continue
        n = int((re.findall(r"\d+", when) or ["2" if re.search("ساعتين|دقيقتين|يومين", when) else "1"])[0])
        hrs = n / 60 if "دقيق" in when or "دقائق" in when else n if "ساع" in when else n * 24 if re.search("يوم|أيام", when) else 0.02
        views = int("".join(re.findall(r"\d", (v.get("viewCountText") or {}).get("simpleText", ""))) or 0)
        out.append({"title": "".join(x["text"] for x in v["title"]["runs"]), "link": "https://youtu.be/" + v["videoId"], "date": now - timedelta(hours=hrs),
                    "src": own[0].get("text", "?"), "side": "YT", "clip": False, "views": views, "vph": round(views / max(hrs, 1))})
    return out


# Latin names -> the Arabic token, so a Spanish or French headline can match his Arabic titles
LATIN = {"maroc": "مغرب", "marocain": "مغرب", "marocaine": "مغرب", "marruecos": "مغرب", "marroquí": "مغرب", "morocco": "مغرب", "algérie": "جزاير", "algérien": "جزاير", "argelia": "جزاير",
         "algeria": "جزاير", "españa": "اسبان", "espagne": "اسبان", "español": "اسبان", "española": "اسبان", "spain": "اسبان", "france": "فرنسا", "francia": "فرنسا", "israël": "اسراييل", "israel": "اسراييل",
         "sahara": "صحراء", "sáhara": "صحراء", "polisario": "بوليساريو", "ceuta": "سبت", "melilla": "مليل", "tebboune": "تبون", "corée": "كوريا", "corea": "كوريا", "mundial": "مونديال", "mondial": "مونديال", "minurso": "مينورسو"}
SAME = {"اسبانيا": "اسبان", "اسباني": "اسبان", "جزايري": "جزاير", "جزايريين": "جزاير", "مغربي": "مغرب", "مغارب": "مغرب", "اسراييلي": "اسراييل", "فرنسي": "فرنسا", "كوري": "كوريا", "بوليزاريو": "بوليساريو", "مونديال": "كاسعالم"}
FILLER = set("في من على الى عن مع بعد قبل هذا هذه التي الذي ان حول بين خلال عند كل ما لا لم لن قد هل كيف لماذا اليوم عاجل جديد هام رسميا فيديو او كان وقد تم غير امام ضد بشكل يتم بسبب دون شاهد مباشر لايف des les une pour dans avec sur par que del los las por con para una the and qui est aux".split())


def toks(t):
    """Words cut to a rough root, so that الجزائري / الجزائريين / Algérie are the same thing."""
    t = re.sub(r"[\u064b-\u0652\u0640\u200e\u200f\u200b]", "", html.unescape(t).lower())
    t = re.sub("[أإآ]", "ا", t).replace("ة", "ه").replace("ى", "ي").replace("ئ", "ي").replace("ؤ", "و").replace("كاس العالم", "كاسعالم").replace("عد العكسي", "عد التنازلي")
    out = set()
    for w in re.findall(r"\w+", t):
        if w in FILLER or len(w) < 3 or w.isdigit():
            continue
        if re.match("[a-zà-ÿ]", w):
            w = LATIN.get(w, w)
        else:
            w = re.sub(r"^(?:[وفبك]?ال|لل)(?=\w{3})", "", w)
            for suf in ("يين", "يون", "ات", "ين", "ون", "يه", "ه", "ي"):
                if w.endswith(suf) and len(w) - len(suf) >= 4:
                    w = w[:-len(suf)]
                    break
        out.add(SAME.get(w, w))
    return out

HYPE = set().union(*map(toks, ["فضيحة جنون سعار كارثية كارثي خطير خطيرة كبير كبيرة قوية بقوة رسميا مشهد مشاهد مضحك مضحكة صور فيديو تفاصيل تعرف نداء مثير السخرية تاريخي غباء الحقير الوقح يهاجم هجوم انزعاج احتفاء رعب تصريحات يكشف يؤكد يعترف وجود تتجه لالغاء بخصوص حول شوارع مستمرة حالة"]))


class Brain:
    """Learns from his own titles: which words he picks (against ordinary headlines) and how rare each word is."""

    def __init__(self, his, background):
        H, B = [toks(t) for t in his], [toks(t) for t in background]
        ch, cb = {}, {}
        for c, L in ((ch, H), (cb, B)):
            for k in L:
                for w in k:
                    c[w] = c.get(w, 0) + 1
        n, m = len(H) + 1, len(B) + 1
        self.w = {w: max(-1.5, min(3, math.log(((ch.get(w, 0) + .3) / n) / ((cb.get(w, 0) + 1) / m)))) for w in set(ch) | set(cb)}
        self.idf = {w: math.log((n + m) / (1 + ch.get(w, 0) + cb.get(w, 0))) for w in set(ch) | set(cb)}
        self.top = math.log(n + m)

    def fit(self, t):
        """0..1: how much a headline looks like something he would make a video about."""
        v = sorted((self.w.get(w, -.3) for w in toks(t)), reverse=True)
        if len(v) < 2:
            return 0
        x = sum(v[:4]) / 4 + .5 * sum(v) / len(v)
        return 1 / (1 + math.exp(-2 * (x - .7)))

    def covers(self, title, keys):
        """How much of a video's title is found in the story's headlines: 0..1. His hype words don't count."""
        title = {w for w in title if w not in HYPE}
        need = max(2, len(keys) * .05) if len(keys) > 4 else 1
        n = {w: sum(w in k for k in keys) for w in title}
        seen = {w for w in title if n[w] >= need}
        i = lambda w: min(self.idf.get(w, self.top), 6.5)
        if len(seen) < 2 or sum(i(w) > 2.2 for w in seen) < 2 and not any(i(w) > 3 for w in seen):
            return 0
        # words that are central to the story (in many of its headlines) weigh more than a passing mention
        hit = sum(i(w) * (.6 + .4 * min(1, 3 * n[w] / len(keys))) for w in seen)
        return hit / max(9, sum(map(i, title)))

    def sim(self, a, b):
        """Shared rare words: 0..1. Country names alone are never enough."""
        i = lambda w: self.idf.get(w, self.top)
        both = a & b
        if len(both) < 2 or sum(i(w) > 4 for w in both) < 1:
            return 0
        return sum(map(i, both)) / (.5 * (sum(map(i, a)) + sum(map(i, b))))


COVERED, MAYBE = .45, .25
GROUP = .30          # headlines of one story are worded differently by each outlet: looser than "he covered it"
# outlets seen on his own screen in his videos of 5-19 Dec 2026: one of them is enough, no "single source" doubt
HOME = re.compile("^(الصحيفة|assahifa|le ?360.*|hespress.*|هسبريس.*|اليوم 24|alyaoum24|2m|medi1.*|ميدي1.*|الدار|aldar.*)$", re.I)
HOME_PTS = 8
LEARNED = .8          # a headline without any of the CORE names still counts if it reads like one of his titles
CORE = re.compile("عمر هلال|أزواد|الأزواد|حفتر|الحموشي|حموشي|هناوي|النيجر|مسعد بولس|والتز|طنجة|الرباط|جبل طارق|كوبا|الصومال|موزمبيق|إف-35|الاتحاد الإسباني لكرة القدم|رئاسة الفيفا|المغرب|مغرب|المغاربة|الصحراء|بوليساريو|بوليزاريو|الجزائر|جزائري|تبون|شنقريحة|عطاف|القبائل|القبايل|محمد السادس|بوريطة|لقجع|مينورسو|موريتانيا|سبتة|مليلية|maroc|marruecos|marroqu|morocc|alg[ée]ri|argeli|polisario|s[aá]hara|ceuta|melilla|tebboune|minurso", re.I)
OURS = re.compile("المغرب|مغرب|المغاربة|الصحراء|محمد السادس|بوريطة|لقجع|مينورسو|بوليساريو|maroc|marruecos|marroqu|morocc|s[aá]hara|polisario|minurso", re.I)
CLASH = re.compile("يهاجم|هجوم|تهاجم|يرد|ترد|ردا|يتهم|تتهم|غضب|أزمة|يهدد|تهديد|تصعيد|فضيحة|تنهي|انسحاب|سحب|تطالب|يطالب|يرفض|ترفض|يعلن رسميا|اقتحام|تقتحم|اشتباك|شغب|تصريحات|خطير|مناورات|تحذر|يحذر|ينتقد|قلق|انزعاج|يجمد|تجميد|يعترف|ataca|acusa|amenaza|crise|menace|tensi", re.I)


# Follow-ups (he often makes several videos on one saga). Off unless the channel's profile turns them on.
FOLLOW = 0           # ranking points for a story that reads like one of the channel's videos of the last 3 days
TELEGRAM = ()        # public channels read as headline feeds (t.me/s/<name>)
EXTRA_BEATS = ()     # more fixed subject searches
FOLLOW_BEATS = False      # also search Google News for the rarest words of its titles of the last 2 days


def follow_queries(titles, brain, n=14):
    """Two telling words from each recent title -> search words. Newest first."""
    out = []
    for t in titles:
        words = {}
        for w in re.findall(r"\w+", t):
            for k in toks(w):
                if k not in HYPE and 2.5 < brain.idf.get(k, 0) < brain.top:      # rare, but seen somewhere: not a typo
                    words.setdefault(k, (brain.idf[k], w))
        best = [w for _, w in sorted(words.values(), reverse=True)[:2]]
        q = " ".join(best)
        if len(best) == 2 and q not in out:
            out.append(q)
    return out[:n]


BEAT_FIT = .4      # a headline found by one of his subject searches needs less likeness to his titles


def rank(items, hist, now, hours, brain):
    """Headlines -> stories, best idea first. `hist`: the watched channels' videos known at `now`."""
    groups = []
    for i in sorted(items, key=lambda i: i["date"]):
        if not timedelta(hours=-.5) < now - i["date"] < timedelta(hours=hours):
            continue
        f = brain.fit(i["title"])
        if not CORE.search(i["title"]) and f < (BEAT_FIT if i.get("beat") else LEARNED):
            continue
        k = toks(i["title"])
        best = max(((sum(sorted((brain.sim(k, x) for x in g["keys"]), reverse=True)[:3]) / min(3, len(g["keys"])), n) for n, g in enumerate(groups)), default=(0, 0))
        if best[0] >= GROUP:
            g = groups[best[1]]
            g["keys"].append(k); g["items"].append({**i, "fit": f})
        else:
            groups.append({"keys": [k], "items": [{**i, "fit": f}]})
    recent = [toks(v["title"]) for v in hist.get(ME, {}).values() if FOLLOW and timedelta(0) <= now - (parse_date(v["published"]) or now) < timedelta(days=3)]
    rows = []
    for g in groups:
        its = g["items"]
        press, yt = [i for i in its if i["side"] != "YT"], [i for i in its if i["side"] == "YT"]
        lead = max(press or yt, key=lambda i: (i["side"] == "MA") * .1 + i["fit"])
        first, last = min(i["date"] for i in its), max(i["date"] for i in its)
        srcs = {i["src"] for i in its}
        vph = sum(i.get("vph", 0) for i in yt)
        fit = sorted((i["fit"] for i in its), reverse=True)[:3]
        fit = sum(fit) / len(fit)
        age = (now - last).total_seconds() / 3600
        cov, maybe = {}, {}
        for ch, vs in hist.items():
            for v in vs.values():
                d = parse_date(v["published"])
                if not d or d < first - timedelta(hours=60):
                    continue
                s = brain.covers(toks(v["title"]), g["keys"])
                if s >= COVERED:
                    cov[ch] = v
                elif s >= MAYBE:
                    maybe[ch] = v
        t = lead["title"]
        strong = bool(STRONG.search(" ".join(i["title"] for i in its[:6])))
        text = " ".join(i["title"] for i in its[:8])
        cat, points = category(text)
        rival = bool(RIVAL.search(text))
        ours = sum(bool(OURS.search(i["title"])) for i in its) / len(its) >= .3
        clash = sum(bool(CLASH.search(i["title"])) for i in its) / len(its)
        parts = {"topic": round(15 * fit + points * .6), "angle": 6 if ours and rival else 4 if ours else 2, "new": 6 if (now - first).total_seconds() < 72000 else 0,
                 "hot": min(30, round(7 * math.log2(len(srcs)) + 2.5 * math.log10(1 + vph))),
                 "fresh": 12 if age < 3 else 9 if age < 8 else 6 if age < 20 else 2, "hook": round(min(10, 12 * clash + 2 * strong)), "clip": 5 if any(i["clip"] for i in its) else 0,
                 "open": 0 if ME in cov else 5, "home": HOME_PTS if any(HOME.match(x) for x in srcs) else 0}
        if recent:
            parts["follow"] = round(FOLLOW * max(brain.sim(k, v) for k in g["keys"] for v in recent))
        risks = [(p, n) for p, n, pat in RISKY if re.search(pat, t, re.I)]
        if len(srcs) == 1 and press and "news.google.com" in press[0]["link"] and not parts["home"]:
            risks.append((5, "one outlet via Google News: open it, it may be an OLD story re-dated"))
        if not press:
            risks.append((12, "only YouTube so far: find a serious source first"))
        parts["risk"] = -sum(p for p, _ in risks)
        order = sorted(press, key=lambda i: "news.google.com" in i["link"]) + sorted(yt, key=lambda i: -i.get("views", 0))
        rows.append({"score": max(0, sum(parts.values())), "cat": cat or "other", "title": t, "age_h": round(age, 1),
                     "first_h": round((now - first).total_seconds() / 3600, 1), "sources": sorted({i["src"] for i in press}), "links": [i["link"] for i in order[:3]],
                     "youtube": [{"id": i["link"][-11:], "title": i["title"], "channel": i["src"], "views": i.get("views", 0)} for i in sorted(yt, key=lambda i: -i.get("views", 0))[:5]],
                     "yt_n": len({i["link"] for i in yt}), "vph": vph, "titles": [i["title"] for i in its[:12]], "parts": parts, "risks": [n for _, n in risks],
                     "maybe_covered": {c: v["title"] for c, v in maybe.items() if c not in cov}, "covered": {c: {"title": v["title"], "views": v["views"], "id": v["id"]} for c, v in cov.items()}})
    rows.sort(key=lambda r: -r["score"])
    return rows


OLD_DAYS, OLD_LABEL_DAYS = 5, 3      # from 5 days a story loses points; from 3 days it only gets the label
PREVIEW = re.compile("موعد|القنوات|القناة الناقلة|توقيت|تذاكر|التشكيل|بث مباشر|horaire|horario", re.I)


def anchors(r, brain):
    """The three words that name the story: repeated in its headlines, and not too common. [(root, word as written)]"""
    keys = [toks(t) for t in r["titles"]]
    c = {}
    for w in re.findall(r"\w+", r["title"]):
        for t in toks(w):
            if t not in HYPE and brain.idf.get(t, brain.top) > 2.2:
                c.setdefault(t, (min(brain.idf.get(t, brain.top), 6) * (.1 + sum(t in k for k in keys) / len(keys)), w))
    return [(t, w) for t, (_, w) in sorted(c.items(), key=lambda x: -x[1][0])[:3]]


def onset(found, words, like):
    """Headlines [(date, outlet, title)] -> (date, title) when the press first wrote about it: 3 outlets within 2 days. None if it never did."""
    hit = sorted((f for f in found if f[0] and len(words & toks(f[2])) >= 2 and CORE.search(f[2]) and not PREVIEW.search(f[2])), key=lambda f: f[0])
    for d, _, _ in hit:
        near = [h for h in hit if d <= h[0] <= d + timedelta(days=2)]
        if len({o for _, o, _ in near}) >= 3:
            return d, max(near, key=lambda h: like(h[2]))[2]
    return None


def mark_old(rows, brain, now, n=15):
    """The feeds only show the last days, so a comment on an old decision looks new. Ask Google News for the last 30 days."""
    path = DATA / "onset.json"
    try:
        cache = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        cache = {}
    cache = {k: v for k, v in cache.items() if (now - datetime.fromisoformat(v["asked"])).total_seconds() < (86400 if v["date"] else 21600)}
    todo, bad = {}, 0
    for r in rows[:n]:
        a = anchors(r, brain)
        if len(a) == 3 and r["cat"] != "football":      # every match is announced days before: not a sign of an old story
            todo[" ".join(t for t, _ in a)] = (a, r)

    def ask(a, keys):
        found = []
        for x, y in ((0, 1), (0, 2), (1, 2)):       # one search per pair: OR searches only bring back the newest headlines
            q = f"{a[x][1]} {a[y][1]}"
            u = gnews(q, "ar", "MA") if re.search("[\u0600-\u06ff]", q) else gnews(q, "fr", "MA")
            found += [(parse_date(tag(b, "pubDate")), tag(b, "source"), re.sub(r"\s+-\s+[^-]{2,40}$", "", tag(b, "title"))) for b in re.findall(r"<item>(.*?)</item>", get(u.replace("3d", "30d")), re.S)]
        return onset(found, {t for t, _ in a}, lambda t: max(brain.sim(toks(t), k) for k in keys))
    with ThreadPoolExecutor(3) as ex:
        for k, f in [(k, ex.submit(ask, a, [toks(t) for t in r["titles"]])) for k, (a, r) in todo.items() if k not in cache]:
            try:
                o = f.result()
                cache[k] = {"asked": now.isoformat(), "date": o[0].isoformat() if o else "", "title": o[1] if o else ""}
            except Exception:
                bad += 1
    for k, (_, r) in todo.items():
        c = cache.get(k)
        days = (now - datetime.fromisoformat(c["date"])).total_seconds() / 86400 if c and c["date"] else 0
        if days >= OLD_LABEL_DAYS:
            r["old"] = {"days": int(days), "date": c["date"], "title": c["title"]}
            if days >= OLD_DAYS:
                p = r["parts"]
                p.update(new=0, fresh=min(p["fresh"], 2), old=-15)
                r["score"] = max(0, sum(p.values()))
    path.write_text(json.dumps(cache, ensure_ascii=False, indent=0), encoding="utf-8")
    rows.sort(key=lambda r: -r["score"])
    return bad


PAGE = 120      # stories shown on the radar page


def scorecard(rows, best, hist, brain, now):
    """Live exam: remember what the page showed and when; each new video of the channel is then looked up in it. No looking back, no tuning."""
    path = DATA / "scorecard.json"
    try:
        s = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        s = {"since": now.isoformat(), "runs": [], "shown": [], "videos": []}
    page = [(r["title"], r["titles"], n, "news") for n, r in enumerate(rows[:PAGE], 1)]
    for kind, lst in (("clips", [c for c in best if c["country"] not in ("MA", "PEER", "WEB")][:40]), ("around", [c for c in best if c["country"] in ("PEER", "WEB")][:40])):
        page += [(c["title"], [c["title"]] + [x["title"] for x in c["same"]], n, kind) for n, c in enumerate(lst, 1)]
    # first judge his new videos against what was shown BEFORE this run
    done = {v["id"] for v in s["videos"]}
    for v in hist.get(ME, {}).values():
        t = parse_date(v["published"])
        if v["id"] in done or t < datetime.fromisoformat(s["since"]):
            continue
        runs = [x for x in s["runs"] if datetime.fromisoformat(x) < t]
        if not runs or t - datetime.fromisoformat(runs[-1]) > timedelta(minutes=60):
            s.setdefault("off", []).append(v["id"]) if v["id"] not in s.get("off", []) else None      # the radar was closed: not counted
            continue
        k = toks(v["title"])
        c, e = max(((brain.covers(k, [toks(x) for x in e["titles"]]), n) for n, e in enumerate(s["shown"]) if datetime.fromisoformat(e["at"]) < t), default=(0, -1))
        e = s["shown"][e] if c >= .55 else None      # strict: at .50 different stories already match
        s["videos"].append({"id": v["id"], "title": v["title"], "published": v["published"], "hit": bool(e), "match": e["title"] if e else "", "rank": e["rank"] if e else 0, "kind": e["kind"] if e else "",
                            "lead_h": round((t - datetime.fromisoformat(e["at"])).total_seconds() / 3600, 1) if e else 0})
    old = {(e["kind"], e["title"]): e for e in s["shown"]}
    for t, ts, n, kind in page:
        e = old.get((kind, t))
        if e:
            e["rank"] = min(e["rank"], n)
        else:
            s["shown"].append({"at": now.isoformat(), "title": t, "titles": ts[:8], "rank": n, "kind": kind})
    s["shown"] = [e for e in s["shown"] if now - datetime.fromisoformat(e["at"]) < timedelta(days=3)]
    s["runs"] = [x for x in s["runs"] if now - datetime.fromisoformat(x) < timedelta(days=3)] + [now.isoformat()]
    path.write_text(json.dumps(s, ensure_ascii=False), encoding="utf-8")
    return s


def collect(hist):
    """Fetch everything once, add it to the archive (4 days kept) and return (items, failed feeds)."""
    now, failed, fresh = datetime.now(timezone.utc), [], []
    FEEDS.update({"TG " + c: ("https://t.me/s/" + c, "INT") for c in TELEGRAM})
    stamp = DATA / "beats.txt"
    beats = [] if stamp.exists() and now.timestamp() - stamp.stat().st_mtime < 1500 else ["GN " + b for b in BEATS]       # every 25 min: go easy on Google
    if beats:
        stamp.write_text(now.isoformat())
        extra = list(EXTRA_BEATS)
        if FOLLOW_BEATS:
            try:
                seen = [v["title"] for v in json.loads((DATA / "archive.json").read_text(encoding="utf-8")).values()]
                mine = sorted((v for v in hist.get(ME, {}).values() if now - (parse_date(v["published"]) or now) < timedelta(days=2)), key=lambda v: v["published"], reverse=True)
                extra += follow_queries([v["title"] for v in mine], Brain([], seen))
            except (OSError, ValueError):
                pass      # first run: nothing collected yet
        for q in extra:
            BEATS[q] = gnews(q, "ar", "MA")
        beats += ["GN " + q for q in extra]
    with ThreadPoolExecutor(16) as ex:
        jobs = [(n, ex.submit(yt_feed, c), "watch") for n, c in WATCHED.items()] + [(n, ex.submit(feed, n), "feed") for n in [*FEEDS, *beats]] + [("YouTube: " + q, ex.submit(yt_search, q), "yt") for q in YTQ]
        for n, f, kind in jobs:
            try:
                got = f.result()
                if kind == "watch":
                    for v in got:
                        hist.setdefault(n, {})[v["id"]] = {k: x for k, x in v.items() if k != "text"}
                else:
                    fresh += got
                if not got and n not in beats:
                    failed.append(f"{n} (empty)")
            except Exception as e:
                failed.append(f"{n} ({str(e)[:60]})")
    clips, bad = clipwatch.collect(yt_feed, DATA / "clips.json")
    failed += [f"clips: {n}" for n in bad]
    fresh += [{"title": v["title"], "link": "https://youtu.be/" + v["id"], "date": parse_date(v["published"]), "src": v["channel"], "side": {"MA": "MA", "PEER": "YT"}.get(clipwatch.CHANNELS.get(v["channel"], ("", "DZ"))[1], "DZ"), "clip": True,
               "views": v["views"], "vph": round(v["views"] / max(1, (now - parse_date(v["published"])).total_seconds() / 3600))}
              for v in clips.values() if not v.get("site") and clipwatch.topic(v["title"], v.get("text", ""))[0] >= 25]
    path = DATA / "archive.json"
    try:
        old = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        old = {}
    for i in fresh:
        if not i["date"] or i["date"] > now + timedelta(minutes=30):       # some sites put a wrong future date
            continue
        if i["side"] == "YT" and (re.search("لايف|مباشر|\\blive\\b", i["title"], re.I) or i["title"].count("#") > 2):
            continue
        o = old.get(i["link"])
        old[i["link"]] = {**i, "date": min(i["date"].isoformat(), o["date"]) if o and i["side"] != "YT" else (o or {}).get("date") or i["date"].isoformat(), **({"beat": True} if i.get("beat") or (o or {}).get("beat") else {})}
    old = {k: v for k, v in old.items() if now - datetime.fromisoformat(v["date"]) < timedelta(days=4)}
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(old, ensure_ascii=False), encoding="utf-8")
    tmp.replace(path)
    (DATA / "history.json").write_text(json.dumps(hist, ensure_ascii=False, indent=0), encoding="utf-8")
    return [{**v, "date": datetime.fromisoformat(v["date"])} for v in old.values()], failed


def use(channel):
    """Load profiles/<channel>.py: its own sources, subjects, taste and data folder. Anas Tube's are the defaults above."""
    global ME, DATA
    p = importlib.import_module("profiles." + channel)
    ME = p.NAME
    if channel != "anastube":
        DATA = DATA / channel
    for k, v in p.SCOUT.items():
        globals()[k] = v(gnews) if callable(v) else {q: gnews(q, "ar", "MA") for q in v} if k == "BEATS" else v
    for k, v in p.CLIPWATCH.items():
        setattr(clipwatch, k, v)
    return p


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--channel", default="anastube", choices=sorted(f.stem for f in (Path(__file__).resolve().parent / "profiles").glob("[a-z]*.py")))
    ap.add_argument("--hours", type=float, default=24)
    ap.add_argument("--top", type=int, default=25)
    ap.add_argument("--find", default="", help="only check whether the watched channels covered these words")
    a = ap.parse_args()
    profile = use(a.channel)
    now = datetime.now(timezone.utc)
    DATA.mkdir(exist_ok=True)
    hist_file = DATA / "history.json"
    hist = json.loads(hist_file.read_text(encoding="utf-8")) if hist_file.exists() else {}
    items, failed = collect(hist)

    if a.find:
        w = norm(a.find)
        for ch, vs in hist.items():
            hit = sorted((v for v in vs.values() if len(w & norm(v["title"])) >= min(2, len(w))), key=lambda v: v["published"], reverse=True)
            print(f"== {ch}: {len(hit)} match(es)")
            for v in hit[:12]:
                print(f"  {v['published'][:10]} | {v['views']:>7} | {v['title']} | https://youtu.be/{v['id']}")
        return

    print(f"# Radar {now.astimezone(MA):%Y-%m-%d %H:%M} Morocco time, last {a.hours:g} h")
    for ch in WATCHED:
        print(f"\n== {ch}: latest uploads")
        for v in sorted(hist.get(ch, {}).values(), key=lambda v: v["published"], reverse=True)[:8]:
            d = parse_date(v["published"])
            h = (now - d).total_seconds() / 3600
            print(f"  {d.astimezone(MA):%d/%m %H:%M} | {h:4.0f}h | {v['views']:>7} | {v['title']}")

    brain = Brain([v["title"] for v in hist.get(ME, {}).values()], [i["title"] for i in items])
    rows = rank(items, hist, now, a.hours, brain)
    bad = mark_old(rows, brain, now)
    if bad:
        failed.append(f"age check: {bad} stories not checked")
    print(f"\n== {len(rows)} stories rated (from {len(items)} dated headlines)")
    for n, r in enumerate(rows[:a.top], 1):
        print(f"\n{n}. [{r['score']}] {r['title']}")
        print(f"   {r['cat']} | {r['age_h']}h old, first seen {r['first_h']}h ago | {len(r['sources'])} outlets, {r['yt_n']} YouTube videos ({r['vph']} views/h) | {', '.join(r['sources'][:4])}")
        print("   " + " ".join(f"{k}={v}" for k, v in r["parts"].items()) + (f" | RISK: {', '.join(r['risks'])}" if r["risks"] else ""))
        print("   covered: " + ("; ".join(f"{c}: {v['title']} ({v['views']})" for c, v in r["covered"].items()) or "no match by title"))
        if r.get("old"):
            print(f"   OLD STORY: in the press since {r['old']['date'][:10]} ({r['old']['days']} days): {r['old']['title']}")
        if r["maybe_covered"]:
            print("   maybe covered: " + "; ".join(f"{c}: {t}" for c, t in r["maybe_covered"].items()))
        direct = [x for x in r["links"] if "news.google.com" not in x]
        print("   " + (direct[0] if direct else "link: Google News, see data/last_run.json"))
    clips = json.loads((DATA / "clips.json").read_text(encoding="utf-8"))
    his = [(v["title"], parse_date(v["published"])) for v in hist.get(ME, {}).values()]
    days = {"hours": 96} if profile.EARS else {}       # he can use a show 5 days later: keep them longer on the page
    best = clipwatch.rank(clips, brain, toks, his, **days)[:200 if days else 150]
    best += [c for c in clipwatch.rank(clips, brain, toks, his, hours=96, floor=-99) if c["followed"] and c["id"] not in {b["id"] for b in best}]      # the people we follow are always shown
    web, bad = clipwatch.viral(get, DATA / "viral.json")
    if bad:
        failed.append(f"viral: {bad} searches")
    ours = {v["id"] for ch in WATCHED for v in hist.get(ch, {}).values()} | set(clips)
    web = clipwatch.rank({k: v for k, v in web.items() if k not in ours}, brain, toks, his, hours=30)[:100]
    best += web
    if profile.EARS:
        import ears
        known = {c["id"] for c in best}         # most of his sources have a title that says nothing: listen to the other station uploads too
        rest = [{**c, "rest": True} for c in clipwatch.rank(clips, brain, toks, his, floor=-99) if c["id"] not in known and c["country"] == "TN"]
        pool = best + rest
        heard = ears.listen(pool, {k: v for k, v in hist.get(ME, {}).items() if now - parse_date(v["published"]) < timedelta(days=2)}, DATA / "ears.json", now)
        best = [c for c in pool if not c.get("rest") or c.get("heard", {}).get("n", 0) >= 3]
        print(f"\n== EARS: {heard}")
    (DATA / "last_clips.json").write_text(json.dumps(best, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"\n== CLIPS: {len(clips)} uploads of the watched TV channels, last 4 days; best foreign ones to answer (48 h)")
    for c in [c for c in best if c["country"] not in ("MA", "PEER", "WEB")][:15]:
        print(f"  [{c['score']}] {c['channel']} | {c['age_h']:.0f}h | {c['views']} views ({c['vph']}/h) | {c['title'][:110]} | https://youtu.be/{c['id']}" + (f" | HE DID: {c['his']}" if c["his"] else ""))
    print(f"\n== GOING AROUND on YouTube today: {len(web)} (small pages too, any country: check who filmed it)")
    for c in web[:15]:
        print(f"  [{c['score']}] {c['channel']} | {c['age_h']:.0f}h | {c['views']} views | {c['title'][:110]} | https://youtu.be/{c['id']}" + (f" | HE DID: {c['his']}" if c["his"] else ""))
    rows = rows[:150]
    sc = scorecard(rows, best, hist, brain, now)
    print(f"\n== SCORECARD since {sc['since'][:16]}: his story was already on our page for {sum(v['hit'] for v in sc['videos'])} of {len(sc['videos'])} new videos")
    (DATA / "last_run.json").write_text(json.dumps(rows, ensure_ascii=False, indent=1), encoding="utf-8")
    if failed:
        print("\nFEEDS THAT FAILED:", "; ".join(failed))


if __name__ == "__main__":
    main()
