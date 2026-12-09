"""每日聽練集點活動的宣傳圖（11-19 john：「做幾張宣傳給 Facebook、LINE 和首頁輪播廣告。排入工作室行程」）。
照片＝queue_promo_1119.py 夜班拍的寬幅照（1280×720，人物在右半邊）→ finish_web 的放大（RealESRGAN ×2）→
  - 首頁輪播：{鏡頭}_2000.webp（字由官網疊：圖角小字「每日聽練 7天送10點」連到 /practice/）
  - Facebook：fb_{鏡頭}.jpg 1080×1350（上面照片、下面排字）
  - LINE：line_{鏡頭}.jpg 1040×1040
中文字一律程式排（Noto Sans CJK TC），AI 不寫字。規則照實寫：每天練完 1 回 1 點、連續 7 天再送 10 點、中斷從頭算、要登入會員。
不寫「改善聽力」這類效果（醫療器材廣告）；小字註明「聽覺小練習，不是聽力檢查」。
用法：/home/john/studio/venv/bin/python compose_promo.py [--demo] [鏡頭 …]
  --demo：夜班照片還沒好時，用官網現有的照片排版面預覽（只輸出到 promo/demo/，不拿來發）"""
import glob
import os
import sys

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import finish_web as fw  # noqa: E402

OUT = "/mnt/hdd/studio/web/promo"
LOGO = f"{OUT}/logo.png"           # 官網 static/img/logo-mark.svg 轉的（256px 透明背景）
BOLD = ("/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc", 3)      # index 3＝TC
REG = ("/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc", 3)
NAVY, NAVY_D, GOLD, GOLD_D, GOLD_L, INK, MUTED = "#0853a5", "#063f7e", "#dcaa10", "#a77f00", "#fbf3d8", "#222222", "#5b6472"
BRAND, BRANCH, URL = "韻譯助聽器", "睿聲中正門市", "y1ear.com/practice"
TAG = "每日聽練 集點活動"
RULES = [("每天練完 1 回", "1 點"), ("連續練 7 天", "再送 10 點"), ("點數", "門市兌換")]
FINE = "聽覺小練習，不是聽力檢查。登入官網會員練習才會集點；\n連續天數中斷就從頭算；兌換項目依門市公告。"

# 11-20 08:3x 審圖選版（手放大、手機背面、耳朵只一顆助聽器）：p01 f（e 拿兩支手機）、p02 k（e、f 孫女也戴助聽器）、p03 f、
# p04 s1、p05 s1（s2 兩個店長）；p04、p05 櫃檯貼紙、牆上海報的假字糊掉。
# 鏡頭 → (夜班工作 id（審圖後填選用的版本）, 要抹掉的框, 要糊的框, 標題（\n 換行）, 副標, 照片說明＝輪播替代文字)
# 11-20 下午：p04、p05 換成重拍的 promo2_*（john「照片不適合的你再多去收集」；舊版櫃檯貼紙糊成色塊、招牌被切）
CARDS = {
    "p01": ("promo_p01_f", [], [], "每天 2 分鐘聽覺小練習\n練完也能集點", "在家用手機就能練，練完 1 回就打卡",
            "長輩在家用手機做每日聽練"),
    "p02": ("promo_p02_k", [], [], "陪爸媽一起練\n連續 7 天送 10 點", "幫長輩打開「每日聽練」，每天一起打卡",
            "孫女陪阿公一起用手機做每日聽練"),
    "p03": ("promo_p03_f", [], [], "早餐後練 2 分鐘\n變成每天的小習慣", "每天 1 點，連續 7 天再送 10 點",
            "長輩早餐後用手機做每日聽練"),
    "p04": ("promo2_p04_s3", [(896, 299, 924, 319)], [(430, 100, 670, 330, 4), (1180, 160, 1280, 420, 4), (270, 160, 345, 390, 4), (650, 10, 1010, 105, 5)], "不會設定？\n到門市我們幫您", "幫您登入會員、把每日聽練放到手機桌面",
            "店長在櫃檯幫長輩設定手機上的每日聽練"),
    "p05": ("promo2_p05_s3", [(598, 347, 640, 364)], [(1210, 100, 1280, 420, 4), (270, 170, 350, 330, 4), (700, 0, 1040, 100, 5)], "點數可以\n到門市兌換", "每一筆加點、兌換，登入會員頁都查得到",
            "店長在櫃檯把小禮物交給長輩"),
}
# --demo：用官網現有的定稿照片（/mnt/hdd/studio/web/picks/）看版面
DEMO = {"p01": "x08", "p02": "i04", "p03": "x13", "p04": "x11", "p05": "i03"}


