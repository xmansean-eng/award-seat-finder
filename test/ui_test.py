"""以假資料測試頁面（不會連到 seats.aero）。截圖存在 test/shots/。"""
import http.server, threading, functools, json, os, datetime as D, re
from urllib.parse import urlparse, parse_qs
from playwright.sync_api import sync_playwright
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); SHOT = os.path.join(ROOT, "test", "shots"); os.makedirs(SHOT, exist_ok=True)
class Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Q, directory=ROOT)); threading.Thread(target=srv.serve_forever, daemon=True).start()
URL = f"http://127.0.0.1:{srv.server_port}/"
day = lambda n: (D.date.today() + D.timedelta(n)).isoformat()
def row(i, src, o, d, n, trips): return {"ID": i, "Source": src, "Date": day(n), "Route": {"OriginAirport": o, "DestinationAirport": d}, "UpdatedAt": D.datetime.now(D.timezone.utc).isoformat(), "AvailabilityTrips": trips}
def trip(fn, seats, cab="economy", stops=0, cost=15500): return {"FlightNumbers": fn, "RemainingSeats": seats, "Cabin": cab, "Stops": stops, "MileageCost": cost, "DepartsAt": day(3) + "T08:10:00Z"}
calls = []; mode = {"status": 200, "polls": 0}
def api(route):
    u = urlparse(route.request.url); q = parse_qs(u.query); H = {"Access-Control-Allow-Origin": "*", "Access-Control-Allow-Headers": "*", "Access-Control-Expose-Headers": "X-RateLimit-Remaining", "X-RateLimit-Remaining": "912", "Content-Type": "application/json"}
    if route.request.method == "OPTIONS": return route.fulfill(status=204, headers=H)
    calls.append((u.path, q, route.request.post_data))
    if mode["status"] != 200: return route.fulfill(status=mode["status"], headers=H, body="{}")
    if u.path == "/refresh": mode["polls"] += 1; return route.fulfill(status=200, headers=H, body=json.dumps({"complete": mode["polls"] > 1}))
    if "cursor" in q: return route.fulfill(status=200, headers=H, body=json.dumps({"data": [row("p2", "flyingblue", "TPE", "KIX", 40, [trip("CI152", 4)])], "hasMore": False}))
    D_ = q["destination_airport"][0].split(","); data = []
    for d in D_:
        data += [row(d+"1", "flyingblue", "TPE", d, 5, [trip("CI156", 9), trip("CI152", 2), trip("CI1, CI2", 5, stops=1), trip("CI156", 1, "business", cost=30000)]),
                 row(d+"2", "flyingblue", "TPE", d, 12, [trip("KE186", 0), trip("KL808", 9), trip("EY1", 3)]),
                 row(d+"3", "virginatlantic", "TPE", d, 12, [trip("KE186", 3, cost=7777)]),
                 row(d+"4", "aeroplan", "TPE", d, 13, [trip("CI999", 9)]),
                 row(d+"5", "flyingblue", "TPE", d, 14, [trip("CI<img src=x onerror=window.xss=1>", 9)])]
    route.fulfill(status=200, headers=H, body=json.dumps({"data": data, "hasMore": len(D_) == 1, "cursor": 77}))
