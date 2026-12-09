"""11-22 12:4x 耳內式第二版：queue_ite_1122.py 的 FLUX.2「加耳內式」8 張全部畫成大顆糖豆耳機（太大、像 AirPods、x07 還有假字，
x13b 沒加上去）→ 不用。改用連續劇許安那套程式合成（ha_composite，11-17 john 看過說很好）：
乾淨耳朵 bte2/clean_*.png → 量好耳窩（cavum conchae）位置 → 小尺寸（< 30 像素）用 composite_ite_small 畫平滑膚色外殼、
≥ 30 像素用 composite_ite 商品照 → 存 bte2/{鏡頭}_ite.png（覆蓋 ite_patch_1122.py 的 FLUX 版）。
CLEAN_PATCH：clean 底圖的貼回橢圓要加大的鏡頭（p03 耳朵上緣有舊機身的羽化殘影）。
FRONT：要蓋回前景的多邊形（x07 店長手指碰在耳朵上）。
用法：/home/john/studio/venv/bin/python ite_comp_1122.py [鏡頭 …]"""
import glob
import sys

import cv2
import numpy as np

argv = sys.argv[1:]
sys.argv = ["x"]
import bte_composite_1121 as bc  # noqa: E402
import ha_composite as hc  # noqa: E402

import finish_web as fw  # noqa: E402

B2 = "/mnt/hdd/studio/web/bte2"
SCALE = 2          # 12:5x 平面橢圓像貼紙 → 先 Lanczos 放大 2 倍（跟官網 1600→3200 同一套）再貼商品照耳內式，面板、按鈕才看得出來
SIZE = 2.4         # 商品照寬＝耳窩寬 w × SIZE（1 倍座標；含上面那片固定翼）
FLIP = {"x13b", "fp03"}    # 臉朝右的鏡頭：商品照左右翻
FLIP_PNG = f"{B2}/ha_ite_flip.png"
CIC_PNG = hc.R + "/products/ha_cic.png"
CIC = 0.80         # v3：殼寬＝耳窩寬 w × CIC
# 鏡頭 → (中心, 寬, 高, 角度)；角度＝cv2.ellipse 的角度（正＝順時針，長軸上端往右偏）
ITE = {
    "p01": ((971, 302), 13, 17, 25),
    "p02": ((1246, 352), 21, 27, 5),
    "p03": ((973, 249), 13, 19, 10),
    "x14": ((1321, 271), 20, 23, 15),
    "x17": ((1324, 231), 20, 27, 5),
    "i04b": ((1228, 288), 12, 15, 15),
    "x13b": ((637, 315), 14, 19, -15),
    "x07": ((1093, 492), 14, 18, 5),
    "x08": ((1349, 353), 20, 26, 10),   # 13:3x 重拍 web6_x08_bare_a（底圖 bte2/clean_x08.png）
    # 14:0x H3 從頭構圖的活動對照組（h3v4f_*，2752 原圖座標，用 --h3n）
    "fp02": ((1793, 474), 30, 36, 5),
    "fp03": ((1378, 445), 30, 36, -10),
}
# 新底圖的耳廓輪廓（bte_composite_1121.SHOTS 沒有或座標不同的鏡頭）
EARS = {"fp02": [(1770, 380), (1790, 365), (1815, 365), (1835, 385), (1845, 420), (1840, 470), (1825, 520), (1805, 560), (1785, 570),
                 (1770, 540), (1765, 480), (1765, 420)],
        "fp03": [(1330, 360), (1350, 342), (1375, 345), (1392, 365), (1400, 400), (1398, 440), (1395, 480), (1390, 510), (1370, 522),
                 (1345, 505), (1335, 470), (1328, 420)],
        "x08": [(1340, 305), (1360, 298), (1378, 305), (1386, 320), (1385, 345), (1378, 370), (1366, 395), (1350, 405), (1338, 395),
                (1332, 370), (1332, 340)]}
CLEAN_PATCH = {"p03": [(978, 238, 52, 72), (1012, 256, 12, 12)]}
# 13:0x 放大檢查：舊耳背機的細管還留在耳朵上緣／髮邊（第一段沒修乾淨、原本被貼上的機身蓋住）→ 畫線 inpaint
LINES = {"p01": [[(982, 244), (986, 242), (990, 241), (995, 241), (999, 243), (1002, 247), (1003, 251)]],
         "x14": [[(1369, 290), (1374, 292), (1378, 291), (1380, 290), (1382, 287)]],
         "i04b": [[(1220, 257), (1221, 255), (1225, 252), (1229, 250), (1233, 249), (1237, 250)]],
         "x08": [[(1363, 296), (1372, 292), (1380, 294), (1385, 300), (1388, 308), (1387, 313), (1383, 317)],   # FLUX 偷畫的掛鉤
                 [(1346, 342), (1350, 348), (1356, 354), (1358, 358)]]}                                         # 進耳道的細線
