"""11-22 耳內式第二步：queue_ite_1122.py 的 ite1_*（FLUX.2 在乾淨耳朵加膚色耳內式）→ 只把耳朵那塊（耳廓外框加大一點的橢圓）
貼回乾淨底圖 bte2/clean_*.png（FLUX.2 修圖整張會漂：對比、斑點）→ 存 bte2/{鏡頭}_ite.png。
橢圓預設用 bte_composite_1121.SHOTS 的 ear 輪廓外框；ELL 可個別指定。用法：venv/bin/python ite_patch_1122.py [鏡頭 …]"""
import glob
import sys

import cv2
import numpy as np

argv = sys.argv[1:]
sys.argv = ["x"]
import bte_composite_1121 as bc  # noqa: E402

B2 = "/mnt/hdd/studio/web/bte2"
KEYS = ("p01", "p02", "p03", "x14", "x17", "i04b", "x13b", "x07")
ELL = {}   # 個別指定 [(cx, cy, rx, ry), …]


def ellipse_of(k):
    if k in ELL:
        return ELL[k]
    pts = np.array(bc.SHOTS[k]["ear"], np.float32)
    x0, y0 = pts.min(0)
    x1, y1 = pts.max(0)
    return [((x0 + x1) / 2, (y0 + y1) / 2, (x1 - x0) / 2 * 1.25 + 4, (y1 - y0) / 2 * 1.12 + 4)]


def main(keys):
    for k in keys:
        hit = sorted(glob.glob(f"/mnt/hdd/studio/output/2026112*/ite1_{k}/f_00001_.png"))
        if not hit:
            print("還沒拍好", k)
            continue
        base = cv2.imread(f"{B2}/clean_{k}.png")
        out = bc.patch_back(base, cv2.imread(hit[-1]), ellipse_of(k))
        cv2.imwrite(f"{B2}/{k}_ite.png", out)
        print("ok", f"{B2}/{k}_ite.png", ellipse_of(k))


if __name__ == "__main__":
    main(argv or KEYS)
