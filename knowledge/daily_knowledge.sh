#!/bin/bash
# 11-23 john「（衛教影片）直接開每天自動」：平日 08:10 粉專草稿寫好後，10:30 從當天草稿挑一則衛教題
# （care>health>family>tool>web，新聞不做）做影片；只用 CPU（nice 19），QA 過才放 /mnt/hdd/studio/final/knowledge/，Telegram 通知 john。
# 影片裡的店長（mgr_counter 已換 H3 版）和 m01 都是 H3 生成 → 每次通知都提醒發文時文末加「（圖片由 AI 生成）」（H3 授權）。
cd /home/john/studio/knowledge || exit 1
LOG=/mnt/hdd/studio/knowledge/daily_$(date +%F).log
NOTIFY="/usr/bin/python3 /home/john/y1crm/scripts/ops/notify.py"
nice -n 10 /home/john/studio/venv/bin/python make_knowledge_video.py --today > "$LOG" 2>&1
rc=$?
final=$(grep -o "成品：.*" "$LOG" | tail -1 | sed 's/^成品：//')
work=$(grep -o "完成：.*knowledge.mp4" "$LOG" | tail -1 | sed 's/^完成：//; s#/knowledge.mp4##')
if [ $rc -eq 0 ] && [ -n "$final" ]; then
  # 11-28 john「同一天晚上自動發」：19:30 knowledge-post.timer → post_knowledge_daily.py 發粉專（文末自動加「（圖片由 AI 生成）」）
  short=$(grep -o "短版成品：.*" "$LOG" | tail -1 | sed 's/^短版成品：//')
  if [ -n "$short" ]; then sline="直式短版：$short"; else sline="⚠ 直式短版沒做成（今晚只發標準版），log：$LOG"; fi
  $NOTIFY "🎬 今日衛教影片完成：$(basename "$final")"$'\n'"檔案：$final"$'\n'"$sline"$'\n'"今晚 19:30 會自動發：粉專影片＋Reels、YouTube 標準版＋Shorts（不想發的話在那之前跟 Claude 說）。"
elif grep -q "今天沒有適合\|找不到草稿" "$LOG"; then
  $NOTIFY "🎬 今日衛教影片：今天的粉專草稿沒有衛教題，沒做。"
else
  $NOTIFY "🎬 今日衛教影片沒做成（品質檢查沒過或出錯），log：$LOG"$'\n'"$(tail -3 "$LOG")"
fi
