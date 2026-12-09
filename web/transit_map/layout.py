"""把 presets.py 某個版本的設定畫成標記、說明卡、標題、圖例、指北、資料來源。"""
import math

from overlay import BLUE, BROWN, GOLD, GOLD_D, GREEN, INK, MUTED, NAVY, ORANGE, RED, TEAL
import presets as PR

ST = {  # 站名: (地點鍵, [(碼, 色)], 大站)
    "中正紀念堂": ("中正紀念堂站", [("R08", RED), ("G10", GREEN)], True),
    "古亭": ("古亭站", [("G09", GREEN), ("O05", ORANGE)], True),
    "台大醫院": ("台大醫院站", [("R09", RED)], False),
    "台北車站": ("台北車站", [("R10", RED), ("BL12", BLUE)], True),
    "小南門": ("小南門站", [("G11", GREEN)], False),
    "東門": ("東門站", [("R07", RED), ("O06", ORANGE)], False),
    "西門": ("西門站", [("G12", GREEN), ("BL11", BLUE)], False),
    "善導寺": ("善導寺站", [("BL13", BLUE)], False),
}
PIN_AT = {"中正紀念堂站": ("中正紀念堂站3號出口", "3"), "古亭站": ("古亭站6號出口", "6")}   # 站牌改插在出口，旁邊標出口號碼
LEGEND = {"mrt": ("mrt", None, "捷運站"), "R": ("line", RED, "淡水信義線（紅線）"), "G": ("line", GREEN, "松山新店線（綠線）"), "O": ("line", ORANGE, "中和新蘆線（橘線）"),
          "BL": ("line", BLUE, "板南線（藍線）"), "bus": ("icon", "bus", "公車（羅斯福路公車專用道）"), "nanchang": ("band2", BROWN, "南昌路商圈"),
          "walk_fy": ("dots", TEAL, "步行到婦幼院區")}


def xy(o, v, axis):
    """負值＝從右邊／下面算。"""
    size = (o.W if axis == 0 else o.H) / o.u
    return size + v if v < 0 else v


def annotate(o, p):
    D, W, H = o.D, o.W / o.u, o.H / o.u
    L = PR.PLACES
    inside = lambda x, y, m=10: m < x < W - m and m < y < H - m
    # 站點（11-25 john：中正紀念堂站、古亭站的捷運標誌直接標在 3 號、6 號出口）
    pin_box = {}                                   # 站牌的框（站的說明卡引線接到這裡）
    pin_anchor = {}                                # 卡片位移的基準點＝站牌上緣中間
    for n, (k, codes, big) in ST.items():
        loc, num = PIN_AT.get(k, (k, None))
        x, y = D(L[loc])
        if not inside(x, y):
            continue
        pin_box[k] = o.mrt_pin(o.P(L[loc]), big, num)
        pin_anchor[k] = (x, pin_box[k][1])
        if p["minor_stations"] and not big and n not in ("台大醫院", "善導寺") and n + "站" not in p.get("hide", []):
            o.halo_text((o.S(x), o.S(y + 20)), n + "站", 17, True, INK)
    # 地標小字
    for name, ll, sz in PR.LANDMARKS_ALL:
        if name in p["labels"]:
            x, y = D(p.get("label_at", {}).get(name, ll))
            if inside(x, y, 40):
                o.halo_text((o.S(x), o.S(y)), name, sz, True, (70, 70, 70))
    # 說明卡（門市最後畫，壓在最上面）；有圖示的先畫卡片和引線、再畫圖示蓋在引線端點上
    for key, (dx, dy) in p["cards"].items():
        if key == "store":
            continue
        k, z, icon = PR.ANCHOR[key]
        sty = PR.CARD_STYLE.get(key, "main")
        if k in pin_box:
            o.card(pin_anchor[k], dx, dy, PR.card_rows(key, p["short"]), accent=PR.ACCENT[key], target=pin_box[k], style=sty)
            continue
        ax, ay = D(L[k], z)
        isz = 30 if icon == "bus" else 28
        box = (ax - isz / 2, ay - isz / 2, ax + isz / 2, ay + isz / 2) if icon else None
        o.card((ax, ay), dx, dy, PR.card_rows(key, p["short"]), accent=PR.ACCENT[key], target=box, style=sty)
        if icon:
            o.icon_box((ax, ay), icon, isz)
    # 邊緣註記（例：往台北車站的箭頭）
    for nt in p.get("notes", []):
        note(o, **nt)
    tip = D(L["store_top"], PR.STORE_PIN_Z)        # 門市不畫大樓時針尖在地面（presets.STORE_BUILDING）
    top = o.pin(tip, p.get("pin", 1.4))             # 門市只剩圖示（不畫大樓）→ 大頭針放大（原 1.15）
    if "store" in p["cards"]:
        dx, dy = p["cards"]["store"]
        o.store_card(top, dx, dy, PR.card_rows("store", p["short"]), target=o.pin_rect)   # 門市卡片：特別款


