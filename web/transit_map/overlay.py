"""交通圖疊加層：捷運線、羅斯福路公車專用道、步行路線、站點、醫院、門市標記、說明卡、圖例、來源標示。
座標單位：設計稿以成品 2400×1350 的像素寫，畫在 SS 倍大圖上再縮小（反鋸齒）。"""
import math

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

import metro
import walk

FB, FR = "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc", "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc"
RED, GREEN, ORANGE, BLUE = (227, 0, 44), (0, 134, 89), (248, 182, 28), (0, 112, 189)
NAVY, GOLD, GOLD_D, INK, MUTED = (8, 83, 165), (220, 170, 16), (176, 132, 0), (34, 34, 34), (100, 100, 100)
TEAL = (30, 140, 135)
PIN_RED = "#EE2A1B"            # 門市圖釘（比捷運紅線 #E3002C 偏橘、亮一點，並排時分得出來）
BROWN = (196, 98, 45)
LINES = {"R": (RED, lambda n: n in ("淡水信義線",) or "淡水線-信義線" in n),
         "G": (GREEN, lambda n: "松山新店線" in n or n in ("松山 => 台電大樓", "台電大樓 => 松山")),
         "O": (ORANGE, lambda n: "中和新蘆線" in n),
         "BL": (BLUE, lambda n: n == "南港-板橋-土城線")}
CODE_COL = {"R": RED, "G": GREEN, "O": ORANGE, "BL": BLUE}
LINE_W = {"R": 7, "G": 7, "O": 7, "BL": 6}      # 捷運線寬（設計稿 px，再乘 lw）；11-25 john 要細一點（原 11／9／8）


