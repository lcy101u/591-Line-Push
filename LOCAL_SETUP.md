# 本機執行設定(macOS launchd)

正式執行跑在你自己的 Mac 上,用台灣住宅 IP 抓 591(避開 591 CloudFront 對國外雲端 IP 的 403 封鎖)。
設定完成後**全自動**,每天 09:00 / 14:00 自動推到 LINE,你只需收訊息。

## 組成

| 檔案 | 作用 |
|------|------|
| `.env` | LINE 憑證(`LINE_CHANNEL_ACCESS_TOKEN`、`LINE_USER_ID`)。**不進版控、權限 600。** |
| `run.sh` | 包裝腳本:載入 `.env` → 用 venv 跑 `python -m src.main` → 寫 `logs/run.log`。 |
| `launchd/com.lcy101u.591-line-push.plist` | launchd 排程定義(09:00 / 14:00,本地時區)。 |
| `seen.json` | 本機記錄看過的物件;每次執行直接寫檔(不需 git)。 |
| `logs/` | 執行紀錄(`run.log`、`launchd.out.log`、`launchd.err.log`)。不進版控。 |

## 安裝(已完成一次)

```bash
cp launchd/com.lcy101u.591-line-push.plist ~/Library/LaunchAgents/
launchctl load -w ~/Library/LaunchAgents/com.lcy101u.591-line-push.plist
launchctl list | grep 591          # 確認已註冊
```

## 日常操作

```bash
# 手動跑一次(立即測試)
./run.sh && tail -n 20 logs/run.log

# 看最近執行紀錄
tail -f logs/run.log

# 改條件:編輯 config.yaml 的 search_url(在 591 設好篩選→複製網址→貼上)
# 改推送時間:編輯 plist 的 StartCalendarInterval,然後 unload + load 重新載入

# 停用排程
launchctl unload ~/Library/LaunchAgents/com.lcy101u.591-line-push.plist
```

## 注意事項

- launchd 時間用 **Mac 本地時區**(=台灣時間),不需換算。
- Mac 在排程時間**睡著**時不會跑,但 launchd 會在**下次喚醒**時補跑一次(best-effort)。
- 想真正「不開電腦也能跑」,需改用有台灣/住宅 IP 的雲端方案(住宅代理或抓取 API),參見 README/設計文件。
