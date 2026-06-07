from pathlib import Path

from src import scraper

_FIXTURE = Path(__file__).parent / "fixtures" / "591_sample.html"


def test_parse_listings_extracts_fields():
    html = _FIXTURE.read_text(encoding="utf-8")
    listings = scraper.parse_listings(html)
    assert len(listings) > 0
    first = listings[0]
    assert first.id
    assert first.price > 0
    assert first.link.startswith("https://rent.591.com.tw")
    assert first.title


def test_parse_dedupes_by_id():
    html = _FIXTURE.read_text(encoding="utf-8")
    listings = scraper.parse_listings(html)
    ids = [l.id for l in listings]
    assert len(ids) == len(set(ids))
