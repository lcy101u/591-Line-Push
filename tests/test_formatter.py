from src.models import Listing
from src import formatter


def _l(id_, title="兩房電梯", price=30000, district="大安區"):
    return Listing(id=id_, title=title, price=price, district=district,
                   link=f"https://rent.591.com.tw/{id_}")


def test_message_has_new_section_when_new_listings_exist():
    msg = formatter.build_message([_l("1")], [_l("1"), _l("2")], max_listings=10)
    assert "🆕" in msg
    assert "兩房電梯" in msg
    assert "https://rent.591.com.tw/1" in msg


def test_message_states_no_new_when_none():
    msg = formatter.build_message([], [_l("1")], max_listings=10)
    assert "沒有新物件" in msg


def test_overview_truncates_to_max_listings():
    current = [_l(str(i)) for i in range(20)]
    msg = formatter.build_message([], current, max_listings=5)
    assert "還有 15 筆" in msg


def test_price_is_formatted_with_thousands():
    msg = formatter.build_message([_l("1", price=55000)], [_l("1", price=55000)],
                                  max_listings=10)
    assert "55,000" in msg


def test_failure_message():
    msg = formatter.build_failure_message()
    assert "⚠️" in msg
    assert "失敗" in msg
