"""Email alerts for the Morocco Foot page without any mail password: comment on one issue of this repository, and GitHub mails the owner.
At most one alert every 3 hours, only about things not sent before."""
import json, os, re, sys, urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path

R = Path(__file__).resolve().parent.parent
CH, TITLE, EVERY = "moroccofoot", "🔔 Morocco Foot alerts", timedelta(hours=3)
PAGE = "https://radar-mx7q2.pages.dev/?channel=" + CH
sys.path.insert(0, str(R / "skill" / "scripts"))
from profiles.moroccofoot import FOOT
SOCCER = re.compile(FOOT + r"|حكيمي|بونو|دياز|النصيري|زياش|أمرابط|أوناحي|صيباري|بوعدي|الركراكي|وهبي|الوداد|الرجاء|hakimi|bounou|brahim|saibari|ounahi|wydad|raja|#football", re.I)     # email soccer only
now = datetime.now(timezone.utc)
seen_file = R / "skill" / "data" / CH / "alerted.json"


def load(f, other):
    try:
        return json.loads(f.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return other


def clean(t):
    """A headline must never ping a stranger or turn into links to other issues."""
    return " ".join(str(t).split()).replace("@", "＠").replace("#", "＃").replace("[", "(").replace("]", ")").replace("<", "‹")[:150]


def message(state, seen):
    clips = [c for c in state.get("tv", []) if c["id"] not in seen and not c.get("his") and c["age_h"] <= 12 and SOCCER.search(c["title"])]
    followed = [c for c in clips if c["country"] not in ("MA", "PEER", "WEB") and c["score"] >= 55]
    small = [c for c in clips if c["country"] == "WEB" and c["score"] >= 85]
    news = [s for s in state.get("stories", []) if s["title"] not in seen and s["score"] >= 60 and s.get("first_h", s["age_h"]) <= 12 and SOCCER.search(s["title"])]
    best = lambda L, n: sorted(L, key=lambda x: -x["score"])[:n]
    followed, small, news = best(followed, 10), best(small, 5), best(news, 5)
    if not followed and not small and not news:
        return "", []
    line = lambda c: f"- **{c['score']}** · {clean(c['channel'])} ({c['country']}, {c['age_h']:.0f}h, {c['views']:,} views): [{clean(c['title'])}]({c.get('url') or 'https://youtu.be/' + c['id']})"
    out = []
    if followed:
        out += ["### 🎬 كليبات أجنبية جديدة", *map(line, followed)]
    if small:
        out += ["", "### 🌍 قنوات صغيرة (check who filmed it)", *map(line, small)]
    if news:
        out += ["", "### 📰 أخبار", *(f"- **{s['score']}** · [{clean(s['title'])}]({s['links'][0]})" if s.get("links") else f"- **{s['score']}** · {clean(s['title'])}" for s in news)]
    out += ["", f"[Open the radar]({PAGE})"]
    return "\n".join(out), [c["id"] for c in followed + small] + [s["title"] for s in news]


def api(path, data=None):
    req = urllib.request.Request(f"https://api.github.com/repos/{os.environ['GITHUB_REPOSITORY']}{path}", data=data and json.dumps(data).encode(),
                                 headers={"Authorization": "Bearer " + os.environ["GH_TOKEN"], "Accept": "application/vnd.github+json"})
    return json.load(urllib.request.urlopen(req, timeout=30))


def main():
    store = load(seen_file, {"sent": "2000-01-01T00:00:00+00:00", "keys": {}})
    if now - datetime.fromisoformat(store["sent"]) < EVERY:
        return print("alert: sent less than 3 hours ago")
    text, keys = message(load(R / "site" / f"state-{CH}.json", {}), store["keys"])
    if not text:
        return print("alert: nothing new")
    if "--dry" in sys.argv:
        return print(text)
    owner = os.environ["GITHUB_REPOSITORY"].split("/")[0]
    mine = [i for i in api("/issues?state=open&per_page=100") if i["title"] == TITLE]
    number = mine[0]["number"] if mine else api("/issues", {"title": TITLE, "body": f"New things on the Morocco Foot radar arrive here as comments. @{owner}", "assignees": [owner]})["number"]
    api(f"/issues/{number}/comments", {"body": f"@{owner}\n\n{text}"})
    store["sent"] = now.isoformat()
    store["keys"] = {k: v for k, v in store["keys"].items() if now - datetime.fromisoformat(v) < timedelta(days=7)} | {k: now.isoformat() for k in keys}
    seen_file.parent.mkdir(parents=True, exist_ok=True)
    seen_file.write_text(json.dumps(store, ensure_ascii=False), encoding="utf-8")
    print(f"alert: sent {len(keys)} items to issue {number}")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
