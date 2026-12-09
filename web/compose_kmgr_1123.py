"""11-23 衛教影片店長照：H3 出圖店長在正中間 → 縮放 1.1 倍、店長中線移到畫面 64%（左上要放標題／條列），左邊空出來的用鏡射模糊補。
用法：python3 compose_kmgr_1123.py <H3 工作 id> <輸出 png>"""
import glob, sys
import cv2
import numpy as np


def compose(src, out, W=1280, H=720, s=1.1, cx=0.64, ya=0.35):
    im = cv2.imread(src)
    sm = cv2.resize(im, (round(im.shape[1] * H * s / im.shape[0]), round(H * s)), interpolation=cv2.INTER_AREA)
    sw, sh = sm.shape[1], sm.shape[0]
    off = round(cx * W - 0.5 * sw)
    canvas = np.zeros((sh, W, 3), np.uint8)
    take = min(sw, W - off)
    canvas[:, off:off + take] = sm[:, :take]
    if off > 0:
        canvas[:, :off] = cv2.GaussianBlur(cv2.flip(sm[:, :off], 1), (0, 0), 25)
        band = min(120, sw // 6)
        a = np.linspace(0, 1, band)[None, :, None]
        edge = cv2.GaussianBlur(sm[:, :band * 2], (0, 0), 25)[:, :band]
        canvas[:, off:off + band] = (edge * (1 - a) + sm[:, :band] * a).astype(np.uint8)
    y0 = round((sh - H) * ya)
    cv2.imwrite(out, canvas[y0:y0 + H])


if __name__ == "__main__":
    compose(sorted(glob.glob(f"/mnt/hdd/studio/output/2026112*/{sys.argv[1]}/*.png"))[-1], sys.argv[2])
