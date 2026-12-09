"""11-22 11:3x john：「活動的圖也檢查一下，耳背型的助聽器都戴反，如果都戴不好就戴耳內型」。
兩段式貼在耳後的機身只是一條扁條（沒有掛鉤、導管），看起來像反黏 → 活動 p01～p03、官網 x14、x17、x07、i04、x13 全改耳內式。
做法：bte_composite_1121.py 第一段修乾淨的耳朵（base＋patch 貼回，不貼機身）存成 bte2/clean_*.png →
FLUX.2 只在那隻耳朵的耳窩加一顆膚色耳內式 → 之後只把耳朵那塊貼回（ite_patch_1122.py）。
weight 29（排在 H3 b 種子前面）。用法：python3 queue_ite_1122.py [--dry]"""
import glob
import json
import os
import sys

import cv2
import numpy as np

sys.argv_backup = list(sys.argv)
sys.argv = ["x"]
import bte_composite_1121 as bc  # noqa: E402
sys.argv = sys.argv_backup

Q = "/mnt/hdd/studio/queue"
B2 = "/mnt/hdd/studio/web/bte2"
KEEP = ("Edit Picture 1 and keep everything else exactly the same: the same people, faces, expressions, hair, skin, clothing, "
        "hands, pose, objects, background, lighting, colors and framing. ")
WHO = {"p01": "elderly woman", "p02": "elderly man", "p03": "elderly man", "x14": "elderly woman", "x17": "elderly man",
       "i04b": "elderly man", "x13b": "elderly man", "x07": "elderly man"}


def clean(k):
    c = bc.SHOTS[k]
    img = cv2.imread(bc.job_png(c["src"]))
    if c.get("base"):
        img = bc.patch_back(cv2.imread(bc.job_png(c["base"])), img, c["patch"])
    if c.get("inpaint"):
        m = np.zeros(img.shape[:2], np.uint8)
        for x, y, r in c["inpaint"]:
            cv2.circle(m, (x, y), r, 255, -1)
        img = cv2.inpaint(img, m, 4, cv2.INPAINT_TELEA)
    p = f"{B2}/clean_{k}.png"
    cv2.imwrite(p, img)
    return p


def main():
    dry = "--dry" in sys.argv
    n = 0
    for i, (k, who) in enumerate(WHO.items()):
        jid = f"ite1_{k}"
        f = f"{Q}/9755{i}f_{jid}.json"
        if glob.glob(f"{Q}/*_{jid}.json*") or glob.glob(f"{Q}/done/*_{jid}.json*") or glob.glob(f"/mnt/hdd/studio/output/2026112*/{jid}"):
            continue
        p = clean(k)
        what = (f"Only add one tiny custom in-the-ear hearing aid to the {who}'s ear that faces the camera: a smooth, soft skin-tone beige "
                "shell that sits snugly inside the hollow bowl of the ear, right at the ear canal opening, discreet and almost invisible. "
                "The rest of the ear and the area behind and above the ear stay exactly as they are. Nobody else wears a hearing aid.")
        j = {"id": jid, "kind": "edit_flux2dev", "card": "5717", "seed": 2201, "weight": 29, "image_paths": [p],
             "prompt": KEEP + what + " No text anywhere.", "width": 1600, "height": 900,
             "note": "11-22 john「耳背型都戴反…戴耳內型」：乾淨耳朵加膚色耳內式"}
        n += 1
        if dry:
            print(os.path.basename(f), p)
            continue
        json.dump(j, open(f + ".edit", "w"), ensure_ascii=False, indent=1)
        os.rename(f + ".edit", f)
    print(f"{'（試算）' if dry else ''}排進佇列 {n} 件")


if __name__ == "__main__":
    main()
