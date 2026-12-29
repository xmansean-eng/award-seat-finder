# 哩程票放票查詢

選哩程計畫、出發地與目的地，看單程兌換所需哩程、有位日期與剩餘機位。版面以 iPhone Safari 為主，電腦也能用。免金鑰、免費用。

| 聯盟 | 哩程計畫 |
|---|---|
| 天合聯盟 SkyTeam | 華航 華夏哩程、維珍 Flying Club、法荷航 Flying Blue、達美 SkyMiles |
| 寰宇一家 Oneworld | 國泰 亞洲萬里通、日航 JMB、阿拉斯加 Atmos Rewards、美航 AAdvantage、澳航、卡達、芬航 |
| 星空聯盟 Star Alliance | 加航 Aeroplan、聯航 MileagePlus、LifeMiles |

- 網站：GitHub Pages（`index.html`，純靜態）
- 自動更新：GitHub Actions 每 4 小時檢查，更新過期的計畫。維珍、法荷航、亞洲萬里通約每 8 小時一次，其他每天一次。結果放在 `data` 分支，每個計畫一個檔
- 馬上更新：Actions → 更新放票資料 → Run workflow，可指定計畫代號（見 `data/rules.json` 的 `programs`）

## 第一次設定

1. Settings → Pages → Source 選 `Deploy from a branch`，分支 `main`、資料夾 `/ (root)`。
2. Actions 分頁若顯示停用，按啟用。推送後會自動跑第一次。

公開 repo 若 60 天沒有任何活動，GitHub 會停掉排程，到 Actions 分頁重新啟用即可。

## 範圍

- 出發日 60 天內（seats.aero 免帳號介面的上限）；每個 IP 每天最多 1,000 次查詢，目前一天約 800 次
- 多數計畫只列直飛；亞洲萬里通、日航、卡達、芬航直飛少，另列轉機 1 次
- 台灣（桃園、松山、高雄、台中）往返 `data/rules.json` 裡 `regions` 的城市；要增減城市或計畫就改這個檔，查詢次數會跟著變
- 長榮、新航、土航等計畫目前在公開介面沒有台灣航線的資料，所以沒有列入

## 資料與計算

- 放票：[seats.aero](https://seats.aero) 的公開 MCP 介面。這是快取，可能已被訂走。各計畫的哩程與稅費直接用抓到的報價。
- 華夏哩程：seats.aero 沒有這個計畫。哩程用[華航官網](https://www.china-airlines.com/tw/zh/member/miles/redeem/reward-ticket)的三級兌換表（`data/rules.json` 的 `dynasty`，2026-12-29 核對；亞洲分區名單來自 [slightlysweets](https://slightlysweets.com/chinaairlines/)），位子則合併法荷航、達美、澳航看得到的華航直飛班機。華夏會員實際能換的可能不同。
- 維珍另外合併華航、東航、印尼鷹航放給 Flying Blue 的位子（要找維珍客服），點數用 `data/rules.json` 的級距表，整理自 [slightlysweets 的文章](https://slightlysweets.com/virginatlantic/)（2026-12）。
- 距離：機場座標（[airportsdata](https://pypi.org/project/airportsdata/)，MIT）＋ WGS-84 大圓距離，與 gcmap.com 相差最多約 2 英里；靠近維珍級距邊界時頁面會提醒。

網址可帶條件，例如 `#TPE-SGN-Y-virginatlantic`、`#TPE-NRT-J-asiamiles`。

## 測試

`node test/fetch.test.mjs`、`python3 test/ui_test.py`
