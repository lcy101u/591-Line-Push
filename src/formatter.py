from src.models import Listing

LINE_MAX = 5000


def _line(l: Listing) -> str:
    return f"・{l.title}｜{l.price:,}元｜{l.district}\n{l.link}"


def build_message(new: list[Listing], current: list[Listing],
                  max_listings: int) -> str:
    parts = ["🏠 591 房源更新"]

    if new:
        parts.append(f"\n🆕 新物件 {len(new)} 筆")
        parts.extend(_line(l) for l in new)
    else:
        parts.append("\n🆕 今天沒有新物件")

    parts.append(f"\n📋 目前符合條件共 {len(current)} 筆:")
    shown = current[:max_listings]
    parts.extend(_line(l) for l in shown)
    remaining = len(current) - len(shown)
    if remaining > 0:
        parts.append(f"…還有 {remaining} 筆")

    msg = "\n".join(parts)
    if len(msg) > LINE_MAX:
        msg = msg[: LINE_MAX - 20].rstrip() + "\n…(訊息過長已截斷)"
    return msg


def build_failure_message() -> str:
    return "⚠️ 今天 591 抓取失敗,稍後會自動重試。"