class O:
    def __init__(self, img, cam, d, ss, enu, dscale=1.0, fs=1.2, lw=1.0):
        """dscale＝成品寬／設計稿寬（設計稿座標乘上它才是成品像素）；fs＝字級倍率；lw＝地圖線條粗細倍率。"""
        self.base, self.cam, self.d, self.ss, self.enu = img, cam, d, ss, enu
        self.u, self.fs, self.lw = ss * dscale, fs, lw
        self.W, self.H = img.size
        self.lines = Image.new("RGBA", img.size, (0, 0, 0, 0))
        self.shadow = Image.new("RGBA", img.size, (0, 0, 0, 0))
        self.top = Image.new("RGBA", img.size, (0, 0, 0, 0))
        self.ld, self.sd, self.td = ImageDraw.Draw(self.lines), ImageDraw.Draw(self.shadow), ImageDraw.Draw(self.top)

    # ---------- 小工具 ----------
    def f(self, sz, bold=False):
        return ImageFont.truetype(FB if bold else FR, max(6, int(sz * self.u * self.fs)), index=3)

    def P(self, lonlat, z=0.0):
        return self.cam.p(*self.enu(*lonlat), z)

    def S(self, v):
        return v * self.u

    def poly_line(self, dr, pts, col, w, round_ends=True):
        w = max(1, int(self.S(w) * self.lw))
        dr.line(pts, fill=col, width=w, joint="curve")
        if round_ends:
            for x, y in (pts[0], pts[-1]):
                dr.ellipse([x - w / 2, y - w / 2, x + w / 2, y + w / 2], fill=col)

    def text_w(self, s, fnt):
        return self.td.textlength(s, font=fnt)

    def pill(self, x, y, code, col, sz=15):
        """站碼小膠囊（例 R08），回傳寬度（設計像素）。"""
        fnt = self.f(sz, True)
        tw = self.text_w(code, fnt) / self.u
        w, h = tw + 12, sz * self.fs + 8
        self.td.rounded_rectangle([self.S(x), self.S(y), self.S(x + w), self.S(y + h)], radius=self.S(h / 2), fill=col)
        self.td.text((self.S(x + w / 2), self.S(y + h / 2)), code, font=fnt, fill="white", anchor="mm")
        return w

    STYLES = {   # 11-26 john「文字方塊都優化一下」：分三級，門市最重、捷運站／公車次之、醫院和遠的站最輕
        "main": dict(pad=14, bar=6, radius=10, bg=(255, 255, 255, 250), border=(222, 218, 208, 255), shadow=60, lead=3.0),
        "minor": dict(pad=10, bar=4, radius=8, bg=(255, 255, 255, 238), border=(226, 222, 212, 255), shadow=35, lead=2.2),
        "store": dict(pad=18, bar=0, radius=12, bg=NAVY + (255,), border=None, shadow=90, lead=3.2),
    }

    def _row_size(self, r):
        """一列的 (寬, 高)（設計稿 px）。"""
        if r[0] == "t":
            _, s, sz, b, c = r
            return self.text_w(s, self.f(sz, b)) / self.u, sz * self.fs * 1.45
        if r[0] == "r":                                   # 同一列不同字級／顏色：[(字, 字級, 粗, 色)…]
            segs = r[1]
            return (sum(self.text_w(t, self.f(sz, b)) / self.u for t, sz, b, _ in segs),
                    max(sz for _, sz, _, _ in segs) * self.fs * 1.45)
        _, codes, s, sz, b, c = r
        pw = sum(self.text_w(cd, self.f(14, True)) / self.u + 12 + 5 for cd, _ in codes)
        return pw + 4 + self.text_w(s, self.f(sz, b)) / self.u, max(sz * self.fs * 1.45, 14 * self.fs + 13)

    def card(self, anchor, dx, dy, rows, accent=None, leader=True, pad=None, minw=0, target=None, style="main", lead_col=None):
        """說明卡。anchor＝設計稿像素 (x, y)；dx/dy＝卡片左上角相對 anchor；rows＝[(類型, 內容…)]。
        類型：("t", 文字, 字級, 粗, 顏色)、("p", [(碼, 色)…], 文字, 字級, 粗, 顏色)、("r", [(字, 字級, 粗, 色)…])。
        target＝引線要接到的框 (x0, y0, x1, y1)（站牌、圖示）；沒給就接到 anchor 點並畫圓點。style＝main／minor／store。"""
        st = O.STYLES[style]
        pad = st["pad"] if pad is None else pad
        ax, ay = anchor
        x, y = ax + dx, ay + dy
        sizes = [self._row_size(r) for r in rows]
        widths, heights = [w_ for w_, _ in sizes], [h_ for _, h_ in sizes]
        bar = st["bar"] if accent else 0
        w = max(max(widths), minw) + pad * 2 + bar
        h = sum(heights) + pad * 2 - 4
        S = self.S
        if leader:
            # 11-25 john：「黑線不容易看出接到哪裡」→ 引線用卡片主色＋白邊，從卡片最近的邊直接接到目標框最近的邊
            tx0, ty0, tx1, ty1 = target or (ax, ay, ax, ay)

            def span(a0, a1, b0, b1):          # 兩段區間：重疊就取重疊中點（引線變水平／垂直），不重疊就取相對的兩端
                lo, hi = max(a0, b0), min(a1, b1)
                if lo <= hi:
                    m = (lo + hi) / 2
                    return m, m
                return (a0, b1) if b1 < a0 else (a1, b0)
            cx, ex = span(x + 8, x + w - 8, tx0, tx1)
            cy, ey = span(y + 8, y + h - 8, ty0, ty1)
            col = lead_col or accent or (70, 70, 70)
            seg = [S(cx), S(cy), S(ex), S(ey)]
            self.td.line(seg, fill=(255, 255, 255, 240), width=int(S(st["lead"] + 3.5)))
            self.td.line(seg, fill=col, width=int(S(st["lead"])))
            if target is None:
                self.td.ellipse([S(ex - 7), S(ey - 7), S(ex + 7), S(ey + 7)], fill=(255, 255, 255, 250))
                self.td.ellipse([S(ex - 4.8), S(ey - 4.8), S(ex + 4.8), S(ey + 4.8)], fill=col)
        rad = st["radius"]
        self.sd.rounded_rectangle([S(x + 1), S(y + 4), S(x + w + 1), S(y + h + 4)], radius=S(rad), fill=(0, 0, 0, st["shadow"]))
        if accent:                                 # 左邊色條：整張先畫主色，再把右邊蓋白（色條和圓角接得乾淨）
            self.td.rounded_rectangle([S(x), S(y), S(x + w), S(y + h)], radius=S(rad), fill=accent)
            self.td.rounded_rectangle([S(x + bar), S(y), S(x + w), S(y + h)], radius=S(rad), fill=st["bg"])
            self.td.rectangle([S(x + bar), S(y), S(x + bar + rad), S(y + h)], fill=st["bg"])
            if st["border"]:
                self.td.rounded_rectangle([S(x), S(y), S(x + w), S(y + h)], radius=S(rad), outline=st["border"], width=max(1, int(S(1))))
                self.td.rounded_rectangle([S(x), S(y), S(x + bar + rad), S(y + h)], radius=S(rad), fill=accent)
                self.td.rectangle([S(x + bar), S(y + 0.5), S(x + bar + rad), S(y + h - 0.5)], fill=st["bg"])
        else:
            self.td.rounded_rectangle([S(x), S(y), S(x + w), S(y + h)], radius=S(rad), fill=st["bg"],
                                      outline=st["border"], width=max(1, int(S(1))) if st["border"] else 0)
        cy = y + pad - 2
        for r, hh in zip(rows, heights):
            tx = x + pad + bar
            if r[0] == "t":
                _, s_, sz, b, c = r
                self.td.text((S(tx), S(cy + hh / 2)), s_, font=self.f(sz, b), fill=c, anchor="lm")
            elif r[0] == "r":
                for t, sz, b, c in r[1]:
                    fnt = self.f(sz, b)
                    self.td.text((S(tx), S(cy + hh / 2)), t, font=fnt, fill=c, anchor="lm")
                    tx += self.text_w(t, fnt) / self.u
            else:
                _, codes, s_, sz, b, c = r
                for cd, col in codes:
                    tx += self.pill(tx, cy + hh / 2 - (14 * self.fs + 8) / 2, cd, col, 14) + 5
                self.td.text((S(tx + 4), S(cy + hh / 2)), s_, font=self.f(sz, b), fill=c, anchor="lm")
            cy += hh
        return (x, y, w, h)

    def roundel(self, xy, cols, r=11, big=False):
        x, y = xy
        r = self.S(r + (4 if big else 0))
        if len(cols) > 1:
            self.td.ellipse([x - r, y - r, x + r, y + r], fill="white", outline=(40, 40, 40), width=int(self.S(4.5)))
        else:
            self.td.ellipse([x - r, y - r, x + r, y + r], fill="white", outline=cols[0], width=int(self.S(4.5)))

    _MARK = None

    def mrt_pin(self, xy, big=False, num=None):
        """台北捷運站圖示（白底圓角牌＋官方標誌，下方尖角指到車站位置）。xy＝SS 像素；回傳牌子的框（設計稿像素 x0, y0, x1, y1）。
        num＝出口號碼（11-25 john：「直接把捷運標誌標在中正紀念堂3號和古亭6號」），畫在牌子右邊的深色小方塊，不動標誌本身。
        標誌：ref/mrt_mark.png（Wikimedia Commons，公眾領域、臺北捷運公司商標，只用來標示車站位置）。"""
        if O._MARK is None:
            import os
            O._MARK = Image.open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "ref/mrt_mark.png")).convert("RGBA")
        S = self.S
        x, y = xy[0] / self.u, xy[1] / self.u
        w = 44 if big else 34
        h = w * 0.82
        tail = 9 if big else 7
        bx0, by1 = x - w / 2, y - tail
        by0 = by1 - h
        x1 = bx0 + w
        if num:
            ns = h * 0.78
            nx0, ny0 = bx0 + w + 3, by0 + (h - ns) / 2
            self.sd.rounded_rectangle([S(nx0 + 1), S(ny0 + 3), S(nx0 + ns + 1), S(ny0 + ns + 3)], radius=S(5), fill=(0, 0, 0, 80))
            self.td.rounded_rectangle([S(nx0), S(ny0), S(nx0 + ns), S(ny0 + ns)], radius=S(5), fill=(50, 50, 50, 255),
                                      outline=(255, 255, 255, 255), width=max(1, int(S(1.6))))
            self.td.text((S(nx0 + ns / 2), S(ny0 + ns / 2 + 0.5)), str(num), font=self.f(ns * 0.62 / self.fs, True), fill="white", anchor="mm")
            x1 = nx0 + ns
        self.sd.rounded_rectangle([S(bx0 + 1), S(by0 + 3), S(bx0 + w + 1), S(by1 + 3)], radius=S(w * 0.22), fill=(0, 0, 0, 85))
        self.td.polygon([(S(x - tail * 0.9), S(by1 - 1)), (S(x + tail * 0.9), S(by1 - 1)), (S(x), S(y))], fill=(255, 255, 255, 255),
                        outline=(150, 150, 150, 255))
        self.td.rounded_rectangle([S(bx0), S(by0), S(bx0 + w), S(by1)], radius=S(w * 0.22), fill=(255, 255, 255, 255),
                                  outline=(165, 165, 165, 255), width=max(1, int(S(1.2))))
        self.td.polygon([(S(x - tail * 0.9 + 1.2), S(by1 - 2)), (S(x + tail * 0.9 - 1.2), S(by1 - 2)), (S(x), S(y - 1.6))], fill=(255, 255, 255, 255))
        mw = w * 0.74
        mk = O._MARK.resize((max(1, int(S(mw))), max(1, int(S(mw) * O._MARK.height / O._MARK.width))), Image.LANCZOS)
        self.top.alpha_composite(mk, (int(S(x) - mk.width / 2), int(S((by0 + by1) / 2) - mk.height / 2)))
        return (bx0, by0, x1, by1)

    def halo_text(self, xy, s, sz, bold=True, col=INK, anchor="mm"):
        self.td.text(xy, s, font=self.f(sz, bold), fill=col, anchor=anchor, stroke_width=int(self.S(3)), stroke_fill=(255, 255, 255, 235))

    # ---------- 主流程 ----------
    def draw(self, opt=None):
        opt = opt or {}
        d, cam, S = self.d, self.cam, self.S
        rail = {r["id"]: r for r in d["rail"]}
        # 11-25 john：「一條就好不要分叉」→ 上下行兩軌合成一條中心線；「捷運路線細一點」；「公車道不要顏色」→ 不畫公車道色帶
        geo = {}
        for code, (col, ok) in LINES.items():
            ids = set()
            for rt in d["routes"]:
                if rt["ref"] == code and ok(rt["name"] or ""):
                    ids |= {w for w in rt["ways"] if w in rail and rail[w]["rw"] == "subway"}
            geo[code] = [cam.pa(c) for c in metro.centerlines([rail[w]["xy"] for w in sorted(ids)])]
        # 不同線在同一走廊並行時並排（紅＋橘到東門、綠＋橘在古亭），不互相蓋住
        placed = []
        for code in ("R", "G", "O", "BL"):
            wpx = S(LINE_W[code]) * self.lw
            geo[code] = [metro.separate(p, wpx, placed, gap=S(1.5) * self.lw, ramp=S(28)) for p in geo[code]]
            placed += [(q, wpx) for q in geo[code]]
        self.metro_geo = geo
        for code in ("R", "G", "O", "BL"):                 # 白色描邊先畫完，交叉處才乾淨
            for p in geo[code]:
                self.poly_line(self.ld, [tuple(q) for q in p], (255, 255, 255, 235), LINE_W[code] + 4)
        for code in ("BL", "O", "G", "R"):
            for p in geo[code]:
                self.poly_line(self.ld, [tuple(q) for q in p], CODE_COL[code] + (255,), LINE_W[code])

        # 步行距離（羅斯福路上的不畫虛線，免得蓋住綠線和公車道；只畫離開大路的兩條）
        G = walk.graph(d)
        self.walks = {}
        for k, ll in {"mk": (121.51823, 25.03234), "cks3": (121.51891, 25.03218), "gt6": (121.52229, 25.02755), "fy": (121.5185, 25.0291)}.items():
            path, m = walk.route(G, (0.0, 0.0), self.enu(*ll))
            self.walks[k] = m
            if k == "fy" and opt.get("walk_fy", True):
                self.dots(cam.pa(path), TEAL)
        # 南昌路商圈：暖色帶（南昌路一段＋二段北段）
        for r in (d["roads"] if opt.get("nanchang", False) else []):    # 11-26 john：商圈都不要了（預設不畫）
            if r["name"] in ("南昌路一段", "南昌路二段") and r["hw"] != "service":
                xy = [p for p in r["xy"]]
                if min(p[1] for p in xy) > self.enu(121.52, 25.0262)[1]:
                    self.poly_line(self.ld, [tuple(q) for q in cam.pa(xy)], BROWN + (150,), 15)
        return self

    def dots(self, pts, col, step=9):
        S = self.S
        seg = np.cumsum(np.r_[0, np.hypot(*np.diff(pts, axis=0).T)])
        for t in np.arange(0, seg[-1], S(step)):
            i = min(np.searchsorted(seg, t, side="right") - 1, len(pts) - 2)
            a = (t - seg[i]) / max(seg[i + 1] - seg[i], 1e-6)
            x, y = pts[i] + (pts[i + 1] - pts[i]) * a
            self.ld.ellipse([x - S(4.4), y - S(4.4), x + S(4.4), y + S(4.4)], fill=(255, 255, 255, 240))
            self.ld.ellipse([x - S(3), y - S(3), x + S(3), y + S(3)], fill=col + (255,))

    # ---------- 標記 ----------
    def D(self, lonlat, z=0.0):
        """經緯度 → 成品像素。"""
        x, y = self.P(lonlat, z)
        return x / self.u, y / self.u

    def icon_box(self, xy, kind, sz=26):
        """醫院 H、公車、市場、出口號碼等方形小圖示（成品像素中心）。"""
        x, y = xy
        S = self.S
        col = {"H": TEAL, "bus": NAVY, "shop": BROWN}.get(kind, (55, 55, 55))
        self.sd.rounded_rectangle([S(x - sz / 2 + 1), S(y - sz / 2 + 3), S(x + sz / 2 + 1), S(y + sz / 2 + 3)], radius=S(6), fill=(0, 0, 0, 80))
        self.td.rounded_rectangle([S(x - sz / 2), S(y - sz / 2), S(x + sz / 2), S(y + sz / 2)], radius=S(6), fill=col, outline="white", width=int(S(2)))
        if kind == "H":
            self.td.text((S(x), S(y + 0.5)), "H", font=self.f(sz * 0.62, True), fill="white", anchor="mm")
        elif kind == "bus":
            u = sz / 26
            self.td.rounded_rectangle([S(x - 7 * u), S(y - 8 * u), S(x + 7 * u), S(y + 6 * u)], radius=S(2.5 * u), fill="white")
            self.td.rectangle([S(x - 5 * u), S(y - 6 * u), S(x + 5 * u), S(y - 1 * u)], fill=col)
            for sx in (-4, 4):
                self.td.ellipse([S(x + sx * u - 1.6 * u), S(y + 2 * u), S(x + sx * u + 1.6 * u), S(y + 5.2 * u)], fill=col)
            for sx in (-4.5, 4.5):
                self.td.rectangle([S(x + sx * u - 1.3 * u), S(y + 6 * u), S(x + sx * u + 1.3 * u), S(y + 8.5 * u)], fill="white")
        elif kind == "shop":                       # 提籃
            u = sz / 26
            self.td.polygon([(S(x - 8 * u), S(y - 2 * u)), (S(x + 8 * u), S(y - 2 * u)), (S(x + 6 * u), S(y + 7 * u)), (S(x - 6 * u), S(y + 7 * u))], fill="white")
            self.td.arc([S(x - 5 * u), S(y - 9 * u), S(x + 5 * u), S(y + 1 * u)], 180, 360, fill="white", width=int(S(2 * u)))
        else:
            self.td.text((S(x), S(y + 0.5)), kind, font=self.f(sz * 0.62, True), fill="white", anchor="mm")

    _STORE_LOGO = None

    def _logo_svg(self):
        import os
        import re
        if O._STORE_LOGO is None:
            src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "ref/store_logo_mark.svg")).read()
            O._STORE_LOGO = re.sub(r"^<svg[^>]*>|</svg>\s*$", "", src.strip())
        return O._STORE_LOGO

    def logo_img(self, size):
        """官網標誌（ref/store_logo_mark.svg）→ RGBA，邊長 size 設計稿 px。"""
        import io

        import cairosvg
        px = max(1, int(self.S(size)))
        svg = f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 48 48">{self._logo_svg()}</svg>'
        return Image.open(io.BytesIO(cairosvg.svg2png(bytestring=svg.encode(), output_width=px, output_height=px))).convert("RGBA")

    def store_card(self, anchor, dx, dy, rows, target=None):
        """門市說明卡（11-26 john：圖示放進圖釘、文字方塊優化、整張圖要有焦點）：官網藏青底＋白字，
        小字「韻譯助聽器」用金色；全圖只有這一張深色卡片，一眼就看到。引線藏青。"""
        remap = {INK: (255, 255, 255), MUTED: (206, 222, 242), GOLD_D: (246, 200, 64)}
        rows = [(r[0], r[1], r[2], r[3], remap.get(r[4], r[4])) if r[0] == "t" else r for r in rows]
        return self.card(anchor, dx, dy, rows, accent=None, target=target, style="store", lead_col=NAVY)


    def pin(self, xy, scale=1.0, halo=True):
        """門市圖釘：紅色圓頭＋細長針（參考 pixtastock 109349972 的樣式自己畫），
        11-26 john「把 icon 做到圖釘中」→ 圓頭裡放官網耳朵標誌（ref/store_logo_mark.svg，藏青圓底），外圈紅、中間細白圈。
        尖端在 xy（設計稿像素）。回傳頭頂 (x, y)；self.pin_rect＝圓頭的框（門市卡片的引線接到這裡）。"""
        import io

        import cairosvg
        x, y = xy
        S = self.S
        pw = 60 * scale                          # 圖釘寬（設計稿 px）；viewBox 64×112
        u = pw / 64
        ph = 112 * u
        se = getattr(self.cam, "se", 0.67) if self.cam else 0.67
        shape = ('<path d="M25.5 50 L32 108 L38.5 50 Z"/>'
                 '<circle cx="32" cy="30" r="28"/>')
        body = f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 112">
