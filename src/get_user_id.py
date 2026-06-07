# 備援取得 userId:跑起來後用 ngrok 對外,設為 LINE webhook,對 Bot 傳訊息即印出 userId。
# 多數情況可直接用 LINE Developers 主控台 Messaging API 分頁的 "Your user ID"。
from http.server import BaseHTTPRequestHandler, HTTPServer
import json


class Handler(BaseHTTPRequestHandler):
    def do_POST(self):
        length = int(self.headers.get("Content-Length", 0))
        body = json.loads(self.rfile.read(length) or "{}")
        for ev in body.get("events", []):
            src = ev.get("source", {})
            if "userId" in src:
                print("USER ID:", src["userId"])
        self.send_response(200)
        self.end_headers()


if __name__ == "__main__":
    print("Listening on :8000 — 設為 LINE webhook 後對 Bot 傳訊息")
    HTTPServer(("0.0.0.0", 8000), Handler).serve_forever()
