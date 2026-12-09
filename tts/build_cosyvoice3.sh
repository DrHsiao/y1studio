#!/usr/bin/env bash
LOG=/mnt/hdd/studio/logs/cosyvoice3_install.log; exec >>"$LOG" 2>&1
echo "$(date '+%F %T') ── 重建（補 build-essential，pyworld 要編譯）"
cd /home/john/studio/tts/CosyVoice && docker build --progress=plain -f Dockerfile.local -t cosyvoice3:local . > /mnt/hdd/studio/logs/cosyvoice3_build.log 2>&1 && echo "$(date '+%F %T') 容器建好" || echo "$(date '+%F %T') ❌ 容器建置失敗"
