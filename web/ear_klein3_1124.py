"""11-24 15:4x john：「FLUX.3 出現助聽器佩戴問題，如果 FLUX.3 不能解決助聽器佩戴問題的話，就把 H3 放回 NVMe 載入，專做佩戴助聽器的人。」
FLUX.3 選用版的耳內式問題：畫得太大、像無線耳機凸出耳朵；有的戴在耳垂／耳前（i04 a、x17）、有的多一條線（x14 a）。
這裡先試 FLUX.3 能不能修：只把長輩耳朵那塊（320px 方塊）放大成 1024 重畫助聽器，縮回去用圓形羽化貼回原圖 → 臉、店長、其他地方完全不動。
  A＝只用文字（小、貼平、塞在耳窩）；B＝再加耳內式商品照當形狀參考（Picture 2）；
  C（16:0x 加）＝更小的耳道式：只看得到耳道口一個膚色小圓面（15:5x A 版 6 張：hp01、x13 好，hp03 尚可，hp02、x14、x17 仍像耳機）。
  D／E（19:5x 加；john：「助聽器廠牌官網可用，我們有多家代理」）＝ReSound 官網耳朵模型圖當位置／大小參考（Picture 2）：
  D＝CIC（耳道口一顆）、E＝ITC（圓面蓋住耳窩下半）；只做 ABC 還不行或勉強的 7 張（DE_SHOTS）。
用法：
  /home/john/studio/venv/bin/python ear_klein3_1124.py prep [--dry]   # 裁耳朵、排佇列（k3e_{鏡頭}_{A|B}）
  /home/john/studio/venv/bin/python ear_klein3_1124.py paste          # 拍好的貼回 → /mnt/hdd/studio/web/earfix_1124/{鏡頭}_{A|B}.png ＋對照圖"""
import glob
import json
import os
import sys

import cv2
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import queue_klein3_web_1124 as kw  # noqa: E402

W = "/mnt/hdd/studio/web/earfix_1124"
S, UP = 320, 1024
# 鏡頭 → (選用的工作 id 或檔案, 耳朵中心 x, y)（原圖座標，11-24 13:2x 檢查時量的）
EARS = {
    "hp01": ("k3w_hp01_a", 1340, 256),
    "hp02": ("/mnt/hdd/studio/web/hero_1124/_work/src_hp02.png", 1579, 221),
    "hp03": ("k3w_hp03_b", 1647, 272),
    "x13": ("k3w_x13_a", 655, 322),
    "x14": ("k3w_x14_a", 621, 369),
    "x17": ("k3w_x17_b", 1475, 254),
    "x08": ("k3w_x08_a", 1450, 426),
    "i04": ("k3w_i04_a", 1341, 338),
    "i02": ("k3w_i02_b", 594, 467),
    "x07": ("k3w_x07_a", 1106, 635),
}
FIX = ("Picture 1 is a close-up photo of an elderly person's ear wearing a hearing aid. Edit only the hearing aid: replace it with a much "
       "smaller, discreet custom in-the-ear hearing aid in a soft skin-tone beige that matches the skin, sitting deep and flush inside the "
       "bowl of the outer ear, right at the opening of the ear canal just behind the tragus. It is about one third the size of the current "
       "device, its smooth flat faceplate is level with the surrounding ear and does not stick out of the ear; there is no wire, no tube, no "
       "button, no light, and nothing on the earlobe, behind the ear or in front of the ear. ")
SHAPE = "Picture 2 shows the shape of that in-the-ear hearing aid shell; recolor it to soft skin-tone beige and make it small. "
CIC = ("Picture 1 is a close-up photo of an elderly person's ear wearing a hearing aid. Edit only the hearing aid: replace it with a tiny, "
       "discreet skin-tone beige hearing aid that sits deep inside the opening of the ear canal, so that only a small smooth round "
       "skin-colored surface about the size of a pea is visible at the entrance of the ear canal, just behind the tragus; the rest of the "
       "bowl of the outer ear is empty, natural skin. Nothing sticks out of the ear: no earbud shape, no dark rim, no wire, no tube, no "
       "button, no light, nothing on the earlobe, behind the ear or in front of the ear. ")
BR = "/home/john/studio/series/drama01/assets/refs/products/brand_ref"
REFS = {"D": f"{BR}/resound_cic_ear.png", "E": f"{BR}/resound_itc_ear.png"}
DE_SHOTS = ("hp03", "x14", "x17", "x08", "hp02", "i02", "x07")
DIAG = ("Picture 2 is a white 3D diagram of an outer ear that shows only where a custom hearing aid sits and how large it is relative to "
        "the ear. Make the hearing aid in Picture 1 sit in exactly the same place with the same size relative to the ear as in Picture 2: "
        "{how}. The hearing aid is a soft skin-tone beige that matches the wearer's skin, with a smooth plain faceplate without holes, "
        "buttons, dots, lines or markings, and its outer face is flush with the surrounding ear. The ear in Picture 1 stays a real human "
        "ear with real skin, exactly as in Picture 1; do not copy the white color, the plastic look or the shape of the diagram ear. "
        "Nothing sticks out of the ear: no earbud shape, no dark rim, no wire, no tube, nothing on the earlobe, behind the ear or in front "
        "of the ear. ")
