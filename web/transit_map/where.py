"""印出經緯度在成品圖上的位置、或反過來由設計稿像素算經緯度（排標籤用）。
用法：.venv/bin/python where.py <版本>_params.json            → 常用地點的像素位置
      .venv/bin/python where.py <版本>_params.json x y [dscale] → 設計稿像素 (x, y) 的經緯度（給 label_at 用）"""
import json
import math
import sys


def inv(params_path, x, y, dscale=1.0):
    """設計稿像素 (x, y)（地面 z=0）→ 經緯度；排 label_at 用。"""
    c = json.load(open(params_path))["camera"]
    h, e = math.radians(c["heading"]), math.radians(c["elev"])
    px, py = x * dscale, y * dscale
    xr, yr = (px - c["ox"]) / c["px_per_m"], -(py - c["oy"]) / (c["px_per_m"] * math.sin(e))
    ex, ey = xr * math.cos(h) + yr * math.sin(h), -xr * math.sin(h) + yr * math.cos(h)
    lon0, lat0 = c["origin_lonlat"]
    return (round(lon0 + ex / (111320 * math.cos(math.radians(lat0))), 6), round(lat0 + ey / 110574, 6))


def fwd(params_path, lon, lat, z=0.0):
    """經緯度 → 成品像素。"""
    import render as R
    c = json.load(open(params_path))["camera"]
    cam = R.Cam(c["heading"], c["elev"], c["px_per_m"], c["ox"], c["oy"])
    return cam.p(*R.enu(lon, lat), z)


if __name__ == "__main__":
    if len(sys.argv) >= 4:
        print(inv(sys.argv[1], float(sys.argv[2]), float(sys.argv[3]), float(sys.argv[4]) if len(sys.argv) > 4 else 1.0))
        sys.exit()
    P = {"南昌路一段北": (121.5165, 25.0320), "南昌路一段中": (121.5176, 25.0307), "南昌路二段": (121.5205, 25.0272), "南昌公園": (121.52043, 25.0268),
         "植物園": (121.5095, 25.0315), "二二八公園": (121.5150, 25.0410), "榕錦時光": (121.5257, 25.0305), "永康街": (121.5298, 25.0325),
         "牯嶺街小劇場": (121.51532, 25.03165), "國語日報書店": (121.52023, 25.02967), "鼎元豆漿": (121.52104, 25.03138),
         "建國中學": (121.5134, 25.0293), "北一女": (121.5128, 25.0377), "總統府": (121.5119, 25.0401), "公車線上南段": (121.5215, 25.0288),
         "師大": (121.5290, 25.0262)}
    for n, ll in P.items():
        x, y = fwd(sys.argv[1], *ll)
        print(f"{n}: ({x:.0f}, {y:.0f})")
