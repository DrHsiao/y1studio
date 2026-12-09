#!/bin/bash
# 工作室模型下載第三版（2026-11-13 09:5x）：john「測一下能不能斷點續傳，半速下載」
# - curl -C - 斷點續傳（HF 的 xet 下載不能續傳，06:29 被自動更新重啟白下約 50 分）：.part 檔中斷後接著下
# - 半速：一次一個檔、--limit-rate（預設 6M＝6 MiB/s ≈ 50 Mbps，這台網口只有 100 Mbps）
# - 下完核對大小＋HF 的 SHA256，對了才改正式檔名
# 順序：今晚試跑要用的 T2V 低噪 → Lightning LoRA → Qwen-Image-Edit（第二階段才用）
# 用法：RATE=6M download_resumable.sh；暫停＝systemctl stop 這個服務（.part 留著，再跑就續傳）
RATE=${RATE:-6M}
LOG=/mnt/hdd/studio/logs/download_models.log
log(){ echo "$(date +%T) $*" >> $LOG; }
log "── curl 續傳版開始（限速 $RATE、一次一個）"
fail=0
while IFS='|' read -r repo path dest size sha; do
  name=$(basename "$dest")
  if [ -f "$dest" ] && [ "$(stat -c %s "$dest")" = "$size" ]; then log "⏭ 已有 $name"; continue; fi
  url="https://huggingface.co/$repo/resolve/main/$path"
  part="$dest.part"
  t0=$(date +%s); before=$( [ -f "$part" ] && stat -c %s "$part" || echo 0 )
  log "⬇ $name $(awk -v s=$size 'BEGIN{printf "%.2f",s/1e9}') GB（已有 $(awk -v s=$before 'BEGIN{printf "%.2f",s/1e9}') GB，續傳）"
  tries=0
  while [ "$( [ -f "$part" ] && stat -c %s "$part" || echo 0 )" != "$size" ]; do
    tries=$((tries + 1))
    [ $tries -gt 60 ] && break
    curl -sS -L -f -C - --limit-rate "$RATE" --speed-limit 10240 --speed-time 120 \
         --connect-timeout 30 -o "$part" "$url" >> $LOG 2>&1 || sleep 20
  done
  got=$( [ -f "$part" ] && stat -c %s "$part" || echo 0 )
  if [ "$got" != "$size" ]; then log "❌ $name 下載沒完成（$got／$size）"; fail=1; continue; fi
  if [ -n "$sha" ] && [ "$(sha256sum "$part" | cut -d' ' -f1)" != "$sha" ]; then
    log "❌ $name SHA256 不符，刪掉 .part 下次重下"; rm -f "$part"; fail=1; continue
  fi
  mv "$part" "$dest"
  t=$(( $(date +%s) - t0 ))
  log "✅ $name $(awk -v s=$size 'BEGIN{printf "%.2f",s/1e9}') GB（$((t / 60)) 分，SHA256 相符）"
done < <(python3 - <<'PY'
import json
order = ["Wan2.2-T2V-A14B-LowNoise-Q8_0.gguf", "Qwen-Image-Edit-2511-Lightning-8steps-V1.0-bf16.safetensors",
         "qwen-image-edit-2511-Q8_0.gguf"]
rows = json.load(open("/home/john/studio/remaining_models.json"))
rows.sort(key=lambda r: order.index(r["dest"].rsplit("/", 1)[1]) if r["dest"].rsplit("/", 1)[1] in order else 99)
for r in rows:
    print("|".join([r["repo"], r["path"], r["dest"], str(r["size"]), r["sha256"] or ""]))
PY
)
[ $fail = 0 ] && log "全部下載完成（curl 續傳版）" || log "有檔案沒完成，再跑一次這個腳本會續傳"
du -sh /mnt/hdd/models/video >> $LOG
