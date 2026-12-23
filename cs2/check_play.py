"""两层试玩版几何检查：从 T 出生点按玩家体积搜索可达范围，查漏口、路程和长视线。约半分钟。
blender -b --factory-startup --python-exit-code 1 -P cs2/check_play.py -- 几何缓存.npz 输出.npz
命令行加 tour 时，另把 play_area.TOUR 连成实机巡检路线，写 play_route.json。"""
import json
import math
import sys
import time
import heapq
from collections import deque
from functools import lru_cache
from pathlib import Path

import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import play_area as A  # noqa: E402

U, STEP, HALF, TALL = 39.37007874, .25, .41, 1.84      # HALF、TALL 取玩家碰撞盒 32 × 72 单位再略放大
CACHE, OUT = sys.argv[-2:]
t0 = time.time()
tris = [np.load(CACHE)["tri"].astype(float)]


def rot(p, y, r):
    p, y, r = map(math.radians, (p, y, r))
    cp, sp, cy, sy, cr, sr = math.cos(p), math.sin(p), math.cos(y), math.sin(y), math.cos(r), math.sin(r)
    return np.array([[cp * cy, sr * sp * cy - cr * sy, cr * sp * cy + sr * sy],
                     [cp * sy, sr * sp * sy + cr * cy, cr * sp * sy - sr * cy], [-sp, sr * cp, cr * cp]])


def box(lo, hi):
    v = np.array([(x, y, z) for z in (lo[2], hi[2]) for x, y in ((lo[0], lo[1]), (hi[0], lo[1]), (hi[0], hi[1]), (lo[0], hi[1]))], float)
    return v[[i for a, b, c, d in ((3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)) for i in (a, b, c, a, c, d)]].reshape(-1, 3, 3)


parts = json.loads((HERE / "stream_parts.json").read_text(encoding="utf-8"))
plates = {m["model"]: m["plate"] for m in parts["models"] if m.get("plate")}
shut = 0
for name, *open_pose, door, closed in (p for p in parts["props"] if len(p) > 7):
    if name in plates:
        q = open_pose if door in A.OPEN else closed
        shut += door not in A.OPEN
        tris.append(box(*plates[name]) @ rot(*q[3:]).T + np.array(q[:3]) / U)
seats = {m["model"]: m["box"] for m in parts["models"] if m.get("box")}
for name, x, y, z, *turn in (p for p in parts["props"] if p[0] in seats and p[3] < 300):
    if A.removed(x / U, y / U, z / U):
        continue
    tris.append(box(*seats[name]) @ rot(*turn[:3]).T + np.array([x, y, z]) / U)
for _, lo, hi, _ in A.boxes():
    tris.append(box(lo, hi))
tri = np.concatenate(tris)
bvh = BVHTree.FromPolygons(tri.reshape(-1, 3).tolist(), np.arange(len(tri) * 3).reshape(-1, 3).tolist(), all_triangles=True)
cast = lambda p, d, far: bvh.ray_cast(Vector(p), Vector(d), far)[3]
SIDE = [(1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0)]


@lru_cache(None)
def stand(x, y, z):
    """从高度 z 的邻格走到 (x, y)，返回落脚高度；走不过去返回 None。允许上 18 单位、一次落下不超过 1 m。"""
    d = cast((x, y, z + .46), (0, 0, -1), 1.46)
    if d is None:
        return None
    g = z + .46 - d
    if cast((x, y, g + .06), (0, 0, 1), TALL) is not None:
        return None
    for h in (.55, 1.1, 1.7):
        for dx, dy, _ in SIDE:
            if cast((x, y, g + h), (dx, dy, 0), HALF) is not None:
                return None
            for w in (-HALF, HALF):         # 从这条边的中点沿边扫到两个角
                if cast((x + dx * HALF, y + dy * HALF, g + h), (dy * w / HALF, dx * w / HALF, 0), HALF) is not None:
                    return None
    return g


@lru_cache(None)
def open_between(i, j, di, dj, z):
    """相邻两格之间没有薄墙。按身体宽度并排三条射线，门缝不算通路。"""
    return all(cast((i * STEP + dj * w, j * STEP + di * w, z + .7), (di, dj, 0), STEP) is None for w in (-.3, 0, .3))


def flood(start):
    i0, j0 = round(start[0] / STEP), round(start[1] / STEP)
    first = (i0, j0, round(start[2] / 1.5))
    seen, todo = {first: (0., start[2], None)}, deque([first])
    while todo:
        key = todo.popleft()
        i, j, _ = key
        n, z, _ = seen[key]
        for di, dj, _ in SIDE:
            g = stand((i + di) * STEP, (j + dj) * STEP, round(z, 2))
            if g is None:
                continue
            k = (i + di, j + dj, round(g / 1.5))
            if k not in seen and (i + di, j + dj, k[2] - 1) not in seen and (i + di, j + dj, k[2] + 1) not in seen or \
                    k not in seen and all(abs(seen[q][1] - g) > .9 for q in ((i + di, j + dj, k[2] - 1), (i + di, j + dj, k[2] + 1)) if q in seen):
                if open_between(i, j, di, dj, round(max(z, g), 2)):
                    seen[k] = (n + 1, g, key)
                    todo.append(k)
    return seen


