#!/bin/bash
# 11-23 john「我們的店長做成動態說明影片也可以」→ Wan 2.2 S2V（聲音驅動：照片＋配音→開口說話）試做；斷點續傳＋SHA256 核對
LOG=/mnt/hdd/studio/logs/download_s2v_1123.log
R=https://huggingface.co/Comfy-Org/Wan_2.2_ComfyUI_Repackaged/resolve/main/split_files
while read -r path dest size sha; do
  [ -f "$dest" ] && [ "$(stat -c %s "$dest")" = "$size" ] && { echo "$(date +%T) 已有 $dest" >> $LOG; continue; }
  for t in $(seq 1 30); do
    curl -sS -L -f -C - --speed-limit 10240 --speed-time 120 --connect-timeout 30 -o "$dest.part" "$R/$path" >> $LOG 2>&1
    [ "$(stat -c %s "$dest.part" 2>/dev/null)" = "$size" ] && break; sleep 15
  done
  got=$(sha256sum "$dest.part" | cut -d' ' -f1)
  if [ "$got" = "$sha" ]; then mv "$dest.part" "$dest"; echo "$(date +%T) OK $dest" >> $LOG; else echo "$(date +%T) SHA 不符 $dest" >> $LOG; fi
done <<LIST
audio_encoders/wav2vec2_large_english_fp16.safetensors /mnt/hdd/models/video/audio_encoders/wav2vec2_large_english_fp16.safetensors 630997322 f0017a43ea57ef6b3d4866be607844bbd8cada6d30966f7d70044ed0d63d3f9e
diffusion_models/wan2.2_s2v_14B_fp8_scaled.safetensors /mnt/hdd/models/video/diffusion_models/wan2.2_s2v_14B_fp8_scaled.safetensors 16394832474 140e75af5534ac3d91e710d9df756f7032addd64b341ba2c1c70e3e6da9aa216
LIST
echo "$(date +%T) 結束" >> $LOG