def note(o, text, x, y, arrow=None, sz=18, col=INK, accent=RED):
    """畫面邊緣的小提示框；arrow＝箭頭角度（度，0＝往右、90＝往上）。"""
    S = o.S
    x, y = xy(o, x, 0), xy(o, y, 1)
    fnt = o.f(sz, True)
    tw = o.td.textlength(text, font=fnt) / o.u
    aw = 26 if arrow is not None else 0
    w, h = tw + 28 + aw, sz * o.fs * 1.5 + 14
    o.sd.rounded_rectangle([S(x + 2), S(y + 4), S(x + w + 2), S(y + h + 4)], radius=S(h / 2), fill=(0, 0, 0, 60))
    o.td.rounded_rectangle([S(x), S(y), S(x + w), S(y + h)], radius=S(h / 2), fill=(255, 255, 255, 245), outline=accent, width=int(S(2.5)))
    if arrow is not None:
        cx, cy, r = x + 14 + 9, y + h / 2, 9
        a = math.radians(arrow)
        ux, uy = math.cos(a), -math.sin(a)
        px, py = -uy, ux
        pts = [(cx + ux * r, cy + uy * r), (cx - ux * r * 0.6 + px * r * 0.75, cy - uy * r * 0.6 + py * r * 0.75),
               (cx - ux * r * 0.25, cy - uy * r * 0.25), (cx - ux * r * 0.6 - px * r * 0.75, cy - uy * r * 0.6 - py * r * 0.75)]
        o.td.polygon([(S(a_), S(b_)) for a_, b_ in pts], fill=accent)
    o.td.text((S(x + 14 + aw), S(y + h / 2)), text, font=fnt, fill=col, anchor="lm")


