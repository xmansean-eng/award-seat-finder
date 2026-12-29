"""頁面測試（不連網）。截圖存在 test/shots/。LIVE=<資料夾> 可改用真實資料截圖。"""
import http.server, threading, functools, json, os, datetime as D
from urllib.parse import quote
from playwright.sync_api import sync_playwright
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); SHOT = os.path.join(ROOT, "test", "shots"); os.makedirs(SHOT, exist_ok=True)
class Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Q, directory=ROOT)); threading.Thread(target=srv.serve_forever, daemon=True).start()
URL = f"http://127.0.0.1:{srv.server_port}/"
day = lambda n: (D.date.today() + D.timedelta(n)).isoformat(); NOW = D.datetime.now(D.timezone.utc).isoformat(); H = int(D.datetime.now().timestamp() // 3600) - 2
def R(o, d, n, cab, fl, seats, miles, dep="08:10", stops=0, dur=150, tax="$22.70 USD", op=None): return [o, d, day(n), cab, fl, seats, miles, H, dep, stops, dur, tax, op or fl[:2]]
F = lambda rows: {"updated": NOW, "from": day(0), "to": day(59), "rows": rows}
FILES = {"virginatlantic": F([R("TPE","PUS",7,"Y","KE186",3,7777)]),
 "flyingblue": F([R("TPE","KIX",-1,"Y","CI100",9,15500), R("TPE","KIX",5,"Y","CI156",9,15500), R("TPE","KIX",5,"Y","CI152",2,15500,"14:20"), R("TPE","KIX",9,"J","CI156",1,30000), R("TPE","KIX",6,"Y","GK54",9,15500), R("TPE","KIX",6,"Y","KL9156",9,99000,op="CI"), R("KIX","TPE",8,"Y","CI157",4,15500)]),
 "asiamiles": F([R("TPE","NRT",10,"Y","CX407, CX500",2,22000,stops=1,dur=555,op="CX"), R("TPE","HKG",3,"Y","CX<img src=x onerror=window.xss=1>",0,8000,op="CX")]),
 "united": F([R("TPE","NRT",4,"Y",f"BR{i}",i%10,8000+i*500,f"{8+i:02d}:00") for i in range(9)] + [R("TPE","NRT",4,"J","NH854",1,45000)])}
FILES["chinaairlines"] = F([R("TPE","KIX",5,"Y","CI156",9,0,tax=""), R("TPE","KIX",5,"J","CI156",1,0,tax=""), R("TPE","FUK",6,"Y","CI110",2,0,tax="")])
FILES["index"] = {"programs": {k: {"updated": NOW, "rows": 1, "calls": 1} for k in FILES}}
if os.environ.get("LIVE"): REAL = {f[:-5]: open(os.path.join(os.environ["LIVE"], f)).read() for f in os.listdir(os.environ["LIVE"]) if f.endswith(".json")}
GC = {"OKA":407,"FUK":807,"PUS":834,"ICN":907,"MNL":727,"HAN":1016,"SGN":1370,"KIX":1058,"NGO":1149,"NRT":1356,"CTS":1685,"HKG":501,"BKK":1546,"SIN":1996,"KUL":2012,"CGK":2359,"DPS":2361,"CEB":1032,"ROR":1502,"SYD":4511,"YVR":5971,"SEA":6074,"SFO":6469,"LAX":6799,"JFK":7808,"PHX":7104,"LHR":6091,"FRA":5830,"AMS":5878,"VIE":5583,"PRG":5611,"FCO":5980,"HIJ":952,"TAK":992,"TOY":1236}
with sync_playwright() as p:
    b = p.chromium.launch(executable_path=os.environ.get("CHROME", "/usr/bin/google-chrome"), args=["--no-sandbox"]); errs = []
    def page(w=390, h=844, dark=False, files=None):
        c = b.new_context(viewport={"width": w, "height": h}, device_scale_factor=2, is_mobile=w < 600, has_touch=w < 600, color_scheme="dark" if dark else "light")
        def raw(r):
            k = r.request.url.split("/")[-1][:-5]; f = files if files is not None else {a: json.dumps(v) for a, v in FILES.items()}
            r.fulfill(status=200, headers={"Access-Control-Allow-Origin": "*"}, body=f[k]) if k in f else r.fulfill(status=404, headers={"Access-Control-Allow-Origin": "*"})
        c.route("https://raw.githubusercontent.com/**", raw); c.route("https://fonts.g**", lambda r: r.abort())
        g = c.new_page(); g.on("pageerror", lambda e: errs.append(str(e))); return g
    ok = lambda g: (g.wait_for_function("window.asf"), g.wait_for_timeout(200))
    wide = lambda g: g.evaluate("document.documentElement.scrollWidth-innerWidth")
    small = lambda g: g.evaluate("[...document.querySelectorAll('button,select,input,summary')].filter(e=>e.offsetParent&&e.getBoundingClientRect().height<43.5).map(e=>e.outerHTML.slice(0,80))")
    out = lambda g: g.inner_text("#out")
    g = page(); g.goto(URL); ok(g)
    bad = {k: g.evaluate(f"asf.miles('TPE','{k}')") - v for k, v in GC.items()}; assert all(abs(v) <= 3 for v in bad.values()), bad
    # 維珍：合併 Flying Blue 的華航位子
    t = out(g); assert "2 個目的地" in t and "7,777" in t and "沒有位子" in t, t; assert wide(g) <= 0 and not small(g), small(g)
    g.click(".dest[data-d=KIX] > summary"); g.wait_for_timeout(100); assert "CI156" in out(g)
    g.click("#to"); g.fill("#to", "大阪"); g.click("#sug button >> nth=0"); g.wait_for_timeout(200)
    t = out(g); assert "CI156" in t and "10,000" in t and "找維珍客服" in t and "小時前" in t and not any(x in t for x in ("CI100", "GK54", "KL9156")), t
    g.select_option("#pax", "4"); assert "CI152" not in out(g); g.select_option("#pax", "1")
    g.fill("#d1", day(6)); g.dispatch_event("#d1", "change"); g.wait_for_timeout(200); assert "CI156" not in out(g); g.fill("#d1", day(0)); g.dispatch_event("#d1", "change"); g.wait_for_timeout(200)
    g.click("#cab button[data-v=J]"); g.wait_for_timeout(200); assert "21,500" in out(g); g.click("#cab button[data-v=Y]"); g.wait_for_timeout(200)
    g.click("#swap"); g.wait_for_timeout(200); assert "CI157" in out(g) and g.evaluate("location.hash") == "#KIX-TPE-Y-virginatlantic"
    # 換計畫
    assert g.locator("#prog optgroup").count() == 3 and g.locator("#prog option").count() == 14; assert "尚無資料" in g.inner_text("#prog option[value=jal]")
    g.click("#swap"); g.select_option("#prog", "flyingblue"); g.wait_for_timeout(200); t = out(g); assert "15,500" in t and "GK54" in t and "捷星日本" in t and "US$22.70" in t
    g.fill("#to", "NRT"); g.press("#to", "Enter"); g.select_option("#prog", "united"); g.wait_for_timeout(200); t = out(g); assert "8,000" in g.inner_text(".fare strong") and "還有 6 班" in t and "長榮 BR0" in t and "45,000" in g.inner_text(".fare"), t; assert not small(g), small(g)
    g.click(".more summary"); assert "BR8" in out(g); assert wide(g) <= 0
    g.select_option("#prog", "asiamiles"); g.wait_for_timeout(200); t = out(g); assert "轉 1 次，9 時 15 分" in t and "含轉機" in t; g.click("#reg button[data-v=香港]"); g.wait_for_timeout(200); assert "HKG" in g.input_value("#to") and "位數未提供" in out(g) and not g.evaluate("window.xss")
    g.reload(); ok(g); assert g.input_value("#prog") == "asiamiles" and "HKG" in out(g)
    g.select_option("#prog", "jal"); g.wait_for_timeout(300); assert "暫時讀不到" in out(g); g.select_option("#prog", "united"); g.wait_for_timeout(200); g.fill("#to", "PVG"); g.press("#to", "Enter"); g.wait_for_timeout(200); assert "不在自動更新" in out(g)
    # 華夏：官網三級表的一半
    want = {"TPE-NRT-Y": [17500,19000,20000], "TPE-FUK-Y": [15000,16000,17500], "TPE-HKG-J": [25000,25000,30000], "KHH-HKG-W": None, "TPE-FRA-J": [80000,95000,105000], "TPE-JFK-Y": [45000,50000,55000], "LAX-TPE-W": [60000,67500,75000], "TPE-SYD-Y": [40000,45000,52500], "TPE-KUL-J": [27500,35000,40000], "NRT-SIN-Y": [17500,19000,20000], "TPE-KHH-Y": None, "LAX-JFK-Y": None}
    for k, v in want.items(): o_, d_, c_ = k.split("-"); assert g.evaluate(f"asf.dyn('{o_}','{d_}','{c_}')") == v, k
    g.select_option("#prog", "chinaairlines"); g.fill("#to", "KIX"); g.press("#to", "Enter"); g.wait_for_timeout(200); t = out(g) + g.inner_text(".fare"); assert "17,500" in t and "最高 20,000" in t and "有限 19,000" in t and "商務艙 30,000 起" in t, t; assert wide(g) <= 0
    g.goto(URL + "#TPE-PUS-Y"); g.reload(); ok(g)   # 舊網址仍可用
    f = REAL if os.environ.get("LIVE") else None
    for i, (w, h, dk, hs) in enumerate(((390, 844, False, f"#TPE-{quote('日韓')}-Y-asiamiles"), (390, 844, False, "#TPE-BKK-Y-chinaairlines"), (390, 844, False, f"#TPE-{quote('日韓')}-J-chinaairlines"), (390, 844, True, f"#TPE-{quote('歐洲')}-J-aeroplan"), (320, 568, False, "#TPE-HKG-Y-alaska"), (844, 390, False, ""), (1280, 900, False, f"#TPE-{quote('日韓')}-Y-qantas"))):
        x = page(w, h, dk, f); x.goto(URL + hs); ok(x); x.wait_for_timeout(500); assert wide(x) <= 0, w; assert not small(x), small(x); x.screenshot(path=f"{SHOT}/{i}-{w}.png", full_page=True)
        if f: print(hs, x.inner_text("#out")[:120].replace("\n", " "))
    assert not errs, errs; b.close(); print("ui ok")
