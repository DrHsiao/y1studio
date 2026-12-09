"""11-29 john「店長造型統一用 FLUX.3 a 組」→ 連續劇小劇場的店長臉換成衛教影片 11-28 選用的 FLUX.3 a 組。
不整張重畫：只裁店長頭部（臉框 2.4 倍見方）→ 放大 1024 → FLUX.3 klein edit（Picture 1＝原圖裁切，只改五官與髮型；
Picture 2、3＝a 組店長臉 kmgr_counter_a／kmgr_greet_a 原尺寸裁切）→ 縮回原大小、橢圓羽化貼回。
秀英、許安、以凡的臉、許安左耳的耳內式、構圖光線全部不動（11-24 長輩耳朵 earfix 同一招）。
臉 < 55 像素的 5 鏡（mt01 s10、mt02 s03／s10、mt03 s03、mt04 s10）看不出是誰，先不換。
用法：
  prep   ：裁切、排佇列（各 a b 種子，card 5717）
  paste  ：做好之後貼回 → edits/mgr_k3a_1129/out/<鏡>_<種子>.png ＋ before/after 對照
  （/home/john/studio/venv/bin/python mgr_k3a_swap_1129.py prep|paste [--dry]）"""
import glob
import json
import os
import sys

import cv2
import numpy as np

sys.path.insert(0, "/home/john/studio/knowledge")
sys.path.insert(0, "/home/john/studio/web")
from queue_flux3_assets_1128 import Q, exists, put  # noqa: E402
from queue_klein3_web_1124 import SKIN  # noqa: E402

D = "/mnt/hdd/studio/series/drama01"
W = f"{D}/edits/mgr_k3a_1129"
FACES = json.load(open(f"{W}/faces.json"))
REF = ["/home/john/studio/knowledge/_review_1128/face_counter_a.jpg", "/home/john/studio/knowledge/_review_1128/face_greet_a.jpg"]
# 每鏡哪一張臉是店長（11-29 看 faces_sheet 確認：#編號＝YuNet 偵測順序）
MGR = {"mt01_s04": 0, "mt01_s05": 0, "mt01_s06": 0, "mt01_s08": 0, "mt01_s11": 0,
       "mt02_s06": 0, "mt02_s07": 0, "mt02_s08": 1,
       "mt03_s02": 1, "mt03_s04": 0, "mt03_s05": 0, "mt03_s06": 1, "mt03_s07": 1, "mt03_s08": 1,
       "mt04_s01": 0, "mt04_s03": 0, "mt04_s05": 0, "mt04_s07": 0, "mt04_s09": 0}
SEEDS = {"a": 404, "b": 1717}
SIZE = 1024
PROMPT = ("Picture 1 is a close-up crop from a film still. Keep Picture 1 exactly as it is: the same head angle and pose, the same "
          "expression and direction of gaze, the same lighting, shadows and colors, the same framing, the same clothes and the same "
          "background. Change only the facial features and hairstyle of the woman in the white lab coat so that she is clearly the same "
          "woman as in Picture 2 and Picture 3: her slim oval face, high cheekbones, narrow chin and jawline, eye shape and double "
          "eyelids, eyebrows, slender nose, lips and the shape of her smile, and her short glossy black hair cut just below the jawline "
          "with soft side-swept bangs. If her face is seen from the side or from behind, keep that angle. " + SKIN +
          "Do not change any other person. No text, no letters, no logos.")


def box(key):
    """店長頭部裁切框（見方、含頭髮），回 (x0, y0, side)。"""
    x, y, w, h, _ = FACES[key]["faces"][MGR[key]]
    W0, H0 = FACES[key]["size"]
    side = int(max(w, h) * 2.4)
    cx, cy = x + w / 2, y + h / 2 - h * 0.15          # 往上一點，把頭髮包進來
    x0 = int(min(max(0, cx - side / 2), W0 - side))
    y0 = int(min(max(0, cy - side / 2), H0 - side))
    return max(0, x0), max(0, y0), min(side, W0, H0)


