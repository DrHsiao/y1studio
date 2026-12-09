"""交通簡圖（捷運路線圖風格的平面示意，不照實際比例）：字大、線條少，給 LINE、名片背面、傳單、長輩看。
方位：羅斯福路畫成橫的（左＝西北往中正紀念堂、右＝東南往古亭），上方＝門市這一側（東北側），下方＝對面（婦幼院區那側）。
11-26 john「商圈都不要了」：拿掉南昌路色帶、南門市場卡片。
文字數字全部取自 presets.FACTS／card_rows，跟立體圖一致。
用法：.venv/bin/python schematic.py  → /mnt/hdd/studio/web/transit_map_out/schematic/"""
import json
import os

from PIL import Image, ImageDraw, ImageFilter

import presets as PR
from overlay import O, BLUE, BROWN, GOLD, GOLD_D, GREEN, INK, MUTED, NAVY, ORANGE, RED, TEAL

W, H, SS = 1200, 1200, 3
BG, ROAD, ROAD_E = (246, 244, 239), (226, 222, 214), (205, 200, 190)
PARK = (214, 232, 200)
OUT = "/mnt/hdd/studio/web/transit_map_out/schematic"
P = {  # 設計稿座標（1200×1200）
    # 11-25 john：捷運標誌直接標在中正紀念堂 3 號、古亭 6 號出口 → 紅線、橘線在出口那裡接上羅斯福路，站牌插在出口
    "road": (40, 640, 1160, 720), "cks": (370, 636), "gt": (890, 636),   # 紅、橘線收在出口站牌後面（線頭藏在尖角裡）
    "store": (620, 630), "exit3": (370, 648), "exit6": (890, 648), "walk_y": 622,
    "park": (360, 440, 592, 562), "shift_y": 75,
    "fy": (640, 800), "ntuh": (160, 380), "tpe": (160, 200),
    "cards": {"store": (-40, -175), "gt": (20, 142), "cks": (-330, 142), "fy": (-60, 45),
              "ntuh": (40, -40), "tpe": (40, -40)},
}
F = PR.FACTS


