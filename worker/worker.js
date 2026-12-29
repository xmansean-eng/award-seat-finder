// seats.aero API 轉接程式（Cloudflare Worker）
// seats.aero 的 API 不允許網頁直接呼叫（沒有 CORS），由這裡代為轉送。
// 不儲存、不記錄任何金鑰：金鑰存在使用者自己的瀏覽器，隨每次請求帶過來。
const UPSTREAM = "https://seats.aero/partnerapi";
const SEARCH_PARAMS = ["origin_airport", "destination_airport", "start_date", "end_date", "cursor", "skip", "take",
  "order_by", "include_trips", "only_direct_flights", "sources", "cabins", "carriers"];

export default {
  async fetch(req, env) {
    const allowed = String(env.ALLOWED_ORIGINS || "").split(",").map(s => s.trim()).filter(Boolean);
    const origin = req.headers.get("Origin") || "";
    const cors = {
      "Access-Control-Allow-Origin": allowed.includes(origin) ? origin : "null",
      "Access-Control-Allow-Methods": "GET, POST, OPTIONS",
      "Access-Control-Allow-Headers": "Partner-Authorization, Content-Type",
      "Access-Control-Expose-Headers": "X-RateLimit-Remaining, Retry-After",
      "Access-Control-Max-Age": "86400",
      "Cache-Control": "no-store",
      "Vary": "Origin"
    };
    const fail = (status, error) => new Response(JSON.stringify({ error }), {
      status, headers: { ...cors, "Content-Type": "application/json; charset=utf-8" }
    });
    if (!allowed.includes(origin)) return fail(403, "origin_not_allowed");
    if (req.method === "OPTIONS") return new Response(null, { status: 204, headers: cors });

    const key = req.headers.get("Partner-Authorization");
    if (!key) return fail(401, "missing_key");

    const url = new URL(req.url);
    const init = { method: req.method, headers: { "Partner-Authorization": key, "Accept": "application/json" } };
    let target;
    if (req.method === "GET" && url.pathname === "/search") {
      const q = new URLSearchParams();
      for (const p of SEARCH_PARAMS) if (url.searchParams.has(p)) q.set(p, url.searchParams.get(p));
      target = `${UPSTREAM}/search?${q}`;
    } else if (req.method === "POST" && url.pathname === "/refresh") {
      const body = await req.text();
      if (body.length > 20000) return fail(413, "body_too_large");
      init.body = body;
      init.headers["Content-Type"] = "application/json";
      target = `${UPSTREAM}/refresh`;
    } else return fail(404, "not_found");

    let r;
    try { r = await fetch(target, init); } catch (e) { return fail(502, "upstream_unreachable"); }
    const h = new Headers(cors);
    h.set("Content-Type", r.headers.get("Content-Type") || "application/json");
    for (const n of ["X-RateLimit-Remaining", "Retry-After"]) if (r.headers.get(n)) h.set(n, r.headers.get(n));
    return new Response(r.body, { status: r.status, headers: h });
  }
};
