"""11-24 19:2x john：「如果 FLUX.3 不能解決助聽器佩戴問題的話，就把 H3 放回 NVMe 載入，專做佩戴助聽器的人。」
FLUX.3 只重畫耳朵（ear_klein3_1124.py）A／B／C 三版結果：hp01、x13、i04 A 版可用；hp02、i02 A 版勉強、x07 C 版勉強；
hp03、x14、x17、x08 三版都不行（像耳機／黑邊、或 C 版變成白色小珠子、戴在耳屏上）。
→ H3 只重畫這 7 張的長輩耳朵：同樣裁 320 方塊 → H3 要 4MP 才好，放大成 2048 → 重畫 → 縮回 320 → 圓形羽化貼回（臉、店長、其他地方仍是 FLUX.3）。
提示詞照 H3 官方 PE 格式＋11-22 john 認可的耳內式描述（h3v5／h3hero2：商品照只給形狀、改膚色、塞耳窩深處、外面齊平）。
**授權**：H3 畫的耳朵上官網＝公開 H3 內容 → 頁尾「本站部分圖片由 AI 生成」不能撤（MiniMax-H3-Image Community License 第 12 條）。
用法：
  /home/john/studio/venv/bin/python ear_h3_1124.py prep [--dry]
  /home/john/studio/venv/bin/python ear_h3_1124.py paste      # → /mnt/hdd/studio/web/earfix_1124/{鏡頭}_H{種子}.png＋cmp_h3_{鏡頭}.jpg"""
import glob
import json
import os
import sys

import cv2
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import queue_klein3_web_1124 as kw  # noqa: E402
import ear_klein3_1124 as ek  # noqa: E402

W, S, UP = ek.W, ek.S, 2048
SHOTS = ("hp03", "x14", "x17", "x08", "hp02", "i02", "x07")
SEEDS = (5151, 404)
NV = "/home/john/studio/models_nvme"
REQ = [f"{NV}/diffusion_models/minimax_h3_image_pruned_int8_convrot.safetensors",
       f"{NV}/text_encoders/qwen3vl_32b_minimax_h3_int8_convrot.safetensors",
       f"{NV}/vae/minimax_h3_image_vae_fp16.safetensors"]
PROMPT = (
    "The close-up photograph in <Picture 1> is <Subject 1>; it shows the ear of an elderly Taiwanese person wearing a hearing aid. "
    "The molded in-the-ear hearing aid shell in <Picture 2> is <Subject 2>. "
    "<Subject 2> supplies only the compact molded shape of the hearing aid; its color changes from dark gray to a soft skin-tone beige "
    "that matches the wearer's ear. "
    "The target image is the same close-up photograph with one change: the hearing aid in the ear is replaced by <Subject 2>. "
    "<Subject 1> is partially preserved; the shape and size of the ear, the skin, the hair, the face, the clothing, the background, the "
    "lighting, the colors, the sharpness and the framing remain exactly the same, while only the hearing aid changes. "
    "The small skin-tone shell sits deep in the lower hollow of the ear, snugly at the ear canal opening, tucked right behind the small "
    "cartilage flap in front of the ear canal and under the inner ridge of the ear; its flat outer face is level with the surrounding ear, "
    "so it looks like a smooth, natural part of the ear. "
    "It is small and discreet, with no dark rim and no visible seam, and nothing hangs from it: no wire, no tube, no cord. "
    "The rim of the ear, the earlobe, the small flap in front of the ear canal, the area behind and in front of the ear and the cheek are "
    "clear and natural.")


def prep(dry):
    os.makedirs(f"{W}/in_h3", exist_ok=True)
    for p in REQ + [kw.ITE]:
        assert os.path.exists(p), p
    n = 0
    for i, k in enumerate(SHOTS):
        s, x, y = ek.EARS[k]
        im = cv2.imread(ek.src(s))
        x0, y0, x1, y1 = ek.box(x, y)
        inp = f"{W}/in_h3/{k}.png"
        if not dry:
            cv2.imwrite(inp, cv2.resize(im[y0:y1, x0:x1], (UP, UP), interpolation=cv2.INTER_LANCZOS4))
        for seed in SEEDS:
            jid = f"h3e_{k}_{seed}"
            f = f"{kw.Q}/99340{i:02d}{seed}h_{jid}.json"
            if glob.glob(f"{kw.Q}/*_{jid}.json*") or glob.glob(f"{kw.Q}/done/*_{jid}.json*") or glob.glob(f"/mnt/hdd/studio/output/2026112*/{jid}"):
                continue
            j = {"id": jid, "kind": "edit_h3", "card": "5717", "seed": seed, "weight": 72, "image_paths": [inp, kw.ITE],
                 "width": UP, "height": UP, "requires": REQ, "prompt": PROMPT,
                 "note": "11-24 john：FLUX.3 助聽器戴法修不好 → H3 只重畫長輩耳朵（公開要標機器生成）"}
            n += 1
            if dry:
                print(jid, len(j["prompt"]))
                continue
            json.dump(j, open(f + ".edit", "w"), ensure_ascii=False, indent=1)
            os.rename(f + ".edit", f)
    print(f"{'（試算）' if dry else ''}排進佇列 {n} 件")


def paste():
    yy, xx = np.mgrid[:S, :S]
    m = ((xx - S / 2) ** 2 + (yy - S / 2) ** 2 <= (0.36 * S) ** 2).astype(np.float32)
    m = cv2.GaussianBlur(m, (0, 0), 0.05 * S)[..., None]
    for k in SHOTS:
        s, x, y = ek.EARS[k]
        im = cv2.imread(ek.src(s))
        x0, y0, x1, y1 = ek.box(x, y)
        tiles = [im[y0:y1, x0:x1].copy()]
        for seed in SEEDS:
            g = glob.glob(f"/mnt/hdd/studio/output/2026112*/h3e_{k}_{seed}/f_00001_.png")
            if not g:
                continue
            e = cv2.resize(cv2.imread(sorted(g)[-1]), (S, S), interpolation=cv2.INTER_AREA).astype(np.float32)
            out = im.copy().astype(np.float32)
            out[y0:y1, x0:x1] = out[y0:y1, x0:x1] * (1 - m) + e * m
            out = np.clip(out, 0, 255).astype(np.uint8)
            cv2.imwrite(f"{W}/{k}_H{seed}.png", out)
            tiles.append(out[y0:y1, x0:x1])
        cv2.imwrite(f"{W}/cmp_h3_{k}.jpg", np.hstack(tiles), [cv2.IMWRITE_JPEG_QUALITY, 92])
        print(k, len(tiles) - 1, "版")


if __name__ == "__main__":
    {"prep": lambda: prep("--dry" in sys.argv), "paste": paste}[sys.argv[1]]()