<g fill="#ffffff" stroke="#ffffff" stroke-width="6" stroke-linejoin="round">{shape}</g>
<g fill="{PIN_RED}">{shape}</g>
<circle cx="32" cy="30" r="21.5" fill="#ffffff"/>
<g transform="translate(12.5 10.5) scale(0.8125)">{self._logo_svg()}</g>
</svg>'''
        png = cairosvg.svg2png(bytestring=body.encode(), output_width=max(1, int(S(pw))), output_height=max(1, int(S(ph))))
        im = Image.open(io.BytesIO(png)).convert("RGBA")
        ox, oy = int(S(x - pw / 2)), int(S(y - ph * 108 / 112))   # 針尖（viewBox y=108）對準 xy
        if halo:                                 # 針插進地面的小影子
            r0 = 9 * scale
            self.sd.ellipse([S(x - r0), S(y - r0 * se * 0.8), S(x + r0), S(y + r0 * se * 0.8)], fill=(0, 0, 0, 120))
        sh = Image.new("RGBA", im.size, (0, 0, 0, 0))
        sh.putalpha(im.getchannel("A").point(lambda a: a * 90 // 255))
        self.shadow.alpha_composite(sh, (ox + int(S(5)), oy + int(S(6))))
        self.top.alpha_composite(im, (ox, oy))
        top = y - ph * 108 / 112
        cy, r = top + 30 * u, 31 * u
        self.pin_rect = (x - r, cy - r, x + r, cy + r)
        return (x, top)

    def finish(self):
        img = self.base.convert("RGBA")
        img.alpha_composite(self.lines)
        img.alpha_composite(self.shadow.filter(ImageFilter.GaussianBlur(self.S(7))))
        img.alpha_composite(self.top)
        return img.convert("RGB")
