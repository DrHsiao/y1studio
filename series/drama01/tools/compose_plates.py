"""門外底圖拼接（11-17）：生成模型一次改好幾處會顧此失彼（day4_a 睿聲玻璃對但中天變助聽器店、跑馬燈跑回來；
night3_a 夜景對但中天沒關、睿聲沒拉一半），幾張底圖都從同一張街景改出來、位置對齊 → 直接逐格拼：
  白天 st3_front_day：day4_a（睿聲透明玻璃、元大開著）＋day_a 的中天櫥窗（眼鏡行、布條已去）＋day_a 招牌下那條（無跑馬燈）
  夜晚 st3_front_night：night3_a＋同一張的元大鐵捲門貼到中天櫥窗（拉下）、貼到睿聲玻璃上半（拉一半）
  兩張都去掉藍色地圖小圖示、柱子門牌（cv2 inpaint）。
座標是 1280×720 實測（tools 註解見 11-17 對話）。用法：/home/john/studio/venv/bin/python compose_plates.py"""
import glob

import cv2
import numpy as np

O = "/mnt/hdd/studio/output/20261117"
C = "/home/john/studio/series/drama01/assets/refs/store/canon"


def load(i):
    return cv2.imread(sorted(glob.glob(f"{O}/{i}/f_*.png"))[-1])


def paste(dst, src, x0, y0, x1, y1, feather=6):
    """src[y0:y1,x0:x1] 貼到 dst 同位置，邊緣羽化。"""
    h, w = y1 - y0, x1 - x0
    m = np.zeros((h, w), np.float32)
    m[feather:h - feather, feather:w - feather] = 1
    m = cv2.GaussianBlur(m, (0, 0), feather / 2)[..., None]
    dst[y0:y1, x0:x1] = (src[y0:y1, x0:x1] * m + dst[y0:y1, x0:x1] * (1 - m)).astype(np.uint8)


def put(dst, patch, x0, y0, x1, y1, feather=4):
    """把 patch 縮放貼到 dst 的框裡。"""
    p = cv2.resize(patch, (x1 - x0, y1 - y0), interpolation=cv2.INTER_AREA)
    tmp = dst.copy()
    tmp[y0:y1, x0:x1] = p
    paste(dst, tmp, x0, y0, x1, y1, feather)


def erase(img, boxes):
    m = np.zeros(img.shape[:2], np.uint8)
    for x0, y0, x1, y1 in boxes:
        m[y0:y1, x0:x1] = 255
    return cv2.inpaint(img, m, 7, cv2.INPAINT_TELEA)


SV = "/home/john/studio/series/drama01/assets/refs/store_exterior/sv"


def match(patch, ref):
    """patch 的顏色亮度對齊 ref（每通道平均／標準差，Lab），白天街景招牌貼到夜景也不會太亮。"""
    p = cv2.cvtColor(patch, cv2.COLOR_BGR2LAB).astype(np.float32)
    r = cv2.cvtColor(ref, cv2.COLOR_BGR2LAB).astype(np.float32)
    for c in range(3):
        ps, rs = p[..., c].std() + 1e-3, r[..., c].std()
        p[..., c] = (p[..., c] - p[..., c].mean()) * (rs / ps) + r[..., c].mean()
    return cv2.cvtColor(np.clip(p, 0, 255).astype(np.uint8), cv2.COLOR_LAB2BGR)


def sign(dst, crop, x0, y0, x1, y1):
    """真招牌（街景裁下）縮放、對色後貼進招牌框。"""
    p = cv2.resize(crop, (x1 - x0, y1 - y0), interpolation=cv2.INTER_AREA)
    put(dst, match(p, dst[y0:y1, x0:x1]), x0, y0, x1, y1, feather=3)


def clone(dst, x0, y0, x1, y1, dx, dy, feather=10):
    """把 (x0+dx, y0+dy) 那塊複製蓋到 (x0, y0)：補街景隱私馬賽克、修補痕。"""
    tmp = dst.copy()
    tmp[y0:y1, x0:x1] = dst[y0 + dy:y1 + dy, x0 + dx:x1 + dx]
    paste(dst, tmp, x0, y0, x1, y1, feather)


def main():
    a, d4, n3 = load("sv_plate_row_day_a"), load("sv_plate_row_day4_a"), load("sv_plate_row_night3_a")
    # 11-17 10:1x 第二版：生成模型把招牌字畫壞（元大→「尺大」、夜景睿聲字亂掉、中天左端一道白刃），
    # 成品會照抄 → 改貼街景真招牌；另去掉門牌 104／103、地上的街景隱私馬賽克、柱子上被畫成黑色怪物的修補痕
    row, front = cv2.imread(f"{SV}/sv19_row_mid.jpg"), cv2.imread(f"{SV}/sv25_front.jpg")
    yuanta, yuanta_glass = row[243:288, 455:717], row[360:420, 575:725]
    ruisheng, zhongtian = front[78:156, 640:1076], front[78:156, 1330:1919]

    day = d4.copy()
    paste(day, a, 768, 284, 1048, 484)          # 中天整格（雨遮＋櫥窗）用 day_a：眼鏡行、無布條
    paste(day, a, 508, 286, 708, 326)           # 睿聲招牌下那條：拿掉舊跑馬燈
    day = erase(day, [(772, 252, 796, 280), (906, 300, 932, 326), (712, 118, 790, 140), (848, 556, 938, 578)])   # 藍色小圖示、兩處淡淡的 Google 浮水印
    clone(day, 92, 346, 194, 382, 0, 44, feather=4)    # 左柱門牌 104／103
    clone(day, 702, 344, 788, 381, 0, 44, feather=4)   # 柱子門牌 105／107 → 用同一根柱子下面的石材蓋（v1 糊掉的那塊被畫成黑色怪物）
    sign(day, yuanta, 178, 228, 420, 271)
    sign(day, yuanta_glass, 285, 335, 430, 395)
    sign(day, ruisheng, 510, 231, 710, 274)
    clone(day, 590, 584, 752, 720, 196, 0, feather=14)   # 機車堆上的隱私馬賽克 → 右邊那台機車
    cv2.imwrite(f"{C}/st3_front_day.png", day)

    night = n3.copy()
    shutter = n3[318:480, 190:415]              # 元大拉下的鐵捲門
    put(night, shutter, 796, 338, 1064, 478)    # 中天：鐵捲門拉到底
    put(night, shutter[:80], 510, 334, 714, 406)   # 睿聲：鐵捲門拉一半（上半蓋住，下半透出店內燈光）
    night = erase(night, [(718, 345, 795, 372), (70, 340, 168, 374)])   # 柱子小牌、門牌
    clone(night, 770, 218, 808, 272, -38, 0, feather=4)   # 中天左邊的藍色小圖示：用左邊牆面蓋（inpaint 會拖出一道白刃）
    sign(night, yuanta, 158, 212, 413, 262)
    sign(night, ruisheng, 512, 215, 712, 266)
    sign(night, zhongtian, 806, 225, 1077, 265)
    cv2.imwrite(f"{C}/st3_front_night.png", night)
    print("ok", day.shape, night.shape)


if __name__ == "__main__":
    main()
