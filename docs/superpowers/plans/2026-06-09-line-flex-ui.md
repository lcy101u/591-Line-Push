# LINE Flex 圖卡 UI Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 把 LINE 推播從純文字升級為 Flex 圖卡:🆕 新物件用大圖卡輪播、📋 概覽用精簡卡輪播,每張卡可點進 591。

**Architecture:** 只改呈現層。`scraper` 多抓房源縮圖(`data-src`),`formatter` 改產生 LINE Flex JSON(純函式),`line_push` 改送訊息陣列,`main` 串接。抓取條件、seen.json 比對、失敗通知、launchd 排程不變。

**Tech Stack:** Python 3.11、BeautifulSoup、LINE Messaging API(Flex Message)、pytest。

---

## File Structure

```
src/models.py      # Listing 加 image 欄位
src/scraper.py     # parse_listings 多抓 image(data-src)
src/formatter.py   # 改為產生 Flex JSON:build_messages / build_new_carousel / build_overview_carousel
src/line_push.py   # push 改收 list[dict] 訊息陣列
src/main.py        # 串新 formatter + show_images 開關
config.yaml        # 加 summary_label、show_images
tests/test_*.py    # 對應更新
```

LINE Flex 規則(本案採用):單一 carousel 最多 12 bubble;一次 push 送 2 則 Flex 訊息。

---

### Task 1: Listing 加 image 欄位

**Files:**
- Modify: `src/models.py`

- [ ] **Step 1: 改 models.py(image 預設空字串,確保既有測試不破)**

```python
from dataclasses import dataclass


@dataclass(frozen=True)
class Listing:
    id: str          # 取自 591 連結的數字 ID,唯一鍵
    title: str
    price: int       # 月租金,整數(元)
    district: str    # 行政區,如「大安區」
    link: str        # 完整網址
    image: str = ""  # 房源縮圖網址(取自 data-src;無則空字串)
```

- [ ] **Step 2: 確認既有測試仍過**

Run: `cd /Users/young/591-line-push && . .venv/bin/activate && pytest -q`
Expected: 15 passed(image 有預設值,既有 Listing(...) 建構不受影響)

- [ ] **Step 3: Commit**

```bash
git add src/models.py
git commit -m "feat: add image field to Listing"
```

---

### Task 2: scraper 抓房源縮圖

**Files:**
- Modify: `src/scraper.py`
- Test: `tests/test_scraper.py`

縮圖在每張 `.item` 的 `img` 標籤的 `data-src`(例:`https://img1.591.com.tw/house/.../...jpg!510x400.jpg`;`src` 是 SVG 佔位圖,不要用)。

- [ ] **Step 1: 加失敗測試(對既有 fixture)**

在 `tests/test_scraper.py` 末端新增:

```python
def test_parse_listings_extracts_images():
    html = _FIXTURE.read_text(encoding="utf-8")
    listings = scraper.parse_listings(html)
    with_img = [l for l in listings if l.image.startswith("https://img") and "591" in l.image]
    # 多數卡片應抓得到 591 縮圖
    assert len(with_img) >= len(listings) * 0.6
    assert with_img[0].image.endswith(".jpg") or "jpg" in with_img[0].image
```

- [ ] **Step 2: 執行確認失敗**

Run: `pytest tests/test_scraper.py::test_parse_listings_extracts_images -v`
Expected: FAIL(目前 image 全為空字串)

- [ ] **Step 3: 在 parse_listings 內補抓 image**

在 `src/scraper.py` 的 `parse_listings` 迴圈中,於組出 `Listing(...)` 之前加入縮圖擷取,並把 `image` 帶入建構式。將原本:

```python
        link = href if href.startswith("http") else f"https://{href.lstrip('/')}"

        found[lid] = Listing(
            id=lid, title=title, price=price, district=district, link=link
        )
```

改為:

```python
        link = href if href.startswith("http") else f"https://{href.lstrip('/')}"

        image = ""
        img_el = item.select_one("img")
        if img_el:
            cand = img_el.get("data-src") or ""
            if cand.startswith("http"):
                image = cand

        found[lid] = Listing(
            id=lid, title=title, price=price, district=district,
            link=link, image=image
        )
```

