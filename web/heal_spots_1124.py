"""11-24 22:4x john：「x07 臉上有痣，要注意店長臉上不要有瑕疵。」
店長臉上的痣用「旁邊乾淨皮膚蓋過去」（像印章工具）：只動痣那幾個像素、不磨皮（11-19 skinfix 整臉磨皮被嫌「像貼柔焦面具」，不准再用）。
自動找深色點（molefind）＋放大 4 倍人工確認後才列在 SPOTS；座標＝原圖座標（2048×1152）。
輸出 /mnt/hdd/studio/web/spotfix_1124/{鏡頭}.png → finish_k3w_1124.py 的 PICKS 指到這裡。
用法：/home/john/studio/venv/bin/python heal_spots_1124.py"""
import glob
import os

import cv2
import numpy as np

OUT = "/mnt/hdd/studio/web/spotfix_1124"
SPOTS = {
    "x07": ("/mnt/hdd/studio/web/earfix_1124/x07_H404.png", [(527, 384, 4), (599, 451, 4)]),   # 店長左臉頰、下巴各一顆痣
    "x12": ("k3w_x12_a", [(1335, 315, 3)]),                                                    # 店長左眼下方小黑點
}


def src(s):
    return s if s.startswith("/") else sorted(glob.glob(f"/mnt/hdd/studio/output/2026112?/{s}/f_00001_.png"))[-1]


def heal(im, x, y, r):
    L = cv2.cvtColor(im, cv2.COLOR_BGR2LAB)[..., 0].astype(np.float32)
    w = L[y - 4:y + 5, x - 4:x + 5]                      # 對準最暗的那一點
    dy, dx = np.unravel_index(np.argmin(cv2.GaussianBlur(w, (3, 3), 0)), w.shape)
    x, y = x - 4 + dx, y - 4 + dy
    R = r + 3
    yy, xx = np.mgrid[-R:R + 1, -R:R + 1]
    ring = ((xx ** 2 + yy ** 2) > (r + 1) ** 2)
    tgt = L[y - R:y + R + 1, x - R:x + R + 1]
    bg = cv2.medianBlur(L.astype(np.uint8), 21).astype(np.float32)
    best = None
    for d in range(9, 17, 2):
        for a in np.linspace(0, 2 * np.pi, 16, endpoint=False):
            sx, sy = int(round(x + d * np.cos(a))), int(round(y + d * np.sin(a)))
            s = L[sy - R:sy + R + 1, sx - R:sx + R + 1]
            dark = (bg[sy - R:sy + R + 1, sx - R:sx + R + 1] - s).max()
            if dark > 9:                                   # 來源不能也有斑點
                continue
            cost = abs(s[ring].mean() - tgt[ring].mean()) + 0.3 * abs(s.std() - tgt[ring].std())
            if best is None or cost < best[0]:
                best = (cost, sx, sy)
    _, sx, sy = best
    m = ((xx ** 2 + yy ** 2) <= (r + 1.5) ** 2).astype(np.float32)
    m = cv2.GaussianBlur(m, (0, 0), 1.2)[..., None]
    out = im.astype(np.float32)
    patch = out[sy - R:sy + R + 1, sx - R:sx + R + 1]
    # 補亮度差（來源和目標周圍平均差多少就補多少）
    patch = patch + (out[y - R:y + R + 1, x - R:x + R + 1][ring].mean(0) - patch[ring].mean(0))
    out[y - R:y + R + 1, x - R:x + R + 1] = out[y - R:y + R + 1, x - R:x + R + 1] * (1 - m) + patch * m
    return np.clip(out, 0, 255).astype(np.uint8), (x, y, sx, sy)


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    for k, (s, pts) in SPOTS.items():
        im = cv2.imread(src(s))
        for x, y, r in pts:
            im, info = heal(im, x, y, r)
            print(k, "痣", info[:2], "← 取", info[2:])
        cv2.imwrite(f"{OUT}/{k}.png", im)
