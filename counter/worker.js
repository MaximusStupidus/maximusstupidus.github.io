/*
 * Visit counter - Cloudflare Worker.
 *
 * Keeps, in a KV namespace bound as COUNTER:
 *   count      visits by people (anything that does not look like a bot)
 *   countries  { "IN": 900, "US": 300, ... } for those visits
 *   bots       visits by things that are not people
 *   botkinds   { "Googlebot": 12, "trap": 4, ... }
 *
 *   GET /          count this visit, then return the totals
 *   GET /?peek=1   return the totals without counting
 *   GET /trap      count one bot. Every page carries an invisible link here
 *                  that people never see and crawlers follow.
 *
 * A visit is a bot if its User-Agent says so (crawlers, headless browsers,
 * scripts, AI fetchers) or if it walks into the trap. A browser driven by a
 * script that hides both still counts as a person; this is a personal site,
 * not a fraud system.
 *
 * KV is eventually consistent and not transactional, so two visits in the
 * same instant can share a number. Fine here.
 */

const ALLOW_ORIGINS = [
  "https://jainojas.com",
  "https://www.jainojas.com",
  "https://maximusstupidus.github.io",
];

// Named first so the breakdown is readable; the generic words catch the rest.
const BOT_NAMES = [
  "Googlebot", "Bingbot", "GPTBot", "ChatGPT-User", "OAI-SearchBot", "ClaudeBot", "Claude-User",
  "anthropic-ai", "PerplexityBot", "Perplexity-User", "CCBot", "Bytespider", "Amazonbot",
  "Applebot", "DuckDuckBot", "YandexBot", "Baiduspider", "AhrefsBot", "SemrushBot", "MJ12bot",
  "DotBot", "PetalBot", "facebookexternalhit", "meta-externalagent", "Twitterbot", "LinkedInBot",
  "Slackbot", "TelegramBot", "WhatsApp", "Discordbot", "HeadlessChrome", "PhantomJS",
  "Lighthouse", "PageSpeed", "UptimeRobot", "Pingdom",
];
const BOT_GENERIC = /bot\b|bot\/|crawl|spider|slurp|scrape|fetch|preview|monitor|headless|python-requests|python-urllib|aiohttp|httpx|curl\/|wget\/|go-http-client|okhttp|java\/|libwww|node-fetch|axios|undici|playwright|puppeteer|selenium/i;

function botKind(ua) {
  if (!ua) return "no user agent";
  const low = ua.toLowerCase();
  for (const name of BOT_NAMES) if (low.includes(name.toLowerCase())) return name;
  return BOT_GENERIC.test(ua) ? "other" : null;
}

async function readJSON(env, key) {
  try { return JSON.parse((await env.COUNTER.get(key)) || "{}"); } catch (e) { return {}; }
}

export default {
  async fetch(request, env) {
    const origin = request.headers.get("Origin") || "";
    const allowOrigin = ALLOW_ORIGINS.includes(origin) ? origin : ALLOW_ORIGINS[0];
    const cors = {
      "Access-Control-Allow-Origin": allowOrigin,
      "Access-Control-Allow-Methods": "GET, OPTIONS",
      "Vary": "Origin",
      "Cache-Control": "no-store",
    };
    if (request.method === "OPTIONS") return new Response(null, { headers: cors });

    const url = new URL(request.url);
    const peek = url.searchParams.has("peek");
    const trap = url.pathname === "/trap";

    let count = parseInt(await env.COUNTER.get("count"), 10) || 0;
    let bots = parseInt(await env.COUNTER.get("bots"), 10) || 0;
    const countries = await readJSON(env, "countries");

    if (!peek) {
      const kind = trap ? "trap" : botKind(request.headers.get("User-Agent"));
      if (kind) {
        const kinds = await readJSON(env, "botkinds");
        bots += 1;
        kinds[kind] = (kinds[kind] || 0) + 1;
        await env.COUNTER.put("bots", String(bots));
        await env.COUNTER.put("botkinds", JSON.stringify(kinds));
      } else {
        count += 1;
        const cc = request.cf && request.cf.country ? request.cf.country : "XX";
        countries[cc] = (countries[cc] || 0) + 1;
        await env.COUNTER.put("count", String(count));
        await env.COUNTER.put("countries", JSON.stringify(countries));
      }
    }

    if (trap) {
      return new Response("Counted. Hello, bot.\n", { headers: { ...cors, "Content-Type": "text/plain" } });
    }
    const body = { count, countries, bots };
    if (url.searchParams.has("kinds")) body.botkinds = await readJSON(env, "botkinds");
    return new Response(JSON.stringify(body), { headers: { ...cors, "Content-Type": "application/json" } });
  },
};
