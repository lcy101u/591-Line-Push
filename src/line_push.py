import os

import requests

_API = "https://api.line.me/v2/bot/message/push"


def push(text: str) -> None:
    token = os.environ["LINE_CHANNEL_ACCESS_TOKEN"]
    user_id = os.environ["LINE_USER_ID"]
    resp = requests.post(
        _API,
        headers={
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
        },
        json={"to": user_id, "messages": [{"type": "text", "text": text}]},
        timeout=30,
    )
    if resp.status_code != 200:
        raise RuntimeError(f"LINE push failed {resp.status_code}: {resp.text}")
