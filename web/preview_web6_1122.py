"""11-22：web6／promo3（11-21 john 新規則重拍：店長無細紋、長輩有年輕家人陪、耳背型戴耳後）定稿預覽。
不動官網現用的 picks/、promo/，輸出到 picks_web6/（照片）和 picks_web6/cards/（活動卡 FB 1080×1350、LINE 1040×1040）。
john 點頭後才：官網 → 併進 finish_web.PICKS、upload_slides --replace；活動 → compose_promo.CARDS（john-33 同意由我改）、promo_set2、publish_promo。
框的座標＝原圖座標（FLUX.2 1600×896；Qwen-2.1 2752×1536）。兩段式修耳背型的成品在 /mnt/hdd/studio/web/bte2/；11-22 起長輩一律耳內式 bte2/*_ite.png（3200 寬，框自動 ×2）。
soften 第 6 個值 "paper"＝只糊框裡低彩度的地方（紙、字），手和臉（膚色）不糊。
用法：/home/john/studio/venv/bin/python preview_web6_1122.py [鏡頭 …]"""
import glob
import os
import sys

import cv2
import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import finish_web as fw  # noqa: E402

OUT = "/mnt/hdd/studio/web/picks_web6"
B2 = "/mnt/hdd/studio/web/bte2"

# 鏡頭 → (工作 id 或檔案路徑, 抹掉的框, 糊掉的框 (x0, y0, x1, y1, 程度[, "paper"]), 說明)
NEW = {
    # 官網
    "w01": ("web6_w01_f2d_c", [], [], "店長形象照（雙手抱胸）；a、b 眼下淡紋 → 換種子 c"),
    "w03": ("web6_w03_f2d_a", [], [(850, 140, 1010, 310, 6)], "拿助聽器展示；糊掉牆上海報"),
    "w05": ("web5_w05_f2d_a", [], [], "拿聽力檢查耳機"),
    "x03": ("web6_x03_f2d_a", [], [], "長輩在隔音室舉手（女兒陪）"),
    "x04": ("web6_x04_f2d_b", [], [], "店長操作聽力檢查儀（家人在外面看）"),
    "x05": ("web6_x05_f2d_h", [], [(600, 10, 1070, 115, 14), (490, 100, 660, 300, 8), (595, 375, 725, 560, 6)],
            "店長保養助聽器（現在官網的背景＋人物）；糊掉招牌、海報、櫃檯貼紙"),
    "x07": (f"{B2}/x07_ite.png", [], [], "店長幫爸爸確認助聽器（女兒扶肩）；g 版＋耳內式（11-22 john：耳背型都戴反）"),
    "x08": (f"{B2}/x08_ite.png", [], [], "阿嬤照鏡子（孫女陪）；11-22 重拍耳朵不戴＋抹掉偷畫的掛鉤＋耳內式"),
    "x10": ("web6_x10_f2d_a", [], [], "阿公用軟布擦助聽器（孫子陪）"),
    "x12": ("web5_x12_f2d_c", [], [(470, 10, 1010, 130, 14), (750, 745, 1230, 850, 1.6, "paper")], "店長接電話記預約；糊掉招牌、本子上的假字"),
    "x13": (f"{B2}/x13b_ite.png", [], [], "長輩和女兒在公園長椅聊天；女兒耳朵上多的修掉＋爺爺改耳內式（11-22 john：耳背型都戴反）"),
    "x14": (f"{B2}/x14_ite.png", [], [], "阿嬤和孫女視訊；改耳內式"),
    "x16": ("web6_x16_f2d_a", [], [(970, 60, 1570, 210, 14), (620, 535, 980, 760, 2.2, "paper")], "店長幫長輩說明表單；糊掉招牌、表單假字"),
    "x17": (f"{B2}/x17_ite.png", [], [(380, 480, 880, 805, 1.8, "paper"), (0, 730, 880, 896, 1.8, "paper")], "女兒陪爸爸填申請表；改耳內式＋糊掉文件假字"),
    "i02": ("web6_i02_q21_a", [], [], "到府幫阿嬤戴（孫女陪）；Qwen-Image-2.1 版"),
    "i03": ("web6_i03_f2d_a", [], [(990, 60, 1575, 205, 14), (765, 630, 880, 770, 2.5)], "櫃檯迎接長輩（女兒陪）；糊掉招牌、紙杯上的字"),
    "i04": (f"{B2}/i04b_ite.png", [], [], "全家喝茶聊天；小女孩耳朵多的修掉＋爺爺改耳內式（11-22 john：耳背型都戴反）"),
    # 活動（每日聽練集點）
    "p01": (f"{B2}/p01_ite.png", [], [], "活動 1：阿嬤和孫女看手機；改耳內式"),
    "p02": (f"{B2}/p02_ite.png", [], [], "活動 2：孫女陪阿公練；改耳內式"),
    "p03": (f"{B2}/p03_ite.png", [], [], "活動 3：早餐後練（兒子陪）；改耳內式"),
    "p04": ("promo3_p04_f2d_a", [(1255, 440, 1283, 463)], [(975, 0, 1600, 140, 14), (88, 235, 228, 302, 6)],
            "活動 4：到門市幫設定（女兒陪）；抹掉胸口假標誌、糊掉招牌和牆上告示"),
    "p05": ("promo3_p05_f2d_a", [(1251, 409, 1275, 429)], [(990, 0, 1600, 168, 14)], "活動 5：門市兌換（孫女陪）；抹掉胸口假標誌、糊掉招牌"),
}
CARD_KEYS = ("p01", "p02", "p03", "p04", "p05")


