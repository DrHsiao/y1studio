"""11-19 白天：審 11-18 下午＋夜班 60 張後更新（picks_1118.py 的下一版；PICK／REDO 照 john 11-18「建議重拍和建議使用的都依照建議」）。
11-18 早上審今晚重拍（11-17 20:44～11-18 04:59，85 件）→ 每鏡選一版存成定稿 + 許安看得到左耳的鏡頭合成耳內式。
john 11-18：「建議重拍和建議使用的都依照建議，差的不要再顯示了」「不堪用的整理一下」「前面做的耳內型很好，為什麼沒用上去」。
輸出：/mnt/hdd/studio/series/drama01/picks/mtNN/sNN.png（原尺寸）＋ 審片頁 boards/img/p_*.jpg、picks.json、redo.json。
用法：venv/bin/python picks_1118.py <boards 目錄>"""
import glob
import json
import os
import sys

import cv2

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ha_composite as hc  # noqa: E402

O = "/mnt/hdd/studio/output"
P = "/mnt/hdd/studio/series/drama01/picks"
T = os.path.dirname(os.path.abspath(__file__))

# 鏡頭 → (工作 id, 說明, 耳內式參數)；耳內式：("small", 中心, 寬, 角度) 或 ("photo", 中心, 寬, 角度)＝11-17 john 看過的商品照版
PICK = {
    # 11-19 審 11-18 下午＋夜班（e／f＝Qwen、k＝FLUX.3 klein、x／d＝只修一處）
    "mt01_s02": ('mt01_s02_f', '大馬路人行道、經過公車站牌、往前指向門市（11-18 john：不是小巷子）', None),
    "mt01_s04": ('mt01_s04_f', '側臉、眼睛彎起來笑，背後直接是紅牆 LOGO、前面沒有第二座櫃檯', None),
    "mt02_s02": ('mt02_s02_d1', '背影、櫃檯後沒人；左邊電腦桌已換成小圓桌＋蛋椅（照平面圖）', None),
    "mt02_s05": ('mt02_s05_e', '照實景照②：店長在櫃檯後的背影往玻璃門看，紅白色的店', None),
    "mt02_s07": ('mt02_s07_k', '兩人並排坐黑沙發，店長在右、以凡在左（照劇本）；背後櫃檯＋紅牆', None),
    "mt02_s08": ('mt02_s08_f', '店長側面說話；e、k 畫面裡出現兩個以凡', None),
    "mt02_s10": ('mt02_s10_f', '以凡背影走出玻璃門，店長還坐在沙發（照實景照）', None),
    "mt03_s01": ('mt03_s01_x1', '紙袋改成素面牛皮紙袋，其他不動', None),
    "mt03_s03": ('mt03_s03_e', '只有店長在櫃檯後，檯面一個白盒子；k 變成貨架', None),
    "mt03_s05": ('mt03_s05_k', '兩人各拿一個白紙袋、蛋餅藏在袋子裡（e、f 又把食物畫出來）＋膚色耳內式', ('small', (946, 250), 13, -25)),
    "mt03_s07": ('mt03_s07_e', '許安比讚、店長誇張放慢動作＋膚色耳內式', ('small', (1109, 311), 11, -20)),
    "mt04_s01": ('mt04_s01_e', '夜裡只有店長在櫃檯後擦檯面；f 多一個白袍、k 變白天', None),
    "mt04_s02": ('mt04_s02_x1', '只有手、抹布、收據、涼掉的茶（熱氣已拿掉）', None),
    "mt04_s03": ('mt04_s03_f', '夜裡坐高椅在櫃檯翻單子；紅牆上的假 logo 抹掉（e 多一個告示牌、k 變白天）', {"fill": [(395, 160, 535, 290)]}),
    "mt04_s07": ('mt04_s07_f', '特寫拉開失物抽屜：鑰匙、髮夾、舊收據、橡皮筋；領口小標誌抹掉、收據假字輕糊', {"erase": [(788, 343, 817, 390)], "soften": [(405, 598, 632, 708, 2.5)]}),
    "mt04_s09": ('mt04_s09_k', '照片背面朝上（空白泛黃）放在櫃檯、手指在旁邊；e 出現兩個店長、f 照片正面朝上', None),
    # 11-19 下午修圖（requeue_1119.py 的 y1／y2）
    "mt03_s02": ("mt03_s02_y2", "白袍標誌、植物後面的人都拿掉（y1 內搭變白色，跟下一鏡不連戲）；牆上深色怪東西抹掉，托盤平放兩顆膚色耳內式",
                 {"fill": [(638, 140, 714, 228, 0.8)], "ite": [("tray", (612, 455), 20, -25), ("tray", (638, 453), 20, 20)]}),
    "mt03_s04": ("mt03_s04_y2", "白袍完全素面（y1 又長出綠色名牌）", None),
    "mt04_s04": ('mt04_s04_k', '秀英坐黑沙發、臉朝玻璃門；e、f 店變成木頭櫃檯米色地磚', None),
    "mt04_s06": ('mt04_s06_e', '折好的牛皮紙袋、有點粗的手，食物藏在袋裡', None),
    "mt04_s10": ('mt04_s10_k', '提兩袋垃圾走出門、臉看得到，招牌字正確（f 銀行招牌亂碼）', None),
    "mt04_s11": ('mt04_s11_k', '鐵捲門全拉下、背影走向遠處垃圾車', None),
    "mt01_s01": ("mt01_s01_b", "清晨光線較暖", None),
    "mt01_s03": ("mt01_s03_a", "兩個人、店長在櫃檯後、招牌在", None),
    "mt01_s05": ("mt01_s05_a", "改提示詞後重拍：只有兩個人，店長在櫃檯後", None),
    "mt01_s06": ("mt01_s06_b", "秀英偏背影，較貼劇本", None),
    "mt01_s07": ("mt01_s07_b", "針線盒、銅頂針、老照片都在", None),
    "mt01_s08": ("mt01_s08_c", "早上重拍：拿上一鏡的老照片當參考，照片接得上；d 版秀英毛衣花紋怪", None),
    "mt01_s09": ("mt01_s09_a", "由臉移到頂針再到水杯，方向順", None),
    "mt01_s10": ("mt01_s10_a", "秀英背對、手搭門把，店長在櫃檯後", None),
    "mt01_s11": ("ab_klein3_mt01_s11", "唯一背景沒有別人的一版（Qwen 完整模式那版背景一排人，john 11-18 指出）", None),
    "mt01_s12": ("mt01_s12_b", "", None),
    "mt02_s01": ("mt02_s01_a", "以凡從右緣入鏡", None),
    "mt02_s03": ("mt02_s03_c", "早上重拍：以凡坐長椅、店長在櫃檯後，桌面乾淨沒有機器", None),
    "mt02_s04": ("mt02_s04_c", "早上重拍後裁切：兩版都還看得到嘴，裁到只剩側後腦、右耳和臉頰邊（照劇本）", ("crop", (0, 150), 730)),
    "mt02_s06": ("mt02_s06_a", "b 版背後多一個白袍；a 版白隔板邊有人探頭 → 修掉", {"shift": [(806, 177, 836, 224, 8, 209)]}),
    "mt02_s09": ("mt02_s09_a", "", None),
    "mt03_s06": ("mt03_s06_b", "＋膚色耳內式", ("small", (955, 237), 19, -20)),
    "mt03_s08": ("mt03_s08_a", "＋膚色耳內式（b 版櫃檯後多一個白袍）", ("small", (1095, 321), 8, -20)),
    "mt03_s09": ("mt03_s09_a", "＋膚色耳內式（11-17 你看過的那張）", ("photo", (846, 220), 30, -15)),
    "mt03_s10": ("mt03_s10_b", "走進巷子", None),
    "mt04_s05": ("mt04_s05_b", "a 版背景多一群人", None),
    "mt04_s08": ("mt04_s08_a", "舉到燈下", None),
}
# 今晚兩版都不能用 → 改提示詞重拍（requeue_1118.py，c／d 兩版）
REDO = {  # 11-19 下午：mt03 s02、s04 修好了，沒有待重拍的鏡頭
}


