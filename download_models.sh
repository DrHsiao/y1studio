#!/bin/bash
# 電影工作室模型下載（2026-11-13）：放備份碟 /mnt/hdd/models/video，逐檔續傳；完成一個印一行
set -u
V=/mnt/hdd/models/video
PY=/home/john/studio/venv/bin/python
dl(){  # repo 檔案 目的子資料夾
  $PY - "$1" "$2" "$V/$3" <<'PY'
import sys, os, shutil, time
from huggingface_hub import hf_hub_download
repo, f, dst = sys.argv[1:4]
t = time.time()
p = hf_hub_download(repo, f, local_dir=dst + "/.hf")
out = os.path.join(dst, os.path.basename(f))
if not os.path.exists(out):
    shutil.move(p, out)
print(f"{time.strftime('%H:%M:%S')} ✅ {os.path.basename(f)} {os.path.getsize(out)/1e9:.2f} GB（{(time.time()-t)/60:.0f} 分）", flush=True)
PY
}
# 共用
dl Comfy-Org/Wan_2.2_ComfyUI_Repackaged split_files/text_encoders/umt5_xxl_fp16.safetensors text_encoders
dl Comfy-Org/Wan_2.2_ComfyUI_Repackaged split_files/vae/wan_2.1_vae.safetensors vae
# 影片：I2V A14B
dl QuantStack/Wan2.2-I2V-A14B-GGUF HighNoise/Wan2.2-I2V-A14B-HighNoise-Q8_0.gguf diffusion_models
dl QuantStack/Wan2.2-I2V-A14B-GGUF LowNoise/Wan2.2-I2V-A14B-LowNoise-Q8_0.gguf diffusion_models
dl Comfy-Org/Wan_2.2_ComfyUI_Repackaged split_files/loras/wan2.2_i2v_lightx2v_4steps_lora_v1_high_noise.safetensors loras
dl Comfy-Org/Wan_2.2_ComfyUI_Repackaged split_files/loras/wan2.2_i2v_lightx2v_4steps_lora_v1_low_noise.safetensors loras
# 定裝／關鍵畫面：T2V A14B（只產一格）
dl QuantStack/Wan2.2-T2V-A14B-GGUF HighNoise/Wan2.2-T2V-A14B-HighNoise-Q8_0.gguf diffusion_models
dl QuantStack/Wan2.2-T2V-A14B-GGUF LowNoise/Wan2.2-T2V-A14B-LowNoise-Q8_0.gguf diffusion_models
dl Comfy-Org/Wan_2.2_ComfyUI_Repackaged split_files/loras/wan2.2_t2v_lightx2v_4steps_lora_v1.1_high_noise.safetensors loras
dl Comfy-Org/Wan_2.2_ComfyUI_Repackaged split_files/loras/wan2.2_t2v_lightx2v_4steps_lora_v1.1_low_noise.safetensors loras
# 角色一致：Qwen-Image-Edit-2511
dl Comfy-Org/Qwen-Image split_files/text_encoders/qwen_2.5_vl_7b.safetensors text_encoders
dl Comfy-Org/Qwen-Image split_files/vae/qwen_image_vae.safetensors vae
dl unsloth/Qwen-Image-Edit-2511-GGUF qwen-image-edit-2511-Q8_0.gguf diffusion_models
dl lightx2v/Qwen-Image-Edit-2511-Lightning Qwen-Image-Edit-2511-Lightning-8steps-V1.0-bf16.safetensors loras
echo "$(date +%T) 全部下載完成"; du -sh $V; rm -rf $V/*/.hf
