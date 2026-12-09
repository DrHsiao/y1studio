"""11-23 首頁活動輪播成品：H3 首頁構圖（queue_h3_hero_1123／hero2）→ 3200×1408（官網電腦版比例約 2.27:1）。
人物放右邊：原圖高度撐滿、靠右，左邊補「原圖左緣鏡射＋強模糊」的延伸背景（不拉長＝沒有條紋），接縫用漸層混合。
電腦版左邊有 .94 遮罩＋活動文案；手機版 4:3 用 focus 85（裁到右邊，看不到延伸區）。
用法：python3 make_hero_banners_1123.py hp01=h3hero_hp01_a hp02=h3hero_hp02_a ..."""
import glob, sys
import cv2
import numpy as np

OUT = "/mnt/hdd/studio/web/hero_1123"
W, H = 3200, 1408


def src(jid):
    return sorted(glob.glob(f"/mnt/hdd/studio/output/2026112*/{jid}/*.png"))[-1]


def banner(path):
    im = cv2.imread(path)
    h, w = im.shape[:2]
    s = H / h
    im = cv2.resize(im, (round(w * s), H), interpolation=cv2.INTER_AREA)
    iw = im.shape[1]
    ext = W - iw
    out = np.zeros((H, W, 3), np.float32)
    out[:, ext:] = im
    if ext > 0:
        m = cv2.flip(im[:, :ext], 1).astype(np.float32)          # 原圖左緣鏡射
        m = cv2.GaussianBlur(m, (0, 0), 60)
        out[:, :ext] = m
        band = min(360, iw // 4)                                   # 接縫：原圖左緣漸漸變模糊再接上
        blur_edge = cv2.GaussianBlur(im[:, :band * 2].astype(np.float32), (0, 0), 60)[:, :band]
        a = np.linspace(0, 1, band)[None, :, None] ** 1.5
        out[:, ext:ext + band] = blur_edge * (1 - a) + im[:, :band].astype(np.float32) * a
    return np.clip(out, 0, 255).astype(np.uint8)


if __name__ == "__main__":
    for arg in sys.argv[1:]:
        k, jid = arg.split("=")
        cv2.imwrite(f"{OUT}/hero_{k}.jpg", banner(src(jid)), [cv2.IMWRITE_JPEG_QUALITY, 88])
        print(k, jid, "→", f"{OUT}/hero_{k}.jpg")
