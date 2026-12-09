"""助聽器合成（11-17 john：「特寫就用商品照合成」「耳機仍然不自然」）。
生成模型畫不好耳掛式助聽器 → 把商品照（去背）的真實機身貼到耳後：縮放、旋轉、對色、壓暗（在耳朵後面的陰影裡），
再把耳廓蓋回上面（機身在耳朵後面，只露出耳廓上緣和後緣外的一小段）。不畫細線（john：耳朵前面不能露線）。

每個鏡頭手動給參數（耳朵位置只有人看得準），寫在 SHOTS；用法：python3 ha_composite.py <shot> [--out path]
"""
import json
import sys

import cv2
import numpy as np

R = "/home/john/studio/series/drama01/assets/refs"
PRODUCT = f"{R}/products/ha_ric_beige.png"


def body_cutout():
    p = cv2.imread(PRODUCT)
    d = 255 - p.min(axis=2)
    m = (d > 18).astype(np.uint8) * 255
    m = cv2.morphologyEx(m, cv2.MORPH_OPEN, np.ones((9, 9), np.uint8))       # 去掉細線，只留機身
    n, lab, st, _ = cv2.connectedComponentsWithStats(m)
    k = 1 + np.argmax(st[1:, 4])
    body = cv2.morphologyEx((lab == k).astype(np.uint8) * 255, cv2.MORPH_CLOSE, np.ones((7, 7), np.uint8))
    x, y, w, h = st[k][:4]
    return p[y:y + h, x:x + w].copy(), body[y:y + h, x:x + w].copy()


def composite(img, top, bottom, ear_poly, width_ratio=0.38, shade=0.82, warm=(0.97, 1.0, 1.04)):
    """top／bottom：機身上端、下端中心點（影像座標）；ear_poly：耳廓輪廓（會蓋在機身上面）。"""
    rgb, a = body_cutout()
    h0, w0 = a.shape
    (tx, ty), (bx, by) = top, bottom
    L = float(np.hypot(bx - tx, by - ty))
    s = L / h0
    W = max(4, int(round(w0 * s * width_ratio / (w0 / h0))))  # 機身寬度＝長度 × width_ratio
    rgb = cv2.resize(rgb, (W, int(round(L))), interpolation=cv2.INTER_AREA)
    a = cv2.resize(a, (W, int(round(L))), interpolation=cv2.INTER_AREA)
    ang = np.degrees(np.arctan2(bx - tx, by - ty))           # 由垂直往右下的角度
    pad = int(L)
    big = np.zeros((rgb.shape[0] + 2 * pad, rgb.shape[1] + 2 * pad, 3), np.uint8)
    ba = np.zeros(big.shape[:2], np.uint8)
    big[pad:pad + rgb.shape[0], pad:pad + rgb.shape[1]] = rgb
    ba[pad:pad + a.shape[0], pad:pad + a.shape[1]] = a
    c = (pad + rgb.shape[1] / 2, pad + rgb.shape[0] / 2)
    M = cv2.getRotationMatrix2D(c, ang, 1.0)
    M[0, 2] += (tx + bx) / 2 - c[0]
    M[1, 2] += (ty + by) / 2 - c[1]
    H, Wimg = img.shape[:2]
    dev = cv2.warpAffine(big, M, (Wimg, H), flags=cv2.INTER_LINEAR)
    da = cv2.warpAffine(ba, M, (Wimg, H), flags=cv2.INTER_LINEAR).astype(np.float32) / 255
    da = cv2.GaussianBlur(da, (3, 3), 0)
    dev = dev.astype(np.float32) * shade * np.array(warm, np.float32)[None, None, :]
    # 機身上半部稍亮（頂光）、下半部更暗（耳朵陰影）
    yy = np.arange(H, dtype=np.float32)[:, None]
    grad = np.clip(1.08 - (yy - min(ty, by)) / max(1.0, abs(by - ty)) * 0.25, 0.8, 1.08)
    dev *= grad[..., None]
    out = img.astype(np.float32) * (1 - da[..., None]) + dev * da[..., None]
    # 耳廓蓋回上面
    em = np.zeros((H, Wimg), np.uint8)
    cv2.fillPoly(em, [np.array(ear_poly, np.int32)], 255)
    em = cv2.GaussianBlur(em.astype(np.float32) / 255, (3, 3), 0)
    # 耳廓後緣在機身上投一點陰影
    sh = cv2.GaussianBlur(cv2.dilate((em > 0.5).astype(np.uint8) * 255, np.ones((5, 5), np.uint8)).astype(np.float32) / 255, (9, 9), 0)
    out *= (1 - 0.18 * np.clip(sh - em, 0, 1) * da)[..., None]
    out = out * (1 - em[..., None]) + img.astype(np.float32) * em[..., None]
    return np.clip(out, 0, 255).astype(np.uint8)


