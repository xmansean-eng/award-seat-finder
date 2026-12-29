// 從 seats.aero 的公開 MCP 介面（免帳號，只有 60 天內出發）抓放票資料，輸出 avail.json
// 用法：node scripts/fetch.mjs out/avail.json
import { readFile, writeFile, mkdir } from "node:fs/promises";
import { dirname } from "node:path";

const URL_ = "https://seats.aero/mcp", PAGE = 50, GAP = 800, MAX_CALLS = 160;
const rules = JSON.parse(await readFile(new URL("../data/rules.json", import.meta.url), "utf8"));
const home = rules.origins, away = [...new Set(Object.values(rules.regions).flat())];
const phone = Object.keys(rules.chartAirlines).filter(k => rules.chartAirlines[k][1] === "phone");
const day = n => new Date(Date.now() + n * 864e5).toISOString().slice(0, 10);
const sleep = ms => new Promise(r => setTimeout(r, ms));
let calls = 0;

async function rpc(args) {
  for (let i = 0; ; i++) {
    if (++calls > MAX_CALLS) throw new Error("超過單次查詢上限");
    let why;
    try {
      const r = await fetch(URL_, {
        method: "POST", signal: AbortSignal.timeout(60000),
        headers: { "Content-Type": "application/json", "Accept": "application/json, text/event-stream", "MCP-Protocol-Version": "2025-06-18", "User-Agent": "award-seat-finder (+https://github.com/xmansean-eng/award-seat-finder)" },
        body: JSON.stringify({ jsonrpc: "2.0", id: calls, method: "tools/call", params: { name: "get_flights", arguments: args } })
      });
      const t = await r.text();
      if (r.ok) {
        const j = JSON.parse(t.trimStart().startsWith("{") ? t : (t.match(/^data: (.*)$/m) || [])[1] || "{}"), s = j.result && j.result.structuredContent;
        if (s && Array.isArray(s.flights) && !j.result.isError) return s;
        throw Object.assign(new Error("回應沒有航班資料：" + t.slice(0, 200)), { fatal: true });
      }
      why = new Error("HTTP " + r.status);
      if (r.status !== 429 && r.status < 500) why.fatal = true;
    } catch (e) { why = e; }
    if (why.fatal || i >= 2) throw why;
    await sleep(5000 * (i + 1));
  }
}
async function pull(origins, destinations, cabin, program, carriers) {
  const out = [];
  for (let offset = 0; ;) {
    const s = await rpc({ origins, destinations, cabin, programs: [program], operating_carriers: carriers, start_date: day(0), end_date: day(59), max_stops: 0, max_results: PAGE, offset, sort: "departure_time" });
    out.push(...s.flights);
    if (!s.has_more || !(s.next_offset > offset)) return out;
    offset = s.next_offset; await sleep(GAP);
  }
}

const CAB = { economy: "Y", premium: "W", business: "J" }, rows = new Map(), now = Date.now();
for (const [o, d] of [[home, away], [away, home]])
  for (const cabin of Object.keys(CAB))
    // 華航等要找客服的：看 Flying Blue 有沒有位。其他：直接看維珍本身
    for (const [program, carriers] of [["flyingblue", phone], ["virginatlantic", null]]) {
      for (const f of await pull(o, d, cabin, program, carriers)) {
        const al = String(f.flights).slice(0, 2), op = f.operating_carriers || [], v = program === "virginatlantic";
        if (f.stops !== 0 || f.mileage_program !== program || f.cabin !== cabin) continue;
        if (!v && !(op.length === 1 && op[0] === al && phone.includes(al))) continue; // 共掛班號不算
        const row = [f.origin, f.destination, f.departs_at.slice(0, 10), CAB[cabin], f.flights, +f.remaining_seats || 0, v ? +f.miles_price : 0, v ? 1 : 0, Math.floor((now - f.minutes_old * 6e4) / 1000), f.departs_at.slice(11, 16)];
        rows.set(row.slice(0, 5).join("|") + "|" + row[7], row);
      }
      await sleep(GAP);
    }
if (!rows.size) throw new Error("沒有抓到任何資料，保留上一份");
const res = { updated: new Date().toISOString(), from: day(0), to: day(59), calls, rows: [...rows.values()].sort((a, b) => a[2] < b[2] ? -1 : a[2] > b[2] ? 1 : 0) };
const out = process.argv[2] || "out/avail.json";
await mkdir(dirname(out), { recursive: true });
await writeFile(out, JSON.stringify(res));
console.log(`${rows.size} 筆，查詢 ${calls} 次`);
