"""門市 → 捷運出口／醫院的步行路線與距離（OSM 道路網最短路，不走隧道、快速道路、公車專用道）。"""
import heapq
import math


def graph(d):
    G = {}
    def add(a, b):
        w = math.dist(a, b); G.setdefault(a, []).append((b, w)); G.setdefault(b, []).append((a, w))
    for r in d["roads"]:
        if r["tunnel"] == "yes" or r["hw"] in ("motorway", "trunk", "motorway_link", "trunk_link", "busway") or "專用道" in (r["name"] or ""):
            continue
        pts = [tuple(round(v, 2) for v in p) for p in r["xy"]]
        for a, b in zip(pts[:-1], pts[1:]):
            add(a, b)
    return G


def route(G, src, dst):
    """回傳 (路線點列, 公尺)。"""
    nodes = list(G)
    near = lambda p: min(nodes, key=lambda n: math.dist(n, p))
    s, t = near(src), near(dst)
    dist, prev, q = {s: 0}, {}, [(0, s)]
    while q:
        dd, u = heapq.heappop(q)
        if u == t:
            break
        if dd > dist[u]:
            continue
        for v, w in G[u]:
            if dd + w < dist.get(v, 1e18):
                dist[v] = dd + w; prev[v] = u; heapq.heappush(q, (dd + w, v))
    path = [t]
    while path[-1] != s:
        path.append(prev[path[-1]])
    path = [tuple(dst)] + path + [tuple(src)]
    path.reverse()
    return path, dist[t] + math.dist(s, src) + math.dist(t, dst)
