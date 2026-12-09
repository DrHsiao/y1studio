"""兌換表商品照定稿（11-20 john：「照片不適合的你再多去收集」→ queue_promo2_1120.py 拍的）：
選版 → 裁出兌換品那一塊（助聽器只當比例，裁掉或留一點）→ 800×800 PNG 到 promo/gifts/{代號}.png。
「深層清潔保養」用官網現成的店長保養照（picks/x05.png）。框＝原圖 1024 的比例 (x0, y0, x1, y1)，0～1。
用法：/home/john/studio/venv/bin/python finish_gifts.py"""
import glob

from PIL import Image

OUT = "/mnt/hdd/studio/web/promo/gifts"
PICKS = {   # 代號 → (工作 id, 裁切框, 品名)
    "filter": ("promo2_g_filter_d", (0.40, 0.55, 0.98, 0.92), "防耳垢濾網"),
    "dome": ("promo2_g_dome_c", (0.46, 0.52, 0.97, 0.90), "耳塞"),
    "tablet": ("promo2_g_tablet_b", (0.06, 0.38, 0.94, 0.96), "乾燥錠"),
    "lens": ("promo2_g_lens_b", (0.10, 0.18, 1.00, 0.90), "放大鏡"),
    "battery": ("promo2_g_battery_a", (0.18, 0.12, 0.88, 0.86), "電池一卡"),
    "brush": ("promo2_g_brush_a", (0.22, 0.38, 0.98, 0.95), "清潔筆"),
    "cord": ("promo2_g_cord_b", (0.12, 0.14, 0.88, 0.90), "防丟繩"),
    "case": ("promo2_g_case_a", (0.30, 0.25, 1.00, 0.95), "外出收納盒"),
    "dryer": ("promo2_g_dryer_b", (0.08, 0.15, 0.92, 0.95), "電子乾燥盒"),
}
SERVICE = ("/mnt/hdd/studio/web/picks/x05.png", (0.55, 0.22, 0.99, 1.0), "深層清潔保養")


def square(box, w, h):
    """把框擴成正方形（以中心為準、不超出圖）。"""
    x0, y0, x1, y1 = box[0] * w, box[1] * h, box[2] * w, box[3] * h
    s = min(max(x1 - x0, y1 - y0), w, h)
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    x0 = min(max(0, cx - s / 2), w - s)
    y0 = min(max(0, cy - s / 2), h - s)
    return round(x0), round(y0), round(x0 + s), round(y0 + s)


def main():
    for key, (job, box, name) in PICKS.items():
        src = sorted(glob.glob(f"/mnt/hdd/studio/output/2026112?/{job}/f_*.png"))[-1]
        im = Image.open(src).convert("RGB")
        im.crop(square(box, *im.size)).resize((800, 800), Image.LANCZOS).save(f"{OUT}/{key}.png")
        print("ok", key, name, src)
    im = Image.open(SERVICE[0]).convert("RGB")
    im.crop(square(SERVICE[1], *im.size)).resize((800, 800), Image.LANCZOS).save(f"{OUT}/service.png")
    print("ok service", SERVICE[2])


if __name__ == "__main__":
    main()
