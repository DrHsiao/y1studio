"""從 Geofabrik 台灣 OSM 抽出中正紀念堂～古亭～台北車站一帶：建築（含樓層／高度）、道路、綠地、水、捷運線、站、醫院。
輸出 osm/area.json（經緯度）。地圖資料 © OpenStreetMap contributors（ODbL），成品要標示來源。
用法：.venv/bin/python extract.py"""
import json
import osmium
import shapely.wkb as wkblib

S, W, N, E = 25.0185, 121.5020, 25.0510, 121.5320
PBF = "osm/taiwan-latest.osm.pbf"
fab = osmium.geom.WKBFactory()


def inside(lon, lat):
    return W <= lon <= E and S <= lat <= N


def num(v):
    try:
        return float(str(v).replace("m", "").strip().split(";")[0])
    except (TypeError, ValueError):
        return None


class H(osmium.SimpleHandler):
    def __init__(self):
        super().__init__()
        self.out = {"buildings": [], "roads": [], "green": [], "water": [], "rail": [], "poi": [], "hospital_areas": [], "plaza": []}

    def _poly(self, a):
        try:
            g = wkblib.loads(fab.create_multipolygon(a), hex=True)
        except Exception:
            return None
        c = g.centroid
        if not inside(c.x, c.y):
            return None
        return g

    def area(self, a):
        t = a.tags
        if not (t.get("building") or t.get("building:part") or t.get("leisure") or t.get("landuse") or t.get("natural")
                or t.get("amenity") == "hospital" or t.get("place") == "square" or t.get("highway") == "pedestrian"):
            return
        g = self._poly(a)
        if g is None:
            return
        polys = [list(p.exterior.coords) for p in (g.geoms if g.geom_type == "MultiPolygon" else [g])]
        if t.get("building") or t.get("building:part"):
            if t.get("building") in ("roof",) or t.get("location") == "underground":
                return
            self.out["buildings"].append({"p": polys, "lv": num(t.get("building:levels")), "h": num(t.get("height")),
                                          "minh": num(t.get("min_height")), "part": bool(t.get("building:part")),
                                          "name": t.get("name"), "id": a.orig_id(), "amenity": t.get("amenity")})
        elif t.get("amenity") == "hospital":
            self.out["hospital_areas"].append({"p": polys, "name": t.get("name")})
        elif t.get("leisure") in ("park", "garden", "pitch", "playground") or t.get("landuse") in ("grass", "recreation_ground", "forest") \
                or t.get("natural") in ("wood", "scrub", "grassland"):
            self.out["green"].append({"p": polys, "k": t.get("leisure") or t.get("landuse") or t.get("natural"), "name": t.get("name")})
        elif t.get("natural") == "water" or t.get("landuse") == "basin":
            self.out["water"].append({"p": polys})
        elif t.get("place") == "square" or t.get("highway") == "pedestrian":
            self.out["plaza"].append({"p": polys, "name": t.get("name")})

    def way(self, w):
        t = w.tags
        hw, rw = t.get("highway"), t.get("railway")
        if not (hw or rw):
            return
        try:
            pts = [(n.lon, n.lat) for n in w.nodes]
        except osmium.InvalidLocationError:
            return
        if not any(inside(*p) for p in pts):
            return
        if hw in ("motorway", "trunk", "primary", "secondary", "tertiary", "unclassified", "residential", "living_street",
                  "motorway_link", "trunk_link", "primary_link", "secondary_link", "tertiary_link", "service", "pedestrian", "busway"):
            self.out["roads"].append({"id": w.id, "pts": pts, "hw": hw, "name": t.get("name"), "lanes": t.get("lanes"),
                                      "bus": t.get("busway") or t.get("bus:lanes") or t.get("lanes:bus") or t.get("busway:both"),
                                      "oneway": t.get("oneway"), "layer": t.get("layer"), "tunnel": t.get("tunnel"),
                                      "bridge": t.get("bridge"), "area": t.get("area")})
        elif rw in ("subway", "rail", "light_rail", "construction"):
            self.out["rail"].append({"id": w.id, "pts": pts, "rw": rw, "name": t.get("name"), "tunnel": t.get("tunnel"), "layer": t.get("layer"),
                                     "service": t.get("service"), "usage": t.get("usage"), "colour": t.get("colour")})

    def node(self, n):
        t = n.tags
        if not inside(n.location.lon, n.location.lat):
            return
        if t.get("railway") in ("station", "subway_entrance") or t.get("public_transport") == "station" or t.get("amenity") == "hospital" \
                or t.get("railway") == "stop" or t.get("highway") == "bus_stop" or t.get("tourism") == "attraction" \
                or t.get("historic") or t.get("shop") == "hearing_aids":
            self.out["poi"].append({"lon": n.location.lon, "lat": n.location.lat, "tags": dict(t)})


h = H()
h.apply_file(PBF, locations=True, idx="flex_mem")
o = h.out


class R(osmium.SimpleHandler):
    """捷運路線 relation（顏色、名稱）＋它們的成員 way id。"""
    def __init__(self):
        super().__init__()
        self.routes = []

    def relation(self, r):
        t = r.tags
        if t.get("type") == "route" and t.get("route") in ("subway", "train", "bus"):
            self.routes.append({"route": t.get("route"), "name": t.get("name"), "ref": t.get("ref"), "colour": t.get("colour"),
                                "ways": [m.ref for m in r.members if m.type == "w"]})


r = R()
r.apply_file(PBF)
o["routes"] = [x for x in r.routes if x["route"] == "subway"]
o["bus_routes"] = [{"name": x["name"], "ref": x["ref"], "ways": x["ways"]} for x in r.routes if x["route"] == "bus"]
json.dump(o, open("osm/area.json", "w"), ensure_ascii=False)
print({k: len(v) for k, v in o.items()})
