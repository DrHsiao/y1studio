#!/bin/bash
# 工作室模型下載第二版（2026-11-13）：已完成的跳過、未完成的續傳（.hf 快取裡的 .incomplete）、三組平行
V=/mnt/hdd/models/video
PY=/home/john/studio/venv/bin/python
dl(){  # repo 檔案 子資料夾
  local out="$V/$3/$(basename "$2")"
  [ -s "$out" ] && { echo "$(date +%T) ⏭ 已有 $(basename "$2")"; return 0; }
  $PY - "$1" "$2" "$V/$3" <<'PY'
import sys, os, shutil, time
from huggingface_hub import hf_hub_download
repo, f, dst = sys.argv[1:4]
t = time.time()
p = None
for i in range(5):
    try:
        p = hf_hub_download(repo, f, local_dir=dst + "/.hf")
        break
    except Exception as e:
        print(f"重試 {i + 1}：{e}", flush=True)
        time.sleep(20)
if p:
    out = os.path.join(dst, os.path.basename(f))
    shutil.move(p, out)
    print(f"{time.strftime('%H:%M:%S')} ✅ {os.path.basename(f)} {os.path.getsize(out) / 1e9:.2f} GB（{(time.time() - t) / 60:.0f} 分）", flush=True)
else:
    print(f"{time.strftime('%H:%M:%S')} ❌ {os.path.basename(f)} 下載失敗", flush=True)
PY
}
R=Comfy-Org/Wan_2.2_ComfyUI_Repackaged
( dl QuantStack/Wan2.2-I2V-A14B-GGUF HighNoise/Wan2.2-I2V-A14B-HighNoise-Q8_0.gguf diffusion_models
  dl $R split_files/loras/wan2.2_i2v_lightx2v_4steps_lora_v1_high_noise.safetensors loras
  dl $R split_files/loras/wan2.2_i2v_lightx2v_4steps_lora_v1_low_noise.safetensors loras
  dl Comfy-Org/Qwen-Image split_files/text_encoders/qwen_2.5_vl_7b.safetensors text_encoders ) &
( dl QuantStack/Wan2.2-I2V-A14B-GGUF LowNoise/Wan2.2-I2V-A14B-LowNoise-Q8_0.gguf diffusion_models
  dl $R split_files/loras/wan2.2_t2v_lightx2v_4steps_lora_v1.1_high_noise.safetensors loras
  dl $R split_files/loras/wan2.2_t2v_lightx2v_4steps_lora_v1.1_low_noise.safetensors loras
  dl Comfy-Org/Qwen-Image split_files/vae/qwen_image_vae.safetensors vae
  dl unsloth/Qwen-Image-Edit-2511-GGUF qwen-image-edit-2511-Q8_0.gguf diffusion_models ) &
( dl QuantStack/Wan2.2-T2V-A14B-GGUF HighNoise/Wan2.2-T2V-A14B-HighNoise-Q8_0.gguf diffusion_models
  dl QuantStack/Wan2.2-T2V-A14B-GGUF LowNoise/Wan2.2-T2V-A14B-LowNoise-Q8_0.gguf diffusion_models
  dl lightx2v/Qwen-Image-Edit-2511-Lightning Qwen-Image-Edit-2511-Lightning-8steps-V1.0-bf16.safetensors loras ) &
wait
echo "$(date +%T) 全部下載完成"
du -sh $V