def src(s):
    return s if s.startswith("/") else sorted(glob.glob(f"/mnt/hdd/studio/output/2026112?/{s}/f_00001_.png"))[-1]


def finish(key):
    s, erase, soften, _ = NEW[key]
    im = cv2.imread(src(s))
    f = 2 if s.endswith("_ite.png") else 1                # 11-22 耳內式成品（ite_comp_1122.py）已放大到 3200：框仍寫 1600 座標，這裡 ×2
    erase = [tuple(v * f for v in b) for b in erase]
    soften = [tuple(v * f for v in b[:5]) + tuple(b[5:]) for b in soften]
    for x0, y0, x1, y1 in erase:                          # 假標誌：用周圍的顏色補
        m = np.zeros(im.shape[:2], np.uint8)
        m[y0:y1, x0:x1] = 255
        im = cv2.inpaint(im, m, 3, cv2.INPAINT_TELEA)
    for x0, y0, x1, y1, sg, *mode in soften:              # 招牌、海報、紙上的假字：糊到看不出筆畫（邊緣羽化）
        m = np.zeros(im.shape[:2], np.float32)
        m[y0:y1, x0:x1] = 1
        blur = cv2.GaussianBlur(im, (0, 0), sg)
        if mode and mode[0] == "paper":                   # 只糊紙（低彩度），手、臉不糊
            hsv = cv2.cvtColor(im, cv2.COLOR_BGR2HSV)
            m *= (hsv[..., 1] < 50).astype(np.float32)
            m = cv2.dilate(m, np.ones((3, 3), np.uint8))
        elif sg >= 8:                                     # 招牌：店長頭髮、臉蓋在招牌前面 → 頭髮（深色）、皮膚（橘黃、中彩度）不糊，招牌的模糊也不混進它們的顏色
            h, s_, v = cv2.split(cv2.cvtColor(im, cv2.COLOR_BGR2HSV))
            skin = (h >= 7) & (h <= 25) & (s_ >= 30) & (s_ <= 165)   # 實測：臉 H 9～13、招牌字 H 1～4、紅牆 H 178
            protect = ((v <= 80) | skin).astype(np.uint8)
            protect = cv2.morphologyEx(protect, cv2.MORPH_OPEN, np.ones((9, 9), np.uint8))   # 只保護成片的頭髮、臉；字邊緣零碎誤判的小點照糊
            keep = cv2.erode(1 - protect, np.ones((5, 5), np.uint8)).astype(np.float32)
            blur = cv2.GaussianBlur(im * keep[..., None], (0, 0), sg) / np.maximum(cv2.GaussianBlur(keep, (0, 0), sg), 1e-3)[..., None]
            m *= cv2.GaussianBlur(keep, (0, 0), 1.0)
        m = cv2.GaussianBlur(m, (0, 0), min(sg, 3))[..., None]
        im = (im * (1 - m) + np.clip(blur, 0, 255) * m).round().astype(np.uint8)
    up = fw.upscale(im, "lanczos") if im.shape[1] < 2000 else im   # 1600 → 3200（Lanczos，不用 RealESRGAN）；Qwen 2752 原尺寸
    os.makedirs(OUT, exist_ok=True)
    cv2.imwrite(f"{OUT}/{key}.png", up)
    web = cv2.resize(up, (2000, round(2000 * up.shape[0] / up.shape[1])), interpolation=cv2.INTER_AREA)
    cv2.imwrite(f"{OUT}/{key}_2000.webp", web, [cv2.IMWRITE_WEBP_QUALITY, 88])
    return f"{OUT}/{key}.png"


def cards(key, path):
    import compose_promo as cp                            # 只借排版函式，不改 compose_promo.py、不寫 promo/
    photo = Image.open(path).convert("RGB")
    os.makedirs(f"{OUT}/cards", exist_ok=True)
    cp.fb_card(photo, key).save(f"{OUT}/cards/fb_{key}.jpg", quality=90)
    cp.line_card(photo, key).save(f"{OUT}/cards/line_{key}.jpg", quality=90)


if __name__ == "__main__":
    for k in sys.argv[1:] or NEW:
        p = finish(k)
        if k in CARD_KEYS:
            cards(k, p)
        print("ok", p, flush=True)
