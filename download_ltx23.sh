#!/usr/bin/env bash
# 11-17 john：「LTX-2.3 也一起下載測試」。照 ComfyUI 官方範例（video_ltx2_3_i2v）用整包 fp8 checkpoint＋Gemma 3 12B fp8，
# 不用另外裝外掛。等 FLUX.2 klein 下完再開始（不同時搶頻寬），限速 8MB/s，可續傳。
M=/home/john/studio/models_nvme; mkdir -p $M/checkpoints $M/text_encoders $M/latent_upscale_models
while [ ! -f $M/text_encoders/qwen_3_4b.safetensors ]; do sleep 30; done
get(){ f=$1; u=$2; [ -f "$f" ] && { echo "已有 $f"; return; }
  for i in 1 2 3 4 5 6; do curl -sSL -A "studio-model-fetch/1.0" --limit-rate 8M -C - -o "$f.part" "$u" && break; sleep 15; done
  mv "$f.part" "$f" && echo "$(date +%T) $f $(stat -c %s "$f")"; }
H=https://huggingface.co
get $M/latent_upscale_models/ltx-2.3-spatial-upscaler-x2-1.1.safetensors $H/Lightricks/LTX-2.3/resolve/main/ltx-2.3-spatial-upscaler-x2-1.1.safetensors
get $M/text_encoders/gemma_3_12B_it_fp8_scaled.safetensors $H/Comfy-Org/ltx-2/resolve/main/split_files/text_encoders/gemma_3_12B_it_fp8_scaled.safetensors
get $M/checkpoints/ltx-2.3-22b-distilled-fp8.safetensors $H/Lightricks/LTX-2.3-fp8/resolve/main/ltx-2.3-22b-distilled-fp8.safetensors
curl -sSL -A "studio-model-fetch/1.0" -o $M/LTX-2.3-LICENSE.txt $H/Lightricks/LTX-2.3/resolve/main/LICENSE 2>/dev/null
chown -R john:john $M/checkpoints $M/text_encoders $M/latent_upscale_models
echo "$(date +%T) LTX-2.3 全部下載完成"
