import json
from datetime import date, timedelta

from src.models import Listing
from src import state


def _listing(id_):
    return Listing(id=id_, title=f"房{id_}", price=30000, district="大安區",
                   link=f"https://rent.591.com.tw/{id_}")


def test_compute_new_returns_only_unseen():
    current = [_listing("1"), _listing("2"), _listing("3")]
    seen = {"1": "2026-06-01", "2": "2026-06-01"}
    new = state.compute_new(current, seen)
    assert [l.id for l in new] == ["3"]


def test_compute_new_empty_seen_means_all_new():
    current = [_listing("1"), _listing("2")]
    assert len(state.compute_new(current, {})) == 2


def test_update_seen_records_today_for_current():
    seen = {}
    today = date(2026, 6, 7)
    updated = state.update_seen(seen, [_listing("1")], today=today)
    assert updated["1"] == "2026-06-07"


def test_update_seen_prunes_expired_entries():
    today = date(2026, 6, 7)
    old = (today - timedelta(days=61)).isoformat()
    seen = {"old": old, "recent": "2026-06-06"}
    updated = state.update_seen(seen, [], today=today, expiry_days=60)
    assert "old" not in updated
    assert "recent" in updated


def test_load_and_save_roundtrip(tmp_path):
    p = tmp_path / "seen.json"
    state.save_seen(str(p), {"1": "2026-06-07"})
    assert state.load_seen(str(p)) == {"1": "2026-06-07"}


def test_load_missing_file_returns_empty(tmp_path):
    assert state.load_seen(str(tmp_path / "nope.json")) == {}
