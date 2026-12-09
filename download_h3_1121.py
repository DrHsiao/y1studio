"""11-21 john：「FLUX.3 Klein 和 H3-Image 都測」→ 下載 MiniMax-H3-Image（Comfy-Org，公開不用申請 → token=False 不送權杖）。
系統碟只剩約 78GB → 放 4TB 硬碟 /mnt/hdd/models/h3，下載完整才在 models_nvme 建捷徑（夜班 requires 看到捷徑＝可用）。
授權：MiniMax-H3-Image Community License（台灣可用；公開內容須標示機器生成）——目前只做內部測試。"""
import os
import shutil
import time

from huggingface_hub import hf_hub_download

REPO = "Comfy-Org/MiniMax-H3-Image"
H = "/mnt/hdd/models/h3"
M = "/home/john/studio/models_nvme"
FILES = ["vae/minimax_h3_image_vae_fp16.safetensors",
         "diffusion_models/minimax_h3_image_pruned_int8_convrot.safetensors",
         "text_encoders/qwen3vl_32b_minimax_h3_int8_convrot.safetensors"]

for path in FILES:
    sub, name = path.split("/")
    dst, link = f"{H}/{sub}/{name}", f"{M}/{sub}/{name}"
    os.makedirs(f"{H}/{sub}", exist_ok=True)
    if not os.path.exists(dst):
        t0 = time.time()
        for tries in range(3):
            try:
                p = hf_hub_download(REPO, path, local_dir=f"{H}/.staging", token=False)
                break
            except Exception as e:
                print("下載失敗重試", path, e, flush=True)
                time.sleep(60)
        else:
            raise SystemExit(f"放棄 {path}")
        shutil.move(p, dst + ".part")
        os.rename(dst + ".part", dst)
        print(f"完成 {name} {os.path.getsize(dst)/1e9:.2f}GB {(time.time()-t0)/60:.1f} 分", flush=True)
    if not os.path.lexists(link):
        os.symlink(dst, link)
        print("捷徑", link, flush=True)
print("全部完成", time.strftime("%H:%M"), flush=True)
