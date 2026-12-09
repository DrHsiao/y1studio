"""11-24 john：「活動的『門市櫃檯』那兩張，店長有點不像」。原因：往外延伸（原圖縮 55% 讓 H3 重畫）時店長臉只剩約 180px，被畫成別人。
→ 把延伸前原圖（h3hero2_*，臉是照第 3 版參考圖畫的）縮到同樣 55%，用 template matching 對位後貼回延伸版的店長頭部，
橢圓羽化遮罩＋每個顏色通道對齊亮度（只看臉周圍一圈）。不用 GPU。
用法：python3 paste_face_1124.py <延伸版工作 id> <原圖工作 id> <輸出 png> [cx cy]（cx, cy＝延伸版裡店長臉中心大約位置）"""
import glob, sys
import cv2
import numpy as np

S = 0.55
W, H = 2752, 1536


def L(k):
    return cv2.imread(sorted(glob.glob(f"/mnt/hdd/studio/output/2026112*/{k}/*.png"))[-1])


def main(ext_id, src_id, out, cx, cy):
    ext, src = L(ext_id), L(src_id)
    sm = cv2.resize(src, (round(W * S), round(H * S)), interpolation=cv2.INTER_AREA)
    x0, y0 = W - sm.shape[1], H - sm.shape[0]
    # 原圖縮小後店長臉的位置（換算延伸版座標）→ 在延伸版附近 ±60px 找最像的位置
    sx, sy = cx - x0, cy - y0
    half = 120
    tpl = sm[max(0, sy - half):sy + half, max(0, sx - half):sx + half]
    win = ext[cy - half - 60:cy + half + 60, cx - half - 60:cx + half + 60]
    r = cv2.matchTemplate(cv2.cvtColor(win, cv2.COLOR_BGR2GRAY), cv2.cvtColor(tpl, cv2.COLOR_BGR2GRAY), cv2.TM_CCOEFF_NORMED)
    _, score, _, (mx, my) = cv2.minMaxLoc(r)
    dx, dy = mx - 60, my - 60
    print(f"對位：位移 ({dx}, {dy})，相似度 {score:.2f}")
    # 把整張縮小原圖依位移放到延伸版座標系
    M = np.float32([[1, 0, x0 + dx], [0, 1, y0 + dy]])
    warped = cv2.warpAffine(sm, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
    # 橢圓遮罩（頭＋一點脖子），羽化
    mask = np.zeros((H, W), np.float32)
    cv2.ellipse(mask, (cx + 0, cy + 10), (78, 108), 0, 0, 360, 1.0, -1)
    mask = cv2.GaussianBlur(mask, (0, 0), 14)
    # 顏色對齊：臉周圍一圈（遮罩 0.05～0.5）兩邊的平均／標準差
    ring = (mask > 0.05) & (mask < 0.5)
    w2 = warped.astype(np.float32).copy()
    for c in range(3):
        a, b = w2[..., c][ring], ext[..., c][ring].astype(np.float32)
        w2[..., c] = (w2[..., c] - a.mean()) * (b.std() / max(a.std(), 1e-3)) * 0.5 + (w2[..., c] - a.mean()) * 0.5 + b.mean()
    outimg = ext.astype(np.float32) * (1 - mask[..., None]) + np.clip(w2, 0, 255) * mask[..., None]
    cv2.imwrite(out, outimg.astype(np.uint8))
    return score


if __name__ == "__main__":
    a = sys.argv
    main(a[1], a[2], a[3], int(a[4]), int(a[5]))
