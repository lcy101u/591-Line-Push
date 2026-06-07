from src import scraper


def test_parse_listings_extracts_fields():
    html = open("tests/fixtures/591_sample.html", encoding="utf-8").read()
    listings = scraper.parse_listings(html)
    assert len(listings) > 0
    first = listings[0]
    assert first.id
    assert first.price > 0
    assert first.link.startswith("https://rent.591.com.tw")
    assert first.title


def test_parse_dedupes_by_id():
    html = open("tests/fixtures/591_sample.html", encoding="utf-8").read()
    listings = scraper.parse_listings(html)
    ids = [l.id for l in listings]
    assert len(ids) == len(set(ids))
