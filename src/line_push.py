import os

import requests

_API = "https://api.line.me/v2/bot/message/push"


def push(text: str) -> None:
    token = os.environ.get("LINE_CHANNEL_ACCESS_TOKEN")
    user_id = os.environ.get("LINE_USER_ID")
    if not token or not user_id:
        raise RuntimeError(
            "LINE_CHANNEL_ACCESS_TOKEN / LINE_USER_ID 未設定 —— 請檢查 GitHub Secrets"
        )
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
