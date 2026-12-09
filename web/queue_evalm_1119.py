"""11-19 john：「我想試 FLUX.2 [dev]（FP8 量化版）和 Qwen-Image-2.1，用目前的幾張圖，相同的文案來看看效果如何？」
官網目前 4 張店長照（雙手抱胸、諮詢桌、接電話、到府）用**原本的參考圖、提示詞、種子**各跑一次；不修膚（看模型本身的膚質）。
Qwen-Image-2.1 用原生 2K（2752×1536，不用放大）、FLUX.2 [dev] 用 1280×720（跟現在一樣）。只做評估，不上官網。
weight 很小＝排在當晚正式工作（動態、店長照重拍）後面；requires＝模型下載完才開始。用法：python3 queue_evalm_1119.py [--dry]"""
import json
import os
import sys

Q = "/mnt/hdd/studio/queue"
O = "/mnt/hdd/studio/output"
M = "/home/john/studio/models_nvme"
SRC = {"w01": "20261118/web_w01_e", "w04": "20261118/web_w04_k", "x12": "20261119/web2_x12_e", "i02": "20261119/web_i02_e"}
MODELS = {
    "q21": ("edit_qwen21", 2752, 1536, 1.0, [f"{M}/diffusion_models/qwen_image_2.1_int8_convrot.safetensors",
                                             f"{M}/text_encoders/qwen3vl_8b_int8_convrot.safetensors",
                                             f"{M}/vae/qwen_image_2.1_vae_bf16.safetensors"]),
    "f2d": ("edit_flux2dev", 1280, 720, 0.5, [f"{M}/diffusion_models/flux2_dev_fp8mixed.safetensors",
                                              f"{M}/text_encoders/mistral_3_small_flux2_fp8.safetensors"]),
}


def main():
    dry = "--dry" in sys.argv
    n = 0
    for mi, (tag, (kind, w, h, wt, req)) in enumerate(MODELS.items()):
        for k, (key, path) in enumerate(SRC.items()):
            m = json.load(open(f"{O}/{path}/meta.json"))
            j = {"id": f"evalm_{tag}_{key}", "kind": kind, "card": "5717", "seed": m["seed"], "image_paths": m["image_paths"],
                 "prompt": m["prompt"], "width": w, "height": h, "weight": wt, "requires": req,
                 "note": f"11-19 模型評估：{kind}，同 {m['id']} 的參考圖＋提示詞＋種子，不修膚"}
            f = f"{Q}/96{mi}{k}_{j['id']}.json"
            n += 1
            if dry:
                print(os.path.basename(f), kind, w, h, m["seed"], [p.split('/')[-1] for p in m["image_paths"]])
                continue
            json.dump(j, open(f + ".edit", "w"), ensure_ascii=False, indent=1)
            os.rename(f + ".edit", f)
    print(f"{'（試算）' if dry else ''}排進佇列 {n} 件")


if __name__ == "__main__":
    main()
