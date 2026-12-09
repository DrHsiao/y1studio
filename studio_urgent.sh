#!/usr/bin/env bash
# 工作室讓卡給 Flash-Next 做緊急任務，做完再接回（john 11-17：「工作室階段能被打斷並接入 flash-next 做緊急任務後再接回繼續嗎？」）
#
#   sudo studio_urgent.sh start [分鐘]   # 預設 60 分。停工作室 → 換回白天三卡 Flash-Next（約 2～3 分）；
#                                        #   正在畫的圖放回佇列（之後重畫）、影片停在存好的那一步（之後接著做）。
#                                        #   這段時間排程不會自己開工。確認 Flash-Next 真的載好才說「就緒」。
#   sudo studio_urgent.sh done           # 緊急任務做完：在工作室時段內就接回；今天有一次性延長（/run/studio_extend_until）也接回
#   sudo studio_urgent.sh status
# 忘了按 done：時間到後，下一個整點的開工排程會自己接回（時段內才會）。
# 11-17 08:07 第一版的漏洞：只停 studio-night.service（今天的延長跑在 studio-night-extend 裡）、換白天被延長的旗標擋住，
#   卻照樣印「已就緒」→ 改成兩種都停、最後實際檢查三個埠的模型。
set -uo pipefail
F=/run/studio_urgent
EXT_UNTIL=/run/studio_extend_until                       # studio_extend_once.sh 寫的「今天延長到幾點 硬停幾點」
FN=qwen3.8-flash-next:125b-a6b-q4_K_M
LOG=/mnt/raid1/monitoring/night_mode.log
log(){ echo "$(date '+%F %T') [緊急] $*" | tee -a "$LOG"; }
mode(){ cat /run/llm_mode 2>/dev/null || echo 未設定; }
queue_n(){ ls /mnt/hdd/studio/queue/*.json 2>/dev/null | wc -l; }
fn_ready(){ [ "$(mode)" = day ] && for p in 11434 11435 11436; do curl -s -m 5 localhost:$p/api/ps | grep -q "$FN" || return 1; done; }

case "${1:-status}" in
  start)
    MIN=${2:-60}
    echo $(( $(date +%s) + MIN * 60 )) > "$F"
    log "工作室讓卡 $MIN 分鐘（到 $(date -d @"$(cat "$F")" '+%H:%M')），換回 Flash-Next"
    # 今天的一次性延長（studio-night-extend）：只停裡面的工作室程式，延長腳本自己會收尾、換回白天。
    # 剛好在「延長正在進夜班、工作室程式還沒起來」時下指令也要停得到 → 每 5 秒找一次，最多等 6 分鐘
    for _ in $(seq 72); do
      systemctl is-active -q studio-night-extend.service || break
      MP=$(systemctl show -p MainPID --value studio-night-extend.service)
      for c in $(pgrep -P "$MP"); do
        grep -q studio_night.py /proc/"$c"/cmdline 2>/dev/null && kill -TERM "$c"
      done
      sleep 5
    done
    if systemctl is-active -q studio-night.service; then
      systemctl stop studio-night.service           # 圖放回佇列、影片存好進度；ExecStopPost 會換回白天
    fi
    [ "$(mode)" = night ] && systemctl start studio-day.service
    for _ in $(seq 36); do fn_ready && break; sleep 5; done
    if fn_ready; then
      log "Flash-Next 三個埠都就緒"
      echo "✅ Flash-Next 已就緒，可以做緊急任務；做完執行：sudo $0 done"
    else
      log "❌ Flash-Next 還沒就緒（模式 $(mode)）"
      echo "❌ Flash-Next 還沒就緒（模式：$(mode)），請看 $LOG"; exit 1
    fi ;;
  done)
    rm -f "$F"
    if /home/john/studio/venv/bin/python /home/john/studio/studio_night.py --check; then
      log "緊急任務結束，時段內 → 接回工作室"
      systemctl start --no-block studio-night.service
    elif [ -s "$EXT_UNTIL" ] && [ "$(queue_n)" -gt 0 ]; then
      read -r DL HS < "$EXT_UNTIL"
      log "緊急任務結束，今天的延長還沒做完 → 接回（上限 $DL）"
      systemctl reset-failed studio-night-extend.service 2>/dev/null   # 同一個名稱，下次 start 才停得到它
      systemd-run --unit=studio-night-extend --description="電影工作室今天延長（緊急任務後接回）" \
        /bin/bash /home/john/studio/studio_extend_once.sh "$DL" "$HS" >/dev/null
    else
      log "緊急任務結束；不在工作室時段，佇列 $(queue_n) 件留到下一個時段"
    fi
    echo "已接回（或留到下一個時段），模型：$(mode)；佇列 $(queue_n) 件" ;;
  status)
    if [ -s "$F" ] && [ "$(cat "$F")" -gt "$(date +%s)" ]; then
      echo "讓卡中，到 $(date -d @"$(cat "$F")" '+%H:%M')"
    else
      echo "沒有讓卡"
    fi
    echo "模型：$(mode)（day＝Flash-Next）；Flash-Next 三埠：$(fn_ready && echo 就緒 || echo 未就緒)；佇列 $(queue_n) 件" ;;
  *) echo "用法：$0 start [分鐘]|done|status"; exit 2 ;;
esac