def font(spec, size):
    return ImageFont.truetype(spec[0], size, index=spec[1])


def base_photo(key, demo):
    """放大後的照片（RGB，PIL）。正式版沿用 finish_web 的抹字／糊字＋放大快取。"""
    if demo:
        return Image.open(f"{fw.OUT}/{DEMO[key]}.png").convert("RGB")
    job, erase, soften = CARDS[key][:3]
    fw.PICKS[key] = (job, None, erase, soften, "宣傳：" + CARDS[key][5], 70, "")
    path = fw.finish(key, "esrgan")          # 也會順便輸出 {key}_2000.webp（首頁輪播用）到 fw.OUT
    return Image.open(path).convert("RGB")


def cover(im, w, h, fx=0.5):
    """裁成 w×h（cover），fx＝水平保留位置 0～1。"""
    s = max(w / im.width, h / im.height)
    im = im.resize((round(im.width * s), round(im.height * s)), Image.LANCZOS)
    x = round((im.width - w) * fx)
    y = round((im.height - h) / 2)
    return im.crop((x, y, x + w, y + h))


def text_w(d, s, f):
    return d.textlength(s, font=f)


def wrap(d, s, f, maxw):
    """中文逐字換行（標題用 \n 自己斷，這裡只防超出）。"""
    out = []
    for para in s.split("\n"):
        line = ""
        for ch in para:
            if text_w(d, line + ch, f) > maxw and line:
                out.append(line)
                line = ch
            else:
                line += ch
        out.append(line)
    return out


