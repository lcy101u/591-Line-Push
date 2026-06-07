import json
import os
from datetime import date

from src.models import Listing


def load_seen(path: str) -> dict:
    if not os.path.exists(path):
        return {}
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def save_seen(path: str, seen: dict) -> None:
    with open(path, "w", encoding="utf-8") as f:
        json.dump(seen, f, ensure_ascii=False, indent=2, sort_keys=True)


def compute_new(current: list[Listing], seen: dict) -> list[Listing]:
    return [l for l in current if l.id not in seen]


def update_seen(seen: dict, current: list[Listing], today: date | None = None,
                expiry_days: int = 60) -> dict:
    today = today or date.today()
    updated = dict(seen)
    for l in current:
        updated[l.id] = today.isoformat()
    cutoff = today.toordinal() - expiry_days
    return {
        k: v for k, v in updated.items()
        if date.fromisoformat(v).toordinal() >= cutoff
    }
