# 一次性設定步驟

設定完成後系統全自動,每天 09:00 / 14:00 自動推訊息,平時不需操作。

## 1. 建立 LINE Bot 並取得 Token
1. 前往 https://developers.line.biz/console/ 登入。
2. 建一個 Provider → 建一個 **Messaging API** channel。
3. 在「Messaging API」分頁底部按 **Issue** 取得 **Channel access token(long-lived)** → 記下。
4. 用手機掃同分頁的 QR code,把這個 Bot **加為好友**。

## 2. 取得你的 userId
- 在「Messaging API」分頁找 **Your user ID**(以 U 開頭),直接複製。
- (備援:`python -m src.get_user_id` + ngrok 設為 webhook,對 Bot 傳訊息看終端輸出。)

## 3. 放進 GitHub Secrets
1. 把本專案推到一個 GitHub repo。
2. repo → Settings → Secrets and variables → Actions → New repository secret:
   - `LINE_CHANNEL_ACCESS_TOKEN` = 步驟 1 的 token
   - `LINE_USER_ID` = 步驟 2 的 userId

## 4. 確認搜尋條件
- `config.yaml` 的 `search_url` 已設為松山/南港/信義/大安/內湖、兩房以上、租金 55000 以內。
- 想改條件:在 591 設好篩選 → 複製網址列 URL → 貼到 `search_url` → commit。

## 5. 測試
- repo → Actions → 「591 daily push」→ **Run workflow** 手動觸發一次,確認 LINE 收到訊息。