def src(job):
    c = sorted(glob.glob(f"{O}/20261117/{job}/f_*.png")) + sorted(glob.glob(f"{O}/20261118/{job}/f_*.png")) \
        + sorted(glob.glob(f"{O}/20261119/{job}/f_*.png"))
    return c[-1]


def touch(im, erase=(), soften=(), clone=(), ite_fill=()):
    """跟官網 finish_web.py 同一套：erase＝cv2 inpaint 用周圍顏色補（小標誌）；soften＝羽化高斯糊（假字，第 5 個值＝糊的程度）；
    clone＝(目標框, 來源左上角)：從同一面素牆複製一塊蓋掉大塊假 logo，顏色對齊目標框外圈、羽化接縫（inpaint 大塊會留三角形痕跡）。"""
    import numpy as np
    for (x0, y0, x1, y1), (sx, sy) in clone:
        w, h = x1 - x0, y1 - y0
        patch = im[sy:sy + h, sx:sx + w].astype(np.float32)
        ring = np.zeros(im.shape[:2], bool)
        ring[max(0, y0 - 12):y1 + 12, max(0, x0 - 12):x1 + 12] = True
        ring[y0:y1, x0:x1] = False
        src_ring = np.zeros(im.shape[:2], bool)
        src_ring[max(0, sy - 12):sy + h + 12, max(0, sx - 12):sx + w + 12] = True
        src_ring[sy:sy + h, sx:sx + w] = False
        patch *= im[ring].mean(0) / np.maximum(im[src_ring].mean(0), 1)
        m = np.zeros((h, w), np.float32)
        m[8:-8, 8:-8] = 1
        m = cv2.GaussianBlur(m, (0, 0), 5)[..., None]
        reg = im[y0:y1, x0:x1].astype(np.float32)
        im = im.copy()
        im[y0:y1, x0:x1] = (reg * (1 - m) + patch * m).clip(0, 255).round().astype(np.uint8)
    for x0, y0, x1, y1, *g in ite_fill:          # 第 5 個值＝顆粒（背景糊的牆給小一點）
        im = fill_wall(im, x0, y0, x1, y1, grain=g[0] if g else None)
    for x0, y0, x1, y1 in erase:
        m = np.zeros(im.shape[:2], np.uint8)
        m[y0:y1, x0:x1] = 255
        im = cv2.inpaint(im, m, 3, cv2.INPAINT_TELEA)
    for x0, y0, x1, y1, *sig in soften:
        sg = sig[0] if sig else 6
        m = np.zeros(im.shape[:2], np.float32)
        m[y0:y1, x0:x1] = 1
        m = cv2.GaussianBlur(m, (0, 0), sg)[..., None]
        im = (im * (1 - m) + cv2.GaussianBlur(im, (0, 0), sg) * m).round().astype(np.uint8)
    return im


