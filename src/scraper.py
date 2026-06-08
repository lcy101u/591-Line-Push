import re
import sys

import yaml
from bs4 import BeautifulSoup
from playwright.sync_api import sync_playwright

from src.models import Listing

_ID_RE = re.compile(r"rent\.591\.com\.tw/(\d+)")
_PRICE_RE = re.compile(r"([\d,]+)\s*元")
# District: a 1-3 char CJK name followed by 區, anchored by the trailing "-"
# that 591 places between the district and the street address
# (e.g. "信義區-吳興街600巷"). The anchor avoids false hits like
# "學區" / "社區" / "商圈".
_DISTRICT_RE = re.compile(r"([一-鿿]{1,3}區)-")
_USER_AGENT = (
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
    "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
)


def parse_listings(html: str) -> list[Listing]:
    """Pure parser: turn rendered 591 list HTML into Listing objects.

    Each result card lives in a ``.item`` container. We read the title from the
    ``a.link.v-middle`` anchor, the price from ``.item-info-price`` and the
    district from the address line. Falls back to scanning the whole card when a
    specific element is missing so a layout tweak degrades gracefully instead of
    dropping the listing.
    """
    soup = BeautifulSoup(html, "html.parser")
    found: dict[str, Listing] = {}

    for item in soup.select(".item"):
        # The title anchor carries the listing's canonical /<id> URL.
        anchor = None
        for a in item.select("a[href*='rent.591.com.tw/']"):
            if _ID_RE.search(a.get("href", "")):
                anchor = a
                break
        if anchor is None:
            continue

        href = anchor.get("href", "")
        m = _ID_RE.search(href)
        if not m:
            continue
        lid = m.group(1)
        if lid in found:
            continue

        card_text = item.get_text(" ", strip=True)

        title = (
            anchor.get("title")
            or anchor.get_text(strip=True)
            or card_text[:30]
        ).strip()

        price = 0
        price_el = item.select_one(".item-info-price")
        price_text = price_el.get_text(" ", strip=True) if price_el else card_text
        pm = _PRICE_RE.search(price_text)
        if pm:
            price = int(pm.group(1).replace(",", ""))

        district = ""
        dm = _DISTRICT_RE.search(card_text)
        if dm:
            district = dm.group(1)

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

    return list(found.values())


def _dump_diagnostics(page, url: str, html: str | None = None) -> None:
    """Evidence-gathering for CI failures: log what the runner actually saw
    and save the page HTML + a screenshot for inspection as build artifacts.
    Never raises — diagnostics must not mask the original failure.
    """
    try:
        title = page.title()
    except Exception:
        title = "<unavailable>"
    if html is None:
        try:
            html = page.content()
        except Exception:
            html = ""
    try:
        final_url = page.url
    except Exception:
        final_url = "<unavailable>"
    parsed = len(parse_listings(html)) if html else 0
    print(f"[diag] requested_url={url}", file=sys.stderr)
    print(f"[diag] final_url={final_url}", file=sys.stderr)
    print(f"[diag] title={title!r}", file=sys.stderr)
    print(f"[diag] html_len={len(html)} parsed_from_html={parsed}", file=sys.stderr)
    print(f"[diag] snippet={html[:1000]!r}", file=sys.stderr)
    try:
        page.screenshot(path="debug_page.png", full_page=True)
    except Exception as e:
        print(f"[diag] screenshot failed: {e}", file=sys.stderr)
    try:
        with open("debug_page.html", "w", encoding="utf-8") as f:
            f.write(html or "")
    except Exception as e:
        print(f"[diag] html dump failed: {e}", file=sys.stderr)


def scrape(config_path: str = "config.yaml") -> list[Listing]:
    """Fetch the rendered search page with Playwright, then parse it."""
    with open(config_path, encoding="utf-8") as f:
        cfg = yaml.safe_load(f)
    url = cfg["search_url"]
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page(user_agent=_USER_AGENT)
        try:
            page.goto(url, wait_until="networkidle", timeout=60000)
            page.wait_for_timeout(3000)
            html = page.content()
        except Exception as e:
            print(f"[diag] goto/fetch raised: {type(e).__name__}: {e}", file=sys.stderr)
            _dump_diagnostics(page, url)
            raise
        listings = parse_listings(html)
        if not listings:
            _dump_diagnostics(page, url, html)
        browser.close()
    return listings
