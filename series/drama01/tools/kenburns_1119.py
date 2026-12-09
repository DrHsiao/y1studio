"""11-19 動態備案：定稿劇照（picks/mtNN/sNN.png）做慢推鏡／橫移，81 格 16fps＝約 5 秒，跟 Wan 2.2 的 clip.mp4 同規格。
用在 i2v 一直出怪動作的鏡頭（mt01 s07 冒人、s09 咬頂針、mt02 s06 店長變透明）；照片先 RealESRGAN 放大 2 倍再裁，推近也不糊。
用法：/home/john/studio/venv/bin/python kenburns_1119.py"""
import os
import sys

import av
import cv2
import numpy as np

sys.path.insert(0, "/home/john/studio/web")
import finish_web as fw  # noqa: E402

PK = "/mnt/hdd/studio/series/drama01/picks"
OUT = "/mnt/hdd/studio/output/20261119"
N, FPS, W, H = 81, 16, 1280, 720
# 鏡頭 → (起始 (中心x, 中心y, 放大), 結束 (中心x, 中心y, 放大))，座標是原圖 1280×720
MOVES = {
    ("mt01", "s07"): ((640, 360, 1.0), (858, 250, 1.25)),   # 從針線盒慢慢推向牆上的老照片
    ("mt01", "s09"): ((470, 400, 1.3), (810, 400, 1.3)),    # 從秀英側臉橫移到頂針、紙杯
    ("mt02", "s06"): ((640, 380, 1.0), (640, 340, 1.1)),    # 兩人坐沙發，非常慢地推近
    # 11-19 15:0x 補做（今晚夜班也排了 AI 動態，明早比較）
    ("mt03", "s03"): ((640, 360, 1.0), (640, 290, 1.3)),    # 全景慢慢推向櫃檯後的店長
    ("mt03", "s06"): ((640, 360, 1.0), (700, 330, 1.12)),   # 兩人笑出來，慢推近
    ("mt04", "s10"): ((640, 360, 1.0), (670, 322, 1.12)),   # 夜裡提垃圾出門，推向店長（招牌留在畫面裡）
}


def ease(t):
    return t * t * (3 - 2 * t)


def crop_at(big, cx, cy, z):
    s = 2                                   # 放大 2 倍後的座標
    w, h = W / z * s, H / z * s
    x0 = min(max(cx * s - w / 2, 0), big.shape[1] - w)
    y0 = min(max(cy * s - h / 2, 0), big.shape[0] - h)
    M = np.float32([[W / w, 0, -x0 * W / w], [0, H / h, -y0 * H / h]])   # 次像素裁切，推鏡不抖
    return cv2.warpAffine(big, M, (W, H), flags=cv2.INTER_AREA if z < 2 else cv2.INTER_CUBIC)


def main():
    only = sys.argv[1:]                       # 可只重做指定鏡頭，例如 mt02_s06
    for (ep, sid), (a, b) in MOVES.items():
        if only and f"{ep}_{sid}" not in only:
            continue
        im = cv2.imread(f"{PK}/{ep}/{sid}.png")
        im = cv2.resize(im, (W, H), interpolation=cv2.INTER_AREA) if im.shape[:2] != (H, W) else im
        big = fw.upscale(im, "esrgan")
        d = f"{OUT}/{ep}_{sid}_kb"
        os.makedirs(d, exist_ok=True)
        c = av.open(f"{d}/clip.mp4", "w")
        st = c.add_stream("libx264", rate=FPS)
        st.width, st.height, st.pix_fmt = W, H, "yuv420p"
        st.options = {"crf": "18", "preset": "slow"}
        for i in range(N):
            t = ease(i / (N - 1))
            cx, cy, z = (a[k] + (b[k] - a[k]) * t for k in range(3))
            fr = crop_at(big, cx, cy, z)
            if i in (0, N // 2, N - 1):
                cv2.imwrite(f"{d}/f_{i + 1:05d}_.png", fr)
            for p in st.encode(av.VideoFrame.from_ndarray(cv2.cvtColor(fr, cv2.COLOR_BGR2RGB), format="rgb24")):
                c.mux(p)
        for p in st.encode():
            c.mux(p)
        c.close()
        print("慢推鏡", ep, sid, f"{d}/clip.mp4")


if __name__ == "__main__":
    main()
