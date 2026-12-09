#!/usr/bin/env bash
# CosyVoice 3（john 11-14：「先裝 CosyVoice 3 讓配音角色更多一些」）
LOG=/mnt/hdd/studio/logs/cosyvoice3_install.log; exec >>"$LOG" 2>&1
log(){ echo "$(date '+%F %T') $*"; }
export HF_HOME=/mnt/hdd/models/tts/hf_cache
log "── 開始"
/home/john/studio/venv_qwentts/bin/python -c "from huggingface_hub import snapshot_download as s; print(s('FunAudioLLM/Fun-CosyVoice3-0.5B-2512'))" && log "模型下載好" || log "❌ 模型下載失敗"
cd /home/john/studio/tts/CosyVoice && docker build --progress=plain -f Dockerfile.local -t cosyvoice3:local . > /mnt/hdd/studio/logs/cosyvoice3_build.log 2>&1 && log "容器建好" || log "❌ 容器建置失敗（看 cosyvoice3_build.log）"
chown -R john:john /mnt/hdd/models/tts /home/john/studio/tts
log "── 結束"
