import argparse
import sys

import yaml

from src import scraper, state, formatter, line_push

SEEN_PATH = "seen.json"
CONFIG_PATH = "config.yaml"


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
            line_push.push(msg)
        return 1

    if not current:
        print("scrape returned 0 listings", file=sys.stderr)
        msg = formatter.build_failure_message()
        if dry_run:
            print(msg)
        else:
            line_push.push(msg)
        return 1

    seen = state.load_seen(SEEN_PATH)
    new = state.compute_new(current, seen)
    msg = formatter.build_message(new, current, cfg["max_listings"])

    if dry_run:
        print(msg)
        return 0

    try:
        line_push.push(msg)
    except Exception as e:                       # 推送失敗:不更新記憶,下次自動重試
        print(f"LINE push failed: {e}", file=sys.stderr)
        return 1
    updated = state.update_seen(seen, current, expiry_days=cfg["expiry_days"])
    state.save_seen(SEEN_PATH, updated)
    return 0


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--dry-run", action="store_true",
                        help="抓取+組訊息但只印出,不推 LINE、不動 seen.json")
    args = parser.parse_args()
    sys.exit(run(dry_run=args.dry_run))
