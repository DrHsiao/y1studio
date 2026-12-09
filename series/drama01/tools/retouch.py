"""自動修膚（11-17 john：「還是有老人斑和皺紋，店長不該有」）。
生成模型 cfg=1 負面提示無效、提示詞寫「沒有斑」也擋不住特寫的斑點細紋 → 出圖後用 CPU 修：
YuNet 找臉 → 臉框內膚色遮罩（避開眼睛、眉毛、嘴）→ 斑點補平＋保邊磨皮＋補一點細顆粒（不要塑膠臉）→ 羽化貼回。
用法：python3 retouch.py in.png [out.png] [--strength 0.8] [--debug]
      或 from retouch import retouch_file
"""
import os
import sys

import cv2
import numpy as np

MODEL = os.path.join(os.path.dirname(os.path.abspath(__file__)), "models", "face_detection_yunet_2023mar.onnx")


def faces(img, thr=0.6):
    h, w = img.shape[:2]
    det = cv2.FaceDetectorYN.create(MODEL, "", (w, h), thr, 0.3, 50)
    _, out = det.detect(img)
    return [] if out is None else [f for f in out if f[2] * f[3] > 24 * 24]


def skin_mask(img, f):
    """臉框（放大）裡的膚色區，挖掉眼、嘴；回傳 0～1 浮點遮罩。"""
    h, w = img.shape[:2]
    x, y, fw, fh = f[:4]
    cx, cy = x + fw / 2, y + fh / 2
    m = np.zeros((h, w), np.uint8)
    cv2.ellipse(m, (int(cx), int(cy + fh * 0.05)), (int(fw * 0.62), int(fh * 0.72)), 0, 0, 360, 255, -1)
    ycc = cv2.cvtColor(img, cv2.COLOR_BGR2YCrCb)
    sk = cv2.inRange(ycc, (40, 133, 77), (255, 178, 130))
    m = cv2.bitwise_and(m, sk)
    pts = f[4:14].reshape(5, 2)  # 右眼、左眼、鼻、右嘴角、左嘴角
    eye_r = max(4, int(fw * 0.13))
    for ex, ey in pts[:2]:
        cv2.ellipse(m, (int(ex), int(ey)), (int(eye_r * 1.5), eye_r), 0, 0, 360, 0, -1)
        cv2.ellipse(m, (int(ex), int(ey - fh * 0.12)), (int(eye_r * 1.7), int(eye_r * 0.6)), 0, 0, 360, 0, -1)  # 眉
    (mx1, my1), (mx2, my2) = pts[3], pts[4]
    mc = ((mx1 + mx2) / 2, (my1 + my2) / 2)
    cv2.ellipse(m, (int(mc[0]), int(mc[1])), (int(abs(mx2 - mx1) * 0.75 + 4), int(fh * 0.09)), 0, 0, 360, 0, -1)
    k = max(3, int(fw * 0.04)) | 1
    m = cv2.morphologyEx(m, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
    return cv2.GaussianBlur(m.astype(np.float32) / 255, (k * 2 + 1, k * 2 + 1), 0)


def smooth_skin(img, fw, strength):
    f = img.astype(np.float32)
    s = max(2.0, fw / 55)
    # 1) 斑點：比周圍暗一截的小點 → 用大模糊值補平
    lab = cv2.cvtColor(img, cv2.COLOR_BGR2LAB)
    L = lab[..., 0].astype(np.float32)
    base = cv2.GaussianBlur(L, (0, 0), s * 3)
    spots = np.clip((base - L - 4) / 10, 0, 1)
    spots = cv2.GaussianBlur(spots, (0, 0), s * 0.6)
    fill = cv2.GaussianBlur(f, (0, 0), s * 3)
    f = f * (1 - spots[..., None] * 0.85) + fill * (spots[..., None] * 0.85)
    # 2) 保邊磨皮（兩次雙邊）＋把中頻（細紋、毛孔）壓低
    u8 = np.clip(f, 0, 255).astype(np.uint8)
    b = cv2.bilateralFilter(u8, 0, 18, s * 2.2)
    b = cv2.bilateralFilter(b, 0, 14, s * 1.6).astype(np.float32)
    low = cv2.GaussianBlur(f, (0, 0), s * 4)
    mid = b - low
    out = low + mid * 0.85
    # 3) 補極細顆粒，避免塑膠臉
    rng = np.random.default_rng(7)
    out += rng.normal(0, 1.4, out.shape[:2]).astype(np.float32)[..., None]
    return f * (1 - strength) + out * strength


def retouch(img, strength=0.8, debug=False):
    res = img.astype(np.float32)
    fs = faces(img)
    for f in fs:
        fw = float(f[2])
        m = skin_mask(img, f) * strength
        sm = smooth_skin(img, fw, 1.0)
        res = res * (1 - m[..., None]) + sm * m[..., None]
        if debug:
            x, y, w, h = map(int, f[:4])
            cv2.rectangle(res, (x, y), (x + w, y + h), (0, 255, 0), 2)
    return np.clip(res, 0, 255).astype(np.uint8), len(fs)


def retouch_file(src, dst=None, strength=0.8, keep_raw=True):
    """dst 省略＝就地修；keep_raw 時原圖改名 raw_<檔名>（不再被 f_*.png 撿到）。回傳找到幾張臉。"""
    img = cv2.imread(src, cv2.IMREAD_COLOR)
    out, n = retouch(img, strength)
    if n == 0:
        return 0
    dst = dst or src
    if keep_raw and dst == src:
        d, b = os.path.split(src)
        raw = os.path.join(d, "raw_" + b)
        if not os.path.exists(raw):
            os.replace(src, raw)
    cv2.imwrite(dst, out)
    return n


if __name__ == "__main__":
    a = [x for x in sys.argv[1:] if not x.startswith("--")]
    st = float(sys.argv[sys.argv.index("--strength") + 1]) if "--strength" in sys.argv else 0.8
    a = [x for x in a if x != str(st) and x != sys.argv[sys.argv.index("--strength") + 1]] if "--strength" in sys.argv else a
    if "--keep-raw" in sys.argv:  # 夜班用：就地修、原圖改名 raw_
        print(f"臉 {retouch_file(a[0], strength=st)} 張")
        sys.exit(0)
    img = cv2.imread(a[0])
    out, n = retouch(img, st, "--debug" in sys.argv)
    cv2.imwrite(a[1] if len(a) > 1 else a[0], out)
    print(f"臉 {n} 張")
