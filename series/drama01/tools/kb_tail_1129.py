"""11-29 動態「剪乾淨的前段＋從最後一格接慢推鏡」：AI 一直冒人或亂動的鏡頭，前段留 AI 動態、後段用慢推鏡補長度（不用 GPU）。
用法：/home/john/studio/venv/bin/python kb_tail_1129.py <鏡> <來源 clip.mp4> <留幾格> [推近倍率 1.06]
→ clips/mtNN/sNN.mp4（前段，舊檔 .bak-1129mo）＋ sNN_b.mp4（81 格 16fps 慢推鏡，Lanczos 放大，不用 RealESRGAN）"""
import os
import shutil
import subprocess
import sys

import av
import cv2
import numpy as np

FF = "/home/john/studio/venv/lib/python3.12/site-packages/imageio_ffmpeg/binaries/ffmpeg-linux-x86_64-v9.0.2"
D = "/mnt/hdd/studio/series/drama01/clips"
W, H = 1280, 720


def main(key, src, keep, zoom=1.06):
    m, s = key.split("_")
    head, tail = f"{D}/{m}/{s}.mp4", f"{D}/{m}/{s}_b.mp4"
    if os.path.exists(head) and not os.path.exists(head + ".bak-1129mo"):
        shutil.copy2(head, head + ".bak-1129mo")
    if os.path.abspath(src) != os.path.abspath(head):
        subprocess.run([FF, "-loglevel", "error", "-y", "-i", src, "-frames:v", str(keep), "-c:v", "libx264", "-crf", "18", "-preset", "slow",
                        "-pix_fmt", "yuv420p", head], check=True)
    cap = cv2.VideoCapture(head)
    last = None
    while True:
        ok, x = cap.read()
        if not ok:
            break
        last = x
    big = cv2.resize(last, (W * 2, H * 2), interpolation=cv2.INTER_LANCZOS4)
    c = av.open(tail, "w")
    st = c.add_stream("libx264", rate=16)
    st.width, st.height, st.pix_fmt = W, H, "yuv420p"
    st.options = {"crf": "18", "preset": "slow"}
    for i in range(81):
        t = i / 80
        t = t * t * (3 - 2 * t)
        z = 1.0 + (zoom - 1.0) * t
        w, h = W / z * 2, H / z * 2
        x0, y0 = (big.shape[1] - w) / 2, (big.shape[0] - h) / 2
        M = np.float32([[W / w, 0, -x0 * W / w], [0, H / h, -y0 * H / h]])
        fr = cv2.warpAffine(big, M, (W, H), flags=cv2.INTER_AREA)
        for p in st.encode(av.VideoFrame.from_ndarray(cv2.cvtColor(fr, cv2.COLOR_BGR2RGB), format="rgb24")):
            c.mux(p)
    for p in st.encode():
        c.mux(p)
    c.close()
    for f in (head, tail):
        os.chown(f, 1000, 1000)
    print(key, f"前段 {keep} 格＋慢推鏡 →", head, tail)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], int(sys.argv[3]), float(sys.argv[4]) if len(sys.argv) > 4 else 1.06)