BLUR = {"p01": 1.4, "x13b": 1.8, "p03": 1.0}   # 外殼柔化（2 倍座標的 sigma）跟耳朵景深一致；其他 0.7
FRONT = {"x07": [[(1097, 500), (1110, 495), (1120, 492), (1130, 490), (1145, 488), (1165, 488), (1165, 570), (1097, 570)]]}


def clean(k):
    if k not in CLEAN_PATCH:
        img = cv2.imread(f"{B2}/clean_{k}.png")
    else:
        c = bc.SHOTS[k]
        img = bc.patch_back(cv2.imread(bc.job_png(c["base"])), cv2.imread(bc.job_png(c["src"])), CLEAN_PATCH[k])
    if k in LINES:
        m = np.zeros(img.shape[:2], np.uint8)
        cv2.polylines(m, [np.array(p, np.int32) for p in LINES[k]], False, 255, 3)
        img = cv2.inpaint(img, m, 3, cv2.INPAINT_TELEA)
    return img


def ite_v3(img, k, S):
    """12:5x 第三版：商品照 ha_cic.png（耳道式，只有橢圓外殼＋面板）當外形和面板細節，自己上色打光——
    顏色只取「耳朵多邊形 ∩ 耳窩外圈」的皮膚（p03 不會取到牆）、外殼比耳朵亮一點、飽和低一點（塑膠）；
    上亮下暗＋左上一點高光＋邊緣內陰影＋外圈接觸陰影。大小＝耳窩寬 w × CIC。"""
    (cx, cy), w, h, ang = ITE[k]
    cx, cy = cx * S, cy * S
    rgb, a = hc.ite_cutout(CIC_PNG)
    hh = a.shape[0]
    rgb, a = rgb[:int(hh * 0.93)], a[:int(hh * 0.93)]
    if k in FLIP:
        rgb, a = rgb[:, ::-1], a[:, ::-1]
    tw = w * CIC * S
    th = tw * a.shape[0] / a.shape[1]
    SS = 4                                                   # 超取樣，邊緣抗鋸齒
    pad = int(max(tw, th)) + 8
    big_a = cv2.resize(a, (int(tw * SS), int(th * SS)), interpolation=cv2.INTER_AREA)
    big_g = cv2.resize(cv2.cvtColor(rgb, cv2.COLOR_BGR2GRAY), (int(tw * SS), int(th * SS)), interpolation=cv2.INTER_AREA)
    canvas_a = np.zeros((2 * pad * SS, 2 * pad * SS), np.uint8); canvas_g = np.zeros_like(canvas_a)
    y0 = pad * SS - big_a.shape[0] // 2; x0 = pad * SS - big_a.shape[1] // 2
    canvas_a[y0:y0 + big_a.shape[0], x0:x0 + big_a.shape[1]] = big_a
    canvas_g[y0:y0 + big_a.shape[0], x0:x0 + big_a.shape[1]] = big_g
    M = cv2.getRotationMatrix2D((pad * SS, pad * SS), -ang, 1.0)
    canvas_a = cv2.warpAffine(canvas_a, M, canvas_a.shape[::-1]); canvas_g = cv2.warpAffine(canvas_g, M, canvas_g.shape[::-1])
    A = cv2.resize(canvas_a, (2 * pad, 2 * pad), interpolation=cv2.INTER_AREA).astype(np.float32) / 255
    G = cv2.resize(canvas_g, (2 * pad, 2 * pad), interpolation=cv2.INTER_AREA).astype(np.float32)
    X0, Y0 = int(cx) - pad, int(cy) - pad
    crop = img[Y0:Y0 + 2 * pad, X0:X0 + 2 * pad].astype(np.float32)
    # 膚色：耳朵多邊形內、離中心 0.6～1.6 個殼寬
    ear = np.zeros(img.shape[:2], np.uint8)
    cv2.fillPoly(ear, [(np.array(EARS.get(k) or bc.SHOTS[k]["ear"]) * S).astype(np.int32)], 255)
    yy, xx = np.mgrid[0:img.shape[0], 0:img.shape[1]]
    d = np.hypot(xx - cx, yy - cy)
    sel = (ear > 0) & (d > tw * 0.6) & (d < tw * 1.6)
    px = img[sel].astype(np.float32)
    lum = px.mean(1)
    skin = np.median(px[(lum >= np.percentile(lum, 45)) & (lum <= np.percentile(lum, 85))], axis=0)
    hsv = cv2.cvtColor(np.uint8([[skin]]), cv2.COLOR_BGR2HSV)[0, 0].astype(np.float32)
    hsv[1] *= 0.80; hsv[2] = min(255, hsv[2] * 1.10)
    base = cv2.cvtColor(np.uint8([[hsv]]), cv2.COLOR_HSV2BGR)[0, 0].astype(np.float32)
    # 明暗：商品照面板細節（壓到 ±12%）＋上亮下暗＋左上高光＋邊緣內陰影
    m = A > 0.5
    gn = G / max(1.0, float(np.median(G[m]))) if m.any() else np.ones_like(G)
    det = 1 + np.clip(gn - 1, -0.5, 0.5) * 0.25
    ly, lx = np.mgrid[0:2 * pad, 0:2 * pad].astype(np.float32)
    ty = (ly - pad) / max(1.0, th)
    light = 1.04 - 0.20 * (ty + 0.5)
    hx, hy = pad - tw * 0.18, pad - th * 0.22
    spec = np.exp(-(((lx - hx) / (tw * 0.16 + 0.5)) ** 2 + ((ly - hy) / (th * 0.10 + 0.5)) ** 2))
    inner = cv2.GaussianBlur((A > 0.5).astype(np.float32), (0, 0), max(0.8, tw * 0.10))
    light *= 0.82 + 0.18 * np.clip(inner * 1.5, 0, 1)
    shell = base[None, None, :] * (light * det)[..., None]
    shell = shell * (1 - 0.35 * spec[..., None]) + 255 * 0.35 * spec[..., None]
    sg = BLUR.get(k, 0.7)
    shell = cv2.GaussianBlur(shell, (0, 0), sg); A = cv2.GaussianBlur(A, (0, 0), sg * 0.8)
    sh = cv2.GaussianBlur(cv2.dilate((A > 0.3).astype(np.uint8), np.ones((max(2, int(tw * 0.14)),) * 2, np.uint8)).astype(np.float32),
                          (0, 0), max(1.0, tw * 0.10))
    out = crop * (1 - 0.30 * np.clip(sh - A, 0, 1))[..., None]
    out = out * (1 - A[..., None]) + shell * A[..., None]
    res = img.copy()
    res[Y0:Y0 + 2 * pad, X0:X0 + 2 * pad] = np.clip(out, 0, 255).astype(np.uint8)
    return res


