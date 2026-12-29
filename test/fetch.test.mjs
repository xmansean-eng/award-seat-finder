// 以假回應測試 scripts/fetch.mjs（不連網）
import assert from "node:assert/strict"; import { readFile } from "node:fs/promises";
const seen = []; let first = true;
const f = (o, d, fl, op, prog, cabin, n = 4) => ({ flight_ref: fl + o + d, origin: o, destination: d, cabin, departs_at: "2027-01-05 08:10", stops: 0, flights: fl, miles_price: prog === "virginatlantic" ? 10000 : 15500, mileage_program: prog, operating_carriers: [op], minutes_old: 120, remaining_seats: n });
globalThis.setTimeout = (g => (fn, ms) => g(fn, 0))(globalThis.setTimeout);
globalThis.fetch = async (u, i) => {
  const a = JSON.parse(i.body).params.arguments; seen.push(a);
  if (first) { first = false; return new Response("busy", { status: 503 }); }
  const p = a.programs[0], tw = a.origins.includes("TPE"), o = tw ? "TPE" : "KIX", d = tw ? "KIX" : "TPE";
  let flights = [], has_more = false, next_offset = null;
  if (a.cabin === "economy" && p === "flyingblue") flights = a.offset ? [f(o, d, "CI152", "CI", p, a.cabin)] : [f(o, d, "CI156", "CI", p, a.cabin, 9), f(o, d, "GK54", "GK", p, a.cabin), f(o, d, "KL210", "CI", p, a.cabin)], has_more = !a.offset, next_offset = a.offset ? null : 50;
  if (a.cabin === "economy" && p === "virginatlantic") flights = [f(o, "HAN", "VN579", "VN", p, a.cabin, 3)];
  return new Response(JSON.stringify({ result: { content: [], structuredContent: { flights, has_more, next_offset } } }), { status: 200 });
};
process.argv[2] = "/tmp/asf/avail.json"; await import("../scripts/fetch.mjs");
const r = JSON.parse(await readFile("/tmp/asf/avail.json", "utf8")), fl = r.rows.map(x => x[4]);
assert.deepEqual([...new Set(fl)].sort(), ["CI152", "CI156", "VN579"]);
assert.ok(r.rows.some(x => x[0] === "KIX" && x[1] === "TPE")); assert.equal(r.rows.find(x => x[4] === "CI156")[6], 0); assert.equal(r.rows.find(x => x[4] === "VN579")[6], 10000);
assert.ok(seen.every(a => a.max_stops === 0 && a.max_results === 50 && a.origins.length <= 100)); console.log("fetch ok");
