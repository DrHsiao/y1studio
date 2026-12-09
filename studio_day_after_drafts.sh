#!/usr/bin/env bash
# 11-19：白天場（studio_extend_once.sh）等 08:10 粉專草稿寫完才換模型——草稿要三卡 Flash-Next 高度思考，中途換模型會寫壞。
# 寫完的判斷：y1crm 日誌出現「粉專草稿：<今天> 寫了」；最晚等到 09:15。
# 用法（root）：systemd-run --on-calendar="YYYY-MM-DD 08:40" --unit=studio-day-run-XXXX /bin/bash studio_day_after_drafts.sh 15:50 15:55
until journalctl -u y1crm --since today --no-pager 2>/dev/null | grep -q "粉專草稿：$(date +%F) 寫了" || [ "$(date +%H%M)" -ge 0915 ]; do
  sleep 30
done
echo "$(date '+%F %T') 粉專草稿已寫完（或已到 09:15）→ 開白天場" >> /mnt/raid1/monitoring/night_mode.log
exec /bin/bash /home/john/studio/studio_extend_once.sh "$@"
