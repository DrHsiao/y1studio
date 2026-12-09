"""11-27 john：好評分享改真實照片——「櫃枱你可以從照片中找到，修個圖就好。其他東西都可以去找圖庫。」
櫃檯照＝john 11-15 給的門市照 S__40649311_0.jpg（＝refs/store_interior/in_reception.jpg，1108×1477 直式）。
修圖（不用 AI，傳統修圖，照片還是原圖）：
- 裁 3:2：右邊裁到藍白壁畫的人物之前（x≤898）、左邊裁掉電視；
- Phonak 海報（品牌字＋三個人）擦掉：每一列用海報左右兩側的紅牆顏色線性補、加上紅牆本來的細微顆粒；前面的 DM 架保留；
- 招牌「睿聲助聽器」、時鐘、盆栽、招財貓、櫃檯上「輔具特約商店」認證貼紙保留（真的資格）。
輸出 /mnt/hdd/studio/output/review_photo_1127/counter_a.jpg（寬版）、counter_b.jpg（緊一點：招牌＋盆栽＋櫃檯）。
用法：/home/john/studio/venv/bin/python -I counter_photo_1127.py"""
import os

import numpy as np
from PIL import Image, ImageFilter, ImageOps

SRC = "/home/john/studio/misc/pic202611150318/S__40649311_0.jpg"
OUT = "/mnt/hdd/studio/output/review_photo_1127"
POSTER = (381, 511, 519, 694)          # 海報外框（含白框），原圖座標
RACK = (0, 0, 0, 0)                    # 11-27：DM 架露出的那張宣傳單上緣也補掉（原本像浮著一張小卡）
CROPS = {"counter_a": (178, 448, 898, 928),     # 720×480
         "counter_b": (330, 430, 870, 790)}     # 540×360


def main():
    os.makedirs(OUT, exist_ok=True)
    im = ImageOps.exif_transpose(Image.open(SRC)).convert("RGB")
    a = np.asarray(im).astype(np.float32)
    x0, y0, x1, y1 = POSTER
    rng = np.random.default_rng(1127)
    # 海報左邊緊貼走道開口（不是紅牆）、下緣有 DM 架 → 只用海報右側紅牆每一列的顏色補（保留紅牆上下的明暗），加很細的顆粒
    R = a[y0:y1, x1 + 3:x1 + 15].mean(axis=1)           # 每列右側紅牆
    h, w = y1 - y0, x1 - x0
    patch = np.repeat(R[:, None, :], w, axis=1) + rng.normal(0, 0.9, (h, w, 1))
    rx0, ry0, rx1, ry1 = RACK
    keep = np.zeros((h, w), bool)                        # DM 架保留原樣
    keep[max(0, ry0 - y0):ry1 - y0, max(0, rx0 - x0):rx1 - x0] = True
    patch[keep] = a[y0:y1, x0:x1][keep]
    a[y0:y1, x0:x1] = patch
    out = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))
    # 補的邊界輕輕柔化，免得看得出一個框
    m = Image.new("L", out.size, 0)
    m.paste(255, (x0 - 3, y0 - 3, x1 + 3, y1 + 3))
    m.paste(0, (x0 + 3, y0 + 3, x1 - 3, y1 - 3))
    out = Image.composite(out.filter(ImageFilter.GaussianBlur(1.2)), out, m.filter(ImageFilter.GaussianBlur(2)))
    for name, box in CROPS.items():
        c = out.crop(box)
        c.save(f"{OUT}/{name}.jpg", quality=93)
        print(name, c.size)


if __name__ == "__main__":
    main()