def make(k, mode="v3"):
    img = clean(k)
    (cx, cy), w, h, ang = ITE[k]
    if mode == "small":
        S = 1
        out = hc.composite_ite_small(img, (cx, cy), w, height=h, angle=ang)
    elif mode == "v3":
        S = SCALE
        img = fw.upscale(img, "lanczos")
        out = ite_v3(img, k, S)
    else:
        S = SCALE
        img = fw.upscale(img, "lanczos")
        path = hc.R + "/products/ha_ite.png"
        if k in FLIP:
            if not __import__("os").path.exists(FLIP_PNG):
                cv2.imwrite(FLIP_PNG, cv2.flip(cv2.imread(path), 1))
            path = FLIP_PNG
        out = hc.composite_ite(img, (cx * S, cy * S), int(round(w * SIZE * S)), angle=-ang, path=path)
    if k in FRONT:
        m = np.zeros(img.shape[:2], np.uint8)
        cv2.fillPoly(m, [(np.array(p) * S).astype(np.int32) for p in FRONT[k]], 255)
        fm = cv2.GaussianBlur(m, (3, 3), 0).astype(np.float32)[..., None] / 255
        out = (out * (1 - fm) + img * fm).astype(np.uint8)
    cv2.imwrite(f"{B2}/{k}_ite.png", out)
    return out


# H3 原尺寸座標：(折線, 粗細, dx, dy)＝線上每點改拿 (x+dx, y+dy) 的像素
CLONE_H3 = {"p01": [([(1684, 418), (1690, 414), (1697, 411), (1705, 410), (1713, 410), (1720, 412), (1725, 417), (1727, 423)], 7, 0, -11)]}
# （耳後往下那段像一縷灰髮，往右拿會拿到白背景 → 不處理）


def make_h3(k, jid, out=None, native=False):
    """13:5x H3 活動對照組（queue_h3_v4_1122.py --promo，構圖照 FLUX 乾淨底圖）：H3 原尺寸 2752 直接合成，
    耳窩、耳廓、細管座標＝FLUX 1600 座標 × 2752/1600（實測三張都對得上）。存 bte2/{k}_h3ite.png。"""
    img = cv2.imread(sorted(glob.glob(f"/mnt/hdd/studio/output/2026112?/{jid}/f_00001_.png"))[-1])
    S = 1 if native else img.shape[1] / 1600
    for pts, th, dx, dy in CLONE_H3.get(k, []):            # H3 照著乾淨底圖把舊細管也畫回來了（p01）：inpaint 會糊成灰帶 → 拿旁邊頭髮紋理蓋
        m = np.zeros(img.shape[:2], np.uint8)
        cv2.polylines(m, [np.array(pts, np.int32)], False, 255, th)
        fm = cv2.GaussianBlur(m, (0, 0), 1.5).astype(np.float32)[..., None] / 255
        src = np.roll(np.roll(img, -dy, 0), -dx, 1)
        img = (img * (1 - fm) + src * fm).astype(np.uint8)
    res = ite_v3(img, k, S)
    cv2.imwrite(out or f"{B2}/{k}_h3ite.png", res)
    return res


if __name__ == "__main__":
    if argv and argv[0] in ("--h3", "--h3n"):
        for kj in argv[1:]:
            k, jid = kj.split("=")
            make_h3(k, jid, native=argv[0] == "--h3n")
            print("ok", f"{B2}/{k}_h3ite.png")
        sys.exit()
    for k in argv or ITE:
        make(k)
        print("ok", f"{B2}/{k}_ite.png", ITE[k])
