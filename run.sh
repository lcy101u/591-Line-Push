#!/bin/bash
# 591 → LINE 本機執行包裝腳本(由 launchd 每日 09:00 / 14:00 觸發)。
# 載入 .env 的 LINE 憑證 → 用專案 venv 跑 main → 把輸出寫進 logs/run.log。
set -u
cd /Users/young/591-line-push || exit 1

# 載入本機憑證(.env 不進版控)
set -a
[ -f .env ] && . ./.env
set +a

mkdir -p logs
{
  echo "===== $(date '+%Y-%m-%d %H:%M:%S') 開始 ====="
  .venv/bin/python -m src.main
  echo "===== 結束 exit=$? ====="
  echo
} >> logs/run.log 2>&1