def main():
    img = Image.new("RGB", (W * SS, H * SS), BG)
    o = O(img, None, None, SS, None, dscale=1.0, fs=1.25)
    S, ld, td = o.S, o.ld, o.td
    rx0, ry0, rx1, ry1 = P["road"]
    ry = (ry0 + ry1) / 2
    # 中正紀念堂（綠地）
    x0, y0, x1, y1 = P["park"]
    ld.rounded_rectangle([S(x0), S(y0), S(x1), S(y1)], radius=S(26), fill=PARK + (255,))
    o.halo_text((S((x0 + x1) / 2), S((y0 + y1) / 2)), "中正紀念堂", 26, True, (70, 90, 60))
    # 羅斯福路：灰底＋綠線（地下）；11-25 john：公車道不要顏色、捷運線細一點
    ld.rounded_rectangle([S(rx0), S(ry0), S(rx1), S(ry1)], radius=S(8), fill=ROAD + (255,), outline=ROAD_E + (255,), width=int(S(2)))
    ld.line([S(rx0 + 8), S(ry), S(rx1 - 8), S(ry)], fill=(255, 255, 255, 255), width=int(S(13)))
    ld.line([S(rx0 + 8), S(ry), S(rx1 - 8), S(ry)], fill=GREEN + (255,), width=int(S(8)))
    o.halo_text((S(380), S(ry1 + 28)), "羅斯福路公車專用道（羅斯福路幹線等）", 19, True, NAVY, anchor="lm")
    # 紅線往上（台大醫院、台北車站），橘線在古亭往上一段
    cx, cy = P["cks"]
    nx = P["ntuh"][0]
    red = [(cx, cy), (cx, 600), (nx, 450), (nx, P["tpe"][1] - 90)]
    o.poly_line(ld, [(S(x), S(y)) for x, y in red], (255, 255, 255, 255), 13)
    o.poly_line(ld, [(S(x), S(y)) for x, y in red], RED + (255,), 8)
    gx, gy = P["gt"]
    # 橘線往東北轉到右邊（往東門）；不要直直往上，免得看起來像門市卡片的引線（11-26 門市卡片改金框後會混淆）
    org = [(gx, gy), (gx, 590), (gx + 45, 548), (1170, 548)]
    o.poly_line(ld, [(S(x), S(y)) for x, y in org], (255, 255, 255, 255), 13)
    o.poly_line(ld, [(S(x), S(y)) for x, y in org], ORANGE + (255,), 8)
    o.halo_text((S(1170), S(574)), "橘線往東門 →", 16, True, (196, 132, 0), anchor="rm")
    # 站
    box = {}                                        # 11-25 john：台北捷運站圖示；中正紀念堂、古亭插在 3 號、6 號出口
    for key, at, big, num in (("cks", "exit3", True, "3"), ("gt", "exit6", True, "6"), ("ntuh", "ntuh", False, None), ("tpe", "tpe", True, None)):
        x, y = P[at]
        box[key] = o.mrt_pin((S(x), S(y)), big, num)
    top = lambda k: ((box[k][0] + box[k][2]) / 2, box[k][1])
    # 步行虛線（門市這側人行道）
    def walk(xa, xb, text):
        y = P["walk_y"]
        for t in range(int(xa), int(xb), 14):
            td.ellipse([S(t - 3.5), S(y - 3.5), S(t + 3.5), S(y + 3.5)], fill=GOLD_D)
        o.halo_text((S((xa + xb) / 2), S(y - 24)), text, 21, True, GOLD_D)
    walk(P["exit3"][0] + 68, P["store"][0] - 30, f"步行 {F['cks3_min']} 分鐘")
    walk(P["store"][0] + 30, P["exit6"][0] - 34, f"步行 {F['gt6_min']} 分鐘")
    # 兩端
    o.halo_text((S(26), S(ry0 - 22)), f"← 小南門・和平院區 {F['hp_stops']} 站", 16, True, GREEN, anchor="lm")
    o.halo_text((S(1170), S(ry0 - 22)), "往新店 →", 17, True, GREEN, anchor="rm")
    # 卡片（11-25 john：卡片不要離太遠、引線要看得出接到哪 → 卡片貼近、引線用主色接到站牌／圖示）
    c = P["cards"]
    o.card(top("cks"), *c["cks"], PR.card_rows("cks", True), accent=RED, target=box["cks"])
    o.card(top("gt"), *c["gt"], PR.card_rows("gt", True), accent=GREEN, target=box["gt"])
    o.card(top("ntuh"), *c["ntuh"], PR.card_rows("ntuh", True), accent=TEAL, target=box["ntuh"])
    o.card(top("tpe"), *c["tpe"], [("p", [("R10", RED), ("BL12", BLUE)], "台北車站", 24, True, INK),
                                    ("t", f"紅線 {F['tpe_stops']} 站｜轉台鐵・高鐵・機場捷運", 18, False, MUTED)], accent=RED, target=box["tpe"])
    for key, icon, acc in (("fy", "H", TEAL),):
        x, y = P[key]
        o.card(P[key], *c[key], PR.card_rows(key, True), accent=acc, target=(x - 17, y - 17, x + 17, y + 17))
        o.icon_box(P[key], icon, 34)
    top_ = o.pin(P["store"], 1.25)                  # 11-26 紅色圖釘＋官網標誌
    o.store_card(top_, *c["store"], PR.card_rows("store", False), target=o.pin_rect)
    # 標題（右上）
    td.text((S(1170), S(40)), "交通簡圖", font=o.f(20, True), fill=GOLD_D, anchor="rt")
    td.text((S(1170), S(76)), "韻譯助聽器 睿聲中正門市", font=o.f(26, True), fill=INK, anchor="rt")
    td.text((S(1170), S(1170)), "示意圖・未依實際比例｜步行時間為約略值", font=o.f(14), fill=(120, 120, 120), anchor="rs")
    img = o.finish()
    # 11-26 拿掉南昌路後下方空了一大塊 → 內容（y 0～1000）整塊往下移 SHIFT_Y，上下留白平均；右下角註記不動
    sy = int(SS * P["shift_y"])
    body = img.crop((0, 0, W * SS, 1000 * SS))
    img.paste(Image.new("RGB", (W * SS, sy), BG), (0, 0))
    img.paste(body, (0, sy))
    os.makedirs(OUT, exist_ok=True)
    fin = img.resize((W, H), Image.LANCZOS)
    for ext, kw in (("png", {"optimize": True}), ("webp", {"quality": 90, "method": 6}), ("jpg", {"quality": 92})):
        fin.save(f"{OUT}/schematic.{ext}", **kw)
    json.dump({"name": "schematic", "size": [W, H], "ss": SS, "layout": P, "facts": F,
               "note": "手排的示意圖（不是地理比例）；文字數字來自 presets.FACTS"}, open(f"{OUT}/schematic_params.json", "w"), ensure_ascii=False, indent=1)
    print("→", OUT)


if __name__ == "__main__":
    main()
