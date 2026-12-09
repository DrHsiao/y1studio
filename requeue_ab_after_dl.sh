#!/usr/bin/env bash
# 11-17：模型下載完才把對應的 A/B 測試放回佇列（沒檔案先跑會直接失敗）
M=/home/john/studio/models_nvme; Q=/mnt/hdd/studio/queue; H=$Q/hold/ab_wait_dl
back(){ for f in $H/*_$1_*.json; do [ -f "$f" ] && mv "$f" $Q/ && echo "$(date +%T) 排回 $(basename $f)"; done; }
d23=0; d3=0; d25=0
for i in $(seq 1 600); do
  [ $d23 = 0 ] && [ -f $M/checkpoints/ltx-2.3-22b-distilled-fp8.safetensors ] && { back ab_ltx; d23=1; }
  [ $d3 = 0 ] && [ -f $M/diffusion_models/flux3-image-klein-int8-convrot.safetensors ] && [ -f $M/text_encoders/qwen3vl_4b_int8_convrot.safetensors ] && { back ab_klein3; d3=1; }
  [ $d25 = 0 ] && [ -f $M/diffusion_models/ltx-2.5-22b-distilled-transformer-comfy-int8-convrot.safetensors ] && [ -f $M/text_encoders/gemma4-12b-with-proj-ltx-2.5-comfy-int8-convrot.safetensors ] && { back ab_ltx25; d25=1; }
  [ $d23 = 1 ] && [ $d3 = 1 ] && [ $d25 = 1 ] && break
  sleep 60
done
echo "$(date +%T) 結束（LTX-2.3=$d23、FLUX.3=$d3、LTX-2.5=$d25）"