def fill_wall(im, x0, y0, x1, y1, pad=24, grain=None):
    """素面牆上的大塊假 logo：用框外一圈的牆色擬合二次曲面（跟得上燈光漸層）填滿，加一點跟牆一樣的顆粒，邊緣羽化。"""
    import numpy as np
    H, W = im.shape[:2]
    X0, Y0, X1, Y1 = max(0, x0 - pad), max(0, y0 - pad), min(W, x1 + pad), min(H, y1 + pad)
    yy, xx = np.mgrid[Y0:Y1, X0:X1]
    ring = ~((xx >= x0) & (xx < x1) & (yy >= y0) & (yy < y1))
    u, v = (xx - X0) / (X1 - X0), (yy - Y0) / (Y1 - Y0)
    A = np.stack([np.ones_like(u), u, v, u * u, u * v, v * v], -1)
    reg = im[Y0:Y1, X0:X1].astype(np.float32)
    coef, *_ = np.linalg.lstsq(A[ring], reg[ring], rcond=None)
    fit = A @ coef
    rng = np.random.default_rng(0)
    sd = (reg[ring] - fit[ring]).std(0).clip(0, 4) if grain is None else grain
    noise = rng.normal(0, sd, fit.shape)
    m = np.zeros(reg.shape[:2], np.float32)
    m[y0 - Y0:y1 - Y0, x0 - X0:x1 - X0] = 1
    m = cv2.GaussianBlur(m, (0, 0), 4)[..., None]
    out = im.copy()
    out[Y0:Y1, X0:X1] = (reg * (1 - m) + (fit + noise) * m).clip(0, 255).round().astype(np.uint8)
    return out