- [ ] **Step 4: 執行確認通過(含全套)**

Run: `pytest tests/test_scraper.py -v && pytest -q`
Expected: 新測試 PASS;全套通過

- [ ] **Step 5: Commit**

```bash
git add src/scraper.py tests/test_scraper.py
git commit -m "feat: scrape listing thumbnail from data-src"
```

---

### Task 3: formatter 改產生 Flex JSON

**Files:**
- Rewrite: `src/formatter.py`
- Rewrite: `tests/test_formatter.py`

說明:移除舊的純文字 `build_message`(由 Flex 取代),保留 `build_failure_message`(維持純文字)。`build_messages` 回傳「要送出的訊息陣列」list[dict](2 則 Flex)。每張卡有 `image` 才放 hero 圖,否則純文字卡(這也是圖被擋時的退路)。

- [ ] **Step 1: 改寫測試 `tests/test_formatter.py`**

```python
from src.models import Listing
from src import formatter


def _l(id_, title="信義商圈大2房 電梯美宅", price=30000, district="大安區", image="https://img1.591.com.tw/x.jpg"):
    return Listing(id=id_, title=title, price=price, district=district,
                   link=f"https://rent.591.com.tw/{id_}", image=image)


def _bubbles(flex):
    return flex["contents"]["contents"]


def test_build_messages_returns_two_flex():
    msgs = formatter.build_messages([_l("1")], [_l("1"), _l("2")],
                                    "https://rent.591.com.tw/list?x=1",
                                    {"when": "06/09 09:00", "label": "台北5區"})
    assert len(msgs) == 2
    assert msgs[0]["type"] == "flex"
    assert msgs[1]["type"] == "flex"
    assert msgs[0]["contents"]["type"] == "carousel"


def test_new_carousel_has_summary_then_cards():
    flex = formatter.build_new_carousel([_l("1"), _l("2")], total_count=5,
                                        meta={"when": "06/09 09:00", "label": "台北5區"})
    bubbles = _bubbles(flex)
    # 第一張是摘要(含「新物件」「目前共」字樣),之後是卡片
    summary_text = str(bubbles[0])
    assert "新物件" in summary_text and "目前共 5 筆" in summary_text
    assert len(bubbles) == 3  # summary + 2 cards


def test_new_card_has_price_title_image_and_link():
    flex = formatter.build_new_carousel([_l("9", price=45000)], 1,
                                        {"when": "", "label": ""})
    card = _bubbles(flex)[1]
    s = str(card)
    assert "45,000" in s
    assert "rent.591.com.tw/9" in s          # 看詳情連結
    assert card["hero"]["url"].startswith("https://img")   # 有縮圖 → 有 hero


def test_card_without_image_has_no_hero():
    flex = formatter.build_new_carousel([_l("9", image="")], 1, {"when": "", "label": ""})
    card = _bubbles(flex)[1]
    assert "hero" not in card


def test_no_new_listings_shows_message_and_no_cards():
    flex = formatter.build_new_carousel([], total_count=7, meta={"when": "", "label": ""})
    bubbles = _bubbles(flex)
    assert len(bubbles) == 1                  # 只有摘要卡
    assert "今天沒有新物件" in str(bubbles[0])


def test_new_carousel_caps_at_12_bubbles():
    flex = formatter.build_new_carousel([_l(str(i)) for i in range(20)], 20,
                                        {"when": "", "label": ""})
    bubbles = _bubbles(flex)
    assert len(bubbles) == 12                 # 1 摘要 + 11 卡片
    assert "還有" in str(bubbles[0])           # 摘要標示有未顯示的


def test_overview_carousel_has_cards_and_view_all_button():
    flex = formatter.build_overview_carousel([_l("1"), _l("2")],
                                             "https://rent.591.com.tw/list?x=1")
    bubbles = _bubbles(flex)
    assert len(bubbles) == 3                   # 2 卡 + 看全部按鈕
    assert "看全部 2 筆" in str(bubbles[-1])
    assert "rent.591.com.tw/list?x=1" in str(bubbles[-1])


def test_overview_caps_at_12_bubbles():
    flex = formatter.build_overview_carousel([_l(str(i)) for i in range(20)],
                                             "https://rent.591.com.tw/list?x=1")
    bubbles = _bubbles(flex)
    assert len(bubbles) == 12                  # 11 卡 + 1 按鈕


def test_failure_message_is_text():
    msg = formatter.build_failure_message()
    assert "⚠️" in msg and "失敗" in msg
```

