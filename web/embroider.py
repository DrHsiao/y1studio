"""白袍左胸繡字（john 11-18：白袍上绣「韻譯助聽器」、「洪婕羚」不用太大看的出來即可）。
AI 畫中文會錯字 → 白袍出圖一律素面，字用程式貼：思源黑體粗體、韻譯 logo 藍（#0853a5 再深一點當繡線色），
細斜紋＝緞面繡的線、邊緣高光／陰影＝繡線浮起，乘上白袍本身的明暗（皺褶、側光處字跟著變暗），下緣 1px 陰影。
用法（程式）：embroider(img_bgr, center=(x, y), width=字寬像素, angle=度)；第二行人名自動依比例。
命令列：python embroider.py 輸入.png 輸出.png x y 寬 [角度]"""
import sys

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

FONT = "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc"
FONT_IDX = 2          # TC（ttc 內順序：JP KR SC TC HK… 實際用 find_tc() 找）
THREAD = (16, 72, 146)   # RGB：比 logo #0853a5 深一點、繡線在白布上看起來的顏色
LINES = ("韻譯助聽器", "洪婕羚")



def find_tc():
    for i in range(10):
        try:
            f = ImageFont.truetype(FONT, 40, index=i)
        except OSError:
            break
        if "TC" in " ".join(f.getname()):
            return i
    return FONT_IDX


