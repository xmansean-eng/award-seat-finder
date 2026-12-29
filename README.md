# 哩程票放票查詢

選出發地與目的地，看維珍 Virgin Points 的單程兌換點數、有位日期與剩餘機位。版面以 iPhone Safari 為主，電腦也能用。免金鑰、免費用。

- 網站：GitHub Pages（`index.html`，純靜態）
- 自動更新：GitHub Actions 每 4 小時抓一次，結果放在 `data` 分支的 `avail.json`，網頁直接讀取
- 馬上更新：Actions → 更新放票資料 → Run workflow

## 第一次設定

1. Settings → Pages → Source 選 `Deploy from a branch`，分支 `main`、資料夾 `/ (root)`。
2. Actions 分頁若顯示停用，按啟用。推送後會自動跑第一次。

公開 repo 若 60 天沒有任何活動，GitHub 會停掉排程，到 Actions 分頁重新啟用即可。

## 範圍

- 出發日 60 天內、只列直飛（seats.aero 免帳號介面的上限）
- 台灣（桃園、松山、高雄、台中）往返 `data/rules.json` 裡 `regions` 的城市；要增減城市就改這個檔
- 其他航線仍可查距離與點數

## 資料與計算

- 放票：[seats.aero](https://seats.aero) 的公開 MCP 介面。這是快取，可能已被訂走。
  - 華航、東航、印尼鷹航：看 Flying Blue 有沒有位，要找維珍客服確認與開票
  - 其他航空：直接看維珍本身有沒有位，點數用維珍的報價
  - 執飛航空不是維珍夥伴的班機（例如捷星、日航）會排除
- 點數：`data/rules.json`，整理自 [slightlysweets 的維珍兌換文章](https://slightlysweets.com/virginatlantic/)（2026-12）。級距有變時改這個檔。
- 距離：機場座標（[airportsdata](https://pypi.org/project/airportsdata/)，MIT）＋ WGS-84 大圓距離，與 gcmap.com 相差最多約 2 英里；靠近級距邊界時頁面會提醒。
- `data/avail.json` 是首份資料，讀不到 `data` 分支時才會用到。

網址可帶條件，例如 `#TPE-SGN-Y`、`#TPE+TSA-HND-J`。

## 測試

`node test/fetch.test.mjs`、`python3 test/ui_test.py`
