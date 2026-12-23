"""给 STREAM 布光：灯具按房间分组，按地面照度统一定流明，写 stream_lights.json。
分两步，第二步不用打开模型，改参数后只重跑它：
blender -b --factory-startup --disable-autoexec stream_light.blend --python-exit-code 1 -P cs2/light_stream.py -- soup 几何缓存.npz
blender -b --factory-startup --python-exit-code 1 -P cs2/light_stream.py -- lights 几何缓存.npz
只算直射光，未计阳光和反弹。单位：位置为游戏单位，照度为 lx。"""
import json
import sys
import time
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

STEP, CACHE = sys.argv[-2:]
sys.argv[-1] = STEP
sys.path.insert(0, str(Path(__file__).resolve().parent))
from export_stream import CENTER, ROOT, U, frame, gather, soup  # noqa: E402

KINDS = {  # 灯具: (组半径 m, 目标照度 lx, 射程)
    "长条平板吊灯": (3.4, 1.0, 460), "平板灯": (3.4, 1.0, 460), "嵌装小筒灯": (3.2, 1.15, 640),
    "顶部_筒灯": (3.2, 1.15, 640), "钟形灯": (3.0, 1.15, 1150), "补光": (0, 1.0, 460)}
LUX = 5                             # 目标照度 1.0 对应的直射照度，决定整体亮度
FLOORS = [0, 5.0, 9.5, 14.0]
COLS, ROWS = [-41.5, 41.5], [-36, 36]      # 每层一个探针体积。层内再切开，地面会在边界上露出暗缝
HEIGHTS = [-.25, 4.738, 9.188, 13.688, 19.5]
DIRS = [(np.cos(a), np.sin(a), 0) for a in np.arange(0, 2 * np.pi, np.pi / 8)]
t0 = time.time()
say = lambda *a: print(f"[{time.time() - t0:.0f}s]", *a, flush=True)


def mesh_soup(objects):
    out = []
    for o in objects:
        if any(k in o.name for k in ("门扇", "闭门器", "连杆", "滑块", "灯")):
            continue
        s = soup(o)
        if s is not None:
            r, t = frame(o.matrix_world)
            out.append(s[0] @ r.T + t)
    return np.concatenate(out)


if STEP == "soup":
    parts, single = gather()
    say("模型就绪")
    tri = mesh_soup(single)
    area = np.linalg.norm(np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0]), axis=1) / 2
    lamps = {}
    for (mesh, _), obs in parts.items():
        kind = next((k for k in KINDS if k in mesh), None)
        if kind:
            lamps.setdefault(kind, []).extend(frame(o.matrix_world)[1] for o in obs)
    np.savez(CACHE, tri=tri[area > 4e-4].astype(np.float32), **{f"lamp_{k}": np.array(v) for k, v in lamps.items()})
    say("SOUP_OK", len(tri), {k: len(v) for k, v in lamps.items()})
    sys.exit(0)
cache = np.load(CACHE)
tri = cache["tri"]
bvh = BVHTree.FromPolygons(tri.reshape(-1, 3).tolist(), np.arange(len(tri) * 3).reshape(-1, 3).tolist(), all_triangles=True)
say("三角面", len(tri))


def ray(p, d, far):
    return bvh.ray_cast(Vector(p), Vector(d), far)[3]


def clear(a, b):
    d = Vector(b) - Vector(a)
    n = d.length
    return n < .06 or bvh.ray_cast(Vector(a), d / n, n - .05)[3] is None


# 发光点取在灯具下方，嵌在吊顶里的灯不会被吊顶挡住
lamps = {k[5:]: cache[k] - [0, 0, .5 if "钟形灯" in k else .3] for k in cache.files if k.startswith("lamp_")}
groups = []
for kind, pts in lamps.items():
    left = list(range(len(pts)))
    while left:
        a = left[0]
        near = [b for b in left if np.linalg.norm(pts[a] - pts[b]) < KINDS[kind][0] * 1.6 and clear(pts[a], pts[b])]
        c = pts[near].mean(0)
        a = min(near, key=lambda b: np.linalg.norm(pts[b] - c))      # 以组心最近的灯为准再收一次
        near = [b for b in left if np.linalg.norm(pts[a] - pts[b]) < KINDS[kind][0] and clear(pts[a], pts[b])] or [a]
        groups.append((kind, pts[a], len(near)))
        left = [b for b in left if b not in near]
data = json.loads((ROOT / "cs2/stream_cells.json").read_text(encoding="utf-8"))
for x, y, _, top in data["stairs"]:
    groups.append(("楼梯间", np.array([x, y, top - 24]) / U, 0))
KINDS["楼梯间"] = (0, 1.0, 460)
say("光源", len(groups), Counter(g[0] for g in groups))

# 地面采样：每层 1 m 网格，离地 5 cm，头顶要有遮盖
pts, floor = [], []
for f, z in enumerate(FLOORS):
    for x in np.arange(-41, 41, 1.):
        for y in np.arange(-34, 34, 1.):
            d = ray((x, y, z + 1.3), (0, 0, -1), 1.6)
            if d is not None and ray((x, y, z + 1.3), (0, 0, 1), 30) is not None:
                pts.append((x, y, z + 1.35 - d))
                floor.append(f)