def _badge(width, lines=LINES, name_scale=0.78):
    """畫出繡字（RGBA，寬＝width 像素）。"""
    idx = find_tc()
    f1 = ImageFont.truetype(FONT, 100, index=idx)
    f2 = ImageFont.truetype(FONT, int(100 * name_scale), index=idx)
    b1, b2 = f1.getbbox(lines[0]), f2.getbbox(lines[1])
    w1, h1, w2, h2 = b1[2] - b1[0], b1[3] - b1[1], b2[2] - b2[0], b2[3] - b2[1]
    gap, pad = 26, 24
    W, H = max(w1, w2) + 2 * pad, h1 + gap + h2 + 2 * pad
    m = Image.new("L", (W, H), 0)
    d = ImageDraw.Draw(m)
    d.text(((W - w1) // 2 - b1[0], pad - b1[1]), lines[0], font=f1, fill=255)
    d.text(((W - w2) // 2 - b2[0], pad + h1 + gap - b2[1]), lines[1], font=f2, fill=255)
    m = np.asarray(m).astype(np.float32) / 255
    yy, xx = np.mgrid[0:H, 0:W]
    stripes = 0.5 + 0.5 * np.sin((xx + yy) * 2 * np.pi / 7.0)           # 緞面繡斜紋
    mb = cv2.GaussianBlur(m, (0, 0), 3)
    relief = np.roll(np.roll(mb, 2, 0), 2, 1) - np.roll(np.roll(mb, -2, 0), -2, 1)   # 左上亮、右下暗
    shade = (0.86 + 0.14 * stripes) * (1 + 0.9 * relief)
    rgb = np.stack([np.full_like(m, c / 255) for c in THREAD], -1) * shade[..., None]
    rgba = np.dstack([np.clip(rgb, 0, 1), m])
    s = width / W
    out = cv2.resize(rgba, (max(1, round(W * s)), max(1, round(H * s))), interpolation=cv2.INTER_AREA)
    return out


def embroider(img, center, width, angle=0.0, lines=LINES):
    """img：BGR uint8；center：繡字中心（像素）；width：繡字區寬度（像素）；angle：逆時針度數（配合身體角度）。"""
    b = _badge(width, lines)
    h, w = b.shape[:2]
    if angle:
        M = cv2.getRotationMatrix2D((w / 2, h / 2), angle, 1.0)
        c, s_ = abs(M[0, 0]), abs(M[0, 1])
        nw, nh = int(h * s_ + w * c) + 2, int(h * c + w * s_) + 2
        M[0, 2] += nw / 2 - w / 2
        M[1, 2] += nh / 2 - h / 2
        b = cv2.warpAffine(b, M, (nw, nh), flags=cv2.INTER_LINEAR, borderValue=(0, 0, 0, 0))
        h, w = nh, nw
    x0, y0 = int(round(center[0] - w / 2)), int(round(center[1] - h / 2))
    out = img.astype(np.float32) / 255
    reg = out[y0:y0 + h, x0:x0 + w]
    a = b[..., 3:4]
    # 白袍本身的明暗：區域亮度 ÷ 附近白布的亮度（取大一點的範圍的 97 百分位）
    big = out[max(0, y0 - h):y0 + 2 * h, max(0, x0 - w // 2):x0 + w + w // 2]
    white = np.percentile(big.mean(2), 97) + 1e-6
    L = cv2.GaussianBlur(reg.mean(2), (0, 0), 1.2)
    shade = np.clip(L / white, 0.45, 1.05)[..., None]
    # 繡線浮起：字的下方右方 1px 微陰影
    sh = np.roll(np.roll(a, 1, 0), 1, 1) * 0.12
    reg = reg * (1 - sh)
    thread = b[..., :3][..., ::-1] * shade                                  # RGB→BGR
    reg = reg * (1 - a) + thread * a
    out[y0:y0 + h, x0:x0 + w] = reg
    return (np.clip(out, 0, 1) * 255).astype(np.uint8)


if __name__ == "__main__":
    src, dst, x, y, wd = sys.argv[1:6]
    ang = float(sys.argv[6]) if len(sys.argv) > 6 else 0.0
    im = cv2.imread(src)
    cv2.imwrite(dst, embroider(im, (float(x), float(y)), float(wd), ang))
    print("ok", dst)


# ── v2（11-19 john：「绣字很不自然」）────────────────────────────────
# v1 問題：完美平面電腦字、太粗太深太銳利、不跟皺褶 → 像貼紙。
# v2：字重可選（Regular 較細）、繡線色淺一點、跟照片同樣柔、順著白袍明暗的梯度微微位移（皺褶）、
#     繡線浮起（上緣亮下緣暗）、乘白袍明暗、加跟周圍一樣的顆粒、可加斜切（身體側轉時字跟著胸口斜）。
FONTS = {"sans": "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
         "sansb": "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc",
         "serif": "/usr/share/fonts/opentype/noto/NotoSerifCJK-Bold.ttc"}


def _tc_index(path):
    for i in range(10):
        try:
            f = ImageFont.truetype(path, 40, index=i)
        except OSError:
            break
        if "TC" in " ".join(f.getname()):
            return i
    return 0


def _mask(lines, font, name_scale=0.8, size=120):
    path = FONTS[font]
    idx = _tc_index(path)
    f1, f2 = ImageFont.truetype(path, size, index=idx), ImageFont.truetype(path, int(size * name_scale), index=idx)
    b1, b2 = f1.getbbox(lines[0]), f2.getbbox(lines[1])
    w1, h1, w2, h2 = b1[2] - b1[0], b1[3] - b1[1], b2[2] - b2[0], b2[3] - b2[1]
    gap, pad = int(size * .28), int(size * .4)
    W, H = max(w1, w2) + 2 * pad, h1 + gap + h2 + 2 * pad
    m = Image.new("L", (W, H), 0)
    d = ImageDraw.Draw(m)
    d.text(((W - w1) // 2 - b1[0], pad - b1[1]), lines[0], font=f1, fill=255)
    d.text(((W - w2) // 2 - b2[0], pad + h1 + gap - b2[1]), lines[1], font=f2, fill=255)
    return np.asarray(m).astype(np.float32) / 255, pad


def embroider2(img, center, width, angle=0.0, shear=0.0, lines=LINES, font="sans", color=(38, 84, 158),
               soft=0.9, disp=2.2, opacity=0.9, seed=7):
    """img：BGR uint8（建議放大後的圖）；width：繡字區寬（像素，不含留白）；shear：水平斜切（身體側轉時 ±0.1～0.25）。"""
    m, pad = _mask(lines, font)
    H0, W0 = m.shape
    s = width / (W0 - 2 * pad)
    # 緞面繡：沿筆畫的細斜紋（放大前做，縮小後剩淡淡的質感）
    yy, xx = np.mgrid[0:H0, 0:W0]
    satin = 0.5 + 0.5 * np.sin((xx * 0.8 + yy) * 2 * np.pi / 9.0)
    mb = cv2.GaussianBlur(m, (0, 0), 4)
    relief = np.roll(mb, 3, 0) - np.roll(mb, -3, 0)            # 上緣亮、下緣暗（繡線浮起）
    # 仿射：縮放＋斜切＋旋轉，一次做完
    w, h = W0 * s, H0 * s
    A = np.array([[s, shear * s, 0], [0, s, 0]], np.float32)
    R = cv2.getRotationMatrix2D((0, 0), angle, 1.0).astype(np.float32)
    M = R[:, :2] @ A[:, :2]
    corners = np.array([[0, 0], [W0, 0], [0, H0], [W0, H0]], np.float32) @ M.T
    mn, mx = corners.min(0), corners.max(0)
    ow, oh = int(np.ceil(mx[0] - mn[0])) + 4, int(np.ceil(mx[1] - mn[1])) + 4
    Mf = np.hstack([M, (-mn + 2)[:, None]]).astype(np.float32)
    warp = lambda a: cv2.warpAffine(a.astype(np.float32), Mf, (ow, oh), flags=cv2.INTER_AREA, borderValue=0)
    a, sat, rel = warp(m), warp(satin * m), warp(relief)
    x0, y0 = int(round(center[0] - ow / 2)), int(round(center[1] - oh / 2))
    out = img.astype(np.float32) / 255
    reg = out[y0:y0 + oh, x0:x0 + ow]
    L = reg.mean(2)
    # 皺褶：白袍明暗的梯度 → 字跟著布微微位移
    Ls = cv2.GaussianBlur(L, (0, 0), 3)
    gx, gy = cv2.Sobel(Ls, cv2.CV_32F, 1, 0, ksize=5), cv2.Sobel(Ls, cv2.CV_32F, 0, 1, ksize=5)
    g = max(1e-6, float(np.percentile(np.hypot(gx, gy), 98)))
    mx_, my_ = np.meshgrid(np.arange(ow, dtype=np.float32), np.arange(oh, dtype=np.float32))
    mapx, mapy = mx_ - disp * gx / g, my_ - disp * gy / g
    rm = lambda z: cv2.remap(z, mapx, mapy, cv2.INTER_LINEAR, borderValue=0)
    a, sat, rel = rm(a), rm(sat), rm(rel)
    if soft:
        a, sat, rel = (cv2.GaussianBlur(z, (0, 0), soft) for z in (a, sat, rel))
    # 白袍本身的明暗（皺褶、側光）乘到繡線上
    big = out[max(0, y0 - oh):y0 + 2 * oh, max(0, x0 - ow // 2):x0 + ow + ow // 2]
    white = np.percentile(big.mean(2), 97) + 1e-6
    shade = np.clip(cv2.GaussianBlur(L, (0, 0), 2) / white, 0.5, 1.04)[..., None]
    tex = (0.9 + 0.1 * np.where(a > 1e-3, sat / np.maximum(a, 1e-3), 0))[..., None]
    thread = np.array(color[::-1], np.float32)[None, None] / 255 * shade * tex * (1 + 0.55 * rel[..., None])
    # 繡線浮起的影子（右下 1px、很淡）
    sh = np.roll(np.roll(a, 1, 0), 1, 1)[..., None] * 0.07
    reg = reg * (1 - sh)
    al = np.clip(a * opacity, 0, 1)[..., None]
    reg = reg * (1 - al) + thread * al
    # 顆粒：照周圍白袍的細雜訊量補回去（AI 放大後很平，字不能比布還乾淨）
    noise_sd = float(np.std(L - cv2.GaussianBlur(L, (0, 0), 1.5))) * 0.9
    rng = np.random.default_rng(seed)
    reg = reg + rng.normal(0, noise_sd, reg.shape[:2])[..., None] * al
    out[y0:y0 + oh, x0:x0 + ow] = reg
    return (np.clip(out, 0, 1) * 255).astype(np.uint8)