SHOTS = {
    # 許安 3/4 側臉參考圖（ch_an_34.png，888×1184）：右側看到的是她的左耳
    "an34": {"src": f"{R}/an/canon/ch_an_34.png", "top": (608, 293), "bottom": (618, 330), "opts": {"width_ratio": 0.5, "shade": 0.88},
             "ear": [(578, 314), (586, 307), (597, 304), (608, 306), (617, 312), (623, 322), (627, 335), (625, 350),
                     (621, 365), (615, 380), (607, 395), (598, 405), (570, 412), (556, 385), (562, 345), (570, 322)]},
}

if __name__ == "__main__":
    k = sys.argv[1]
    cfg = SHOTS[k]
    out = sys.argv[sys.argv.index("--out") + 1] if "--out" in sys.argv else f"/tmp/ha_{k}.png"
    img = cv2.imread(cfg["src"])
    cv2.imwrite(out, composite(img, cfg["top"], cfg["bottom"], cfg["ear"], **cfg.get("opts", {})))
    print(json.dumps({"out": out}))


def ite_cutout(path=f"{R}/products/ha_ite.png"):
    p = cv2.imread(path)
    d = 255 - p.min(axis=2)
    m = (d > 60).astype(np.uint8) * 255                 # 嚴一點：商品照底下的淺灰陰影不要
    m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, np.ones((7, 7), np.uint8))
    n, lab, st, _ = cv2.connectedComponentsWithStats(m)
    k = 1 + np.argmax(st[1:, 4])
    x, y, w, h = st[k][:4]
    a = (lab == k).astype(np.uint8) * 255
    a = cv2.erode(a, np.ones((9, 9), np.uint8))           # 邊緣往內收，去掉白邊
    return p[y:y + h, x:x + w].copy(), a[y:y + h, x:x + w].copy()


