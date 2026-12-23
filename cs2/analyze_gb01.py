"""不进游戏的静态检查：连通性、路线时长、长视线、出生点净空。输出 routes.json 供实机跑图。"""
import heapq
import json
import math

import numpy as np

from map_gb01 import CT_SPAWNS, SITES, T_SPAWNS, build
from vmaplib import HERE

S = 16                       # 平面采样
LO, N = -1792, 224
R, STAND, CROUCH, STEP, DROP = 16, 72, 54, 18, 240
solids = [(lo, hi) for lo, hi in build().solids if hi[0] > LO]
cx = LO + S * (np.arange(N) + 0.5)
walls = [[[] for _ in range(N)] for _ in range(N)]
for lo, hi in solids:
    xs = np.where((cx + R > lo[0] + .01) & (cx - R < hi[0] - .01))[0]
    ys = np.where((cx + R > lo[1] + .01) & (cx - R < hi[1] - .01))[0]
    for i in xs:
        for j in ys:
            walls[i][j].append((lo[2], hi[2]))
stand = [[[] for _ in range(N)] for _ in range(N)]
for i in range(N):
    for j in range(N):
        z = None
        for a, b in sorted(walls[i][j]):
            if z is not None and a - z >= STAND and z < 300:
                stand[i][j].append(z)
            z = b if z is None else max(z, b)
        if z is not None and z < 300:
            stand[i][j].append(z)


def node(p):
    i, j = (int((v - LO) // S) for v in p[:2])
    best = min(((abs(z - p[2]), a, b, z) for a in range(i - 2, i + 3) for b in range(j - 2, j + 3)
                for z in stand[a][b]), key=lambda t: (t[0] > 20, math.hypot(t[1] - i, t[2] - j)))
    return best[1:]


def dijkstra(src):
    dist, prev, heap = {src: 0}, {}, [(0, src)]
    while heap:
        d, n = heapq.heappop(heap)
        if d > dist[n]:
            continue
        i, j, z = n
        for di in (-1, 0, 1):
            for dj in (-1, 0, 1):
                if not (di or dj):
                    continue
                for z2 in stand[i + di][j + dj]:
                    if -DROP <= z2 - z <= STEP:
                        if di and dj and not (any(abs(q - z) <= STEP for q in stand[i + di][j])
                                              and any(abs(q - z) <= STEP for q in stand[i][j + dj])):
                            continue
                        c = d + S * math.hypot(di, dj)
                        m = (i + di, j + dj, z2)
                        if c < dist.get(m, 1e9):
                            dist[m], prev[m] = c, n
                            heapq.heappush(heap, (c, m))
    return dist, prev


def path(prev, n):
    out = [n]
    while n in prev:
        n = prev[n]
        out.append(n)
    return out[::-1]


pos = lambda n: (float(cx[n[0]]), float(cx[n[1]]), n[2])
clear = lambda a, b: all(
    any(abs(z - (a[2] + (b[2] - a[2]) * t)) <= STEP for z in
        stand[int((a[0] + (b[0] - a[0]) * t - LO) // S)][int((a[1] + (b[1] - a[1]) * t - LO) // S)])
    for t in np.linspace(0, 1, max(2, int(math.dist(a[:2], b[:2]) / 8))))


def simplify(points):
    out, i = [points[0]], 0
    while i < len(points) - 1:
        j = i + 1
        while j + 1 < len(points) and abs(points[j + 1][2] - points[i][2]) < 1 and clear(points[i], points[j + 1]):
            j += 1
        # 台阶段逐级高度不同，允许沿同一直线合并
        while j + 1 < len(points) and clear(points[i], points[j + 1]) and abs(points[j+1][2] - points[j][2]) <= STEP:
            j += 1
        out.append(points[j])
        i = j
    return out


T, CT = (0, -1520, 0), (0, 1520, 0)
AIM = {"A": (-1200, 560, 0), "B": (1312, 576, 0), "mid": (0, -160, 0), "upper": (384, 128, 160)}
fields = {"T": dijkstra(node(T)), "CT": dijkstra(node(CT))}
routes, report = {}, {}
for side, (dist, prev) in fields.items():
    for name, goal in AIM.items():
        g = node(goal)
        d = dist.get(g)
        report[f"{side}->{name}"] = None if d is None else {"units": round(d), "seconds": round(d / 250, 1)}
        if d is not None:
            routes[f"{side}->{name}"] = simplify([pos(n) for n in path(prev, g)])
up = dijkstra(node(AIM["upper"]))
g = node((880, 400, 160))
routes["upper->B"] = simplify([pos(n) for n in path(up[1], g)] + [pos(n) for n in path(dijkstra(g)[1], node(AIM["B"]))][1:])
# 指定走侧路时的时长
for name, via in {"T->A long": ("T", (-1504, -600, 0), "A"), "T->B lane": ("T", (1504, -600, 0), "B")}.items():
    side, v, goal = via
    d2 = dijkstra(node(v))[0]
    d = fields[side][0][node(v)] + d2[node(AIM[goal])]
    report[name] = {"units": round(d), "seconds": round(d / 250, 1)}
all_nodes = {(i, j, z) for i in range(N) for j in range(N) for z in stand[i][j]}
floor_nodes = {n for n in all_nodes if n[2] in (0, 160, 48)}
lost = floor_nodes - set(fields["T"][0])

# 视线：眼高 64，取站立点稀疏采样，两两射线
lo = np.array([s[0] for s in solids], float)
hi = np.array([s[1] for s in solids], float)
pts = np.array([[*pos(n)[:2], n[2] + 64] for n in fields["T"][0] if n[0] % 6 == 0 and n[1] % 6 == 0])


def visible(a, others):
    d = others - a
    d = np.where(abs(d) < 1e-6, 1e-6, d)
    t1 = (lo[None] - a) / d[:, None]
    t2 = (hi[None] - a) / d[:, None]
    near = np.minimum(t1, t2).max(2)
    far = np.maximum(t1, t2).min(2)
    return ~((near < far) & (far > 0) & (near < 1)).any(1)


longest = []
for k, a in enumerate(pts[:-1]):
    rest = pts[k + 1:]
    length = np.linalg.norm(rest - a, axis=1)
    keep = length > 1100
    if keep.any():
        v = visible(a, rest[keep])
        for b, n in zip(rest[keep][v], length[keep][v]):
            longest.append((float(n), a.tolist(), b.tolist()))
longest.sort(reverse=True)
spawn_eye = lambda ps: np.array([[x, y, 64] for x, y in ps], float)
sv = sum(int(visible(a, spawn_eye(CT_SPAWNS)).sum()) for a in spawn_eye(T_SPAWNS))
site_seen = {s: [bool(visible(np.array([x, y, 64.]), np.array([[(a[0]+b[0])/2, (a[1]+b[1])/2, 40.]]))[0])
                 for x, y in ((0, 0), (384, 128))] for s, (a, b) in SITES.items()}
report["不可达站立格"] = len(lost)
report["不可达样例"] = [pos(n) for n in sorted(lost)[:8]]
report["最长视线"] = [[round(n), a, b] for n, a, b in longest[:3]]
report["T-CT 出生点互见数"] = sv
report["中路能直接看到包点中心"] = site_seen
(HERE / "routes.json").write_text(json.dumps(routes, indent=1), encoding="utf-8")
(HERE / "analysis.json").write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding="utf-8")
print(json.dumps(report, ensure_ascii=False, indent=1))
print({k: len(v) for k, v in routes.items()})