def tray_ite(img, center, width, angle=0.0, color=(142, 178, 214), blur=0.6):
    """11-19 托盤上平放的耳內式：商品照去背 → 保留明暗、換成膚色外殼 → 旋轉 → 托盤上的落影（右下）。
    （composite_ite 是給耳窩用的：顏色取周圍膚色＋邊緣內陰影，貼在托盤上會變成褐色塊、黑邊。）"""
    import numpy as np
    rgb, a = hc.ite_cutout()
    rgb, a = rgb[:int(a.shape[0] * 0.9)], a[:int(a.shape[0] * 0.9)]
    a = cv2.erode(a, np.ones((15, 15), np.uint8))                 # 再往內收：商品照邊緣混到白底會變一圈灰白
    g = cv2.cvtColor(rgb, cv2.COLOR_BGR2GRAY).astype(np.float32)
    rel = np.clip(g / max(np.median(g[a > 200]), 1), 0.75, 1.12)
    rel = 1 + (rel - 1) * 0.8
    col = np.clip(np.array(color, np.float32)[None, None] * rel[..., None], 0, 255)
    s = width / a.shape[1]
    col = cv2.resize(col, None, fx=s, fy=s, interpolation=cv2.INTER_AREA)
    al = cv2.resize(a, None, fx=s, fy=s, interpolation=cv2.INTER_AREA).astype(np.float32) / 255
    h, w = al.shape
    pad = max(h, w)
    C = np.zeros((h + 2 * pad, w + 2 * pad, 3), np.float32)
    A = np.zeros(C.shape[:2], np.float32)
    C[pad:pad + h, pad:pad + w] = col
    A[pad:pad + h, pad:pad + w] = al
    M = cv2.getRotationMatrix2D(((w + 2 * pad) / 2, (h + 2 * pad) / 2), angle, 1)
    C = cv2.warpAffine(C, M, A.shape[::-1], flags=cv2.INTER_LINEAR)
    A = cv2.warpAffine(A, M, A.shape[::-1], flags=cv2.INTER_LINEAR)
    if blur:
        C, A = cv2.GaussianBlur(C, (0, 0), blur), cv2.GaussianBlur(A, (0, 0), blur)
    sh = cv2.GaussianBlur(np.roll(np.roll(A, 2, 0), 1, 1), (0, 0), 2.0) * 0.4
    H2, W2 = A.shape
    x0, y0 = int(center[0] - W2 / 2), int(center[1] - H2 / 2)
    reg = img[y0:y0 + H2, x0:x0 + W2].astype(np.float32) * (1 - sh[..., None])
    reg = reg * (1 - A[..., None]) + C * A[..., None]
    out = img.copy()
    out[y0:y0 + H2, x0:x0 + W2] = reg.clip(0, 255).round().astype(np.uint8)
    return out


def shift_patch(im, x0, y0, x1, y1, band, keep_dark_below=None):
    """素牆上的小東西（11-19 mt02 s06 白色隔板邊探頭的人）：每一直行用框上方 band 列的平均色往下補滿（紅牆／白隔板的
    直線交界照樣對齊），加一點顆粒；keep_dark_below：這條線以下的深色像素（前景人物的頭髮）保留不蓋。邊緣羽化。"""
    import numpy as np
    out = im.copy()
    reg = im[y0:y1, x0:x1].astype(np.float32)
    col = im[y0 - band:y0, x0:x1].astype(np.float32).mean(0)            # 每一直行上方的牆色
    fill = np.repeat(col[None], y1 - y0, 0) + np.random.default_rng(0).normal(0, 1.0, reg.shape)
    m = np.zeros(reg.shape[:2], np.float32)
    m[:, 1:-1] = 1
    m[-2:] = 0
    m = cv2.GaussianBlur(m, (0, 0), 1.0)
    if keep_dark_below is not None:
        yy = np.arange(y0, y1)[:, None]
        dark = (reg.max(2) < 70) & (yy >= keep_dark_below)
        m[cv2.dilate(dark.astype(np.uint8), np.ones((3, 3), np.uint8)) > 0] = 0
        m = cv2.GaussianBlur(m, (0, 0), 0.8)
    out[y0:y1, x0:x1] = (reg * (1 - m[..., None]) + fill * m[..., None]).clip(0, 255).round().astype(np.uint8)
    return out


