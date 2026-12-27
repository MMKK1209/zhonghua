"""回读 Fence_Set.blend，检查尺寸、网格、悬空、重面、拼接和引用。结果写 previews/Fence_Set/check.txt。

blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P scripts/check_fence_set.py
"""
from collections import defaultdict
from itertools import combinations
from pathlib import Path
import sys

import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

sys.path.insert(0, str(Path(__file__).resolve().parent))
import fence_set as S

bpy.ops.wm.open_mainfile(filepath=str(S.BLEND))
bad, log = [], []


def check(ok, text):
    log.append(('通过  ' if ok else '失败  ')+text)
    print(log[-1])
    if not ok:
        bad.append(text)


def pieces(me):
    """按共用顶点分成一块块的封闭体。"""
    up = list(range(len(me.vertices)))

    def root(i):
        while up[i] != i:
            up[i] = up[up[i]]
            i = up[i]
        return i
    for e in me.edges:
        a, b = (root(i) for i in e.vertices)
        up[a] = b
    out = defaultdict(list)
    for p in me.polygons:
        out[root(p.vertices[0])].append(p)
    return list(out.values())


def solids(o, M):
    """每块：世界坐标的三角面、所属零件。"""
    me = o.data
    me.calc_loop_triangles()
    co = [M @ v.co for v in me.vertices]
    tri = defaultdict(list)
    for t in me.loop_triangles:
        tri[t.polygon_index].append(tuple(t.vertices))
    return [(o.name, [[co[i] for i in t] for p in g for t in tri[p.index]]) for g in pieces(me)]


def box(T):
    a = np.array([p for t in T for p in t])
    return a.min(0), a.max(0)


def tree(T):
    return BVHTree.FromPolygons([p for t in T for p in t], [(3*i, 3*i+1, 3*i+2) for i in range(len(T))])


def inside(p, T, t):
    """点在封闭体里：斜着射一条线，数穿过几次。"""
    d, n, q = Vector((.3131, .5417, .7793)).normalized(), 0, Vector(p)
    while True:
        h = t.ray_cast(q, d)
        if h[0] is None:
            return n % 2 == 1
        n, q = n+1, h[0]+d*1e-5


def connected(L):
    """所有块经接触或嵌入连成几组。"""
    B, R, up = [box(T) for _, T in L], [tree(T) for _, T in L], list(range(len(L)))

    def root(i):
        while up[i] != i:
            i = up[i]
        return i
    for i, j in combinations(range(len(L)), 2):
        if root(i) != root(j) and (B[i][0] <= B[j][1]+1e-5).all() and (B[j][0] <= B[i][1]+1e-5).all():
            if R[i].overlap(R[j]) or inside(L[i][1][0][0], L[j][1], R[j]) or inside(L[j][1][0][0], L[i][1], R[i]):
                up[root(i)] = root(j)
    g = defaultdict(list)
    for i in range(len(L)):
        g[root(i)].append(i)
    return list(g.values())


def clip(P, Q):
    """两个凸多边形（二维，逆时针）的公共面积。"""
    for a, b in zip(Q, Q[1:]+Q[:1]):
        out = []
        f = lambda p: (b[0]-a[0])*(p[1]-a[1])-(b[1]-a[1])*(p[0]-a[0])
        for p, q in zip(P, P[1:]+P[:1]):
            u, v = f(p), f(q)
            if u >= 0:
                out.append(p)
            if u*v < 0:
                out.append((p[0]+(q[0]-p[0])*u/(u-v), p[1]+(q[1]-p[1])*u/(u-v)))
        P = out
        if len(P) < 3:
            return 0.
    return abs(sum(p[0]*q[1]-q[0]*p[1] for p, q in zip(P, P[1:]+P[:1])))/2


def doubles(L, gap=2e-4):
    """不同块之间朝向相同、贴在同一平面上又相互重叠的面（会闪）。返回 (面积, 甲, 乙, 位置)。"""
    G = defaultdict(list)
    for i, (_, T) in enumerate(L):
        for t in T:
            n = (t[1]-t[0]).cross(t[2]-t[0])
            if n.length < 1e-10:
                continue
            n.normalize()
            d = n.dot(t[0])
            G[tuple(round(c, 2)+0. for c in n)].append((d, i, n, t))
    out = []
    for g in G.values():
        g.sort(key=lambda q: q[0])
        for k, (d, i, n, t) in enumerate(g):
            x = n.orthogonal().normalized()
            y = n.cross(x)
            A = [(p.dot(x), p.dot(y)) for p in t]
            lo, hi = np.min(A, 0), np.max(A, 0)
            for d2, j, n2, t2 in g[k+1:]:
                if d2-d > gap:
                    break
                if i == j or n.dot(n2) < .99999:
                    continue
                C = [(p.dot(x), p.dot(y)) for p in t2]
                if (np.min(C, 0) >= hi).any() or (np.max(C, 0) <= lo).any():
                    continue
                a = clip(A, C)
                if a > 1e-7:
                    out.append((a, L[i][0], L[j][0], tuple(round(c, 3) for c in t[0])))
    return out


