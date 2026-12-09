"""睿聲中正門市 交通位置立體圖（11-25 john：整合 4 張 3D 截圖 → 專業交通示意圖；突顯中正紀念堂站、古亭站、羅斯福路公車幹線、
台大醫院／婦幼院區／和平院區等大醫院，有的建築沒 3D 化要注意）。
不拿 Google 截圖改（Google 地圖條款不准改圖／做衍生圖），改用 OpenStreetMap 資料（ODbL，標示來源即可商用）自己畫：
每棟建築都依樓層數拉高（沒寫樓層的給預設），所以不會有「沒 3D 化」的平面區。
用法：.venv/bin/python render.py [--heading 70] [--elev 42] [--w 2400] [--ss 3] [--draft] [--out out/map.png]"""
import argparse
import json
import math
import random

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageOps
from shapely.geometry import LineString, Point, Polygon, MultiPolygon
from shapely.ops import unary_union
from shapely.strtree import STRtree
from shapely.geometry.polygon import orient

STORE = (121.520126, 25.030625)          # 羅斯福路一段 105 號（官網 STORE_GEO）
LAT0 = STORE[1]
KX, KY = 111320 * math.cos(math.radians(LAT0)), 110574


def enu(lon, lat):
    return (lon - STORE[0]) * KX, (lat - STORE[1]) * KY


# ---------- 配色（官網 --gold #dcaa10、--navy #0853a5）----------
C = dict(
    ground=(236, 233, 226), block=(241, 238, 232), road=(255, 255, 255), casing=(216, 211, 202), minor=(250, 249, 246),
    green=(204, 224, 186), green_d=(186, 211, 166), water=(188, 216, 236), plaza=(245, 242, 235),
    roof=(252, 251, 248), wall_l=(228, 225, 219), wall_d=(203, 199, 191), edge=(178, 172, 162),
    h_roof=(214, 236, 234), h_wall_l=(186, 219, 215), h_wall_d=(158, 199, 194), h_edge=(110, 160, 154),
    s_roof=(246, 205, 82), s_wall_l=(220, 170, 16), s_wall_d=(190, 146, 0), s_edge=(140, 104, 0),
    m_roof=(247, 214, 190), m_wall_l=(226, 160, 118), m_wall_d=(196, 122, 80), m_edge=(150, 80, 40),
    cks_roof=(40, 62, 140), cks_roof_d=(28, 44, 104),
    tree=(140, 186, 118), tree_d=(108, 156, 92), tree_s=(170, 190, 150),
    red=(227, 0, 44), green_l=(0, 134, 89), orange=(248, 182, 28), blue=(0, 112, 189), navy=(8, 83, 165), gold=(220, 170, 16),
)
ROAD_W = {"primary": 16, "trunk": 18, "secondary": 13, "tertiary": 10, "unclassified": 7, "residential": 7, "living_street": 6,
          "primary_link": 7, "secondary_link": 7, "tertiary_link": 6, "trunk_link": 7, "pedestrian": 6, "service": 4.5, "busway": 6}
MAJOR = {"primary", "trunk", "secondary", "tertiary", "primary_link", "trunk_link", "secondary_link", "busway"}
MARKET_BLDG = 1157894783                  # 南門大樓（南門市場，羅斯福路一段 8 號）
STORE_BLDG = 469719811                    # 史坦威大樓（門市在 1 樓；OSM 門市座標落在這棟）
CKS_ROOF = 1052759768                    # 中正紀念堂八角攢尖屋頂（38.5～70 m）
CKS_HALL = {1052759757, 1052759759, 1052759768, 1052759756, 1052759769}


def pil_arr(img):
    """PIL 圖 → numpy（tobytes 比 np.asarray 快很多；numpy 2.5＋Pillow 13 的 asarray 會一個一個元素讀）。"""
    return np.frombuffer(img.tobytes(), np.uint8).reshape(img.height, img.width, -1).squeeze()


class Cam:
    def __init__(self, heading, elev, scale, ox=0.0, oy=0.0):
        h = math.radians(heading)
        self.r = (math.cos(h), -math.sin(h))
        self.f = (math.sin(h), math.cos(h))
        self.se, self.ce = math.sin(math.radians(elev)), math.cos(math.radians(elev))
        self.k, self.ox, self.oy = scale, ox, oy

    def depth(self, x, y):
        return x * self.f[0] + y * self.f[1]

    def p(self, x, y, z=0.0):
        xr = x * self.r[0] + y * self.r[1]
        yr = x * self.f[0] + y * self.f[1]
        return (xr * self.k + self.ox, -(yr * self.se + z * self.ce) * self.k + self.oy)

    def pa(self, xy, z=0.0):
        a = np.asarray(xy, dtype=float)
        xr = a[:, 0] * self.r[0] + a[:, 1] * self.r[1]
        yr = a[:, 0] * self.f[0] + a[:, 1] * self.f[1]
        return np.stack([xr * self.k + self.ox, -(yr * self.se + z * self.ce) * self.k + self.oy], 1)


