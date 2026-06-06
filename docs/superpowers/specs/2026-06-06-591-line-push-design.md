# 591 房源每日自動推送到 LINE — 設計文件

- **日期**: 2026-06-06
- **狀態**: 已核可,待寫實作計畫
- **作者**: young + Claude

## 1. 目標

打造一個**完全自動化**的系統,每天兩次(早上 09:00、下午 14:00)抓取 591 租屋網上
符合指定條件的房源,並把結果(含標題、價格、連結)推送到使用者的 LINE。

使用者的日常操作 = **只有收 LINE 訊息**。設定完成後不需開電腦、不需點任何按鈕。

### 成功標準

- 每天 09:00 與 14:00(台灣時間)各收到一則 LINE 訊息。
- 訊息中**新出現的物件**會被特別標記,並附上目前所有符合條件的物件概覽。
- 系統不會每天重複「轟炸」同一批舊房源(靠記憶看過的物件達成)。
- 抓取失敗時會主動通知,不會讓使用者誤以為「今天沒新房 = 真的沒新房」。

## 2. 房源條件(寫死進設定,使用者不需每天碰)

| 項目 | 值 |
|------|-----|
| 地區 | 台北市:松山區、南港區、信義區、大安區、內湖區 |
| 建物型態 | 公寓 或 電梯大樓 |
| 格局 | 兩房以上 |
| 租金上限 | 55,000 元 / 月 |

> **實作注意**:上述條件需在實作時翻譯成 591 實際的搜尋參數(region / section / 格局 / 型態 / 租金),
> 並**實際執行一次驗證確實抓到正確結果**才算完成,不可只憑推測。「兩房以上 + 公寓/電梯大樓」
> 對應到 591 哪幾個篩選鈕需經實測確認。

## 3. 關鍵技術決策

| 決策 | 選擇 | 理由 |
|------|------|------|
| 資料來源 | **Playwright 無頭瀏覽器** | 最能抵抗 591 防爬;一天兩次的頻率不在意速度 |
| 執行環境 | **GitHub Actions** 排程 (cron) | 免費、不需自備常開主機 |
| 推送管道 | **LINE Messaging API** (push message) | LINE Notify 已於 2025/3 關閉;Messaging API 免費額度 200 則/月,本案約 60 則/月 |
| 狀態保存 | 把 `seen.json` **commit 回 repo** | Actions 每次執行無狀態;低頻低量,commit 回 repo 最簡單可靠 |
| 程式語言 | **Python** | 抓取 + HTTP 推送生態最成熟 |
| 訊息格式 | **純文字 + 連結**(第一版) | 最穩定;日後可升級為 Flex 圖卡 |

## 4. 架構與模組

```
591-line-push/
├── config.yaml            # 搜尋條件(翻譯後的 591 搜尋網址/參數)、推送筆數上限
├── src/
│   ├── scraper.py         # Playwright 開搜尋 → 抓出每筆 {id, title, price, district, link}
│   ├── state.py           # 讀寫 seen.json,計算「新物件」(純函式)
│   ├── formatter.py       # 組純文字訊息:🆕 新物件區 + 目前符合清單概覽(純函式)
│   ├── line_push.py       # 呼叫 LINE Messaging API push 給指定 userId
│   └── main.py            # 編排:抓 → 比對 → 組訊息 → 推 → 更新 seen.json
├── tests/                 # state / formatter 單元測試 + scraper 對固定範本的解析測試
├── seen.json              # 看過的物件 ID(由 Actions 自動 commit)
├── requirements.txt
└── .github/workflows/daily.yml   # 每日 09:00 與 14:00(台灣)cron 排程
```

### 模組職責(每個單元職責單一、可獨立測試)

- **scraper.py** — 輸入:搜尋設定;輸出:`list[Listing]`,每筆含 `id`(取自連結數字)、
  `title`、`price`、`district`、`link`。負責 Playwright 開頁、必要時翻頁/捲動、解析欄位。
- **state.py** — 純函式。`load_seen(path) -> dict`、`compute_new(current, seen) -> list`、
  `update_seen(seen, current) -> dict`(含 60 天過期清理)、`save_seen(path, seen)`。
- **formatter.py** — 純函式。輸入:新物件清單 + 全部符合清單;輸出:LINE 訊息字串。
  處理 5000 字上限截斷(超過標「…還有 N 筆」)。
- **line_push.py** — 呼叫 LINE push API,讀環境變數 `LINE_CHANNEL_ACCESS_TOKEN`、`LINE_USER_ID`。
- **main.py** — 串接流程,並支援 `--dry-run`(抓+組訊息但只印出、不推、不動 seen.json)。

## 5. 資料流

```
GitHub Actions (cron 09:00 / 14:00 TW)
  → main.py
    → scraper.scrape(config)            # 取得目前符合條件的所有物件
    → seen = state.load_seen()
    → new = state.compute_new(current, seen)
    → msg = formatter.build(new, current)
    → line_push.push(msg)               # 推到使用者 LINE
    → seen = state.update_seen(seen, current)
    → state.save_seen(seen)             # 寫回檔案
  → workflow commit & push seen.json
```

## 6. 錯誤處理與邊界

- **抓取失敗 / 被擋 / 0 筆**:**不**覆蓋 `seen.json`(避免清空記憶導致下次全變「新」),
  並推一則「⚠️ 今天抓取失敗」通知。
- **LINE 推送失敗**:該次 Actions 標記為失敗(GitHub 上可見),且不更新 `seen.json`,下次自動重試。
- **seen.json 膨脹**:超過 60 天未再出現的 ID 自動清除。
- **物件 ID**:以 591 連結中的數字 ID 為唯一鍵。
- **時區**:Actions cron 為 UTC,需換算台灣時間(09:00 = `0 1 * * *`,14:00 = `0 6 * * *`)。
- **訊息長度**:LINE 單則上限 5000 字,清單過長自動截斷並標「…還有 N 筆」。

## 7. 測試策略(TDD)

- `state.py`、`formatter.py` 為純函式 → 先寫測試再實作:涵蓋新舊比對、空清單、過期清理、截斷。
- `scraper.py` → 存一份 591 結果頁範本檔,測試解析邏輯,不打真實網路。
- `line_push.py` → mock HTTP 呼叫。
- `--dry-run` 模式 → 供本機端到端驗證(真抓 + 組訊息,只印出)。

## 8. 使用者一次性設定(將寫成 SETUP 步驟文件)

1. 在 LINE Developers 建立 Messaging API channel(免費)→ 取得 **Channel access token**。
2. 將 Bot 加為好友 → 取得自己的 **userId**(附小工具協助取得)。
3. 建 GitHub repo,將 token 與 userId 放入 **GitHub Secrets**(不寫入程式碼)。
4. 房源條件已寫入 `config.yaml`(松山/南港/信義/大安/內湖、公寓或電梯大樓、兩房以上、租金 55000 以內)。

設定完成後,系統即每日 09:00 與 14:00 自動執行,使用者僅需收訊息。

## 9. 範圍外(YAGNI)

- Flex Message 圖卡(第二版再考慮)。
- 多使用者 / 多條件訂閱。
- 網頁管理介面。
- 價格變動追蹤(本版僅追蹤「新物件出現」)。