def composite_ite(img, center, width, angle=0.0, shade=0.85, beige=True, path=f"{R}/products/ha_ite.png", depth=0.12):
    """耳內式（11-17 john：許安戴膚色耳內式）：商品照去背（裁掉底部地面反光）→ 外殼顏色取耳朵周圍膚色再提亮
    → 保留商品照的明暗（面板、按鈕）→ 上亮下暗＋邊緣內陰影＋周圍接觸陰影（看起來嵌在耳窩裡，不是貼上去）。
    11-18：遠景耳朵只有 30～80 像素 → 縮小前先把白底換成機身顏色（不然邊緣一圈灰白）、小尺寸把輪廓修圓、
    紋路壓平、陰影跟著縮；膚色只取像皮膚的像素（不會被頭髮拉暗）。"""
    rgb, a = ite_cutout(path)
    hh = a.shape[0]
    rgb, a = rgb[:int(hh * 0.9)].copy(), a[:int(hh * 0.9)].copy()           # 底部 10%：商品照的地面反光
    rgb[a < 128] = np.median(rgb[a > 200].reshape(-1, 3), axis=0)           # 白底換機身色，縮小時邊緣才不會發白
    s_ = width / a.shape[1]
    rgb = cv2.resize(rgb, None, fx=s_, fy=s_, interpolation=cv2.INTER_AREA)
    a = cv2.resize(a, None, fx=s_, fy=s_, interpolation=cv2.INTER_AREA)
    small = min(1.0, width / 40.0)                                           # 1＝特寫；越小越要修圓、壓平
    if small < 1:
        af = cv2.GaussianBlur(a.astype(np.float32) / 255, (0, 0), max(0.6, width * 0.06))
        a = (np.clip((af - 0.5) * 2.4 + 0.5, 0, 1) * 255).astype(np.uint8)
    H, W = img.shape[:2]
    cx, cy = center
    if beige:
        yy_, xx_ = np.mgrid[0:H, 0:W]
        d = np.hypot(xx_ - cx, yy_ - cy)
        ring = (d > width * 0.7) & (d < width * (1.1 if small >= 1 else 2.2))
        px = img[ring].reshape(-1, 3)
        ycc = cv2.cvtColor(px.reshape(-1, 1, 3), cv2.COLOR_BGR2YCrCb).reshape(-1, 3).astype(np.float32)
        isskin = (ycc[:, 1] > 133) & (ycc[:, 1] < 180) & (ycc[:, 2] > 77) & (ycc[:, 2] < 135) & (ycc[:, 0] > 70)
        if isskin.sum() > 20:
            px = px[isskin]
        px = px.astype(np.float32)
        lum = px.mean(axis=1)
        skin = np.median(px[(lum >= np.percentile(lum, 50)) & (lum <= np.percentile(lum, 80))], axis=0)   # 一般亮度的膚色
        hsv = cv2.cvtColor(np.uint8([[skin]]), cv2.COLOR_BGR2HSV)[0, 0].astype(np.float32)
        hsv[1] = min(255, hsv[1] * 1.05); hsv[0] = hsv[0] + 2; hsv[2] = min(255, hsv[2] * 1.06)   # 耳內式外殼偏暖、略亮
        base = cv2.cvtColor(np.uint8([[hsv]]), cv2.COLOR_HSV2BGR)[0, 0].astype(np.float32)
        g = cv2.cvtColor(rgb, cv2.COLOR_BGR2GRAY).astype(np.float32)
        g = g / max(1.0, float(np.median(g[a > 128]))) if (a > 128).any() else np.ones_like(g)
        g = 1 + (g - 1) * small                                              # 小尺寸紋路壓平（不然像一塊塊）
        rgb = np.clip(base[None, None, :] * (0.75 + 0.25 * g[..., None]), 0, 255).astype(np.uint8)
    big = np.zeros((H, W, 3), np.uint8); ba = np.zeros((H, W), np.uint8)
    h0, w0 = a.shape
    x0, y0 = int(cx - w0 / 2), int(cy - h0 / 2)
    big[y0:y0 + h0, x0:x0 + w0] = rgb; ba[y0:y0 + h0, x0:x0 + w0] = a
    M = cv2.getRotationMatrix2D((float(cx), float(cy)), angle, 1.0)
    big = cv2.warpAffine(big, M, (W, H)); ba = cv2.warpAffine(ba, M, (W, H)).astype(np.float32) / 255
    ba = cv2.GaussianBlur(ba, (3, 3), 0)
    yy = np.arange(H, dtype=np.float32)[:, None]
    grad = np.clip(1.06 - (yy - (cy - h0 / 2)) / max(1.0, h0) * 0.22, 0.8, 1.06)   # 上亮下暗
    dev = big.astype(np.float32) * shade * grad[..., None]
    k = max(3, int(width * 0.18)) | 1
    inner = np.clip(ba - cv2.GaussianBlur(cv2.erode((ba > 0.5).astype(np.float32), np.ones((k, k), np.uint8)), (k, k), 0), 0, 1)
    dev *= (1 - depth * small * inner)[..., None]                             # 邊緣內陰影：嵌進耳窩
    out = img.astype(np.float32)
    kd = max(2, int(round(width * 0.15))); kb = max(3, int(width * 0.3)) | 1
    sh = cv2.GaussianBlur(cv2.dilate((ba > 0.3).astype(np.uint8) * 255, np.ones((kd, kd), np.uint8)).astype(np.float32) / 255, (kb, kb), 0)
    out *= (1 - (0.08 + 0.10 * small) * np.clip(sh - ba, 0, 1))[..., None]    # 周圍接觸陰影
    out = out * (1 - ba[..., None]) + dev * ba[..., None]
    return np.clip(out, 0, 255).astype(np.uint8)


