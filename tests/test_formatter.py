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
    summary_text = str(bubbles[0])
    assert "新物件" in summary_text and "目前共 5 筆" in summary_text
    assert len(bubbles) == 3  # summary + 2 cards


def test_new_card_has_price_title_image_and_link():
    flex = formatter.build_new_carousel([_l("9", price=45000)], 1,
                                        {"when": "", "label": ""})
    card = _bubbles(flex)[1]
    s = str(card)
    assert "45,000" in s
    assert "rent.591.com.tw/9" in s
    assert card["hero"]["url"].startswith("https://img")


def test_card_without_image_has_no_hero():
    flex = formatter.build_new_carousel([_l("9", image="")], 1, {"when": "", "label": ""})
    card = _bubbles(flex)[1]
    assert "hero" not in card


def test_no_new_listings_shows_message_and_no_cards():
    flex = formatter.build_new_carousel([], total_count=7, meta={"when": "", "label": ""})
    bubbles = _bubbles(flex)
    assert len(bubbles) == 1
    assert "今天沒有新物件" in str(bubbles[0])


def test_new_carousel_caps_at_12_bubbles():
    flex = formatter.build_new_carousel([_l(str(i)) for i in range(20)], 20,
                                        {"when": "", "label": ""})
    bubbles = _bubbles(flex)
    assert len(bubbles) == 12
    assert "還有" in str(bubbles[0])


def test_overview_carousel_has_cards_and_view_all_button():
    flex = formatter.build_overview_carousel([_l("1"), _l("2")],
                                             "https://rent.591.com.tw/list?x=1")
    bubbles = _bubbles(flex)
    assert len(bubbles) == 3
    assert "看全部 2 筆" in str(bubbles[-1])
    assert "rent.591.com.tw/list?x=1" in str(bubbles[-1])


def test_overview_caps_at_12_bubbles():
    flex = formatter.build_overview_carousel([_l(str(i)) for i in range(20)],
                                             "https://rent.591.com.tw/list?x=1")
    bubbles = _bubbles(flex)
    assert len(bubbles) == 12


def test_failure_message_is_text():
    msg = formatter.build_failure_message()
    assert "⚠️" in msg and "失敗" in msg