def load():
    d = json.load(open("osm/area.json"))
    tolocal = lambda pts: [enu(*p) for p in pts]
    for b in d["buildings"]:
        b["xy"] = [tolocal(r) for r in b["p"]]
    for k in ("green", "water", "plaza", "hospital_areas"):
        for g in d[k]:
            g["xy"] = [tolocal(r) for r in g["p"]]
    for r in d["roads"] + d["rail"]:
        r["xy"] = tolocal(r["pts"])
    for p in d["poi"]:
        p["xy"] = enu(p["lon"], p["lat"])
    return d


def height(b):
    if b["h"]:
        return max(b["h"], 3)
    if b["lv"]:
        return b["lv"] * 3.3 + 0.8
    a = Polygon(b["xy"][0]).area if len(b["xy"][0]) >= 3 else 0
    return 4 * 3.3 if a > 120 else 3 * 3.3


def polys_of(xy_rings):
    out = []
    for ring in xy_rings:
        if len(ring) >= 3:
            g = Polygon(ring)
            if not g.is_valid:
                g = g.buffer(0)
            if not g.is_empty:
                out.extend(g.geoms if isinstance(g, MultiPolygon) else [g])
    return out


def draw_geom(dr, cam, g, fill, outline=None, width=1, z=0.0):
    """有洞的多邊形（道路網聯集、公園）用遮罩畫，洞才不會被塗滿。"""
    img = dr._image
    m = Image.new("L", img.size, 0)
    md = ImageDraw.Draw(m)
    for p in (g.geoms if hasattr(g, "geoms") else [g]):
        if p.is_empty or p.geom_type != "Polygon":
            continue
        md.polygon([tuple(q) for q in cam.pa(p.exterior.coords, z)], fill=255)
        for hole in p.interiors:
            md.polygon([tuple(q) for q in cam.pa(hole.coords, z)], fill=0)
    img.paste(fill, mask=m)


OUTROOT = "/mnt/hdd/studio/web/transit_map_out"     # 各版本成品＋素材（大檔放硬碟）
DATA_NOTE = {"source": "OpenStreetMap（Geofabrik taiwan-latest.osm.pbf，2026-11-25 下載）", "license": "ODbL，圖上要標「地圖資料 © OpenStreetMap 貢獻者」",
             "bbox": {"S": 25.0185, "W": 121.5020, "N": 25.0510, "E": 121.5320},
             "osm_ids": {"門市大樓（史坦威大樓）": 469719811, "南門大樓（南門市場）": 1157894783, "中正紀念堂屋頂": 1052759768}}


def make_camera(p, W, H, SS):
    from presets import PLACES
    h, e = p["heading"], p["elev"]
    fr = p["frame"]
    if "fit" in fr:
        cam0 = Cam(h, e, 1.0)
        pts = [enu(*(PLACES[n] if isinstance(n, str) else n)) for n in fr["fit"]]
        q = np.array([cam0.p(*v) for v in pts] + [cam0.p(*v, z=60) for v in pts])
        (x0, y0), (x1, y1) = q.min(0), q.max(0)
        mx = fr["mx"][0] * (x1 - x0) + fr["mx"][1]
        my = fr["my"][0] * (y1 - y0) + fr["my"][1]
        x0, x1, y0, y1 = x0 - mx, x1 + mx, y0 - my * fr.get("top", 1.0), y1 + my * fr.get("bottom", 1.0)
        k = min(W / (x1 - x0), H / (y1 - y0))
        cx, cy = (x0 + x1) / 2 + fr.get("shift", (0, 0))[0] * (x1 - x0), (y0 + y1) / 2 + fr.get("shift", (0, 0))[1] * (y1 - y0)
        return Cam(h, e, k, W / 2 - cx * k, H / 2 - cy * k)
    k = fr["scale"] * SS
    c = PLACES[fr["center"]] if isinstance(fr["center"], str) else fr["center"]
    cam0 = Cam(h, e, k)
    cx, cy = cam0.p(*enu(*c))
    at = fr.get("at", (0.5, 0.5))
    return Cam(h, e, k, W * at[0] - cx, H * at[1] - cy)


