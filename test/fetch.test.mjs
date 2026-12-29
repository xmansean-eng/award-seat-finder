// 以假回應測試 scripts/fetch.mjs（不連網）
import assert from "node:assert/strict"; import { readFile, writeFile, rm, mkdir } from "node:fs/promises"; import { execFileSync } from "node:child_process";
if (process.argv[2] !== "child") {
  const D = "/tmp/asf-out", run = env => execFileSync(process.execPath, [new URL(import.meta.url).pathname, "child"], { env: { ...process.env, ...env }, encoding: "utf8" }), J = async f => JSON.parse(await readFile(`${D}/${f}.json`, "utf8"));
  await rm(D, { recursive: true, force: true });
  let o = run({ BUDGET: "750" }); let ix = await J("index"); assert.equal(Object.keys(ix.programs).length, 14, o);
  let c = (await J("chinaairlines")).rows.filter(x => x[0] === "TPE"); assert.deepEqual(c.map(x => [x[4], x[6]]), [["CI156", 0], ["CI200", 0]], JSON.stringify(c)); assert.match(o, /共查詢 1\d\d 次/);
  let r = (await J("flyingblue")).rows; assert.ok(r.some(x => x[4] === "CI156") && r.some(x => x[4] === "KL9156")); assert.ok(!r.some(x => x[6] === 99999));
  r = (await J("united")).rows.filter(x => x[0] === "TPE"); assert.deepEqual(r.map(x => [x[4], x[6]]), [["CI156", 12000], ["CI200", 15000]], JSON.stringify(r)); assert.ok(!r.some(x => x[9]));
  assert.ok((await J("asiamiles")).rows.some(x => x[9] === 1 && x[4] === "CX1, CX2"));
  o = run({}); assert.match(o, /完成 0，失敗 0，共查詢 0 次/);                                    // 都還新，不查
  for (const k in ix.programs) ix.programs[k].updated = new Date(Date.now() - 864e5).toISOString(); ix.programs.united.calls = 190; await writeFile(`${D}/index.json`, JSON.stringify(ix));
  o = run({ BUDGET: "200" }); assert.match(o, /united 留到下次/); assert.ok((await J("index")).programs.united.calls === 190);
  o = run({ PROGRAMS: "jal", FAIL: "429", BUDGET: "50" }).toString?.() ?? ""; 
} else {
  process.argv[2] = "/tmp/asf-out"; globalThis.setTimeout = (g => (fn, ms) => g(fn, 0))(globalThis.setTimeout); let n = 0;
  globalThis.fetch = async (u, i) => {
    if (process.env.FAIL) { process.exitCode = 0; process.exit = () => { }; return new Response("", { status: +process.env.FAIL }); }
    if (!n++) return new Response("busy", { status: 503 });
    const a = JSON.parse(i.body).params.arguments, p = a.programs[0], tw = a.origins.includes("TPE"), o = tw ? "TPE" : "KIX", d = tw ? "KIX" : "TPE";
    const f = (fl, op, m, dep, stops = 0) => ({ flight_ref: fl, origin: o, destination: d, cabin: a.cabin, departs_at: "2027-01-05 " + dep, stops, flights: fl, miles_price: m, mileage_program: p, operating_carriers: op, minutes_old: 120, remaining_seats: 4, taxes: "$22.70 USD", duration_minutes: 150 });
    let flights = [], has_more = false, next_offset = null;
    if (a.cabin === "economy") { flights = a.offset ? [f("CI200", ["CI"], 15000, "12:00")] : [f("CI156", ["CI"], 12000, "08:10"), f("KL9156", ["CI"], 13000, "08:10"), f("CX1, CX2", ["CX"], 9000, "09:00", 1)]; has_more = !a.offset; next_offset = a.offset ? null : 50; }
    return new Response(JSON.stringify({ result: { content: [], structuredContent: { flights, has_more, next_offset } } }), { status: 200 });
  };
  await import("../scripts/fetch.mjs");
}
if (process.argv[2] !== "/tmp/asf-out") console.log("fetch ok");
