/*
 * Visit counter — Cloudflare Worker.
 *
 * Tracks a total visit count plus a per-country breakdown (from Cloudflare's
 * request.cf.country) in a KV namespace (bound as COUNTER), returning:
 *   { "count": 1234, "countries": { "IN": 900, "US": 300, ... } }
 *
 *   GET /          increment (total + visitor's country), then return
 *   GET /?peek=1   return current values WITHOUT incrementing
 *
 * CORS is locked to the site origin(s) listed in ALLOW_ORIGINS.
 *
 * Note: KV is eventually consistent and not transactional, so two visits
 * landing in the same instant can occasionally share a number (slight
 * undercount under heavy concurrent load). Fine for a personal site.
 */

const ALLOW_ORIGINS = [
  "https://jainojas.com",
  "https://www.jainojas.com",
  "https://maximusstupidus.github.io",
];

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

    if (request.method === "OPTIONS") {
      return new Response(null, { headers: cors });
    }

    const peek = new URL(request.url).searchParams.has("peek");

    let count = parseInt(await env.COUNTER.get("count"), 10) || 0;
    let countries = {};
    try {
      countries = JSON.parse((await env.COUNTER.get("countries")) || "{}");
    } catch (e) {
      countries = {};
    }

    if (!peek) {
      count += 1;
      const cc = request.cf && request.cf.country ? request.cf.country : "XX";
      countries[cc] = (countries[cc] || 0) + 1;
      await env.COUNTER.put("count", String(count));
      await env.COUNTER.put("countries", JSON.stringify(countries));
    }

    return new Response(JSON.stringify({ count, countries }), {
      headers: { ...cors, "Content-Type": "application/json" },
    });
  },
};
