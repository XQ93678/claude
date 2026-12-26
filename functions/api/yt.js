// One YouTube search (?q=&when=) or one channel's country (?cid=). Runs on Cloudflare, behind the page's login.
const H = { "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/130 Safari/537.36", "Accept-Language": "en-US,en", Cookie: "SOCS=CAI" };
const SP = { today: "EgQIAhAB", week: "EgQIAxAB", month: "EgQIBBAB" };

function walk(o, out) {
  if (o && typeof o === "object") {
    if (o.videoRenderer) out.push(o.videoRenderer);
    else for (const v of Object.values(o)) walk(v, out);
  }
  return out;
}

export async function onRequestGet({ request }) {
  const p = new URL(request.url).searchParams;
  try {
    const cid = p.get("cid");
    if (cid) {
      if (!/^UC[\w-]{22}$/.test(cid)) return Response.json({ country: "unknown" });
      const h = await (await fetch(`https://www.youtube.com/channel/${cid}/about?hl=en`, { headers: H })).text();
      return Response.json({ country: h.match(/"country":"([^"]+)"/)?.[1] || "unknown" });
    }
    const q = (p.get("q") || "").slice(0, 120);
    const r = await fetch("https://www.youtube.com/results?hl=en&search_query=" + encodeURIComponent(q) + "&sp=" + (SP[p.get("when")] || SP.week), { headers: H });
    const h = await r.text();
    const start = h.indexOf("var ytInitialData = ");
    if (start < 0) return Response.json({ error: "YouTube " + r.status }, { status: 502 });
    const data = JSON.parse(h.slice(start + 20, h.indexOf(";</script>", start)));
    return Response.json({ videos: walk(data, []).slice(0, 20).map(v => ({
      id: v.videoId, title: (v.title?.runs || []).map(x => x.text).join(""), channel: v.ownerText?.runs?.[0]?.text || "?",
      cid: v.ownerText?.runs?.[0]?.navigationEndpoint?.browseEndpoint?.browseId || "", when: v.publishedTimeText?.simpleText || "live?",
      len: v.lengthText?.simpleText || "", views: v.viewCountText?.simpleText || "" })) });
  } catch (e) {
    return Response.json({ error: String(e).slice(0, 200) }, { status: 502 });
  }
}
