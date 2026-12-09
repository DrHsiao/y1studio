"""11-19 john：「想試 FLUX.2 [dev]（FP8 量化版）和 Qwen-Image-2.1」→ 下載評估用模型到 models_nvme（20:40 台股排程結束後由 systemd 計時器啟動）。
兩個 repo 都不用申請權限 → token=False（不送權杖）。先下 Qwen-Image-2.1（17GB），再下 FLUX.2 [dev]（54GB）。
每個檔下載到 .staging 再改名，夜班的「requires」看到正式檔名＝已經下載完整。"""
import os
import shutil
import time

from huggingface_hub import hf_hub_download

M = "/home/john/studio/models_nvme"
ST = f"{M}/.staging"
FILES = [
    ("Comfy-Org/Qwen-Image-2.1", "vae/qwen_image_2.1_vae_bf16.safetensors", "vae"),
    ("Comfy-Org/Qwen-Image-2.1", "diffusion_models/qwen_image_2.1_int8_convrot.safetensors", "diffusion_models"),
    ("Comfy-Org/Qwen-Image-2.1", "text_encoders/qwen3vl_8b_int8_convrot.safetensors", "text_encoders"),
    ("Comfy-Org/Flux-2-Dev", "split_files/text_encoders/mistral_3_small_flux2_fp8.safetensors", "text_encoders"),
    ("Comfy-Org/Flux-2-Dev", "split_files/diffusion_models/flux2_dev_fp8mixed.safetensors", "diffusion_models"),
]


def main():
    os.makedirs(ST, exist_ok=True)
    for repo, path, sub in FILES:
        dst = f"{M}/{sub}/{os.path.basename(path)}"
        if os.path.exists(dst):
            print("已有", dst, flush=True)
            continue
        t0 = time.time()
        for tries in range(3):
            try:
                p = hf_hub_download(repo, path, local_dir=ST, token=False)
                break
            except Exception as e:
                print("下載失敗重試", path, e, flush=True)
                time.sleep(60)
        else:
            print("放棄", path, flush=True)
            continue
        shutil.move(p, dst + ".part")
        os.rename(dst + ".part", dst)
        print(f"完成 {dst} {os.path.getsize(dst) / 1e9:.1f}GB {time.time() - t0:.0f} 秒", flush=True)
    print("全部結束", time.strftime("%H:%M"), flush=True)


if __name__ == "__main__":
    main()