- [ ] **Step 2: 執行確認失敗**

Run: `pytest tests/test_formatter.py -v`
Expected: FAIL(`build_messages` / `build_new_carousel` 尚未存在)

- [ ] **Step 3: 改寫 `src/formatter.py`**

```python
import re

from src.models import Listing

CAROUSEL_MAX = 12          # LINE 單一 carousel 最多 12 bubble
PRICE_COLOR = "#f4511e"
LINE_GREEN = "#06c755"

_ROOM_RE = re.compile(r"(\d+)\s*房")


def _meta_text(l: Listing) -> str:
    """從行政區 + 標題推導標籤列:行政區 · X房 · 電梯/公寓。"""
    parts = [l.district] if l.district else []
    m = _ROOM_RE.search(l.title)
    if m:
        parts.append(f"{m.group(1)}房")
    for kw in ("電梯", "公寓"):
        if kw in l.title:
            parts.append(kw)
            break
    return " · ".join(parts) or "—"


def _new_card(l: Listing) -> dict:
    bubble = {
        "type": "bubble", "size": "kilo",
        "body": {"type": "box", "layout": "vertical", "spacing": "sm", "contents": [
            {"type": "text", "text": f"{l.price:,} 元/月", "weight": "bold",
             "size": "xl", "color": PRICE_COLOR},
            {"type": "text", "text": l.title, "size": "sm", "color": "#333333",
             "wrap": True, "maxLines": 2},
            {"type": "text", "text": _meta_text(l), "size": "xs", "color": "#888888"},
        ]},
        "footer": {"type": "box", "layout": "vertical", "contents": [
            {"type": "button", "style": "primary", "color": LINE_GREEN, "height": "sm",
             "action": {"type": "uri", "label": "看詳情", "uri": l.link}}
        ]},
    }
    if l.image:
        bubble["hero"] = {"type": "image", "url": l.image, "size": "full",
                          "aspectRatio": "510:400", "aspectMode": "cover",
                          "action": {"type": "uri", "uri": l.link}}
    return bubble


def _summary_bubble(new_count: int, total_count: int, meta: dict,
                    more_note: str = "") -> dict:
    contents = [{"type": "text", "text": "🏠 591 房源更新", "weight": "bold", "size": "lg"}]
    if meta.get("when"):
        contents.append({"type": "text", "text": meta["when"], "size": "xs", "color": "#888888"})
    if meta.get("label"):
        contents.append({"type": "text", "text": meta["label"], "size": "xs",
                         "color": "#888888", "wrap": True})
    contents.append({"type": "separator", "margin": "md"})
    new_text = f"{new_count} 筆新物件" if new_count else "今天沒有新物件"
    contents.append({"type": "text", "text": f"🆕 {new_text}", "size": "sm",
                     "color": PRICE_COLOR, "weight": "bold", "margin": "md"})
    if more_note:
        contents.append({"type": "text", "text": more_note, "size": "xxs", "color": "#aaaaaa"})
    contents.append({"type": "text", "text": f"📋 目前共 {total_count} 筆", "size": "sm",
                     "color": "#555555"})
    return {"type": "bubble", "size": "kilo",
            "body": {"type": "box", "layout": "vertical", "spacing": "sm", "contents": contents}}


def build_new_carousel(new: list[Listing], total_count: int, meta: dict) -> dict:
    shown = new[:CAROUSEL_MAX - 1]            # 留一格給摘要 bubble
    more = len(new) - len(shown)
    note = f"(顯示前 {len(shown)} 筆,還有 {more} 筆)" if more > 0 else ""
    bubbles = [_summary_bubble(len(new), total_count, meta, note)]
    bubbles += [_new_card(l) for l in shown]
    alt = f"🏠 591:{len(new)} 筆新物件" if new else "🏠 591:今天沒有新物件"
    return {"type": "flex", "altText": alt,
            "contents": {"type": "carousel", "contents": bubbles}}


def _overview_card(l: Listing) -> dict:
    bubble = {
        "type": "bubble", "size": "micro",
        "body": {"type": "box", "layout": "vertical", "spacing": "xs", "contents": [
            {"type": "text", "text": f"{l.price:,}", "weight": "bold", "size": "md",
             "color": PRICE_COLOR},
            {"type": "text", "text": _meta_text(l), "size": "xxs", "color": "#888888"},
            {"type": "text", "text": l.title, "size": "xxs", "color": "#333333",
             "wrap": True, "maxLines": 2},
        ]},
        "action": {"type": "uri", "uri": l.link},
    }
    if l.image:
        bubble["hero"] = {"type": "image", "url": l.image, "size": "full",
                          "aspectRatio": "2:1", "aspectMode": "cover"}
    return bubble


def _overview_button_card(total_count: int, search_url: str) -> dict:
    return {"type": "bubble", "size": "micro",
            "body": {"type": "box", "layout": "vertical", "justifyContent": "center",
                     "contents": [
                         {"type": "button", "style": "link", "height": "sm",
                          "action": {"type": "uri", "label": f"看全部 {total_count} 筆 ›",
                                     "uri": search_url}}
                     ]}}


def build_overview_carousel(current: list[Listing], search_url: str) -> dict:
    shown = current[:CAROUSEL_MAX - 1]
    bubbles = [_overview_card(l) for l in shown]
    bubbles.append(_overview_button_card(len(current), search_url))
    return {"type": "flex", "altText": f"📋 目前符合 {len(current)} 筆",
            "contents": {"type": "carousel", "contents": bubbles}}


def build_messages(new: list[Listing], current: list[Listing],
                   search_url: str, meta: dict) -> list[dict]:
    return [build_new_carousel(new, len(current), meta),
            build_overview_carousel(current, search_url)]


def build_failure_message() -> str:
    return "⚠️ 今天 591 抓取失敗,稍後會自動重試。"
```

