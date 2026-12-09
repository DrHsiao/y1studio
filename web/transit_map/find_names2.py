import osmium, sys, json
S, W, N, E = 25.0185, 121.5020, 25.0510, 121.5320
KEYS = ("榕錦", "東門市場", "永康", "師大夜市", "師大商圈", "鼎元", "金峰", "牯嶺", "郵政博物館", "植物園", "國語日報", "健康服務中心", "歷史博物館", "自由廣場", "國家音樂廳", "國家戲劇院", "中正紀念堂", "臺灣師範大學", "國立臺灣師範", "建國中學", "北一女", "台北一女", "臺北市立第一女子", "總統府", "二二八", "228", "紀州庵", "晴光", "銀髮", "長青", "老人服務", "郵局", "中正郵局", "中華郵政")
out = []
class H(osmium.SimpleHandler):
    def node(self, n):
        nm = n.tags.get("name", "")
        if any(k in nm for k in KEYS) and W <= n.location.lon <= E and S <= n.location.lat <= N:
            out.append(("n", n.id, nm, n.location.lat, n.location.lon, dict(n.tags)))
    def way(self, w):
        nm = w.tags.get("name", "")
        if any(k in nm for k in KEYS) and not w.tags.get("highway"):
            try:
                la = sum(x.lat for x in w.nodes) / len(w.nodes); lo = sum(x.lon for x in w.nodes) / len(w.nodes)
            except osmium.InvalidLocationError:
                return
            if W <= lo <= E and S <= la <= N:
                out.append(("w", w.id, nm, la, lo, dict(w.tags)))
H().apply_file("osm/taiwan-latest.osm.pbf", locations=True, idx="flex_mem")
json.dump(out, open("osm/names2.json", "w"), ensure_ascii=False)
for o in out: print(o[0], o[1], o[2], round(o[3], 5), round(o[4], 5), {k: v for k, v in o[5].items() if k in ("amenity", "shop", "building", "building:levels", "addr:full", "addr:street", "addr:housenumber", "opening_hours", "railway")})