seen = flood(A.T_SPAWNS[2])
keys = list(seen)


def trail(n, every=8):
    """从出生点到第 n 个可达点的路径，隔几格取一点。"""
    out, k = [], keys[n]
    while k:
        out.append((round(k[0] * STEP, 1), round(k[1] * STEP, 1), round(seen[k][1], 1)))
        k = seen[k][2]
    return out[::every]


pts = np.array([(i * STEP, j * STEP, v[1]) for (i, j, _), v in seen.items()])
print(f"[{time.time() - t0:.0f}s] 关门扇 {shut}，可达点 {len(pts)}，最高 {pts[:, 2].max():.2f} m，x {pts[:, 0].min():.1f}–{pts[:, 0].max():.1f}，y {pts[:, 1].min():.1f}–{pts[:, 1].max():.1f}")
np.savez(OUT, pts=pts.astype(np.float32), extra=np.concatenate(tris[1:]).astype(np.float32))
for name, sel in (("高于二层 1.2 m 以上", pts[:, 2] > A.F2 + 1.2), ("北侧室外", pts[:, 1] > 30.4), ("南侧室外", pts[:, 1] < -27.9), ("二层南平台", (pts[:, 1] < -20.6) & (pts[:, 2] > 4))):
    q = pts[sel]
    print("漏口" if len(q) else "封住", name, len(q), trail(int(np.flatnonzero(sel)[0]))[:9] if len(q) else "")


@lru_cache(None)
def roomy(x, y, z):
    """四周 0.6 m 内没有墙和栏杆。"""
    return all(cast((x, y, z + h), d, .6) is None for h in (.3, .55, .8, 1.0) for d in (*SIDE, (.7, .7, 0), (.7, -.7, 0), (-.7, .7, 0), (-.7, -.7, 0)))


def nearest(p):
    return keys[int(np.linalg.norm((pts - p) * [1, 1, 3], axis=1).argmin())]


def walkway(start, goal):
    """两点间的可走折线：尽量离墙和栏杆 0.6 m 以上，再把能直走的相邻段并起来，每段不超过 9 m。"""
    first, last = nearest(start), nearest(goal)
    done, heap = {}, [(0., first, None)]
    while heap and last not in done:
        cost, key, back = heapq.heappop(heap)
        if key in done:
            continue
        done[key] = back
        i, j, _ = key
        z = seen[key][1]
        for di, dj, _ in SIDE:
            for q in range(5):
                k = (i + di, j + dj, q)
                if k in seen and k not in done and abs(seen[k][1] - z) < .46 and open_between(i, j, di, dj, round(max(z, seen[k][1]), 2)):
                    heapq.heappush(heap, (cost + (1 if roomy(k[0] * STEP, k[1] * STEP, round(seen[k][1], 2)) else 5), k, key))
    assert last in done, ("走不到", start, goal)
    path, k = [], last
    while k:
        path.append((k[0] * STEP, k[1] * STEP, seen[k][1]))
        k = done[k]
    path.reverse()

    def straight(a, b):
        n = max(2, int(math.dist(a[:2], b[:2]) / .125))
        z = a[2]
        for t in np.linspace(0, 1, n + 1)[1:]:
            g = stand(a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, z)
            if g is None or abs(g - z) > .46 or a[0] != b[0] and a[1] != b[1] and not roomy(*(round(v, 2) for v in (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, g))):      # 窄处只走正直线
                return False
            z = g
        return abs(z - b[2]) < .1
    legs, i = [], 0
    while i < len(path) - 1:
        j = i + 1
        for q in range(i + 2, min(i + 60, len(path))):
            if 0 < math.dist(path[i][:2], path[q][:2]) < 9 and straight(path[i], path[q]):
                j = q
        legs.append((path[i], path[j]))
        i = j
    return legs


if "tour" in sys.argv:
    tour, at = [], A.TOUR[0]
    for want in A.TOUR[1:]:
        off = np.linalg.norm((pts - want) * [1, 1, 3], axis=1)      # 取最近的可站位置
        goal = tuple(float(v) for v in pts[off.argmin()])
        if off.min() > 1:
            print("巡检点偏差大", want, "→", goal)
        got = walkway(at, goal)
        tour += got
        at = got[-1][1]
    (HERE / "play_route.json").write_text(json.dumps([[[round(v * U, 1) for v in p] for p in leg] for leg in tour]))
    print(f"[{time.time() - t0:.0f}s] 巡检路线 {len(tour)} 段，{sum(math.dist(a[:2], b[:2]) for a, b in tour):.0f} m")
rng = np.random.default_rng(3)
eye = pts[rng.choice(len(pts), 500, replace=False)] + [0, 0, 1.6]
best = []
for a in range(len(eye)):
    d = np.linalg.norm(eye - eye[a], axis=1)
    for b in np.flatnonzero((d > 38) & (np.arange(len(eye)) > a)):
        v = (eye[b] - eye[a]) / d[b]
        if cast(eye[a], v, d[b]) is None:
            best.append((round(float(d[b]), 1), eye[a].round(1).tolist(), eye[b].round(1).tolist()))
best.sort(reverse=True)
print(f"[{time.time() - t0:.0f}s] 超过 38 m 的视线 {len(best)} 对", *best[:8], sep="\n  ")
