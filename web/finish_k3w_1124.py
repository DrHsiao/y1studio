"""11-24 FLUX.3 klein 官網重拍（queue_klein3_web_1124.py，k3w_*）選用版 → 官網大小成品。john 點頭前不上線。
john 11-24 08:1x：「FLUX.3 與店長本人比較接近，改用 FLUX.3 作業並撤除網頁上的 AI 相關文字，H3 暫時封存到硬碟」。

13:2x 逐張檢查（臉 1:1、手指、助聽器、假字、櫃檯裡只有店長）後的選版：
  店長單人 w01／w03／w05／x12／x05 一律 a（b 版放大有眼下紋、法令紋，額頭反光）
  x16 b、i03 b（a 臉頰雀斑＋眼下紋）；x04 a；x07 a；i02 b（a 店長自己耳朵戴助聽器 → 不行）
  x08 a；x13 a（b 耳內式多一條細線）；x14 a（b 孫女看起來 20 歲）；x17 b（照提示用筆指文件）；i04 a（b 兒子戴助聽器）；x03 a；x10 a
  首頁活動 hp01 a；hp02 b（a 耳朵上像白色耳機）；hp03 b（a 耳內式多一條線）；hp04 a（b 手機三鏡頭像 iPhone）；hp05 a
11-24 21:4x 長輩耳朵（ear_klein3_1124.py／ear_h3_1124.py，只重畫耳朵那塊 320px、臉和其他地方不動）：
  hp01、x13、i04 用 FLUX.3 A 版；hp02、hp03、x07、x08、x14、x17、i02 FLUX.3 五版都不行 → 用 H3（種子見檔名）。
  **H3 畫的耳朵上官網＝公開 H3 內容 → 頁尾「本站部分圖片由 AI 生成」不能撤（授權第 12 條），no_ai_text_1124 不能套。**
  hp02 的耳朵是在 src_hp02.png（手機已蓋掉）上修的。
11-24 22:4x john「x07 臉上有痣，要注意店長臉上不要有瑕疵」→ heal_spots_1124.py 只蓋掉痣（x07 兩顆、x12 一顆），不磨皮。
框的座標＝原圖座標（2048×1152／首頁 2048×896）。soften 第 6 個值 "paper"＝只糊低彩度（紙、字）；程度 ≥8＝招牌模式（頭髮、臉不糊）。
「睿聲助聽器」招牌照實景畫對的字就留（x12、x05）；畫錯的字一律糊掉。
輸出：輪播 /mnt/hdd/studio/web/picks_k3w/{鏡頭}.png、{鏡頭}_2000.webp；首頁活動 /mnt/hdd/studio/web/hero_1124/hero_{鏡頭}.jpg（3200×1408，同 hero_1123）。
用法：/home/john/studio/venv/bin/python finish_k3w_1124.py [鏡頭 …]"""
import os
import sys

import cv2
import numpy as np

argv = sys.argv[1:]
sys.argv = ["x"]
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import preview_web6_1122 as pv  # noqa: E402

pv.OUT = "/mnt/hdd/studio/web/picks_k3w"
HERO_OUT = "/mnt/hdd/studio/web/hero_1124"
HW, HH = 3200, 1408

