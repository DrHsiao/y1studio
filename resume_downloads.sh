#!/bin/bash
# 收盤後恢復 torch 安裝（john 2026-11-13 08:1x：「即將開盤，可以斷點續傳到收盤後再繼續嗎？」）
# 08:14 已用 SIGSTOP 凍結 pip 裝 torch（337172）；模型 09:5x 起改由 download_resumable.sh（curl 續傳、半速）下載，這裡不管。
# 這裡送 SIGCONT 讓 pip 接著跑；5 分鐘後檢查，pip 如果因為連線逾時而結束，就重跑 install_env.sh。
LOG=/mnt/hdd/studio/logs/install_env.log
P=337172
echo "$(date +%T) ── 收盤後恢復 pip（SIGCONT $P）" >> $LOG
kill -0 $P 2>/dev/null && kill -CONT $P
sleep 300

msg="🎬 工作室收盤後恢復"
if systemctl is-active -q studio-install-20261113; then
  msg="$msg｜torch：安裝中"
elif /home/john/studio/venv/bin/python -c 'import torch' 2>/dev/null; then
  msg="$msg｜torch：已裝好"
else
  systemd-run --unit=studio-install-20261113c --uid=john --gid=john --setenv=HOME=/home/john \
    --working-directory=/home/john/studio -p StandardOutput=append:$LOG -p StandardError=append:$LOG \
    /home/john/studio/install_env.sh >/dev/null 2>&1
  msg="$msg｜torch：安裝中斷、已重跑"
fi
m=$(grep -E '✅|❌|全部下載完成' /mnt/hdd/studio/logs/download_models.log | tail -1)
msg="$msg｜模型（curl 半速）：$m"
echo "$(date +%T) $msg" >> $LOG
/usr/bin/python3 /home/john/y1crm/scripts/ops/notify.py "$msg" >/dev/null 2>&1