pts, floor = np.array(pts), np.array(floor)
say("采样点", Counter(floor.tolist()))


def reach_of(kind, p):
    """一盏灯每流明在各采样点的直射照度。"""
    v = p - pts
    d = np.linalg.norm(v, axis=1)
    reach = KINDS[kind][2] / U
    e = np.zeros(len(pts))
    for i in np.flatnonzero((d < reach) & (v[:, 2] > .3)):
        if clear(p, pts[i]):
            e[i] = v[i, 2] / d[i] ** 3 * (1 - (d[i] / reach) ** 4) / (4 * np.pi)
    return e


rows = [reach_of(kind, p) for kind, p, _ in groups]
# 补光：看不到天空的成片暗区，在顶棚下加灯
flux = np.sum(rows, 0)
low = flux < np.median(flux[flux > 0]) * .12
rng = np.random.default_rng(1)
sky = rng.normal(size=(40, 3))
sky[:, 2] = np.abs(sky[:, 2])
sky /= np.linalg.norm(sky, axis=1, keepdims=True)
hollow = lambda p: -2 < p[0] < 10 and -5 < p[1] < 10 and p[2] < 1.5      # 大阶梯底下的封闭空腔
inside = np.array([low[i] and abs(p[0]) < 38.6 and not hollow(p) and np.mean([ray(p, d, 60) is None for d in sky]) < .06 for i, p in enumerate(pts)])
while inside.any():
    near = {i: np.flatnonzero(inside & (np.linalg.norm(pts - pts[i], axis=1) < 2.6)) for i in np.flatnonzero(inside)}
    i = max(near, key=lambda k: len(near[k]))
    if len(near[i]) < 9:
        break
    c = pts[near[i]].mean(0)
    i = min(near[i], key=lambda k: np.linalg.norm(pts[k] - c))
    p = pts[i] + [0, 0, min(ray(pts[i], (0, 0, 1), 30) or 3, 4.4) - .35]
    e = reach_of("补光", p)
    groups.append(("补光", p, 0))
    rows.append(e)
    hit = inside & (e > 0) & (np.linalg.norm(pts - pts[i], axis=1) < 4)
    hit[i] = True
    inside &= ~hit
say("补光", [g[1].round(1).tolist() for g in groups if g[0] == "补光"])
A = np.array(rows, np.float32)                                  # 每流明在各点的直射照度
say("射线算完")
goal = np.array([KINDS[g[0]][1] for g in groups])
weight = A / np.maximum(A.sum(0), 1e-9)
target = np.where(A.sum(0) > 0, (weight * goal[:, None]).sum(0), 0) * LUX
lm = np.full(len(groups), 300., np.float32)
for _ in range(50):
    e = np.maximum(lm @ A, 1e-6)
    w = A * (e > 1e-5)
    ratio = (w * np.clip(target / e, .2, 5)).sum(1) / np.maximum(w.sum(1), 1e-9)
    lm = np.clip(lm * np.where(w.sum(1) > 0, ratio, 1) ** .7, LUX * 2, LUX * 260)
e = lm @ A
lit = A.sum(0) > 0
for f in range(4):
    q = e[lit & (floor == f)] / LUX
    print(f"{f + 1} 层 照度/目标 5%/50%/95%:", np.percentile(q, [5, 50, 95]).round(2), " 无直射点", int((~lit & (floor == f)).sum()), "/", int((floor == f).sum()))
for k in KINDS:
    q = lm[[g[0] == k for g in groups]]
    if len(q):
        print(k, len(q), "流明 最小/中位/最大", q.min().round(), np.median(q).round(), q.max().round())
# 探针体积：上下边界藏在楼板里，与导出切块的分层对齐。反射从该层最空旷的一点拍
probes = []
for f, (z0, z1) in enumerate(zip(HEIGHTS, HEIGHTS[1:])):
    for x0, x1 in zip(COLS, COLS[1:]):
        for y0, y1 in zip(ROWS, ROWS[1:]):
            here = np.flatnonzero((floor == f) & (pts[:, 0] > x0) & (pts[:, 0] < x1) & (pts[:, 1] > y0) & (pts[:, 1] < y1) & (e > .4 * LUX))
            if not len(here):
                continue
            room = [min((ray(pts[i] + [0, 0, 1.5], d, 12) or 12) for d in DIRS) for i in here]
            eye = pts[here[int(np.argmax(room))]] + [0, 0, 1.5]
            probes.append([(eye * U).round(1).tolist(), (np.array([x0, y0, z0]) * U).round(1).tolist(), (np.array([x1, y1, z1]) * U).round(1).tolist()])
say("探针区", len(probes))
dark = pts[(e < .25 * LUX)]
print("暗点", len(dark))
(ROOT / "cs2/stream_lights.json").write_text(json.dumps({
    "lights": [[g[0], *(g[1] * U).round(1).tolist(), round(float(v)), KINDS[g[0]][2]] for g, v in zip(groups, lm)],
    "probes": probes, "dark": dark.round(2).tolist()}, ensure_ascii=False), encoding="utf-8")
say("LIGHT_OK")
