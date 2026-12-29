// 從 seats.aero 的公開 MCP 介面（免帳號，只有 60 天內出發）抓各哩程計畫的放票資料
// 用法：node scripts/fetch.mjs <輸出資料夾>
//   BUDGET    這次最多查幾次（預設 200；介面上限是每個 IP 每天 1,000 次）
//   PROGRAMS  指定計畫，逗號分隔；不指定就更新過期的，最舊的先
// 輸出：index.json（各計畫更新時間）與 <計畫>.json
import { readFile, writeFile, mkdir } from "node:fs/promises";
import { join } from "node:path";

const URL_ = "https://seats.aero/mcp", PAGE = 50, GAP = 700, dir = process.argv[2] || "out";
const budget = Math.min(+process.env.BUDGET || 200, 900), only = (process.env.PROGRAMS || "").split(",").map(s => s.trim()).filter(Boolean);
const rules = JSON.parse(await readFile(new URL("../data/rules.json", import.meta.url), "utf8"));
const home = rules.origins, away = [...new Set(Object.values(rules.regions).flat())];
const CAB = { economy: "Y", premium: "W", business: "J" };
const day = n => new Date(Date.now() + n * 864e5).toISOString().slice(0, 10);
const sleep = ms => new Promise(r => setTimeout(r, ms));
let calls = 0;

async function rpc(args) {
  for (let i = 0; ; i++) {
    if (calls >= budget) throw Object.assign(new Error("這次的查詢額度用完"), { stop: true });
    calls++;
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
      if (r.status === 429) why.stop = true;
      else if (r.status < 500) why.fatal = true;
    } catch (e) { why = e; }
    if (why.fatal || why.stop || i >= 2) throw why;
    await sleep(5000 * (i + 1));
  }
}
/* 列：[出發,目的地,日期,艙等,班號,剩餘位,哩程,抓取時間(小時),起飛,轉機次數,分鐘,稅費,執飛航空] */
async function pull(p) {
  const best = new Map(), now = Date.now();
  for (const [origins, destinations] of [[home, away], [away, home]])
    for (const cabin of Object.keys(CAB))
      for (let offset = 0; ;) {
        const s = await rpc({ origins, destinations, cabin, programs: [p.id], start_date: day(0), end_date: day(59), max_stops: p.stops, max_results: PAGE, offset, sort: "departure_time" });
        for (const f of s.flights) {
          if (f.mileage_program !== p.id || f.cabin !== cabin || f.stops > p.stops || !(f.miles_price > 0)) continue;
          const op = (f.operating_carriers || []).join("+"), dep = f.departs_at.slice(11, 16), date = f.departs_at.slice(0, 10);
          const row = [f.origin, f.destination, date, CAB[cabin], f.flights, +f.remaining_seats || 0, +f.miles_price, Math.floor((now / 6e4 - f.minutes_old) / 60), dep, +f.stops || 0, +f.duration_minutes || 0, f.taxes || "", op];
          // 同一班機以不同共掛班號或艙位出現時，留哩程最低的（Flying Blue 留班號：維珍要用它認出華航班機）
          const k = [f.origin, f.destination, date, cabin, dep, f.stops || p.id === "flyingblue" ? f.flights : op].join("|"), b = best.get(k);
          if (!b || row[6] < b[6] || (row[6] === b[6] && row[5] > b[5])) best.set(k, row);
        }
        await sleep(GAP);
        if (!s.has_more || !(s.next_offset > offset)) break;
        offset = s.next_offset;
      }
  return [...best.values()].sort((a, b) => a[2] < b[2] ? -1 : a[2] > b[2] ? 1 : a[8] < b[8] ? -1 : 1);
}

await mkdir(dir, { recursive: true });
let index = { programs: {} };
try { index = JSON.parse(await readFile(join(dir, "index.json"), "utf8")); } catch { }
const age = p => index.programs[p.id] ? (Date.now() - Date.parse(index.programs[p.id].updated)) / 36e5 : 1e9;
const todo = rules.programs.filter(p => only.length ? only.includes(p.id) : age(p) >= p.every).sort((a, b) => a.every - b.every || age(b) - age(a));
let ok = 0, bad = 0;
for (const p of todo) {
  const need = (index.programs[p.id] || {}).calls || 0;
  if (ok && calls + need > budget) { console.log(`${p.id} 留到下次（約需 ${need} 次）`); continue; }
  const c0 = calls;
  try {
    const rows = await pull(p), updated = new Date().toISOString();
    await writeFile(join(dir, p.id + ".json"), JSON.stringify({ updated, from: day(0), to: day(59), rows }));
    index.programs[p.id] = { updated, rows: rows.length, calls: calls - c0 };
    await writeFile(join(dir, "index.json"), JSON.stringify(index));
    ok++; console.log(`${p.id} ${rows.length} 筆，${calls - c0} 次`);
  } catch (e) {
    bad++; console.log(`::warning::${p.id} 失敗：${e.message}`);
    if (e.stop) break;
  }
}
console.log(`完成 ${ok}，失敗 ${bad}，共查詢 ${calls} 次`);
if (bad && !ok) process.exit(1);
