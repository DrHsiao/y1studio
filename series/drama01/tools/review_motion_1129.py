"""11-29 動態審片：每支 clip 抽 6 格排一列（第 0、16、32、48、64、80 格），看冒人、變形、店長臉、許安耳內式、招牌字。
用法：/home/john/studio/venv/bin/python review_motion_1129.py <鏡,鏡,…> [輸出.jpg] [--suffix _mo1129]
另：install <鏡,鏡,…> → 把 output 的 clip.mp4 換進 clips/mtNN/sNN.mp4（舊檔 .bak-1129mo，已有就不覆蓋）"""
import glob
import os
import shutil
import sys

import cv2
import numpy as np

D = "/mnt/hdd/studio/series/drama01"
O = "/mnt/hdd/studio/output"


def clip_of(key, suffix):
    hits = sorted(glob.glob(f"{O}/20261[12]*/{key}{suffix}/clip.mp4"))   # 11-29 起跨到 12 月
    return hits[-1] if hits else None


def frames(p, idx=(0, 16, 32, 48, 64, 80)):
    cap = cv2.VideoCapture(p)
    out, i = [], 0
    while True:
        ok, x = cap.read()
        if not ok:
            break
        if i in idx:
            out.append(cv2.resize(x, (384, 216)))
        i += 1
    return out


def review(keys, dst, suffix):
    rows = []
    for key in keys:
        p = clip_of(key, suffix)
        if not p:
            continue
        fr = frames(p)
        fr += [np.zeros((216, 384, 3), np.uint8)] * (6 - len(fr))
        row = np.hstack(fr)
        cv2.putText(row, key, (6, 26), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 0, 0), 4)
        cv2.putText(row, key, (6, 26), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 255, 255), 2)
        rows.append(row)
    cv2.imwrite(dst, np.vstack(rows), [cv2.IMWRITE_JPEG_QUALITY, 85])
    print(dst, len(rows), "支")


def install(keys, suffix, part=""):
    for key in keys:
        p = clip_of(key, suffix)
        assert p, key
        m, s = key.split("_")
        dst = f"{D}/clips/{m}/{s}{part}.mp4"
        if os.path.exists(dst) and not os.path.exists(dst + ".bak-1129mo"):
            shutil.copy2(dst, dst + ".bak-1129mo")
        shutil.copy2(p, dst)
        os.chown(dst, 1000, 1000)
        print("換上", key, "←", p)


if __name__ == "__main__":
    suffix = sys.argv[sys.argv.index("--suffix") + 1] if "--suffix" in sys.argv else "_mo1129"
    args = [a for a in sys.argv[1:] if not a.startswith("--") and a != suffix]
    if args[0] == "install":
        install(args[1].split(","), suffix, args[2] if len(args) > 2 else "")
    else:
        review(args[0].split(","), args[1] if len(args) > 1 else f"/root/.claude/jobs/e9e70263/tmp/motion_{args[0][:20]}.jpg", suffix)