- [ ] **Step 4: 執行確認通過**

Run: `pytest tests/test_formatter.py -v`
Expected: 9 passed

- [ ] **Step 5: Commit**

```bash
git add src/formatter.py tests/test_formatter.py
git commit -m "feat: render LINE Flex carousels (big cards + overview)"
```

---

### Task 4: line_push 改送訊息陣列

**Files:**
- Modify: `src/line_push.py`
- Modify: `tests/test_line_push.py`

- [ ] **Step 1: 改寫測試 `tests/test_line_push.py`**

```python
from unittest.mock import patch, MagicMock

from src import line_push


def _msgs():
    return [{"type": "flex", "altText": "a", "contents": {"type": "carousel", "contents": []}}]


def test_push_posts_messages_array(monkeypatch):
    monkeypatch.setenv("LINE_CHANNEL_ACCESS_TOKEN", "tok")
    monkeypatch.setenv("LINE_USER_ID", "U123")
    with patch("src.line_push.requests.post") as mock_post:
        mock_post.return_value = MagicMock(status_code=200, text="{}")
        line_push.push(_msgs())
    args, kwargs = mock_post.call_args
    assert args[0] == "https://api.line.me/v2/bot/message/push"
    assert kwargs["headers"]["Authorization"] == "Bearer tok"
    assert kwargs["json"]["to"] == "U123"
    assert kwargs["json"]["messages"] == _msgs()


def test_push_raises_on_error_status(monkeypatch):
    monkeypatch.setenv("LINE_CHANNEL_ACCESS_TOKEN", "tok")
    monkeypatch.setenv("LINE_USER_ID", "U123")
    with patch("src.line_push.requests.post") as mock_post:
        mock_post.return_value = MagicMock(status_code=400, text="bad")
        try:
            line_push.push(_msgs())
            assert False, "should have raised"
        except RuntimeError as e:
            assert "400" in str(e)


def test_push_raises_when_secrets_missing(monkeypatch):
    monkeypatch.delenv("LINE_CHANNEL_ACCESS_TOKEN", raising=False)
    monkeypatch.delenv("LINE_USER_ID", raising=False)
    try:
        line_push.push(_msgs())
        assert False, "should have raised"
    except RuntimeError as e:
        assert "LINE_CHANNEL_ACCESS_TOKEN" in str(e)
```

