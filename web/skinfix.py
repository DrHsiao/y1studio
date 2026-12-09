"""11-19 john：「首頁那張照片的臉上光澤怪怪的」→ 修膚（retouch）把臉磨成平面＋硬色階，RealESRGAN 再放大成塑膠／油亮。
皮膚區（臉＋同色的手）改用：只在皮膚裡糊開硬色階 → 柔和放大 → 加毛孔／膚色起伏顆粒 → 壓一點過亮的高光。五官、頭髮、背景照用 ESRGAN。"""
import cv2, numpy as np


def skin_mask(im):
    """膚色區（YCrCb）去掉五官：眼睛、眉毛、嘴、牙齒、鼻孔都是強邊緣或很暗／很飽和。"""
    ycc = cv2.cvtColor(im, cv2.COLOR_BGR2YCrCb)
    y, cr, cb = ycc[..., 0].astype(np.float32), ycc[..., 1].astype(np.float32), ycc[..., 2].astype(np.float32)
    m = ((cr > 135) & (cr < 175) & (cb > 85) & (cb < 128) & (y > 90)).astype(np.uint8)
    m = cv2.morphologyEx(m, cv2.MORPH_OPEN, np.ones((5, 5), np.uint8))
    n, lab, st, cen = cv2.connectedComponentsWithStats(m)
    keep = np.zeros_like(m)
    H = m.shape[0]
    top = [i for i in range(1, n) if cen[i][1] < 0.55 * H and st[i, 4] > 800]
    if not top:
        return np.zeros(m.shape, np.float32)
    face = max(top, key=lambda i: st[i, 4])                      # 臉（含脖子）
    fcr, fcb = cr[lab == face].mean(), cb[lab == face].mean()
    for i in range(1, n):                                         # 手：顏色跟臉一樣才算；米色牆、木頭、招牌不算
        if i == face or (st[i, 4] > 1500 and abs(cr[lab == i].mean() - fcr) < 6 and abs(cb[lab == i].mean() - fcb) < 6
                         and cen[i][1] > cen[face][1] and abs(cen[i][0] - cen[face][0]) < 0.3 * m.shape[1]):
            keep[lab == i] = 1
    g = cv2.cvtColor(im, cv2.COLOR_BGR2GRAY)
    feat = cv2.Canny(cv2.GaussianBlur(g, (0, 0), 1.0), 70, 150)   # 只擋五官的強邊；鼻樑那種硬色階要抹掉
    feat = cv2.dilate(feat, np.ones((5, 5), np.uint8))
    dark = (y < 110).astype(np.uint8)
    feat = np.maximum(feat > 0, cv2.dilate(dark, np.ones((7, 7), np.uint8)) > 0)
    m = keep.astype(np.float32) * (1 - feat.astype(np.float32))
    return cv2.GaussianBlur(m, (0, 0), 3)


def fix(src, up_esrgan):
    """src 1280 原圖、up_esrgan 2 倍放大圖 → 皮膚區改用柔和放大＋抹平硬色階＋加自然膚質顆粒。"""
    m = skin_mask(src)
    # 只在皮膚裡面糊（正規化卷積：五官、頭髮的顏色不會滲進來）→ 鼻樑、臉頰的硬色階變成柔和漸層
    hard = (m > 0.5).astype(np.float32)
    f = src.astype(np.float32)
    num = cv2.GaussianBlur(f * hard[..., None], (0, 0), 3.0)
    den = cv2.GaussianBlur(hard, (0, 0), 3.0)[..., None]
    sm = np.where(den > 0.05, num / np.maximum(den, 1e-3), f)
    base = src.astype(np.float32) * (1 - m[..., None]) + sm.astype(np.float32) * m[..., None]
    lz = cv2.resize(base, None, fx=2, fy=2, interpolation=cv2.INTER_CUBIC)
    M = cv2.resize(m, None, fx=2, fy=2, interpolation=cv2.INTER_LINEAR)[..., None]
    out = up_esrgan.astype(np.float32) * (1 - M) + lz * M
    H, W = out.shape[:2]
    rng = np.random.default_rng(7)
    fine = cv2.GaussianBlur(rng.normal(0, 1, (H, W)).astype(np.float32), (0, 0), 0.8)
    mid = cv2.GaussianBlur(rng.normal(0, 1, (H, W)).astype(np.float32), (0, 0), 2.2)
    tex = fine / fine.std() * 2.2 + mid / mid.std() * 1.4         # 毛孔＋膚色起伏（亮度）
    lum = out.mean(2, keepdims=True)
    tex = tex[..., None] * (0.6 + 0.4 * np.clip(lum / 200, 0, 1.2))
    out = out + tex * M
    # 高光太亮太平的地方（像上油）壓一點
    hl = np.clip((lum - 215) / 30, 0, 1) * M
    out = out - (lum - 215).clip(0) * 0.35 * hl
    return out.clip(0, 255).round().astype(np.uint8), m