# 鏡頭 → (工作 id, 抹掉的框, 糊掉的框, 說明)
PICKS = {
    "w01": ("k3w_w01_a", [], [], "店長形象照（諮詢室）"),
    "w03": ("k3w_w03_a", [], [], "店長拿耳背型助聽器展示"),
    "w05": ("k3w_w05_a", [], [(500, 50, 880, 300, 6)], "店長拿檢查耳機；糊掉隔音室玻璃上的字"),
    "x12": ("/mnt/hdd/studio/web/spotfix_1124/x12.png", [], [(1280, 1095, 1720, 1152, 2.5, "paper")], "店長接電話；糊掉本子封面假字"),
    "x05": ("k3w_x05_a", [], [], "店長清潔助聽器"),
    "x16": ("k3w_x16_b", [], [(1680, 30, 2048, 190, 14), (620, 900, 1420, 1152, 2.2, "paper")], "店長說明表單；糊掉招牌、表單假字"),
    "i03": ("k3w_i03_b", [], [(1040, 60, 1900, 250, 14)], "櫃檯遞溫水給長輩；糊掉畫錯的招牌字"),
    "x04": ("k3w_x04_a", [], [], "聽力檢查（玻璃斜線隔兩個空間）"),
    "x07": ("/mnt/hdd/studio/web/spotfix_1124/x07.png", [], [(1190, 0, 1470, 230, 8)], "店長拿鏡子讓長輩看耳內式；糊掉牆上海報字"),
    "i02": ("/mnt/hdd/studio/web/earfix_1124/i02_H5151.png", [], [], "到府服務：店長給阿嬤看充電盒"),
    "x08": ("/mnt/hdd/studio/web/earfix_1124/x08_H404.png", [], [], "阿嬤和孫女照鏡子"),
    "x13": ("/mnt/hdd/studio/web/earfix_1124/x13_A.png", [], [], "爸爸和女兒在公園長椅"),
    "x14": ("/mnt/hdd/studio/web/earfix_1124/x14_H404.png", [], [], "阿嬤和孫女視訊"),
    "x17": ("/mnt/hdd/studio/web/earfix_1124/x17_H5151.png", [], [(540, 980, 1760, 1152, 1.8, "paper")], "女兒陪爸爸看文件；糊掉文件假字"),
    "i04": ("/mnt/hdd/studio/web/earfix_1124/i04_A.png", [], [], "全家喝茶聊天"),
    "x03": ("k3w_x03_a", [], [], "隔音室聽力檢查（女兒在門口）"),
    "x10": ("k3w_x10_a", [], [], "阿公清潔助聽器（孫子陪）"),
}
HERO = {
    "hp01": ("/mnt/hdd/studio/web/earfix_1124/hp01_A.png", [], [], "活動 1：阿嬤和女兒用手機聽練"),
    "hp02": ("/mnt/hdd/studio/web/earfix_1124/hp02_H404.png", [], [], "活動 2：阿公和孫女；手機背面的多鏡頭用機身顏色蓋掉（phone_plain）"),
    "hp03": ("/mnt/hdd/studio/web/earfix_1124/hp03_H5151.png", [], [], "活動 3：阿公和兒子早餐桌"),
    "hp04": (f"{HERO_OUT}/_work/src_hp04.png", [], [(1024, 125, 1250, 330, 6)],
             "活動 4（11-24 下午重拍 k3w2_hp04_9393：臉轉向鏡頭）：店長在櫃檯教阿嬤；手機鏡頭用程式蓋掉、招牌（聲、聽筆畫錯）照頭髮輪廓糊掉（都在 phone_plain_hp04）；糊掉海報字"),
    "hp05": ("k3w3_hp05_3131", [], [(1930, 80, 2048, 245, 6), (1930, 455, 2048, 550, 6), (1020, 560, 1150, 630, 6)],
             "活動 5（11-24 下午重拍 k3w3_hp05_3131：臉轉向鏡頭、背後只有牆上海報）：門市兌換；糊掉右牆海報字、後櫃小立牌"),
}


def phone_plain():
    """hp02 b：手機背面三鏡頭像 iPhone → 鏡頭區（全在機身內，左緣 1292）填機身顏色＋原本的細雜訊，邊緣羽化。"""
    im = cv2.imread(pv.src("k3w_hp02_b")).astype(np.float32)
    x0, y0, x1, y1 = 1298, 527, 1358, 584
    body = im[540:580, 1362:1402].reshape(-1, 3)
    fill = np.median(body, 0)
    rng = np.random.default_rng(0)
    patch = fill + rng.normal(0, body.std(0).mean() * 0.6, (y1 - y0, x1 - x0, 1))
    m = np.zeros(im.shape[:2], np.float32)
    m[y0 + 2:y1 - 2, x0 + 2:x1 - 2] = 1
    m = cv2.GaussianBlur(m, (0, 0), 1.5)[y0:y1, x0:x1, None]
    im[y0:y1, x0:x1] = im[y0:y1, x0:x1] * (1 - m) + patch * m
    os.makedirs(f"{HERO_OUT}/_work", exist_ok=True)
    cv2.imwrite(f"{HERO_OUT}/_work/src_hp02.png", np.clip(im, 0, 255).astype(np.uint8))


