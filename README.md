# 哩程票放票查詢

輸入出發地與目的地，查維珍 Virgin Points 的單程兌換點數、有位日期與剩餘機位。版面以 iPhone Safari 為主，電腦也能用。

- 網站：GitHub Pages（`index.html`，純靜態）
- 不用設定就能看：任兩個機場的距離與經濟艙／豪經艙／商務艙點數
- 完成下面設定後：即時查有位日期、班次、剩餘機位，也能要求 seats.aero 重抓

## 設定（第一次使用）

1. **seats.aero Pro 金鑰**：到 [seats.aero 設定頁](https://seats.aero/settings) 的 API 分頁產生（`pro_` 開頭）。每天 1,000 次，限個人非商業使用，部分地區可能無法申請。
2. **轉接程式**：seats.aero 的 API 不允許網頁直接呼叫，需要一個 Cloudflare Worker 代轉（免費方案即可）。
   - 登入 Cloudflare → Workers & Pages → 建立 Worker → 把 [`worker/worker.js`](worker/worker.js) 全部貼上 → 部署
   - 到該 Worker 的 Settings → Variables，新增 `ALLOWED_ORIGINS`，值為 `https://xmansean-eng.github.io`
   - 或在電腦上：`cd worker && npm install && npx wrangler deploy`
3. 打開網站 → 右上角「設定」→ 貼上金鑰與 Worker 網址。

金鑰只存在該裝置的瀏覽器，不會進 repo；Worker 只轉送，不儲存。請勿把金鑰寫進 `config.json`。Worker 網址可以寫進 `config.json` 的 `proxy`，其他裝置就不用再填。

## 資料與計算

- 點數：`data/rules.json`，整理自 [slightlysweets 的維珍兌換文章](https://slightlysweets.com/virginatlantic/)（2026-12）。級距有變時改這個檔。
- 距離：機場座標（[airportsdata](https://pypi.org/project/airportsdata/)，MIT）＋ WGS-84 大圓距離，與 gcmap.com 相同算法。座標略有差異，可能差 1–2 英里；靠近級距邊界時頁面會提醒。
- 放票：[seats.aero](https://seats.aero) 的 Flying Blue 與 Virgin Atlantic 資料，只列直飛。這是快取，可能已被訂走。
- 華航只有 Flying Blue 資料，有位不保證維珍客服一定訂得到。

網址可帶條件，例如 `#TPE-KIX-Y`、`#TPE+TSA-HND-J`。

## 測試

`node test/worker.test.mjs`、`python3 test/ui_test.py`
