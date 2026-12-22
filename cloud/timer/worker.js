// Cloudflare Worker "radar-timer": GitHub's own timer did not fire, so Cloudflare starts the radar (cron */15). Needs the secret GH_TOKEN.
export default {
  async scheduled(event, env, ctx) {
    const r = await fetch("https://api.github.com/repos/XQ93678/claude/actions/workflows/radar.yml/dispatches", {
      method: "POST",
      headers: { authorization: `Bearer ${env.GH_TOKEN}`, accept: "application/vnd.github+json", "user-agent": "radar-timer" },
      body: JSON.stringify({ ref: "main" }),
    });
    if (!r.ok) throw new Error(`GitHub said ${r.status}: ${await r.text()}`);
  },
  async fetch() {
    return new Response("radar timer");   // visiting the address starts nothing
  },
};
