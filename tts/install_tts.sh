#!/usr/bin/env bash
# 配音模型試聽用（2026-11-14 john：「我比較擔心配音，要慎重挑選模型處理」→ 同意安裝）
# A. Qwen3-TTS（文字描述做聲音／3 秒仿聲）：複製工作室 venv（沿用 torch 2.10，不重下）再裝 qwen-tts
# B. BreezyVoice（聯發科，台灣華語、注音控制破音字；Apache-2.0）：照官方 Dockerfile 建映像（torch 2.3.1/cu118、py3.10）
# 模型都放 /mnt/hdd/models/tts/hf_cache。試聽樣本用 CPU，不碰線上服務。
LOG=/mnt/hdd/studio/logs/tts_install.log; exec >>"$LOG" 2>&1
log(){ echo "$(date '+%F %T') $*"; }
export HF_HOME=/mnt/hdd/models/tts/hf_cache HF_HUB_DISABLE_TELEMETRY=1
log "── 開始"
V=/home/john/studio/venv_qwentts
if [ ! -x $V/bin/python ]; then cp -a /home/john/studio/venv $V && log "A：已複製 venv"; fi
$V/bin/python -m pip install -q --extra-index-url https://download.pytorch.org/whl/cu128 qwen-tts==0.1.1 "torch==2.10.0" "torchaudio==2.10.0" "torchvision==0.25.0" && log "A：qwen-tts 裝好" || log "A：❌ pip 失敗"
for m in Qwen/Qwen3-TTS-12Hz-1.7B-VoiceDesign Qwen/Qwen3-TTS-12Hz-1.7B-Base Qwen/Qwen3-TTS-Tokenizer-12Hz MediaTek-Research/BreezyVoice-300M; do
  $V/bin/python -c "from huggingface_hub import snapshot_download as s; print(s('$m'))" && log "下載好 $m" || log "❌ 下載失敗 $m"
done
cd /home/john/studio/tts/BreezyVoice && docker build -q -t breezyvoice:latest . && log "B：docker 映像建好" || log "B：❌ docker build 失敗"
chown -R john:john $V /mnt/hdd/models/tts /home/john/studio/tts
log "── 結束"