def composite_ite_small(img, center, width, height=None, angle=0.0, lift=1.04, sat=0.95):
    """11-18 遠景／中景用（耳朵 < 100 像素、耳內式只有 8～25 像素）：商品照縮到這麼小只剩鋸齒，
    改畫一顆平滑的膚色外殼填在耳窩：顏色取耳朵附近的皮膚（亮部）、上亮下暗、左上一點反光、邊緣略暗、外圈接觸陰影。
    特寫（耳內式 ≥ 30 像素）仍用 composite_ite()（商品照，11-17 john 看過說很好）。"""
    H, W = img.shape[:2]
    cx, cy = center
    h = height or width * 0.82
    S = 8                                                    # 放大 8 倍畫再縮回來＝邊緣抗鋸齒
    pad = int(max(width, h) * 2) + 4
    x0, y0 = int(cx) - pad, int(cy) - pad
    big = np.zeros((2 * pad * S, 2 * pad * S), np.uint8)
    cv2.ellipse(big, ((cx - x0) * S, (cy - y0) * S), (int(width * S / 2), int(h * S / 2)), angle, 0, 360, 255, -1, cv2.LINE_AA)
    a = cv2.resize(big, (2 * pad, 2 * pad), interpolation=cv2.INTER_AREA).astype(np.float32) / 255
    crop = img[y0:y0 + 2 * pad, x0:x0 + 2 * pad].astype(np.float32)
    # 膚色：中心外圈 0.8～2.2 倍寬、像皮膚、亮度 55～85 百分位
    yy, xx = np.mgrid[0:2 * pad, 0:2 * pad]
    d = np.hypot(xx - (cx - x0), yy - (cy - y0))
    ring = (d > width * 0.8) & (d < width * 2.2)
    px = crop[ring].reshape(-1, 3)
    ycc = cv2.cvtColor(px.reshape(-1, 1, 3).astype(np.uint8), cv2.COLOR_BGR2YCrCb).reshape(-1, 3).astype(np.float32)
    ok = (ycc[:, 1] > 133) & (ycc[:, 1] < 180) & (ycc[:, 2] > 77) & (ycc[:, 2] < 135) & (ycc[:, 0] > 70)
    if ok.sum() > 20:
        px = px[ok]
    lum = px.mean(axis=1)
    skin = np.median(px[(lum >= np.percentile(lum, 55)) & (lum <= np.percentile(lum, 85))], axis=0)
    hsv = cv2.cvtColor(np.uint8([[skin]]), cv2.COLOR_BGR2HSV)[0, 0].astype(np.float32)
    hsv[1] *= sat; hsv[2] = min(255, hsv[2] * lift)
    base = cv2.cvtColor(np.uint8([[hsv]]), cv2.COLOR_HSV2BGR)[0, 0].astype(np.float32)
    # 光影：上亮下暗＋左上反光＋邊緣暗
    ty = (yy - (cy - y0)) / max(1.0, h)                       # -0.5（上）～0.5（下）
    light = 1.03 - 0.22 * (ty + 0.5)
    hx, hy = (cx - x0) - width * 0.18, (cy - y0) - h * 0.2
    light += 0.10 * np.exp(-(((xx - hx) / (width * 0.18 + 0.5)) ** 2 + ((yy - hy) / (h * 0.15 + 0.5)) ** 2))
    inner = cv2.GaussianBlur((a > 0.5).astype(np.float32), (0, 0), max(0.7, width * 0.12))
    light *= 0.86 + 0.14 * np.clip(inner * 1.6, 0, 1)
    shell = base[None, None, :] * light[..., None]
    # 接觸陰影
    sh = cv2.GaussianBlur(cv2.dilate((a > 0.3).astype(np.uint8), np.ones((max(2, int(width * 0.18)),) * 2, np.uint8)).astype(np.float32),
                          (0, 0), max(0.8, width * 0.12))
    out = crop * (1 - 0.16 * np.clip(sh - a, 0, 1))[..., None]
    out = out * (1 - a[..., None]) + shell * a[..., None]
    res = img.copy()
    res[y0:y0 + 2 * pad, x0:x0 + 2 * pad] = np.clip(out, 0, 255).astype(np.uint8)
    return res