GC = {"OKA":407,"FUK":807,"PUS":834,"ICN":907,"MNL":727,"HAN":1016,"SGN":1370,"KIX":1058,"NGO":1149,"NRT":1356,"CTS":1685,"HKG":501,"BKK":1546,"SIN":1996,"KUL":2012,"CGK":2359,"DPS":2361,"CEB":1032,"ROR":1502,"SYD":4511,"YVR":5971,"SEA":6074,"SFO":6469,"LAX":6799,"JFK":7808,"PHX":7104,"LHR":6091,"FRA":5830,"AMS":5878,"VIE":5583,"PRG":5611,"FCO":5980,"HIJ":952,"TAK":992,"TOY":1236}
with sync_playwright() as p:
    b = p.chromium.launch(executable_path=os.environ.get("CHROME", "/usr/bin/google-chrome"), args=["--no-sandbox"])
    errs = []
    def page(w=390, h=844, dark=False, **k):
        c = b.new_context(viewport={"width": w, "height": h}, device_scale_factor=2, is_mobile=w < 600, has_touch=w < 600, color_scheme="dark" if dark else "light", **k)
        c.route("https://mock.workers.dev/**", api); c.route("https://fonts.g**", lambda r: r.abort())
        g = c.new_page(); g.on("pageerror", lambda e: errs.append(str(e))); return g
    wide = lambda g: g.evaluate("document.documentElement.scrollWidth-innerWidth")
    small = lambda g: g.evaluate("[...document.querySelectorAll('button,select,input,summary')].filter(e=>e.offsetParent&&(e.getBoundingClientRect().height<43.5)).map(e=>e.outerHTML.slice(0,80))")
    g = page(); g.goto(URL); g.wait_for_function("window.asf")
    diff = {k: g.evaluate(f"asf.miles('TPE','{k}')") - v for k, v in GC.items()}; bad = {k: v for k, v in diff.items() if v}
    print("與 gcmap 差異（英里）", bad); assert all(abs(v) <= 3 for v in bad.values()), bad
    print("TSA-HND", g.evaluate("asf.miles('TSA','HND')"), "gcmap 1303")
    assert g.inner_text(".fare strong") == "10,000"; assert wide(g) <= 0; assert not small(g), small(g)
    g.screenshot(path=f"{SHOT}/1-start.png")
    g.click("#go"); assert "金鑰" in g.inner_text("#out"); g.click("[data-a=demo]"); assert "假的" in g.inner_text("#out"); g.screenshot(path=f"{SHOT}/2-demo.png", full_page=True)
    # 建議清單
    g.click("#to"); g.fill("#to", "大阪"); assert "KIX" in g.inner_text("#sug"); g.screenshot(path=f"{SHOT}/3-suggest.png")
    g.fill("#to", "曼谷"); g.click("#sug button >> nth=0"); assert g.inner_text(".fare strong") == "11,500", g.inner_text(".fare")
    g.fill("#to", "kix"); g.press("#to", "Enter"); assert "KIX" in g.input_value("#to")
    # 設定後查詢
    g.click("#set"); g.fill("#key", "pro_test"); g.fill("#proxy", "http://bad.example"); g.click("#sf button[type=submit]"); assert g.evaluate("dlg.open")
    g.fill("#proxy", "https://mock.workers.dev/"); g.screenshot(path=f"{SHOT}/4-settings.png"); g.click("#sf button[type=submit]")
    g.wait_for_selector(".dest"); t = g.inner_text("#out"); print(t)
    assert "CI156" in t and "7,777" in t and "維珍有位" in t and "剩 4 位" in t and "912" in t
    assert "KL808" not in t and "EY1" not in t and "CI999" not in t and "CI1, CI2" not in t
    assert not g.evaluate("window.xss"); assert wide(g) <= 0; assert not small(g), small(g); g.screenshot(path=f"{SHOT}/5-results.png", full_page=True)
    g.select_option("#pax", "4"); t = g.inner_text("#out"); assert "剩 2 位" not in t and "剩 3 位" not in t; g.select_option("#pax", "1")
    g.click("#cab button[data-v=J]"); assert "21,500" in g.inner_text(".dest"); g.click("#cab button[data-v=Y]")
    n = len(calls); g.evaluate("window.setTimeout=(f=>(a,b)=>f(a,Math.min(b||0,50)))(window.setTimeout)"); g.click("[data-a=re]"); assert g.inner_text("[data-a=re]") == "重抓中…"; g.wait_for_function("(b=>b&&b.textContent==='重抓最新機位')(document.querySelector('[data-a=re]'))")
    pr = [c for c in calls[n:] if c[0] == "/refresh"]; assert len(pr) == 2 and len([c for c in calls[n:] if c[0] == "/search"]) == 2, calls[n:]
    # 區域
    g.click("#reg button[data-v=日韓]"); g.wait_for_timeout(100); g.screenshot(path=f"{SHOT}/6-region.png", full_page=True); g.click("#go"); g.wait_for_selector(".dest"); assert g.locator(".dest").count() == 17; assert wide(g) <= 0; g.screenshot(path=f"{SHOT}/7-region-results.png")
    # 錯誤
    for s, w in ((401, "金鑰無效"), (429, "額度"), (500, "500")):
        mode["status"] = s; g.click("#go"); g.wait_for_selector(".msg.bad"); assert w in g.inner_text("#out")
    mode["status"] = 200; g.reload(); g.wait_for_selector(".dest"); print("重開自動查詢 ok")
    for i, (w, h, dk) in enumerate(((320, 568, False), (390, 844, True), (844, 390, False), (1280, 900, False))):
        x = page(w, h, dk); x.goto(URL + "#TPE+TSA-HND-Y"); x.wait_for_function("window.asf"); x.click("#go"); x.click("[data-a=demo]"); assert wide(x) <= 0, w; x.screenshot(path=f"{SHOT}/8-{w}{'-dark' if dk else ''}.png", full_page=w < 400)
    assert not errs, errs; b.close(); print("ui ok")
