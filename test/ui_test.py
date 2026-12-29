"""頁面測試（不連網）。截圖存在 test/shots/。"""
import http.server, threading, functools, json, os, datetime as D
from playwright.sync_api import sync_playwright
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); SHOT = os.path.join(ROOT, "test", "shots"); os.makedirs(SHOT, exist_ok=True)
class Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Q, directory=ROOT)); threading.Thread(target=srv.serve_forever, daemon=True).start()
URL = f"http://127.0.0.1:{srv.server_port}/"
day = lambda n: (D.date.today() + D.timedelta(n)).isoformat(); T = int(D.datetime.now().timestamp()) - 7200
LIVE = {"updated": D.datetime.now(D.timezone.utc).isoformat(), "from": day(0), "to": day(59), "rows": [
  ["TPE","KIX",day(-1),"Y","CI100",9,0,0,T,"08:10"], ["TPE","KIX",day(5),"Y","CI156",9,0,0,T,"08:10"], ["TPE","KIX",day(5),"Y","CI152",2,0,0,T,"14:20"], ["TPE","KIX",day(9),"J","CI156",1,0,0,T,"08:10"],
  ["TPE","KIX",day(12),"Y","CI<img src=x onerror=window.xss=1>",0,0,0,T,""], ["KIX","TPE",day(8),"Y","CI157",4,0,0,T,"12:00"], ["TPE","PUS",day(7),"Y","KE186",3,7777,1,T,"09:00"], ["TSA","GMP",day(7),"J","CI260",2,0,0,T,"09:00"]]}
GC = {"OKA":407,"FUK":807,"PUS":834,"ICN":907,"MNL":727,"HAN":1016,"SGN":1370,"KIX":1058,"NGO":1149,"NRT":1356,"CTS":1685,"HKG":501,"BKK":1546,"SIN":1996,"KUL":2012,"CGK":2359,"DPS":2361,"CEB":1032,"ROR":1502,"SYD":4511,"YVR":5971,"SEA":6074,"SFO":6469,"LAX":6799,"JFK":7808,"PHX":7104,"LHR":6091,"FRA":5830,"AMS":5878,"VIE":5583,"PRG":5611,"FCO":5980,"HIJ":952,"TAK":992,"TOY":1236}
with sync_playwright() as p:
    b = p.chromium.launch(executable_path=os.environ.get("CHROME", "/usr/bin/google-chrome"), args=["--no-sandbox"]); errs = []
    def page(w=390, h=844, dark=False, live=LIVE):
        c = b.new_context(viewport={"width": w, "height": h}, device_scale_factor=2, is_mobile=w < 600, has_touch=w < 600, color_scheme="dark" if dark else "light")
        c.route("https://raw.githubusercontent.com/**", lambda r: r.fulfill(status=200, headers={"Access-Control-Allow-Origin": "*"}, body=json.dumps(live)) if live else r.fulfill(status=404)); c.route("https://fonts.g**", lambda r: r.abort())
        g = c.new_page(); g.on("pageerror", lambda e: errs.append(str(e))); return g
    ok = lambda g: g.wait_for_function("window.asf")
    wide = lambda g: g.evaluate("document.documentElement.scrollWidth-innerWidth")
    small = lambda g: g.evaluate("[...document.querySelectorAll('button,select,input,summary')].filter(e=>e.offsetParent&&e.getBoundingClientRect().height<43.5).map(e=>e.outerHTML.slice(0,80))")
    g = page(); g.goto(URL); ok(g)
    bad = {k: g.evaluate(f"asf.miles('TPE','{k}')") - v for k, v in GC.items()}; print("與 gcmap 差異（英里）", {k: v for k, v in bad.items() if v}); assert all(abs(v) <= 3 for v in bad.values())
    t = g.inner_text("#out"); assert "2 個目的地" in t and "7,777" in t and "沒有位子" in t; assert wide(g) <= 0 and not small(g), small(g)
    g.click("#to"); g.fill("#to", "大阪"); g.click("#sug button >> nth=0"); assert "KIX" in g.input_value("#to")
    t = g.inner_text("#out"); assert "CI156" in t and "CI100" not in t and "剩 9+ 位" in t and "找維珍客服" in t and "2 小時前" in t; assert not g.evaluate("window.xss"); assert wide(g) <= 0
    g.select_option("#pax", "4"); assert "CI152" not in g.inner_text("#out"); g.select_option("#pax", "1")
    g.fill("#d1", day(6)); g.dispatch_event("#d1", "change"); assert "CI156" not in g.inner_text("#out"); g.fill("#d1", day(0)); g.dispatch_event("#d1", "change")
    g.click("#cab button[data-v=J]"); assert "21,500" in g.inner_text("#out"); g.click("#cab button[data-v=Y]")
    g.click("#swap"); assert "CI157" in g.inner_text("#out") and g.evaluate("location.hash") == "#KIX-TPE-Y"; g.reload(); ok(g); assert "CI157" in g.inner_text("#out")
    g.fill("#to", "PVG"); g.press("#to", "Enter"); assert "不在自動更新" in g.inner_text("#out")
    # 以隨附的首份真實資料截圖；data 分支不存在也要能用
    for i, (w, h, dk, hs) in enumerate(((390, 844, False, ""), (390, 844, False, "#TPE-SGN-Y"), (390, 844, True, "#TPE-%E6%9D%B1%E5%8D%97%E4%BA%9E-Y"), (320, 568, False, "#TPE-VIE-Y"), (844, 390, False, ""), (1280, 900, False, "#TPE-%E6%AD%90%E6%B4%B2-Y"))):
        x = page(w, h, dk, live=None); x.goto(URL + hs); ok(x); assert wide(x) <= 0, w; assert not small(x), small(x); x.screenshot(path=f"{SHOT}/{i}-{w}.png", full_page=True)
    assert not errs, errs; b.close(); print("ui ok")