def prep(dry):
    n = 0
    os.makedirs(f"{W}/in", exist_ok=True)
    for i, key in enumerate(MGR):
        m, s = key.split("_")
        im = cv2.imread(f"{D}/picks/{m}/{s}.png")
        x0, y0, side = box(key)
        crop = cv2.resize(im[y0:y0 + side, x0:x0 + side], (SIZE, SIZE), interpolation=cv2.INTER_LANCZOS4)
        src = f"{W}/in/{key}.png"
        if not dry:
            cv2.imwrite(src, crop)
        for ab, seed in SEEDS.items():
            jid = f"k3a_{key}_{ab}"
            if exists(jid):
                continue
            put(f"{Q}/9980{i:02d}{ab}k_{jid}.json",
                {"id": jid, "kind": "edit_klein3", "card": "5717", "seed": seed, "weight": 72, "image_paths": [src] + REF,
                 "prompt": PROMPT, "width": SIZE, "height": SIZE,
                 "note": f"11-29 john「店長造型統一用 FLUX.3 a 組」：{key} 店長頭部換臉（裁切 {side}px 放大 {SIZE}）"}, dry)
            n += 1
    print(f"{'（試算）' if dry else ''}排進佇列 {n} 件")


def paste(prefix="k3a", variants=tuple(SEEDS), keys=None):
    """prefix＝工作 id 前綴（k3a 第一版、k3t 校準、k3b 以原圖為底的正式版）；variants＝種子或強度代號。"""
    os.makedirs(f"{W}/out", exist_ok=True)
    os.makedirs(f"{W}/cmp", exist_ok=True)
    for key in (keys or MGR):
        m, s = key.split("_")
        im = cv2.imread(f"{D}/picks/{m}/{s}.png")
        x0, y0, side = box(key)
        x, y, w, h, _ = FACES[key]["faces"][MGR[key]]
        for ab in variants:
            outs = sorted(glob.glob(f"/mnt/hdd/studio/output/2026112*/{prefix}_{key}_{ab}/f_*.png")) + \
                sorted(glob.glob(f"/mnt/hdd/studio/output/2026113*/{prefix}_{key}_{ab}/f_*.png"))
            if not outs:
                print("還沒有", key, ab)
                continue
            new = cv2.resize(cv2.imread(outs[-1]), (side, side), interpolation=cv2.INTER_AREA)
            # 橢圓羽化遮罩：以臉為中心、涵蓋頭髮（寬 1.7 倍臉寬、高 2.1 倍臉高），邊緣 Gaussian 羽化
            mask = np.zeros((side, side), np.float32)
            c = (int(x + w / 2 - x0), int(y + h / 2 - h * 0.12 - y0))
            cv2.ellipse(mask, c, (int(w * 0.85), int(h * 1.05)), 0, 0, 360, 1.0, -1)
            mask = cv2.GaussianBlur(mask, (0, 0), max(3, w * 0.12))[..., None]
            out = im.copy()
            reg = out[y0:y0 + side, x0:x0 + side].astype(np.float32)
            out[y0:y0 + side, x0:x0 + side] = (new.astype(np.float32) * mask + reg * (1 - mask)).astype(np.uint8)
            cv2.imwrite(f"{W}/out/{prefix}_{key}_{ab}.png", out)
            # 對照：原圖頭部｜a 換後｜（同一框）
            pad = int(max(w, h) * 0.9)
            bx0, by0 = max(0, int(x - pad)), max(0, int(y - pad))
            bx1, by1 = int(x + w + pad), int(y + h + pad)
            pair = np.hstack([cv2.resize(im[by0:by1, bx0:bx1], (360, 360)), cv2.resize(out[by0:by1, bx0:bx1], (360, 360))])
            cv2.imwrite(f"{W}/cmp/{prefix}_{key}_{ab}.jpg", pair)
    print("貼回完成", W)


if __name__ == "__main__":
    if sys.argv[1] == "paste":
        a = [x for x in sys.argv[2:] if not x.startswith("--")]
        paste(a[0] if a else "k3a", tuple(a[1].split(",")) if len(a) > 1 else tuple(SEEDS), a[2].split(",") if len(a) > 2 else None)
    else:
        prep("--dry" in sys.argv)
