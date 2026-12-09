#!/bin/bash
# 11-28 john「配樂和環境音今晚先開始找」→ 連續劇配樂（ACE-Step 1.5，MIT，可商用）＋環境音（Stable Audio 3 Medium，stable-audio-community：年營收 < 100 萬美元才可商用）
# 放 /mnt/hdd/models/video（extra_model_paths.yaml 的 studio 區；checkpoints 11-28 加進去）。權杖只送 huggingface.co。
V=/mnt/hdd/models/video; TK=/root/.cache/huggingface/token; H=https://huggingface.co
A=$H/Comfy-Org/ace_step_1.5_ComfyUI_files/resolve/main/split_files; S=$H/Comfy-Org/stable-audio-3/resolve/main; Q=$H/Comfy-Org/Qwen3.5/resolve/main
get(){ f=$1; u=$2; mkdir -p "$(dirname "$f")"; [ -f "$f" ] && { echo "已有 $f"; return; }
  for i in 1 2 3 4 5 6; do curl -sSL -f -H "Authorization: Bearer $(cat $TK)" -A "studio-model-fetch/1.0" -C - -o "$f.part" "$u" && break; sleep 15; done
  mv "$f.part" "$f" && echo "$(date +%T) $f $(stat -c %s "$f")"; }
get $V/diffusion_models/acestep_v1.5_turbo.safetensors $A/diffusion_models/acestep_v1.5_turbo.safetensors
get $V/text_encoders/qwen_0.6b_ace15.safetensors $A/text_encoders/qwen_0.6b_ace15.safetensors
get $V/text_encoders/qwen_4b_ace15.safetensors $A/text_encoders/qwen_4b_ace15.safetensors
get $V/vae/ace_1.5_vae.safetensors $A/vae/ace_1.5_vae.safetensors
get $V/checkpoints/stable_audio_3_medium.safetensors $S/checkpoints/stable_audio_3_medium.safetensors
get $V/text_encoders/t5gemma_b_b_ul2.safetensors $S/text_encoders/t5gemma_b_b_ul2.safetensors
get $V/text_encoders/qwen3.5_2b_bf16.safetensors $Q/text_encoders/qwen3.5_2b_bf16.safetensors
chown -R john:john $V/diffusion_models $V/text_encoders $V/vae $V/checkpoints
echo "$(date +%T) 音樂／音效模型下載完成"
