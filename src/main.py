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