- [ ] **Step 2: 執行確認失敗**

Run: `pytest tests/test_line_push.py -v`
Expected: FAIL(`push` 目前收字串,不收陣列;`messages` 結構不符)

- [ ] **Step 3: 改 `src/line_push.py`**

```python
import os

import requests

_API = "https://api.line.me/v2/bot/message/push"


def push(messages: list[dict]) -> None:
    token = os.environ.get("LINE_CHANNEL_ACCESS_TOKEN")
    user_id = os.environ.get("LINE_USER_ID")
    if not token or not user_id:
        raise RuntimeError(
            "LINE_CHANNEL_ACCESS_TOKEN / LINE_USER_ID 未設定 —— 請檢查 .env"
        )
    resp = requests.post(
        _API,
        headers={
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
        },
        json={"to": user_id, "messages": messages},
        timeout=30,
    )
    if resp.status_code != 200:
        raise RuntimeError(f"LINE push failed {resp.status_code}: {resp.text}")
```

- [ ] **Step 4: 執行確認通過**

Run: `pytest tests/test_line_push.py -v`
Expected: 3 passed

- [ ] **Step 5: Commit**

```bash
git add src/line_push.py tests/test_line_push.py
git commit -m "feat: push accepts a messages array (Flex support)"
```

---

### Task 5: config + main 串接(含 show_images 開關)

**Files:**
- Modify: `config.yaml`
- Modify: `src/main.py`

- [ ] **Step 1: config.yaml 加兩個欄位**

在 `config.yaml` 末端新增:

```yaml
summary_label: "台北5區 · 兩房+ · ≤55,000"   # 摘要卡顯示的條件文字
show_images: true                             # 圖卡是否帶房源照片(若 LINE 載不到 591 圖可改 false)
```

- [ ] **Step 2: 改寫 `src/main.py`**

```python
import argparse
import json
import sys
from dataclasses import replace
from datetime import datetime

import yaml

from src import scraper, state, formatter, line_push

SEEN_PATH = "seen.json"
CONFIG_PATH = "config.yaml"


def _text(s: str) -> dict:
    return {"type": "text", "text": s}


def run(dry_run: bool = False) -> int:
    with open(CONFIG_PATH, encoding="utf-8") as f:
        cfg = yaml.safe_load(f)

    try:
        current = scraper.scrape(CONFIG_PATH)
    except Exception as e:
        print(f"scrape failed: {e}", file=sys.stderr)
        msg = formatter.build_failure_message()
        if dry_run:
            print(msg)
        else:
            line_push.push([_text(msg)])
        return 1

    if not current:
        print("scrape returned 0 listings", file=sys.stderr)
        msg = formatter.build_failure_message()
        if dry_run:
            print(msg)
        else:
            line_push.push([_text(msg)])
        return 1

    seen = state.load_seen(SEEN_PATH)
    new = state.compute_new(current, seen)

    if not cfg.get("show_images", True):       # 退路:不帶圖(LINE 載不到 591 圖時)
        current = [replace(l, image="") for l in current]
        new = [replace(l, image="") for l in new]

    meta = {"when": datetime.now().strftime("%m/%d %H:%M"),
            "label": cfg.get("summary_label", "")}
    messages = formatter.build_messages(new, current, cfg["search_url"], meta)

    if dry_run:
        print(json.dumps(messages, ensure_ascii=False, indent=2))
        return 0

    line_push.push(messages)
    updated = state.update_seen(seen, current, expiry_days=cfg["expiry_days"])
    state.save_seen(SEEN_PATH, updated)
    return 0


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--dry-run", action="store_true",
                        help="抓取+組訊息但只印出 JSON,不推 LINE、不動 seen.json")
    args = parser.parse_args()
    sys.exit(run(dry_run=args.dry_run))
```

