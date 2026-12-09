"""捷運線整理（11-25 john：「紅色和橘色的捷運路線都有分叉，一條就好不要分叉」）。

OSM 把每條捷運線的上、下行隧道分開畫（相距 5～20 m），近看就像兩條線或分叉。
這裡做兩件事：
1. centerlines()：同一條線的上下行合成一條中心線（ENU 公尺）。
2. separate()：不同線在同一個走廊並行時（例：紅線＋橘線到東門、綠線＋橘線在古亭），
   在畫面上把後畫的線推到旁邊，並排而不是互相蓋住（捷運路線圖的畫法）。
"""
import math

import numpy as np
from shapely.geometry import LineString, MultiLineString, Point

MERGE_FULL, MERGE_FADE = 25.0, 10.0      # 兩軌相距 25 m 內取中線，25～35 m 漸變回單軌
SMOOTH_M = 24.0                          # 中心線平滑窗（公尺）


def _chain(ways):
    """把一堆 way（點列）依共用端點串成連續路徑，回傳路徑列表（長的在前）。"""
    key = lambda p: (round(p[0], 2), round(p[1], 2))
    ends = {}
    for i, w in enumerate(ways):
        for e, p in ((0, w[0]), (1, w[-1])):
            ends.setdefault(key(p), []).append((i, e))
    used, paths = set(), []

    def walk(i, e):                      # 從 way i 的 e 端出發往另一端走
        pts = list(ways[i]) if e == 0 else list(ways[i][::-1])
        used.add(i)
        while True:
            nb = [(j, f) for j, f in ends.get(key(pts[-1]), []) if j not in used]
            if len(ends.get(key(pts[-1]), [])) > 2 or not nb:
                return pts
            j, f = nb[0]
            used.add(j)
            pts += (list(ways[j]) if f == 0 else list(ways[j][::-1]))[1:]

    # 先從度數 1 的端點開始，剩下的（環）隨便挑
    order = [v[0] for v in ends.values() if len(v) == 1] + [v[0] for v in ends.values()]
    for i, e in order:
        if i not in used:
            paths.append(walk(i, e))
    return sorted(paths, key=lambda p: -LineString(p).length)


def _resample(pts, step):
    ls = LineString(pts)
    n = max(2, int(ls.length / step) + 1)
    return np.array([ls.interpolate(t).coords[0] for t in np.linspace(0, ls.length, n)])


def _smooth(a, k):
    """沿路徑移動平均（頭尾固定）。"""
    if k < 2 or len(a) < 3:
        return a
    pad = np.vstack([np.repeat(a[:1], k, 0), a, np.repeat(a[-1:], k, 0)])
    ker = np.ones(2 * k + 1) / (2 * k + 1)
    out = np.stack([np.convolve(pad[:, j], ker, "valid") for j in range(a.shape[1])], 1)
    out[0], out[-1] = a[0], a[-1]
    return out


def centerlines(ways, step=3.0):
    """ways＝同一條捷運線所有軌道 way（ENU 點列）。回傳合併後的路徑列表（ENU 點列）。
    最長那條軌當主線，旁邊 25 m 內有另一軌就取兩軌中間；另一軌離主線遠的部分（真的支線）才另外畫。"""
    paths = [p for p in _chain(ways) if len(p) > 1]
    if not paths:
        return []
    A = _resample(paths[0], step)
    others = [LineString(p) for p in paths[1:]]
    if others:
        m = []
        for p in A:
            pt = Point(p)
            g = min(others, key=lambda g: g.distance(pt))
            q = np.array(g.interpolate(g.project(pt)).coords[0])
            dist = np.hypot(*(q - p))
            w = 0.5 * np.clip((MERGE_FULL + MERGE_FADE - dist) / MERGE_FADE, 0, 1)
            m.append(p + w * (q - p))
        A = np.array(m)
    A = _smooth(A, int(SMOOTH_M / step / 2))
    out = [A]
    near = LineString(A).buffer(MERGE_FULL + MERGE_FADE)
    for g in others:                                   # 真的分出去的支線（這張圖的範圍內目前沒有）
        rest = g.difference(near)
        for part in getattr(rest, "geoms", [rest]):
            if not part.is_empty and part.length > 60:
                out.append(np.array(part.coords))
    return out


def separate(pts, w, placed, gap, ramp, step=None, max_angle=35):
    """pts＝畫面座標點列（N×2）、w＝線寬（px）；placed＝[(點列, 線寬)] 已經畫好的線。
    跟已畫的線平行且靠太近的段落，推到旁邊（中心距＝兩線半寬＋gap），頭尾 ramp px 漸變。"""
    step = step or max(1.0, w / 3)
    P = _resample(pts, step)
    n = len(P)
    if n < 3:
        return P
    t = np.gradient(P, axis=0)
    t /= np.maximum(np.hypot(t[:, 0], t[:, 1]), 1e-9)[:, None]
    disp = np.zeros_like(P)
    cosmax = math.cos(math.radians(max_angle))
    for q_pts, wq in placed:
        L = LineString(q_pts)
        need = (w + wq) / 2 + gap
        s = np.array([L.project(Point(p)) for p in P])
        Q = np.array([L.interpolate(v).coords[0] for v in s])
        Qa = np.array([L.interpolate(max(v - step, 0)).coords[0] for v in s])
        Qb = np.array([L.interpolate(min(v + step, L.length)).coords[0] for v in s])
        tq = Qb - Qa
        tq /= np.maximum(np.hypot(tq[:, 0], tq[:, 1]), 1e-9)[:, None]
        nq = np.stack([-tq[:, 1], tq[:, 0]], 1)
        d = np.hypot(*(P - Q).T)
        par = np.abs((t * tq).sum(1)) > cosmax
        hit = (d < need) & par
        sd = ((P - Q) * nq).sum(1)
        i = 0
        while i < n:
            if not hit[i]:
                i += 1
                continue
            j = i
            while j < n and hit[j]:
                j += 1
            side = 1.0 if sd[i:j].sum() >= 0 else -1.0
            tgt = Q[i:j] + nq[i:j] * side * need
            disp[i:j] += tgt - P[i:j]
            i = j
    k = max(1, int(ramp / step))
    disp = _smooth(disp, k)
    return P + disp