kit = {k: bpy.data.objects.get('WQ_'+k) for k in S.LENGTH}
check(all(kit.values()), '四种零件都在')
for k, o in kit.items():
    me = o.data
    lo, hi = np.array([v.co for v in me.vertices]).min(0), np.array([v.co for v in me.vertices]).max(0)
    want = S.LENGTH[k]+(0 if '柱' in k else .04)               # 跨的基座两端各插进柱子 2 cm
    top = S.COL_TOP+.482 if '柱' in k else S.POST_TOP+.01
    check(abs(hi[0]-lo[0]-want) < 1e-4 and abs(hi[0]+lo[0]) < 1e-4, f'{k} 长 {hi[0]-lo[0]:.3f}，左右对称于原点')
    check(abs(hi[2]-top) < 1e-3 and abs(lo[2]-S.DEEP) < .021, f'{k} 顶 {hi[2]:.3f}，底 {lo[2]:.3f}')
    use = defaultdict(int)
    for p in me.polygons:
        for e in p.edge_keys:
            use[e] += 1
    check(set(use.values()) == {2}, f'{k} 每条边正好两个面，全部封闭')
    g = pieces(me)
    vol = [sum(me.vertices[p.vertices[0]].co.dot(me.vertices[p.vertices[i]].co.cross(me.vertices[p.vertices[i+1]].co)) for p in q for i in range(1, len(p.vertices)-1))/6 for q in g]
    check(min(vol) > 0, f'{k} {len(g)} 块，法线都朝外')
    check(min(p.area for p in me.polygons) > 1e-9, f'{k} 没有零面积面')
    L = solids(o, o.matrix_basis.to_3x3().to_4x4())
    c = connected(L)
    check(len(c) == 1, f'{k} 零件都连着'+('' if len(c) == 1 else f'，散成 {len(c)} 组：'+str([[tuple(round(float(v), 3) for v in box(L[i][1])[0]) for i in q[:2]] for q in c[:6]])))
    d = doubles(L)
    check(not d, f'{k} 没有同向重合面'+('' if not d else f'：{len(d)} 对，最大 {sorted(d, reverse=True)[:3]}'))
    check(o.asset_data is not None and all(o.get(q) for q in ('依据', '可信度', '未核实')), f'{k} 已标记资产，有依据、可信度、未核实')
    check(all(m and m.name.startswith('WQ_') for m in me.materials), f'{k} 材质齐全')

seg = bpy.data.collections['WQ_样板段']
O = sorted(seg.objects, key=lambda o: o.name)
check([o.name.split('_')[-1] for o in O] == list(S.PATTERN), '样板段零件顺序正确')
check(all(o.data is kit[n].data for o, n in zip(O, S.PATTERN)), '样板段共用零件网格')
x = 0.
for o, n in zip(O, S.PATTERN):
    if abs(o.location.x-x-S.LENGTH[n]/2) > 1e-5:
        check(False, f'{o.name} 位置不对')
    x += S.LENGTH[n]
check(abs(x-seg['长度']) < 1e-6 and abs(x-15.5) < 1e-6, f'样板段长 {x:.3f}')
# 首尾相接：同一段沿 x 再摆一次。圆徽内部上面已查过，这里只查跨零件的
from mathutils import Matrix
W = [q for k in (0, 1) for o in O for q in solids(o, Matrix.Translation((o.location.x+k*x, 0, 0)))]
W = [(f'{n}@{i}', T) for i, (n, T) in enumerate(W) if len(T) < 400 and box(T)[1][0]-box(T)[0][0] > .011 or len(T) >= 400]
near = [q for q in W if min(abs((box(q[1])[0][0]+box(q[1])[1][0])/2-c) for c in np.cumsum([0]+[S.LENGTH[n] for n in S.PATTERN*2])) < .8 or box(q[1])[1][0]-box(q[1])[0][0] > 2]
d = [q for q in doubles(near) if q[1].split('@')[0] != q[2].split('@')[0]]
check(not d, f'两段首尾相接，零件之间没有同向重合面（查 {len(near)} 块）'+('' if not d else f'：{sorted(d, reverse=True)[:3]}'))
big = [q for q in near if box(q[1])[1][0]-box(q[1])[0][0] > .2 and box(q[1])[0][2] < -.1]
check(len(connected(big)) == 1, f'两段首尾相接，柱和基座连成一条（{len(big)} 块）')
check(not bpy.data.libraries and not [i for i in bpy.data.images if i.source == 'FILE'], '没有外部引用和缺失文件')
check(not [m.name for m in bpy.data.materials if '.0' in m.name], '没有重名材质')
S.OUT.mkdir(parents=True, exist_ok=True)
(S.OUT/'check.txt').write_text('\n'.join(log+[f'共 {len(log)} 项，失败 {len(bad)} 项'])+'\n', encoding='utf-8')
print(f'共 {len(log)} 项，失败 {len(bad)} 项')
sys.exit(1 if bad else 0)