def frame(o, p):
    """標題卡、圖例、指北、資料來源。"""
    S, W, H, td = o.S, o.W / o.u, o.H / o.u, o.td
    t = p.get("title")
    if t:
        rows = {"full": [("交通位置圖", 16, True, GOLD_D), ("韻譯助聽器 睿聲中正門市", 32, True, INK),
                         ("台北市中正區羅斯福路一段105號", 17, False, MUTED),
                         ("捷運紅、綠、橘線環繞・羅斯福路公車幹線・大醫院就在附近", 16, True, NAVY)],
                "short": [("交通位置圖", 16, True, GOLD_D), ("韻譯助聽器 睿聲中正門市", 30, True, INK),
                          ("台北市中正區羅斯福路一段105號", 17, False, MUTED)],
                "tagline": [("韻譯助聽器 睿聲中正門市", 30, True, INK), ("捷運兩站之間・公車到門口", 20, True, NAVY)]}[t["rows"]]
        x, y = xy(o, t["x"], 0), xy(o, t["y"], 1)
        w = 40 + max(td.textlength(s, font=o.f(sz, b)) / o.u for s, sz, b, _ in rows) + 24
        h = 28 + sum(sz * o.fs * 1.5 for _, sz, _, _ in rows) + 6
        o.sd.rounded_rectangle([S(x + 2), S(y + 5), S(x + w + 2), S(y + h + 5)], radius=S(14), fill=(0, 0, 0, 70))
        td.rounded_rectangle([S(x), S(y), S(x + w), S(y + h)], radius=S(14), fill=(255, 255, 255, 248))
        td.rectangle([S(x + 24), S(y + 20), S(x + 64), S(y + 24)], fill=GOLD)
        cy = y + 30
        for s, sz, b, col in rows:
            td.text((S(x + 24), S(cy + sz * o.fs * 0.75)), s, font=o.f(sz, b), fill=col, anchor="lm")
            cy += sz * o.fs * 1.5
    lg = p.get("legend")
    if lg:
        items = [LEGEND[k] for k in lg["items"]]
        step = 26 * o.fs + 3
        lw_ = 80 + max(td.textlength(s, font=o.f(15)) / o.u for _, _, s in items) + 24
        lh = step * len(items) + 18
        lx, ly = xy(o, lg["x"], 0), xy(o, lg["y"], 1)
        if lg["y"] < 0:
            ly = H + lg["y"] - lh
        o.sd.rounded_rectangle([S(lx + 2), S(ly + 4), S(lx + lw_ + 2), S(ly + lh + 4)], radius=S(12), fill=(0, 0, 0, 60))
        td.rounded_rectangle([S(lx), S(ly), S(lx + lw_), S(ly + lh)], radius=S(12), fill=(255, 255, 255, 240))
        for i, (k, col, s) in enumerate(items):
            yy = ly + 9 + step * (i + 0.5)
            if k == "mrt":
                o.mrt_pin((S(lx + 43), S(yy + 13)), False)
            elif k == "line":
                td.line([S(lx + 20), S(yy), S(lx + 66), S(yy)], fill=col, width=int(S(7 if col != BLUE else 6)))
            elif k == "icon":
                o.icon_box((lx + 43, yy), col, 24)
            elif k in ("band", "band2"):
                td.line([S(lx + 20), S(yy), S(lx + 66), S(yy)], fill=col + ((255,) if k == "band" else (150,)), width=int(S(14 if k == "band" else 11)))
            else:
                for j in range(4):
                    cx = lx + 24 + j * 12
                    td.ellipse([S(cx - 4.4), S(yy - 4.4), S(cx + 4.4), S(yy + 4.4)], fill="white", outline=(225, 225, 225))
                    td.ellipse([S(cx - 3.2), S(yy - 3.2), S(cx + 3.2), S(yy + 3.2)], fill=col)
            td.text((S(lx + 80), S(yy)), s, font=o.f(15), fill=INK, anchor="lm")
    if p.get("compass"):
        cx, cy = xy(o, p["compass"][0], 0), xy(o, p["compass"][1], 1)
        r = 30
        hd = math.radians(o.cam_heading)       # 北方在畫面上：x＝−sin(方位)、y＝−cos(方位)×sin(俯角)（往上為負）
        ux, uy = -math.sin(hd), -math.cos(hd) * o.cam.se
        n_ = math.hypot(ux, uy)
        ux, uy = ux / n_, uy / n_
        px, py = -uy, ux
        td.ellipse([S(cx - r), S(cy - r), S(cx + r), S(cy + r)], fill=(255, 255, 255, 235), outline=(200, 200, 200), width=int(S(1.5)))
        tip = (cx + ux * r * 0.78, cy + uy * r * 0.78)
        tail = (cx - ux * r * 0.55, cy - uy * r * 0.55)
        td.polygon([(S(tip[0]), S(tip[1])), (S(cx + px * 9), S(cy + py * 9)), (S(tail[0]), S(tail[1])), (S(cx - px * 9), S(cy - py * 9))], fill=(60, 60, 60))
        td.polygon([(S(tip[0]), S(tip[1])), (S(cx + px * 9), S(cy + py * 9)), (S(cx), S(cy))], fill=RED)
        td.text((S(cx + ux * (r + 14)), S(cy + uy * (r + 14))), "N", font=o.f(16, True), fill=INK, anchor="mm",
                stroke_width=int(S(3)), stroke_fill=(255, 255, 255))
    cr = p.get("credit", "br")
    if cr:
        x, anchor = (W - 24, "rs") if cr == "br" else (24, "ls")
        td.text((S(x), S(H - 18)), PR.FACTS["credit"], font=o.f(14 if W > 1500 else 12), fill=(110, 110, 110),
                anchor=anchor, stroke_width=int(S(2)), stroke_fill=(255, 255, 255, 220))
