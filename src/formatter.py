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