HOW = {"D": "a small rounded device seated deep in the opening of the ear canal, just behind the small cartilage flap in front of the "
            "ear canal, only its small outer face visible",
       "E": "a compact rounded device that fills only the opening of the ear canal and the lowest part of the bowl of the ear, just "
            "behind the small cartilage flap, leaving the upper bowl of the ear empty"}
KEEP = ("Keep the shape of the ear, the skin, hair, face, clothing, lighting, colors, sharpness and everything else exactly the same as in "
        "Picture 1. ")


def src(s):
    return s if s.startswith("/") else sorted(glob.glob(f"/mnt/hdd/studio/output/2026112?/{s}/f_00001_.png"))[-1]


def box(x, y):
    return x - S // 2, y - S // 2, x + S // 2, y + S // 2


def prep(dry):
    os.makedirs(f"{W}/in", exist_ok=True)
    n = 0
    for v in "ABCDE":
        for i, (k, (s, x, y)) in enumerate(EARS.items()):
            if v in "DE" and k not in DE_SHOTS:
                continue
            im = cv2.imread(src(s))
            x0, y0, x1, y1 = box(x, y)
            assert x0 >= 0 and y0 >= 0 and x1 <= im.shape[1] and y1 <= im.shape[0], (k, im.shape)
            inp = f"{W}/in/{k}.png"
            if not dry:
                cv2.imwrite(inp, cv2.resize(im[y0:y1, x0:x1], (UP, UP), interpolation=cv2.INTER_LANCZOS4))
            jid = f"k3e_{k}_{v}"
            f = f"{kw.Q}/99330{'ABCDE'.index(v)}{i:02d}k_{jid}.json"
            if glob.glob(f"{kw.Q}/*_{jid}.json*") or glob.glob(f"{kw.Q}/done/*_{jid}.json*") or glob.glob(f"/mnt/hdd/studio/output/2026112*/{jid}"):
                continue
            imgs = [inp] + ([kw.ITE] if v == "B" else [REFS[v]] if v in REFS else [])
            j = {"id": jid, "kind": "edit_klein3", "card": "5717", "seed": 404, "weight": 70 if v in "DE" else 72, "image_paths": imgs,
                 "prompt": (CIC if v == "C" else DIAG.format(how=HOW[v]) if v in "DE" else FIX + (SHAPE if v == "B" else "")) + KEEP,
                 "width": UP, "height": UP,
                 "note": "11-24 john：FLUX.3 助聽器戴法有問題 → 試只重畫耳朵（不行就恢復 H3 專做戴助聽器的人）"}
            n += 1
            if dry:
                print(jid, len(imgs), len(j["prompt"]))
                continue
            json.dump(j, open(f + ".edit", "w"), ensure_ascii=False, indent=1)
            os.rename(f + ".edit", f)
    print(f"{'（試算）' if dry else ''}排進佇列 {n} 件")


def paste():
    """拍好的 1024 → 縮回 320 → 圓形（半徑 0.36S）羽化貼回原圖；另存放大對照（原／A／B／C）。"""
    yy, xx = np.mgrid[:S, :S]
    m = ((xx - S / 2) ** 2 + (yy - S / 2) ** 2 <= (0.36 * S) ** 2).astype(np.float32)
    m = cv2.GaussianBlur(m, (0, 0), 0.05 * S)[..., None]
    for k, (s, x, y) in EARS.items():
        im = cv2.imread(src(s))
        x0, y0, x1, y1 = box(x, y)
        tiles = [im[y0:y1, x0:x1].copy()]
        for v in "ABCDE":
            g = glob.glob(f"/mnt/hdd/studio/output/2026112*/k3e_{k}_{v}/f_00001_.png")
            if not g:
                continue
            e = cv2.resize(cv2.imread(sorted(g)[-1]), (S, S), interpolation=cv2.INTER_AREA).astype(np.float32)
            out = im.copy().astype(np.float32)
            out[y0:y1, x0:x1] = out[y0:y1, x0:x1] * (1 - m) + e * m
            out = np.clip(out, 0, 255).astype(np.uint8)
            cv2.imwrite(f"{W}/{k}_{v}.png", out)
            tiles.append(out[y0:y1, x0:x1])
        cv2.imwrite(f"{W}/cmp_{k}.jpg", np.hstack(tiles), [cv2.IMWRITE_JPEG_QUALITY, 92])
        print(k, len(tiles) - 1, "版")


if __name__ == "__main__":
    {"prep": lambda: prep("--dry" in sys.argv), "paste": paste}[sys.argv[1]]()
