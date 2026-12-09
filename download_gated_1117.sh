#!/usr/bin/env bash
# 11-17 john 給 HF 權杖（存在 /root/.cache/huggingface/token，600，不印出）。FLUX.3 klein、LTX-2.5 是 gated：
# john 要在網頁按「同意」→ 這支每 5 分鐘試一次，開通了就接在 LTX-2.3 後面下載（限速 8MB/s、可續傳）。V100 實測 int8 可算 → 下 int8 版。
M=/home/john/studio/models_nvme; TK=/root/.cache/huggingface/token; H=https://huggingface.co
mkdir -p $M/diffusion_models $M/text_encoders $M/vae $M/latent_upscale_models
ok(){ curl -sSI -H "Authorization: Bearer $(cat $TK)" -A "studio-model-fetch/1.0" "$1" | grep -qE "^HTTP/[0-9.]+ (200|302)"; }
get(){ f=$1; u=$2; [ -f "$f" ] && { echo "已有 $f"; return; }
  for i in 1 2 3 4 5 6; do curl -sSL -H "Authorization: Bearer $(cat $TK)" -A "studio-model-fetch/1.0" --limit-rate 8M -C - -o "$f.part" "$u" && break; sleep 15; done
  mv "$f.part" "$f" && echo "$(date +%T) $f $(stat -c %s "$f")"; }
F3=$H/black-forest-labs/flux-3-image-klein-comfy/resolve/main; L5=$H/Lightricks/LTX-2.5/resolve/main
for t in $(seq 1 144); do   # 最多等 12 小時
  a=0; b=0; ok $F3/vae/flux2-vae.safetensors && a=1; ok $L5/vae/ltx-2.5-audio-vae-bf16.safetensors && b=1
  [ $a = 1 ] || [ $b = 1 ] && break
  [ $t = 1 ] && echo "$(date +%T) 還沒開通（FLUX.3 klein=$a、LTX-2.5=$b），每 5 分鐘再試"
  sleep 300
done
echo "$(date +%T) 權限：FLUX.3 klein=$a、LTX-2.5=$b"
while pgrep -f "[d]ownload_ltx23.sh" >/dev/null; do sleep 60; done     # 不跟 LTX-2.3 搶頻寬
if [ $a = 1 ]; then
  get $M/diffusion_models/flux3-image-klein-int8-convrot.safetensors $F3/diffusion_models/flux3-image-klein-int8-convrot.safetensors
  get $M/text_encoders/qwen3vl_4b_int8_convrot.safetensors $F3/text_encoders/qwen3vl_4b_int8_convrot.safetensors
  curl -sSL -H "Authorization: Bearer $(cat $TK)" -o $M/FLUX.3-klein-LICENSE.md $F3/LICENSE.md
fi
if [ $b = 1 ] || ok $L5/vae/ltx-2.5-audio-vae-bf16.safetensors; then
  get $M/vae/ltx-2.5-video-vae-bf16.safetensors $L5/vae/ltx-2.5-video-vae-bf16.safetensors
  get $M/vae/ltx-2.5-audio-vae-bf16.safetensors $L5/vae/ltx-2.5-audio-vae-bf16.safetensors
  get $M/latent_upscale_models/ltx-2.5-latent-spatial-upscaler-x2-bf16-1.0.safetensors $L5/latent_upscale_models/ltx-2.5-latent-spatial-upscaler-x2-bf16-1.0.safetensors
  get $M/text_encoders/gemma4-12b-with-proj-ltx-2.5-comfy-int8-convrot.safetensors $L5/text_encoders/gemma4-12b-with-proj-ltx-2.5-comfy-int8-convrot.safetensors
  get $M/diffusion_models/ltx-2.5-22b-distilled-transformer-comfy-int8-convrot.safetensors $L5/diffusion_models/ltx-2.5-22b-distilled-transformer-comfy-int8-convrot.safetensors
fi
chown -R john:john $M/diffusion_models $M/text_encoders $M/vae $M/latent_upscale_models 2>/dev/null
echo "$(date +%T) gated 模型下載結束"
