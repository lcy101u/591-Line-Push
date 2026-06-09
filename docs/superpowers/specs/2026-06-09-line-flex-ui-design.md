# LINE 推播 UI 升級:純文字 → Flex 圖卡(A+B 混合)— 設計文件

- **日期**: 2026-06-09
- **狀態**: 已核可,待寫實作計畫
- **前置**: 已上線的純文字版(見 `2026-06-06-591-line-push-design.md`);執行已改本機 launchd(見 `LOCAL_SETUP.md`)

## 1. 目標

把目前「一長串純文字」的 LINE 推播,升級成 **LINE Flex Message 圖卡**,讓房源一眼看到照片、價格與重點,並可點按進入詳情。

只改「訊息呈現」這一層;抓取條件、新舊比對(seen.json)、失敗通知、launchd 排程 **皆不變**。

### 成功標準

- 收到的推播是圖卡(非純文字):新物件為大圖卡、概覽為精簡卡。
- 每張卡可點「看詳情」開啟該物件 591 頁面。
- 每月訊息量安全落在 LINE 免費額度(200 則)內。
- 抓不到照片 / LINE 無法載入 591 圖時,版面仍完整(自動退回無圖呈現)。

## 2. 使用者看到的訊息結構

每次推播送出 **2 則 Flex 訊息**:

### 訊息一 — 🆕 新物件(大圖卡輪播 carousel)
- 第 1 個 bubble:**摘要卡** — 日期/時間、搜尋條件摘要(台北 5 區·兩房+·≤55,000)、`🆕 N 筆新物件`、`📋 目前共 M 筆`。
- 後續 bubbles:每個新物件一張**大圖卡** —
  - hero:房源縮圖(`510x400`)
  - body:價格(大、橘色,`xx,xxx 元/月`)、標題(最多 2 行)、標籤列(`行政區 · 房型 · 型態`)
  - footer:綠色按鈕「看詳情 ›」→ 連到該物件 591 連結(URI action)
- **無新物件時**:摘要卡文字顯示「🆕 今天沒有新物件」,且不接後續大圖卡。

### 訊息二 — 📋 目前符合條件(精簡卡輪播 carousel)
- 每個 bubble 一張**精簡卡**:左小圖、右側價格+標題(1 行省略)+`行政區·房型·型態`。
- 最後一個 bubble:**「看 591 全部 M 筆 ›」按鈕卡**,連到 `config.yaml` 的 `search_url`。

### Flex / 額度限制處理
- 單一 carousel 最多 **12 個 bubble**(LINE 限制)。
- 訊息一:摘要卡 + 最多 11 張新物件大圖卡;新物件超過 11 筆時,摘要卡標「🆕 N 筆(顯示前 11 筆)」。
- 訊息二:最多 11 張精簡卡 + 1 張「看全部」按鈕卡;超過時精簡卡顯示前 11 筆,其餘靠「看全部」涵蓋。

## 3. 額度試算

LINE 免費額度 200 則/月,每則 Flex 訊息計 1 則。
**2 則/推 × 2 推/天 × 30 天 = 120 則/月**,安全 < 200 ✅。
(未來若需更省:可合併為 1 則輪播 = 60/月,列為範圍外選項。)

## 4. 架構與模組異動

沿用既有結構,僅改呈現層:

| 檔案 | 異動 |
|------|------|
| `src/models.py` | `Listing` 新增 `image: str` 欄位(房源縮圖網址;無則為空字串) |
| `src/scraper.py` | `parse_listings` 從每張 `.item` 的 `img` 讀 `data-src` 取縮圖;抓不到留空字串 |
| `src/formatter.py` | 改產生 Flex JSON:`build_new_carousel(new, current, meta) -> dict`、`build_overview_carousel(current, search_url) -> dict`、`build_messages(...) -> list[dict]`(回傳要送的訊息陣列);保留 `build_failure_message()`(維持純文字即可) |
| `src/line_push.py` | `push()` 改為接受「訊息物件陣列」(`list[dict]`),送 `{"to":..., "messages":[...]}`;純文字情境包成 `{"type":"text","text":...}` |
| `src/main.py` | 成功路徑改呼叫 `formatter.build_messages(...)` → `line_push.push(messages)`;失敗路徑仍送純文字失敗訊息 |

### 圖片處理規則
- 縮圖來源:`.item img` 的 `data-src`(例:`https://img1.591.com.tw/house/.../...jpg!510x400.jpg`)。
- 某筆無縮圖:該大圖卡改用**預設佔位圖**(專案內固定一個 HTTPS 佔位圖網址)或退為無 hero 的卡。
- **LINE 載圖風險**:LINE 伺服器需能抓取 `img1/img2.591.com.tw`。實作時先送單張測試卡驗證;若被防盜連/擋 IP 導致破圖,則大圖卡全面退回「無圖精簡呈現」(版面仍完整)。此為唯一不確定點,已有退路。

## 5. 資料流(不變,只換呈現)

```
launchd → run.sh → main.py
  → scraper.scrape()            # 現在每筆多帶 image
  → state.compute_new(...)
  → messages = formatter.build_messages(new, current, search_url, meta)
  → line_push.push(messages)    # 送 2 則 Flex
  → state.update_seen(...) / save_seen(...)
```

## 6. 錯誤處理與邊界(沿用現況 + 新增)

- 抓取失敗 / 0 筆:仍送純文字「⚠️ 今天 591 抓取失敗」,不動 seen.json。
- 新物件 0 筆:訊息一摘要卡顯示「今天沒有新物件」,訊息二照常。
- 縮圖缺失:用佔位圖,不讓整則訊息失敗。
- Flex JSON 必須符合 LINE schema;送出前結構由單元測試覆蓋。
- carousel 超過 12 bubble:截斷並於摘要/按鈕卡反映。

## 7. 測試策略(TDD)

- `scraper.parse_listings`:用既有 fixture,新增斷言「每筆(或多數)抓得到 `image`,且為 591 圖片網址」。
- `formatter`(純函式):
  - 大圖卡輪播:含摘要 bubble、每個新物件含價格/標題/連結/圖、bubble 數正確、截斷至 12。
  - 精簡卡輪播:含「看全部」按鈕卡、連到 search_url。
  - 無新物件:摘要顯示「今天沒有新物件」、不接大圖卡。
- `line_push`:mock HTTP,驗證送出的 `messages` 為 flex 結構、帶正確 token/userId。
- 端到端:`--dry-run` 印出 Flex JSON;再實送一則到 LINE 驗證真實渲染與圖片載入。

## 8. 範圍外(YAGNI)

- 合併成單則輪播省額度(先做 2 則,清楚優先)。
- 價格/狀態變動追蹤、收藏、互動式按鈕回覆。
- 概覽也用大圖卡(密度太低,放棄)。
- 自架圖片代理以繞過可能的 591 防盜連(僅在實測確定被擋時才考慮)。