def pill(d, xy, text, f, fill, ink, pad=(22, 10)):
    x, y = xy
    w = text_w(d, text, f)
    h = f.size
    d.rounded_rectangle((x, y, x + w + pad[0] * 2, y + h + pad[1] * 2 + 6), radius=(h + pad[1] * 2) // 2, fill=fill)
    d.text((x + pad[0], y + pad[1] - 2), text, font=f, fill=ink)
    return x + w + pad[0] * 2, y + h + pad[1] * 2 + 6


def brand_row(card, d, x, y, size):
    logo = Image.open(LOGO).convert("RGBA").resize((size, size), Image.LANCZOS)
    card.paste(logo, (x, y), logo)
    fb, fr = font(BOLD, round(size * 0.46)), font(REG, round(size * 0.36))
    d.text((x + size + 16, y + round(size * 0.02)), BRAND, font=fb, fill=NAVY)
    d.text((x + size + 16, y + round(size * 0.55)), BRANCH, font=fr, fill=GOLD_D)


def fb_card(photo, key):
    W, H, PH = 1080, 1350, 560
    card = Image.new("RGB", (W, H), "white")
    card.paste(cover(photo, W, PH, 0.62), (0, 0))
    d = ImageDraw.Draw(card)
    d.rectangle((0, PH, W, PH + 10), fill=GOLD)
    M, y = 64, PH + 38
    _, y = pill(d, (M, y), TAG, font(BOLD, 30), NAVY, "white")
    y += 18
    ft = font(BOLD, 64)
    for line in wrap(d, CARDS[key][3], ft, W - 2 * M):
        d.text((M, y), line, font=ft, fill=NAVY_D)
        y += 82
    fs = font(REG, 36)
    for line in wrap(d, CARDS[key][4], fs, W - 2 * M):
        d.text((M, y), line, font=fs, fill=INK)
        y += 50
    # 三個規則格
    y += 20
    gap, bw, bh = 20, (W - 2 * M - 40) // 3, 132
    for i, (a, b) in enumerate(RULES):
        x = M + i * (bw + gap)
        d.rounded_rectangle((x, y, x + bw, y + bh), radius=22, fill=GOLD_L)
        fa, fb2 = font(REG, 30), font(BOLD, 44 if len(b) <= 4 else 40)
        d.text((x + (bw - text_w(d, a, fa)) / 2, y + 18), a, font=fa, fill=MUTED)
        d.text((x + (bw - text_w(d, b, fb2)) / 2, y + 62), b, font=fb2, fill=GOLD_D if i < 2 else NAVY)
    y += bh + 24
    # 按鈕列
    fc = font(BOLD, 40)
    label = f"開始練習  {URL}  ›"
    d.rounded_rectangle((M, y, W - M, y + 86), radius=43, fill=GOLD)
    d.text(((W - text_w(d, label, fc)) / 2, y + 15), label, font=fc, fill=NAVY_D)
    y += 86 + 26
    # 底部：品牌＋小字（跟著內容往下排；超出就是字太多，直接報錯別默默蓋掉）
    brand_row(card, d, M, y, 60)
    ff = font(REG, 22)
    fy = y + 60 + 16
    for line in wrap(d, FINE, ff, W - 2 * M):
        d.text((M, fy), line, font=ff, fill=MUTED)
        fy += 30
    assert fy <= H - 10, f"{key} Facebook 圖排不下（{fy} > {H}）"
    return card


def line_card(photo, key):
    W, H, PH = 1040, 1040, 585
    card = Image.new("RGB", (W, H), "white")
    card.paste(cover(photo, W, PH, 0.62), (0, 0))
    d = ImageDraw.Draw(card)
    d.rectangle((0, PH, W, PH + 8), fill=GOLD)
    M, y = 56, PH + 34
    ft = font(BOLD, 56)
    for line in wrap(d, CARDS[key][3], ft, W - 2 * M):
        d.text((M, y), line, font=ft, fill=NAVY_D)
        y += 74
    y += 6
    fr = font(BOLD, 34)
    rule = "每天練完 1 回 1 點・連續 7 天再送 10 點"
    d.text((M, y), rule, font=fr, fill=GOLD_D)
    y += 58
    fc = font(BOLD, 34)
    label = f"開始練習  {URL}  ›"
    d.rounded_rectangle((M, y, M + text_w(d, label, fc) + 64, y + 74), radius=37, fill=GOLD)
    d.text((M + 32, y + 14), label, font=fc, fill=NAVY_D)
    brand_row(card, d, M, H - 84, 52)
    ff = font(REG, 20)
    tail = "聽覺小練習，不是聽力檢查；登入會員才會集點"
    d.text((W - M - text_w(d, tail, ff), H - 50), tail, font=ff, fill=MUTED)
    return card


def main():
    args = sys.argv[1:]
    demo = "--demo" in args
    keys = [a for a in args if not a.startswith("--")] or list(CARDS)
    out = f"{OUT}/demo" if demo else OUT
    os.makedirs(out, exist_ok=True)
    for k in keys:
        photo = base_photo(k, demo)
        fb_card(photo, k).save(f"{out}/fb_{k}.jpg", quality=90)
        line_card(photo, k).save(f"{out}/line_{k}.jpg", quality=90)
        print("ok", k, f"{out}/fb_{k}.jpg", f"{out}/line_{k}.jpg",
              "" if demo else f"{fw.OUT}/{k}_2000.webp", flush=True)


if __name__ == "__main__":
    # 11-22 21:0x john 核准：活動照片／圖卡已換成 H3 第 5 輪（picks_h3v5 → picks/、promo/）並發佈；
    # 這支照 CARDS 的 FLUX 工作重做會把 H3 版蓋掉 → 除了 --demo 之外要加 --force 才跑。
    if "--demo" not in sys.argv and "--force" not in sys.argv:
        sys.exit("活動圖已改用 H3 第 5 輪並上線（11-22）；要重做請加 --force（會覆蓋 promo/ 的 H3 版圖卡）")
    if "--force" in sys.argv:
        sys.argv.remove("--force")
    main()