def phone_plain_hp04():
    """k3w2_hp04_9393：手機背面斜放的鏡頭模組像 iPhone → 橢圓（全在機身內）用周圍機身補（Telea）＋細雜訊，邊緣羽化。"""
    im = cv2.imread(pv.src("k3w2_hp04_9393"))
    m = np.zeros(im.shape[:2], np.uint8)
    cv2.ellipse(m, (1098, 648), (30, 13), 141.5, 0, 360, 255, -1)
    r = cv2.inpaint(im, m, 9, cv2.INPAINT_TELEA).astype(np.float32)
    mf = cv2.GaussianBlur(m.astype(np.float32) / 255, (0, 0), 1.5)[..., None]
    noise = np.random.default_rng(0).normal(0, 2.0, im.shape).astype(np.float32)
    out = np.clip(im.astype(np.float32) * (1 - mf) + (r + noise) * mf, 0, 255)
    # 招牌（960～1800、0～125）：店長頭頂最高到 y≈53、和字重疊 → 每一欄從頭髮最上緣往上 3px 起不糊，頭頂細髮不會被糊成灰霧
    x0, y0, x1, y1 = 960, 0, 1800, 125
    v = cv2.cvtColor(out.astype(np.uint8), cv2.COLOR_BGR2HSV)[..., 2]
    head = np.zeros(im.shape[:2], np.float32)
    tops = {}
    for x in range(1320, 1620):
        ys = np.where(v[:200, x] < 90)[0]
        if len(ys):
            tops[x] = ys[0]
    xs = sorted(tops)
    for x in xs:
        t = int(np.median([tops[k] for k in xs if abs(k - x) <= 4]))
        head[max(t - 3, 0):, x] = 1
    keep = 1 - head
    blur = cv2.GaussianBlur(out * keep[..., None], (0, 0), 14) / np.maximum(cv2.GaussianBlur(keep, (0, 0), 14), 1e-3)[..., None]
    m = np.zeros(im.shape[:2], np.float32)
    m[y0:y1, x0:x1] = 1
    m = cv2.GaussianBlur(m * keep, (0, 0), 2)[..., None]
    out = out * (1 - m) + np.clip(blur, 0, 255) * m
    os.makedirs(f"{HERO_OUT}/_work", exist_ok=True)
    cv2.imwrite(f"{HERO_OUT}/_work/src_hp04.png", np.clip(out, 0, 255).astype(np.uint8))


def hero(key):
    """首頁活動：2048×896（2.29:1）放大填滿 3200×1408（2.27:1），右邊對齊（人物在右半邊），左邊裁掉 18px。"""
    pv.OUT = HERO_OUT + "/_work"
    png = pv.finish(key)
    im = cv2.imread(png)
    s = HH / im.shape[0]
    im = cv2.resize(im, (round(im.shape[1] * s), HH), interpolation=cv2.INTER_LANCZOS4)
    im = im[:, im.shape[1] - HW:]
    out = f"{HERO_OUT}/hero_{key}.jpg"
    cv2.imwrite(out, im, [cv2.IMWRITE_JPEG_QUALITY, 90])
    pv.OUT = "/mnt/hdd/studio/web/picks_k3w"
    return out


if __name__ == "__main__":
    pv.NEW = {**PICKS, **HERO}
    keys = argv or list(PICKS) + list(HERO)
    os.makedirs(HERO_OUT, exist_ok=True)
    if "hp02" in keys:
        phone_plain()
    if "hp04" in keys:
        phone_plain_hp04()
    for k in keys:
        print(k, PICKS.get(k, HERO.get(k))[0], "→", hero(k) if k in HERO else pv.finish(k))