- [ ] **Step 3: 全套測試 + dry-run 冒煙測試**

Run:
```bash
cd /Users/young/591-line-push && . .venv/bin/activate && pytest -q && python -m src.main --dry-run | head -40
```
Expected: 全套 PASS;dry-run 印出 Flex JSON(看得到 `"type": "carousel"`、`"hero"`、價格、`rent.591.com.tw` 連結)。

- [ ] **Step 4: 確認 dry-run 沒動 seen.json**

Run: `git status --porcelain seen.json`
Expected: 無輸出(dry-run 不寫 seen.json)

- [ ] **Step 5: Commit**

```bash
git add config.yaml src/main.py
git commit -m "feat: wire Flex messages into main with show_images switch"
```

---

### Task 6: 真機驗證(LINE 渲染 + 圖片載入)

**Files:** 無(驗證步驟)

這一步確認 spec 第 4 節的「唯一不確定點」:LINE 能否載入 591 圖片。

- [ ] **Step 1: 實送一則到 LINE**

Run(用本機 .env 的憑證):
```bash
cd /Users/young/591-line-push && ./run.sh && tail -n 5 logs/run.log
```
Expected: `exit=0`;手機 LINE 收到 2 則 Flex(大圖卡 + 概覽卡)。

- [ ] **Step 2: 檢查圖片是否正常顯示**

在手機上看大圖卡:
- 若**照片正常顯示** → 完成,維持 `show_images: true`。
- 若**照片破圖/空白**(591 擋 LINE 取圖)→ 編輯 `config.yaml` 設 `show_images: false`,再 `./run.sh` 一次確認改成無圖卡後版面完整。提交此設定變更:
  ```bash
  git add config.yaml && git commit -m "chore: disable card images (591 blocks LINE image fetch)"
  ```

- [ ] **Step 3: 還原測試造成的 seen.json 變動(若要保持首次完整推播)**

Run: `git checkout seen.json 2>/dev/null; cat seen.json`
(註:本機正式跑時本就會更新 seen.json,此步僅為避免把測試狀態混入;可視情況略過。)

---

## Self-Review

**Spec coverage:**
- 大圖卡輪播(新物件)+ 摘要卡 → Task 3 `build_new_carousel`/`_summary_bubble` ✅
- 精簡卡輪播(概覽)+ 看全部按鈕 → Task 3 `build_overview_carousel` ✅
- 房源縮圖 → Task 1 + Task 2 ✅
- 2 則訊息 / push 陣列 → Task 4 + Task 5 ✅
- 無新物件呈現 → Task 3 `test_no_new_listings...` ✅
- 12 bubble 上限截斷 → Task 3 cap 測試 ✅
- 圖載不到的退路(show_images)→ Task 5 + Task 6 ✅
- 失敗通知 / seen.json / launchd 不變 → main 失敗路徑保留、Task 6 不改排程 ✅
- 額度(2 則/推)→ 由 build_messages 回傳 2 則達成 ✅

**Placeholder scan:** 無 TBD/TODO;每個程式步驟皆含完整程式碼;Task 6 為驗證步驟(含明確指令與分支處理),非佔位。

**Type consistency:** `Listing(id,title,price,district,link,image="")` 一致;`build_messages(new,current,search_url,meta)`、`build_new_carousel(new,total_count,meta)`、`build_overview_carousel(current,search_url)`、`push(messages: list[dict])` 在 plan / main / 測試中簽名一致 ✅