def render_base(d, cam, W, H, SS):
    """3D 底圖（地面、道路、建築、樹），回傳 RGB 圖。"""
    import presets as PR
    k = cam.k

    def ground_of(sx, sy):                       # 畫面四角回推地面範圍（裁掉看不到的東西）
        xr = (sx - cam.ox) / k
        yr = -(sy - cam.oy) / k / cam.se
        return xr * cam.r[0] + yr * cam.f[0], xr * cam.r[1] + yr * cam.f[1]
    view = Polygon([ground_of(0, -H * 0.3), ground_of(W, -H * 0.3), ground_of(W, H), ground_of(0, H)]).buffer(80)
    BS, BW, BN, BE = 25.0185, 121.5020, 25.0510, 121.5320    # 同 extract.py 的範圍
    view = view.intersection(Polygon([enu(BW, BS), enu(BE, BS), enu(BE, BN), enu(BW, BN)]).buffer(-40))
    img = Image.new("RGB", (W, H), C["ground"])
    dr = ImageDraw.Draw(img)

    # ---------- 地面：綠地、水、廣場（同類先聯集再畫一次）----------
    def cat(items, keep=lambda g: True):
        return [p for g in items if keep(g) for p in polys_of(g["xy"]) if p.intersects(view)]
    plaza = unary_union(cat(d["plaza"]))
    green_all = cat(d["green"], lambda g: g["k"] != "pitch")
    draw_geom(dr, cam, unary_union(green_all), C["green"])
    draw_geom(dr, cam, unary_union(cat(d["green"], lambda g: g["k"] == "pitch")), (196, 222, 176))
    draw_geom(dr, cam, plaza, C["plaza"])
    draw_geom(dr, cam, unary_union(cat(d["water"])), C["water"])
    greens = [p for g in d["green"] if g["k"] in ("park", "garden", "wood", "forest", "scrub")
              for p in polys_of(g["xy"]) if p.intersects(view) and p.area > 300]

    # ---------- 道路（公尺空間加寬 → 投影，寬度才會跟著透視）----------
    cas, fill_major, fill_minor = [], [], []
    for r in d["roads"]:
        if r["tunnel"] in ("yes", "building_passage") or len(r["xy"]) < 2 or r["area"] == "yes":
            continue
        ln = LineString(r["xy"])
        if not ln.intersects(view):
            continue
        w = ROAD_W.get(r["hw"], 6)
        try:
            ln_l = int(str(r["lanes"]).split(";")[0])
            if r["hw"] in MAJOR and ln_l:
                w = max(w * 0.6, ln_l * 3.3 + (1.5 if r["oneway"] == "yes" else 2.5))
        except (TypeError, ValueError):
            pass
        (fill_major if r["hw"] in MAJOR else fill_minor).append(ln.buffer(w / 2, cap_style=1, join_style=1))
        cas.append(ln.buffer(w / 2 + (1.6 if r["hw"] in MAJOR else 0.9), cap_style=1, join_style=1))
    draw_geom(dr, cam, unary_union(cas).intersection(view), C["casing"])
    draw_geom(dr, cam, unary_union(fill_minor).intersection(view), C["minor"])
    draw_geom(dr, cam, unary_union(fill_major).intersection(view), C["road"])

    # ---------- 建築＋樹（由遠到近畫）----------
    bl = [b for b in d["buildings"] if b["xy"] and len(b["xy"][0]) >= 3]
    parts = [Point(np.mean(b["xy"][0], 0)) for b in bl if b["part"]]
    outl = [b for b in bl if not b["part"]]
    tree_ = STRtree([Polygon(b["xy"][0]).buffer(0) for b in outl])
    has_parts = set()
    for pt in parts:
        for i in tree_.query(pt, predicate="within"):
            has_parts.add(id(outl[i]))
    hosp = unary_union([p for g in d["hospital_areas"] for p in polys_of(g["xy"])])
    store_poly = next(Polygon(b["xy"][0]).buffer(0) for b in bl if b["id"] == STORE_BLDG)
    market_poly = next(Polygon(b["xy"][0]).buffer(0) for b in bl if b["id"] == MARKET_BLDG)

    objs = []
    for b in bl:
        if not b["part"] and id(b) in has_parts:
            continue
        ps = polys_of(b["xy"])
        if not ps:
            continue
        g = unary_union(ps)
        if not g.intersects(view):
            continue
        z1 = height(b)
        z0 = b["minh"] or 0
        if z0 >= z1:
            z0 = 0
        is_store = store_poly.buffer(1).contains(g.representative_point())
        if is_store and PR.STORE_BUILDING == "none":   # john 11-25：門市不要建築物，只要圖示
            continue
        if is_store and PR.STORE_BUILDING == "plain":
            is_store = False
        is_h = (b["name"] and "醫院" in b["name"] and "動物" not in b["name"]) or hosp.contains(g.representative_point())
        is_mkt = market_poly.buffer(1).contains(g.representative_point())
        is_mkt = is_mkt and PR.MARKET_HIGHLIGHT                 # 11-26 john：商圈都不要了 → 南門市場當一般建築
        kind = "store" if is_store else "mkt" if is_mkt else "hosp" if is_h else "cks_roof" if b["id"] == CKS_ROOF else "cks" if b["id"] in CKS_HALL else "b"
        for p in (g.geoms if hasattr(g, "geoms") else [g]):
            objs.append(("b", cam.depth(*p.centroid.coords[0]) + 0.001 * z0, p, z0, z1, kind))
    # 公園樹（避開廣場、路、建築，中正紀念堂廣場才不會長滿樹）
    from shapely.prepared import prep
    block = prep(unary_union([plaza, unary_union(fill_major + fill_minor).buffer(1.5)] +
                             [o[2].buffer(3) for o in objs if o[0] == "b"]))
    for p in greens:
        n = int(p.area / 190)
        pp = prep(p)
        minx, miny, maxx, maxy = p.bounds
        got = 0
        for _ in range(n * 4):
            if got >= n:
                break
            q = (random.uniform(minx, maxx), random.uniform(miny, maxy))
            if pp.contains(Point(q)) and not block.contains(Point(q)):
                got += 1
                objs.append(("t", cam.depth(*q), q, 0, random.uniform(6, 10), random.uniform(3.2, 5.0)))
    objs.sort(key=lambda o: -o[1])
    print(f"建築 {sum(1 for o in objs if o[0] == 'b')} 棟、樹 {sum(1 for o in objs if o[0] == 't')} 棵")

    L = np.array([-0.6, 0.8])                      # 光從西北來
    L = L / np.linalg.norm(L)
    mk = Image.new("L", (W, H), 0)              # 門市大樓遮罩（捷運線經過大樓後面／底下那段要被擋住）
    md = ImageDraw.Draw(mk)
    for o in objs:
        hv = 255 if (o[0] == "b" and o[5] == "store") else 0
        if o[0] == "t":
            _, _, q, _, th, cr = o
            sx, sy = cam.p(q[0] + 1.2, q[1] - 1.2, 0)
            rx, ry = cr * cam.k, cr * cam.k * cam.se
            dr.ellipse([sx - rx, sy - ry, sx + rx, sy + ry], fill=C["tree_s"])
            sx, sy = cam.p(q[0], q[1], th)
            ry = cr * cam.k * 0.92
            dr.ellipse([sx - rx, sy - ry, sx + rx, sy + ry], fill=C["tree_d"])
            md.ellipse([sx - rx, sy - ry, sx + rx, sy + ry], fill=0)
            dr.ellipse([sx - rx * 0.85, sy - ry, sx + rx * 0.7, sy + ry * 0.6], fill=C["tree"])
            continue
        _, _, p, z0, z1, kind = o
        pre = {"store": "s_", "hosp": "h_", "mkt": "m_"}.get(kind, "")
        roof, wl, wd, edge = C[pre + "roof"], C[pre + "wall_l"], C[pre + "wall_d"], C[pre + "edge"]
        p = orient(p, 1.0)
        ring = list(p.exterior.coords)
        if kind == "cks_roof":                      # 攢尖頂：從基座邊緣斜到中心頂點
            ap_ = p.centroid.coords[0]
            top = cam.p(*ap_, z1)
            for (xa, ya), (xb, yb) in zip(ring[:-1], ring[1:]):
                n = np.array([yb - ya, -(xb - xa)])
                if np.dot(n, cam.f) > 0:
                    continue
                n = n / (np.linalg.norm(n) + 1e-9)
                t = 0.55 + 0.45 * max(0.0, float(np.dot(n, L)))
                col = tuple(int(c * t + 20 * (1 - t)) for c in C["cks_roof"])
                dr.polygon([cam.p(xa, ya, z0), cam.p(xb, yb, z0), top], fill=col, outline=C["cks_roof_d"])
                md.polygon([cam.p(xa, ya, z0), cam.p(xb, yb, z0), top], fill=hv)
            continue
        if kind == "cks":
            roof, wl, wd, edge = (250, 250, 250), (240, 240, 238), (222, 222, 218), (170, 170, 165)
        for (xa, ya), (xb, yb) in zip(ring[:-1], ring[1:]):
            n = np.array([yb - ya, -(xb - xa)])
            if np.dot(n, cam.f) > 0:                  # 背面牆看不到
                continue
            n = n / (np.linalg.norm(n) + 1e-9)
            t = max(0.0, float(np.dot(n, L)))
            col = tuple(int(wd[i] + (wl[i] - wd[i]) * t) for i in range(3))
            dr.polygon([cam.p(xa, ya, z0), cam.p(xb, yb, z0), cam.p(xb, yb, z1), cam.p(xa, ya, z1)], fill=col)
            md.polygon([cam.p(xa, ya, z0), cam.p(xb, yb, z0), cam.p(xb, yb, z1), cam.p(xa, ya, z1)], fill=hv)
        dr.polygon([tuple(q) for q in cam.pa(ring, z1)], fill=roof, outline=edge, width=max(1, SS // 2))
        md.polygon([tuple(q) for q in cam.pa(ring, z1)], fill=hv)
        for hole in p.interiors:
            dr.polygon([tuple(q) for q in cam.pa(hole.coords, z1)], fill=wd)

    return img, mk


def fade(img, W, H, f):
    """邊緣淡出到底色（看不到資料邊界）；f＝(左右, 上, 下) 佔畫面比例。"""
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    e = np.minimum.reduce([xx / (W * f[0]), (W - 1 - xx) / (W * f[0]), (yy + H * 0.02) / (H * f[1]), (H - 1 - yy) / (H * f[2])])
    m = (np.clip(e, 0, 1) ** 1.5)[..., None]
    out = pil_arr(img).astype(np.float32) * m + np.array(C["ground"], np.float32) * (1 - m)
    return Image.fromarray(out.astype(np.uint8))


def focus(img, cam, f):
    """焦點：以門市（原點）為中心，地面半徑 r0 公尺內完全清楚，r0～r1 漸漸往底色淡出，r1 外淡出 s（0～1）。
    在 1/8 大小算遮罩再放大（快）。f＝None 不做。"""
    if not f:
        return img
    W, H = img.size
    sw, sh = max(1, W // 8), max(1, H // 8)
    cx, cy = cam.p(0, 0, 0)
    yy, xx = np.mgrid[0:sh, 0:sw].astype(np.float32)
    dx = (xx * W / sw - cx) / cam.k
    dy = (yy * H / sh - cy) / (cam.k * cam.se)
    dist = np.hypot(dx, dy)
    t = np.clip((dist - f["r0"]) / (f["r1"] - f["r0"]), 0, 1)
    t = t * t * (3 - 2 * t) * f["s"]
    m = Image.fromarray((t * 255).astype(np.uint8), "L").resize((W, H), Image.BILINEAR)
    return Image.composite(Image.new("RGB", (W, H), tuple(f.get("col", C["ground"]))), img, m)


def run(name, draft=False, reuse=False):
    import os
    import presets as PR
    from overlay import O
    import layout
    p = PR.PRESETS[name]
    SS = 1 if draft else p["ss"]
    W, H = p["w"] * SS, p["h"] * SS
    random.seed(7)
    d = load()
    cam = make_camera(p, W, H, SS)
    print(f"[{name}] {p['w']}×{p['h']} ss{SS}　比例 {cam.k / SS:.3f} px/m")
    od = f"{OUTROOT}/{name}"
    os.makedirs(od, exist_ok=True)
    cache, cache_j, cache_m = f"{od}/_cache_base_ss{SS}.png", f"{od}/_cache_base_ss{SS}.json", f"{od}/_cache_storemask_ss{SS}.png"
    key = {"cam": [cam.k, cam.ox, cam.oy, p["heading"], p["elev"]], "W": W, "H": H, "fade": p.get("fade"), "mask": 1,
           "store": PR.STORE_BUILDING, "mkt": PR.MARKET_HIGHLIGHT}
    if reuse and os.path.exists(cache) and os.path.exists(cache_m) and os.path.exists(cache_j) and json.load(open(cache_j)) == json.loads(json.dumps(key)):
        base, smask = Image.open(cache).convert("RGB"), Image.open(cache_m).convert("L")
        print("  底圖沿用快取")
    else:
        base, smask = render_base(d, cam, W, H, SS)
        base = fade(base, W, H, p.get("fade", (0.07, 0.10, 0.08)))
        base.save(cache)
        smask.save(cache_m)
        json.dump(key, open(cache_j, "w"))
    vis = focus(base, cam, p.get("focus"))         # 11-26 john「仍然感覺失焦」→ 門市周邊清楚、遠處淡出（_底圖.png 留沒淡出的）
    o = O(vis, cam, d, SS, enu, dscale=p.get("dscale", 1.0), fs=p["fs"], lw=p.get("lw", 1.0))
    o.cam_heading = p["heading"]
    o.draw(p)
    # 11-25 john：捷運線壓到門市大樓 → 線在大樓看得到的地方透明（大樓蓋在線上面，像線從大樓底下過）
    # （numpy 2.5＋Pillow 13 的 np.asarray(PIL 圖) 一張要 45 秒，改用 ImageChops：alpha × (255 − 遮罩) / 255）
    o.lines.putalpha(ImageChops.multiply(o.lines.getchannel("A"), ImageOps.invert(smask)))
    o.ld = ImageDraw.Draw(o.lines)
    layout.annotate(o, p)
    layout.frame(o, p)
    full = o.finish()
    size = (p["w"], p["h"])
    if draft:
        full.save(f"out/draft_{name}.png")
        print("  →", f"out/draft_{name}.png")
        return
    lines = vis.convert("RGBA")
    lines.alpha_composite(o.lines)
    ov = Image.new("RGBA", base.size, (0, 0, 0, 0))
    ov.alpha_composite(o.lines)
    from PIL import ImageFilter
    ov.alpha_composite(o.shadow.filter(ImageFilter.GaussianBlur(o.S(7))))
    ov.alpha_composite(o.top)
    sm = lambda im: im.resize(size, Image.LANCZOS)
    fin = sm(full)
    fin.save(f"{od}/{name}.png", optimize=True)
    fin.save(f"{od}/{name}.webp", quality=90, method=6)
    fin.save(f"{od}/{name}.jpg", quality=92, optimize=True)
    sm(base).save(f"{od}/{name}_底圖.png", optimize=True)
    sm(lines.convert("RGB")).save(f"{od}/{name}_路線.png", optimize=True)
    sm(ov).save(f"{od}/{name}_標籤層.png", optimize=True)
    # 參數紀錄：版本設定＋實際相機＋每個地點在成品上的像素位置（以後要加標籤直接用）
    u = SS
    places_px = {}
    for n, ll in PR.PLACES.items():
        x, y = cam.p(*enu(*ll), PR.STORE_PIN_Z if n == "store_top" else 0)
        places_px[n] = [round(x / u, 1), round(y / u, 1)]
    rec = {"name": name, "preset": json.loads(json.dumps(p, default=str)), "facts": PR.FACTS,
           "camera": {"heading": p["heading"], "elev": p["elev"], "px_per_m": cam.k / SS, "ox": cam.ox / SS, "oy": cam.oy / SS,
                      "origin_lonlat": STORE, "公式": "x=(lon-lon0)*111320*cos(lat0), y=(lat-lat0)*110574；xr=x*cos(h)-y*sin(h), yr=x*sin(h)+y*cos(h)；"
                                                     "px=xr*k+ox, py=-(yr*sin(e)+z*cos(e))*k+oy"},
           "places_px": places_px, "walk_m_measured": {k_: round(v) for k_, v in o.walks.items()}, "data": DATA_NOTE,
           "files": {"成品": [f"{name}.png", f"{name}.webp", f"{name}.jpg"], "底圖（沒標籤）": f"{name}_底圖.png",
                     "底圖＋路線": f"{name}_路線.png", "透明標籤層": f"{name}_標籤層.png"}}
    json.dump(rec, open(f"{od}/{name}_params.json", "w"), ensure_ascii=False, indent=1)
    print("  →", od)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("names", nargs="*", help="版本名（presets.PRESETS 的鍵），不給＝全部")
    ap.add_argument("--draft", action="store_true", help="1 倍快速草稿，存 out/draft_<名>.png")
    ap.add_argument("--reuse", action="store_true", help="相機沒變就沿用上次的底圖")
    a = ap.parse_args()
    import presets as PR
    for n in a.names or list(PR.PRESETS):
        run(n, a.draft, a.reuse)


if __name__ == "__main__":
    main()
