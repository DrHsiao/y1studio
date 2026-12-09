#!/usr/bin/env bash
# 一次性延長工作室（john 11-17 06:0x：「今天夜班可以延長到工作全部完成」）。固定時段（studio-night.timer、window()）不改。
#   1. 等排程的工作室（studio-night.service）結束；不是夜班就先進夜班（緊急任務後接回時）
#   2. 同兩張卡（5717、573）做到佇列清空；保險上限＝參數 1（最晚做完）、參數 2（硬停）
#   3. 解除時脈鎖 → 拿掉暫停旗標 → 換回白天三卡 Flash-Next（studio-day.service）
# 延長期間 studio-day.service 被 /run 的旗標擋住（drop-in ExecCondition），07:50 收工的 ExecStopPost 和 08:00 保底都不會換回白天。
# /run 是 tmpfs：中途重開機旗標自動消失，開機復原（llm-boot-mode）照常判斷。
# 被緊急讓卡打斷（studio_urgent.sh start）時佇列還沒空 → 保留 /run/studio_extend_until，studio_urgent.sh done 會再叫起這支。
# 用法（root）：systemd-run --unit=studio-night-extend /bin/bash studio_extend_once.sh 15:50 15:55
set -uo pipefail
DL=${1:-15:50}; HS=${2:-15:55}
PY=/home/john/studio/venv/bin/python; SN=/home/john/studio/studio_night.py
FLAG=/run/studio_extend; DROP=/run/systemd/system/studio-day.service.d; UNTIL=/run/studio_extend_until
LOG=/mnt/raid1/monitoring/night_mode.log
log(){ echo "$(date '+%F %T') [延長] $*" | tee -a "$LOG"; }
notify(){ /usr/bin/python3 /home/john/y1crm/scripts/ops/notify.py "$*" >/dev/null 2>&1 || true; }
qn(){ compgen -G "/mnt/hdd/studio/queue/*.json" | wc -l; }

# 11-17 17:00 事故：中午以為還早、其實已 16:59 → 上限 15:50 早過了照樣進夜班，打斷台股 sbox（32 檔失敗）。
# 守門：已過上限、或台股 sbox 正在跑（要白天三卡 Flash-Next）→ 不延長、不動模型
if [ "$(date +%s)" -ge "$(date -d "$DL" +%s)" ]; then
  log "現在 $(date +%H:%M) 已過上限 $DL → 不延長（佇列 $(qn) 件留到下一個時段）"; exit 0
fi
if systemctl is-active -q openclaw-twv-sbox.service; then
  log "台股 sbox 正在跑（要白天 Flash-Next）→ 不延長"; exit 0
fi
echo "$DL $HS" > "$UNTIL"
touch "$FLAG"; mkdir -p "$DROP"
printf '[Service]\nExecCondition=/bin/sh -c '"'"'! test -e /run/studio_extend'"'"'\n' > "$DROP/extend-hold.conf"
systemctl daemon-reload
log "等排程工作室收工後接著做（上限 $DL／硬停 $HS）"
while systemctl is-active -q studio-night.service; do sleep 20; done
if [ "$(qn)" -gt 0 ] && [ "$(cat /run/llm_mode 2>/dev/null)" != night ]; then
  log "目前是白天模式 → 先進夜班"
  /home/john/y1crm/scripts/gpu/night_mode.sh enter
fi
if [ "$(cat /run/llm_mode 2>/dev/null)" = night ] && [ "$(qn)" -gt 0 ]; then
  log "佇列還有 $(qn) 件 → 繼續"
  $PY $SN --cards 5717 --deadline "$DL" --hard-stop "$HS" --power 300
else
  log "不是夜班或佇列已空 → 不延長"
fi
$PY $SN --reset-clocks
rm -f "$FLAG" "$DROP/extend-hold.conf"; rmdir "$DROP" 2>/dev/null; systemctl daemon-reload
[ "$(qn)" -eq 0 ] && rm -f "$UNTIL"
WHY="延長結束"; [ -s /run/studio_urgent ] && WHY="緊急讓卡"
log "$WHY（佇列剩 $(qn) 件）→ 換回白天三卡"
systemctl start studio-day.service
notify "🎬 工作室$WHY，已換回白天三卡 Flash-Next（剩 $(qn) 件排隊）"