def legacy_ite():
    """11-17 john 看過的 s09 用的是 11-18 改版前的 composite_ite（商品照版）。"""
    from importlib.machinery import SourceFileLoader
    return SourceFileLoader("hc_old", f"{T}/ha_composite.py.bak-1118").load_module()


def main(boards):
    old = legacy_ite()
    meta = {}
    for key, (job, why, ite) in PICK.items():
        ep, sid = key.split("_")
        im = cv2.imread(src(job))
        if isinstance(ite, tuple) and ite[0] == "crop":   # 裁切後放大回原尺寸（劇本要嘴在畫面外，兩版都看得到嘴）
            (x0, y0), w = ite[1], ite[2]
            h0, w0 = im.shape[:2]
            im = cv2.resize(im[y0:y0 + round(w * h0 / w0), x0:x0 + w], (w0, h0), interpolation=cv2.INTER_LANCZOS4)
            im = cv2.addWeighted(im, 1.4, cv2.GaussianBlur(im, (0, 0), 1.2), -0.4, 0)
        elif isinstance(ite, dict):   # 11-19：抹掉（用周圍顏色補）／糊掉（羽化）小區塊，再合成耳內式（可多顆，托盤用商品照版）
            im = touch(im, ite.get("erase", ()), ite.get("soften", ()), ite.get("clone", ()), ite.get("fill", ()))
            for x0, y0, x1, y1, dy, kd in ite.get("shift", ()):
                im = shift_patch(im, x0, y0, x1, y1, dy, kd)
            for mode, c, w, a in ite.get("ite", ()):
                im = (hc.composite_ite_small(im, c, w, angle=a) if mode == "small" else tray_ite(im, c, w, a) if mode == "tray"
                      else hc.composite_ite(im, c, w, angle=a))
        elif ite:
            mode, c, w, a = ite
            im = hc.composite_ite_small(im, c, w, angle=a) if mode == "small" else old.composite_ite(im, c, w, a)
        os.makedirs(f"{P}/{ep}", exist_ok=True)
        cv2.imwrite(f"{P}/{ep}/{sid}.png", im)
        th = cv2.resize(im, (960, int(960 * im.shape[0] / im.shape[1])), interpolation=cv2.INTER_AREA)
        cv2.imwrite(f"{boards}/img/p1118_{key}.jpg", th, [cv2.IMWRITE_JPEG_QUALITY, 84])
        meta[key] = {"label": f"選用 {job.split('_')[-1] if job.startswith('mt') else ('FLUX.3 klein' if 'klein3' in job else 'Qwen 完整模式')}" + (f"：{why}" if why else ""),
                     "web": f"img/p1118_{key}.jpg", "w": th.shape[1], "h": th.shape[0], "src": src(job), "ite": bool(ite) and (bool(ite.get("ite")) if isinstance(ite, dict) else ite[0] != "crop")}
    json.dump(meta, open(f"{boards}/picks.json", "w"), ensure_ascii=False, indent=1)
    json.dump({k: {"why": a, "fix": b} for k, (a, b) in REDO.items()}, open(f"{boards}/redo.json", "w"), ensure_ascii=False, indent=1)
    print(f"定稿 {len(meta)} 鏡（含耳內式 {sum(v['ite'] for v in meta.values())} 鏡）、重拍 {len(REDO)} 鏡")


if __name__ == "__main__":
    main(sys.argv[1])
