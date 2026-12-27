"""全校 0.6.0：从 0.5.1 加劳劳亭花园。STREAM、行政楼、教学楼、食堂、操场构件都不变。

blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P scripts/campus_0_6_0.py [-- 输出.blend]

花园直接做进全校，不出单体（用户 2026-12-27）。平面和标高在 laolao_plan_0_6_0.py，亭子和石头在 laolao_parts_0_6_0.py。
地面是一整块高度场：把坡地在花园范围内的三角形拿掉，用同一圈边界重新剖分，所以和周围没有缝。
"""
import csv
import json
from math import atan2, ceil, cos, hypot, pi, radians, sin
from pathlib import Path
import os
import random
import sys
import time

import bpy
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree
from mathutils.geometry import delaunay_2d_cdt

sys.path.insert(0, str(Path(__file__).resolve().parent))
from campus_0_3_0 import I, M, MODEL, ROOT
import laolao_parts_0_6_0 as L
import laolao_plan_0_6_0 as G
from laolao_parts_0_6_0 import Shape

BASE, OUT = MODEL/'Zhonghua_Yuhua_0_5_1.blend', MODEL/'Zhonghua_Yuhua_0_6_0.blend'
PREV = ROOT/'previews/Campus_0_6_0'
VERSION, REVIEW = '0.6.0', '全校 0.6.0 复核'
BANK, NAME, COL = '场地_西区_坡地', '场地_西区_劳劳亭花园', '场地_劳劳亭花园'
PRE = 'CC_劳劳亭_'

REF = 'references/劳劳亭花园/'
A = f'小红书照片 {REF}照片（2026-03 发布）'
B_ = f'小红书照片 {REF}照片 B01、B18（2026-09-18）'
C_ = f'小红书照片 {REF}照片 C01–C05（2025-11 发布）'
O = f'俯拍帧 {REF}视频帧 O'
G24 = f'官方视频截帧 {REF}视频帧 G1–G8（2024 年春）'
SAT = 'Esri 影像 2025-06-05'
SAID = '用户 2026-12-27'


def note(o, basis, sure, todo, what='新建'):
    o['全校版本'], o['依据'], o['可信度'], o['未核实'], o[REVIEW] = VERSION, basis, sure, todo, what


def put(shape, name, origin, sure, todo, basis):
    o = bpy.data.objects.new(PRE+name, shape.mesh('ME_'+PRE+name, origin))
    o.matrix_world = M@Matrix.Translation(Vector(origin))
    bpy.data.collections[COL].objects.link(o)
    note(o, basis, sure, todo)
    return o


# ---------------------------------------------------------------- 高度场
_SEG = {}


def near(p, ring, closed=True):
    """点到折线的距离和沿线长度。线段表按对象缓存。"""
    k = (id(ring), len(ring), closed)
    if k not in _SEG:
        q = np.array([tuple(c)[:2] for c in ring], float)
        e = np.roll(q, -1, 0) if closed else q[1:]
        s = q if closed else q[:-1]
        d = e-s
        LL = (d*d).sum(1)
        ok = LL > 1e-12
        L_ = np.sqrt(LL)
        _SEG[k] = (s[ok], d[ok], LL[ok], (np.cumsum(L_)-L_)[ok], ring)      # 留住 ring，免得 id 被重用
    s, d, LL, run, _ = _SEG[k]
    w = np.array(p, float)[:2]-s
    t = np.clip((w*d).sum(1)/LL, 0, 1)
    r = np.hypot(*(w-t[:, None]*d).T)
    i = int(r.argmin())
    return float(r[i]), float(run[i]+t[i]*LL[i]**.5)


class Land:
    def __init__(self, old):
        self.old = old
        self.pools = [(G.smooth(G.POND, .4), G.WATER), (G.smooth(G.CASCADE, .4), G.UPPER)]
        self.lanes = [G.lane(tuple(r)) for r in G.LANES]
        self.slabs = [G.lane(tuple(r)) for r in G.SLABS]
        self.east = G.lane(tuple(G.EAST))
        self.flights = {}
        for k, f in G.FLIGHTS.items():
            line = G.smooth(f['line'], .1, closed=False)
            size = sum(hypot(b[0]-a[0], b[1]-a[1]) for a, b in zip(line, line[1:]))
            n = ceil((G.TERRACE-f['foot'])/f['rise'])
            self.flights[k] = dict(line=line, size=size, n=n, rise=(G.TERRACE-f['foot'])/n, tread=min(f['tread'], size/(n-1)), w=f['w'], foot=f['foot'])

    def base(self, x, y):
        h = self.old.ray_cast(Vector((x, y, 50)), Vector((0, 0, -1)))
        if h[0] is None:
            q = self.old.find_nearest(Vector((x, y, 4)))
            return q[0].z
        return h[0].z

    @staticmethod
    def back(y):
        """石台下面的土：南边跌水后面往下斜。y 是亭子自身坐标。"""
        return 3.5+3.05*min(1, max(0, (y+1.7)/2.3))

    def z(self, x, y):
        p = (x, y)
        z = self.base(x, y)
        d, _ = near(p, G.TERR)
        if G.inside(p, G.TERR):
            z = self.back(G.into(p)[1])
        else:                                                 # 亭子下面的土石堆，往四周放坡
            X, Y = G.into(p)
            if Y > G.SLAB[2]+.2:                               # 南面是跌水，不堆土
                z = max(z, min(6.95-1.18*max(d, .2), self.back(Y)+.3))
        for ring, w in self.pools:
            d, _ = near(p, ring)
            top = w+(G.RIM-G.WATER)
            if G.inside(p, ring):
                return max(top-G.SLOPE*d, w-.55)
            if d < 3.2:
                t = d/3.2
                t = t*t*(3-2*t)
                z = top+(z-top)*t if z < top+1.2 else min(z, top+d*1.5+.05)
        for c, h, r, fade in G.PADS:
            d = hypot(p[0]-c[0], p[1]-c[1])
            if d < r+fade:
                t = max(0, min(1, (d-r)/fade))
                t = t*t*(3-2*t)
                e = min(near(p, q)[0] for q, _ in self.pools)
                z += (h-z)*(1-t)*min(1, e/.9)
        for f in self.flights.values():
            d, s = near(p, f['line'], closed=False)
            if d < f['w']/2+.9:
                h = max(f['foot'], G.TERRACE-f['rise']*(s/f['tread']+1))-(.10 if s < f['tread']*(f['n']-1) else .0)
                t = max(0, min(1, (d-f['w']/2)/.9))
                z = h+(z-h)*t if d > f['w']/2 else h
        return z


def ground(log):
    o = bpy.data.objects[BANK]
    me = o.data
    T = I@o.matrix_world
    loc = [T@v.co for v in me.vertices]
    pick, tri = [], []
    for p in me.polygons:
        q = [loc[i] for i in p.vertices]
        c = sum(q, Vector())/len(q)
        if p.normal.z > .3 and G.inside((c.x, c.y), G.REGION):
            pick.append(p.index)
            tri.append(tuple(p.vertices))
    old = BVHTree.FromPolygons(loc, tri)
    land = Land(old)
    edge = {}
    for f in tri:
        for a, b in zip(f, f[1:]+f[:1]):
            edge[(a, b)] = 1
    key = lambda i: (round(loc[i].x, 4), round(loc[i].y, 4), round(loc[i].z, 4))
    have = {(key(a), key(b)) for a, b in edge}
    rimedges = [(a, b) for a, b in edge if (key(b), key(a)) not in have]
    pts, seen, edges = [], {}, []

    def point(p, tag=None):
        k = (round(p[0], 4), round(p[1], 4))
        if k not in seen:
            seen[k] = len(pts)
            pts.append(Vector(p[:2]))
        return seen[k]
    fixed = {}
    for a, b in rimedges:
        i, j = point(loc[a]), point(loc[b])
        fixed[i], fixed[j] = a, b
        edges.append((i, j))
    nb = len(pts)
    outline = [(pts[a], pts[b]) for a, b in edges]

    def within(p):                                            # 奇偶规则，边界可能不止一圈
        n = 0
        for a, b in outline:
            if (a.y > p[1]) != (b.y > p[1]) and p[0] < (b.x-a.x)*(p[1]-a.y)/(b.y-a.y)+a.x:
                n += 1
        return n % 2 == 1

    def ring(r, closed=True):
        r = [p for p in r]
        k = [point(p) if within(p) else None for p in r]
        for a, b in zip(k, k[1:]+k[:1] if closed else k[1:]):
            if a is not None and b is not None and a != b:
                edges.append((a, b))
    for r, w in land.pools:
        for d in (0, -.45, -.92):
            ring(G.offset(r, d) if d else r)
    zones = [(L.SETT, q) for q in land.lanes]+[(L.SETT, G.QUAY)]+[(L.FLAG, q) for q in land.slabs]+[(L.SETT, land.east)]
    for _, q in zones:
        ring(q)
    verge = G.lane((*G.LANES[0][:-1], G.LANES[0][-1]+2*G.VERGE))
    lawns = [verge]+[G.smooth(q, .6) for q in G.LAWNS]
    for q in lawns:
        ring(q)
    for f in land.flights.values():
        ring(G.lane((*f['line'][::4], f['line'][-1], f['w'])))
    x0, x1 = min(p.x for p in pts), max(p.x for p in pts)
    y0, y1 = min(p.y for p in pts), max(p.y for p in pts)
    fine = 0
    rimpts = np.array([p[:] for p in pts[:nb]])
    n = int((x1-x0)/.5)
    for i in range(n+1):
        for j in range(int((y1-y0)/.5)+1):
            x, y = x0+i*.5+.013, y0+j*.5+.017
            d = near((x, y), G.TERR)[0]
            step = 1 if d < 5.5 or G.inside((x, y), G.TERR) else 2
            if i % step or j % step or not within((x, y)):
                continue
            if (((rimpts-(x, y))**2).sum(1)).min() < .16:
                continue
            point((x, y))
            fine += 1
    v, _, f, orig, *_ = delaunay_2d_cdt(pts, edges, [], 0, 1e-4)
    back = {}
    for k, src in enumerate(orig):
        for s in src:
            if s in fixed:
                back[k] = fixed[s]
    inv = T.inverted()
    z = []
    for k, p in enumerate(v):
        if k in back:                                         # 边界点照抄原坐标
            z.append(loc[back[k]].z)
        else:
            z.append(land.z(p.x, p.y))
    # 限坡：池子、踏步和外圈不动，其余三角形坡度超过 1.5 的，把三个点往平均高收
    lock = [k in back or any(G.inside(p, r) or near(p, r)[0] < .02 for r, _ in land.pools) or any(near(p, g_['line'], closed=False)[0] < g_['w']/2+.02 for g_ in land.flights.values()) for k, p in enumerate(v)]
    zz, free = np.array(z), ~np.array(lock)
    tri3 = np.array([q for q in f if len(q) == 3])
    xy = np.array([p[:] for p in v])
    e1, e2 = xy[tri3[:, 1]]-xy[tri3[:, 0]], xy[tri3[:, 2]]-xy[tri3[:, 0]]
    det = e1[:, 0]*e2[:, 1]-e1[:, 1]*e2[:, 0]
    good = np.abs(det) > 1e-7
    tri3, e1, e2, det = tri3[good], e1[good], e2[good], det[good]
    for turn in range(1500):
        d1, d2 = zz[tri3[:, 1]]-zz[tri3[:, 0]], zz[tri3[:, 2]]-zz[tri3[:, 0]]
        g_ = np.hypot((d1*e2[:, 1]-d2*e1[:, 1])/det, (d2*e1[:, 0]-d1*e2[:, 0])/det)
        over = (g_ > 1.5) & free[tri3].any(1)
        if not over.any():
            break
        q = tri3[over]
        k = (1-1.45/g_[over])[:, None]*.5
        move = (zz[q].mean(1)[:, None]-zz[q])*k
        s_, n_ = np.zeros(len(zz)), np.zeros(len(zz))
        np.add.at(s_, q, move)
        np.add.at(n_, q, 1)
        zz += np.where(free & (n_ > 0), s_/np.maximum(n_, 1), 0)
    log['限坡'] = dict(轮数=turn+1, 改动点=int((np.abs(zz-np.array(z)) > 1e-3).sum()))
    z = zz.tolist()
    co = [tuple(me.vertices[back[k]].co) if k in back else tuple(inv@Vector((p.x, p.y, z[k]))) for k, p in enumerate(v)]
    faces, mats = [], []
    names = [L.SOIL, L.LAWN, L.CEMENT, L.SETT, L.FLAG]
    for t in f:
        c = sum((v[i] for i in t), Vector((0, 0)))/len(t)
        p = (c.x, c.y)
        if not within(p):
            continue
        a, b, d = (v[i] for i in t[:3])
        if abs((b-a).cross(d-a)) < 1e-7:
            continue
        t = list(t) if (b-a).cross(d-a) > 0 else list(t)[::-1]
        m = L.SOIL
        wet = any(G.inside(p, r) for r, _ in land.pools)
        zone = next((m_ for m_, q in zones if G.inside(p, q)), None)
        if wet:
            m = L.CEMENT
        elif zone:
            m = zone
        elif any(G.inside(p, q) for q in lawns) and near(p, G.TERR)[0] > 4.6:
            m = L.LAWN
        faces.append(t)
        mats.append(names.index(m))
    new = bpy.data.meshes.new('ME_'+NAME)
    new.from_pydata(co, [], faces)
    for q in names:
        new.materials.append(bpy.data.materials[q])
    new.polygons.foreach_set('material_index', mats)
    new.update()
    L.box_uv(new, np.array([(p.x, p.y, h) for p, h in zip(v, z)]))
    g = bpy.data.objects.new(NAME, new)
    g.matrix_world = o.matrix_world.copy()
    bpy.data.collections['场地_地面'].objects.link(g)
    lo, hi = min(z), max(z)
    g['绝对标高'] = f'{lo+25.6:.3f} 至 {hi+25.6:.3f}'
    note(g, f'{SAT}；{O}；{A}；{G24}', '池岸、小路由影像和俯拍帧两边互相核对，误差约 1 m；水面标高由倒影和桥桩两种办法得出', '岸边放坡、池底深 0.55 m、土石堆的坡度、被树遮住的小路和草地范围为推定；植物没有建，只留草地和土面')
    import bmesh
    b = bmesh.new()
    b.from_mesh(me)
    b.faces.ensure_lookup_table()
    bmesh.ops.delete(b, geom=[b.faces[i] for i in pick], context='FACES')
    b.to_mesh(me)
    b.free()
    me.update()
    o['全校版本'], o[REVIEW] = VERSION, '劳劳亭花园范围内的三角形移走，换成花园地面；其余的点和面没有动'
    log['地面'] = dict(拿掉=len(pick), 边界=len(rimedges), 新面=len(faces), 格点=fine, 标高=[round(lo+25.6, 2), round(hi+25.6, 2)])
    g['花园边界点'] = len(back)
    return land, BVHTree.FromPolygons([(p.x, p.y, h) for p, h in zip(v, z)], faces)


class Top:
    def __init__(self, tree):
        self.tree = tree

    def __call__(self, x, y, default=4.0):
        h = self.tree.ray_cast(Vector((x, y, 30)), Vector((0, 0, -1)))
        return h[0].z if h[0] else default


# ---------------------------------------------------------------- 水
def water(land):
    for name, (r, w) in zip(('大池水面', '跌水池水面'), land.pools):
        P = Shape()
        ring = G.offset(r, -.26)
        pts = [Vector(p) for p in ring]
        v, _, f, *_ = delaunay_2d_cdt(pts, [(i, (i+1) % len(pts)) for i in range(len(pts))], [], 1, 1e-4)
        f = [t if (v[t[1]]-v[t[0]]).cross(v[t[2]]-v[t[0]]) > 0 else t[::-1] for t in f]
        n = len(v)
        e = {}
        for t in f:
            for a, b in zip(t, list(t[1:])+[t[0]]):
                e[(a, b)] = 1
        side_ = [(b, a, a+n, b+n) for a, b in e if (b, a) not in e]
        P.add(L.WATER, [(p.x, p.y, w) for p in v]+[(p.x, p.y, w-G.SHEET) for p in v], [tuple(t) for t in f]+[tuple(i+n for i in t[::-1]) for t in f]+side_)
        put(P, name, (*G.offset(r, 0)[0], w), '大池水面 28.70 由倒影和桥桩落点两种办法得出，误差约 0.2 m' if name[0] == '大' else '跌水池在大池东南，中间隔一排石头，照片清楚', '做成静止薄片，没有鱼、睡莲和喷泉' if name[0] == '大' else '水面比大池高 0.20 m 为推定；没有睡莲和种植箱', f'{A}；{G24}；{SAT}')


# ---------------------------------------------------------------- 桥和平台
def boards(P, mat, ring, u, z0, z1, w=.142, gap=.006, long=None):
    """木板铺面：板长沿 u。"""
    from stream_v6_9_2 import clip
    s = hypot(*u)
    u = (u[0]/s, u[1]/s)
    o = ring[0]
    q = [((p[0]-o[0])*u[0]+(p[1]-o[1])*u[1], -(p[0]-o[0])*u[1]+(p[1]-o[1])*u[0]) for p in ring]
    a0, a1, b0, b1 = min(p[0] for p in q), max(p[0] for p in q), min(p[1] for p in q), max(p[1] for p in q)
    long = long or a1-a0+1
    for j in range(int((b1-b0)/w)+1):
        for i in range(int((a1-a0)/long)+1):
            r = clip(q, a0+i*long+(gap/2 if i else -1), a0+(i+1)*long-gap/2, b0+j*w+gap/2, b0+(j+1)*w-gap/2)
            if len(r) > 2 and abs(L.G_area(r)) > .002:
                P.slab(mat, [(o[0]+u[0]*a-u[1]*b, o[1]+u[1]*a+u[0]*b) for a, b in r], z0, z1)


def bridge(top):
    c, w, z = G.BRIDGE, G.BRIDGE_W, G.DECK
    lft, rgt = side(c, w/2), side(c, -w/2)
    P, R = Shape(), Shape()
    for i in range(len(c)-1):
        u = (c[i+1][0]-c[i][0], c[i+1][1]-c[i][1])
        q = [rgt[i], rgt[i+1], lft[i+1], lft[i]]
        n = (-u[1], u[0])
        boards(P, L.DECKING, q, n, z-.035, z)
        for s in (lft, rgt):
            a, b = s[i], s[i+1]
            k = .05 if s is lft else -.05
            sa, sb = side(c, w/2+k if s is lft else -w/2+k)[i:i+2]
            P.slab(L.FASCIA, L.mitre(a, b, sb, sa), z-.33, z+.012)
        ia, ib = [side(c, h)[i:i+2] for h in (w/2-.25, -w/2+.25)]
        for s in (ia, ib):
            v = Vector((s[1][0]-s[0][0], s[1][1]-s[0][1]))
            P.box(L.FASCIA, s[0], v, (.0, v.length), (-.05, .05), (z-.30, z-.0355))
    for i in range(1, 3):
        for h in (w/2-.12, -w/2+.12):
            x, y = side(c, h)[i]
            P.lathe(L.CONCRETE, (x, y, 0), [(.19, 2.40), (.19, z-.3305)], 18)
    for t in ((c[0], c[1]), (c[3], c[2])):                    # 两头的桥台
        u = Vector((t[1][0]-t[0][0], t[1][1]-t[0][1])).normalized()
        P.box(L.CEMENT, t[0], u, (-.10, .45), (-w/2+.02, w/2-.02), (2.7, z-.3305))
        P.box(L.KERB, t[0], u, (-.38, -.004), (-w/2, w/2), (3.0, z))
    posts = 0
    for h in (w/2-.07, -w/2+.07):                             # 两侧栏杆
        s = side(c, h)
        for i in range(3):
            a, b = Vector(s[i]), Vector(s[i+1])
            u = b-a
            size = u.length
            u.normalize()
            k = max(1, round(size/3.1))
            e = .06
            for j in range(k+1):
                if j == k and i < 2:
                    continue
                p = a+u*(size*j/k)
                if i == 0 and j == 0:
                    p = p+u*.10
                if i == 2 and j == k:
                    p = p-u*.10
                q = u if j else (u+(a-Vector(s[i-1])).normalized()).normalized() if i else u
                R.box(L.RAILWOOD, p, q, (-e, e), (-e, e), (z+.0005, z+1.13))
                R.box(L.RAILWOOD, p, q, (-e-.012, e+.012), (-e-.012, e+.012), (z+1.1305, z+1.165))
                R.box(L.RAILWOOD, p, q, (-e+.01, e-.01), (-e+.01, e-.01), (z+1.1655, z+1.20))
                posts += 1
            for j in range(k):
                p, r = a+u*(size*j/k), a+u*(size*(j+1)/k)
                if i == 0 and j == 0:
                    p = p+u*.10
                if i == 2 and j == k-1:
                    r = r-u*.10
                p, r = p+u*(e+.0005), r-u*(e+.0005)
                m = (r-p).length
                R.box(L.RAILWOOD, p, u, (0, m), (-.035, .035), (z+1.02, z+1.08))
                v = Vector((-u.y, u.x))
                k3 = .025                                     # 三根细立柱：两边离主柱 0.10 m，中间一根，把一跨分成两块花板
                xs = [.10, m/2, m-.10]
                for x in xs:
                    R.box(L.RAILWOOD, p+u*x, u, (-k3, k3), (-k3, k3), (z+.0005, z+1.0195))
                for h0, h1 in ((.055, .10), (.885, .935)):    # 下横档、中横档
                    for x0_, x1_ in ((0, xs[0]-k3), (xs[0]+k3, xs[1]-k3), (xs[1]+k3, xs[2]-k3), (xs[2]+k3, m)):
                        R.box(L.RAILWOOD, p, u, (x0_+.0004, x1_-.0004), (-.021, .021), (z+h0, z+h1))
                for x0_, x1_ in ((xs[0]+k3, xs[1]-k3), (xs[1]+k3, xs[2]-k3)):
                    at = lambda x, h_, d, p=p, u=u, v=v, x0_=x0_: (p.x+u.x*(x0_+x)+v.x*d, p.y+u.y*(x0_+x)+v.y*d, z+.1004+h_)
                    L.fret(R, L.RAILWOOD, at, x1_-x0_, .7842, .026, .024, 'rail')
    at = (*c[1], z)
    put(P, '桥_桥面与桩', at, '折线三段由影像看清，折点与 2024 年截帧里的桥桩对得上；桥面 29.40 由 A06 反算', '两头伸到岸上多少被灌木挡住；桥台和梁为推定；没有结构验算', f'{SAT}；{G24}；{A}')
    put(R, '桥_木栏杆', at, '2024 年是玻璃栏板，2026 年照片已换成木栏杆，按新的做；主柱约 3 m 一根，每跨三根细立柱、两块花板，花纹照 A07、A08 描', '花板尺寸由照片比例估；桥西段的花纹没有拍清楚，照中段和南段做', f'{A}（A06、A07、A08）')
    return posts


def side(c, h):
    """中心线往左平移 h，转角斜接。"""
    out = []
    for i, p in enumerate(c):
        a, b = c[max(i-1, 0)], c[min(i+1, len(c)-1)]
        d = [Vector((q[0]-r[0], q[1]-r[1])).normalized() for q, r in ((p, a), (b, p)) if q != r]
        n = [Vector((-v.y, v.x)) for v in d]
        m = sum(n, Vector((0, 0))).normalized()
        k = h/m.dot(n[0])
        out.append((p[0]+m.x*k, p[1]+m.y*k))
    return out


def chain(P, a, b, sag=.16):
    """白色铁链：一环横一环竖。"""
    a, b = Vector(a), Vector(b)
    n = max(4, round((b-a).length/.062))
    f = lambda t: a.lerp(b, t)-Vector((0, 0, sag*4*t*(1-t)))
    for i in range(n):
        p, q = f(i/n), f((i+1)/n)
        t = (q-p).normalized()
        x = t.cross(Vector((0, 0, 1))).normalized()
        if i % 2:
            x = x.cross(t).normalized()
        w = .013
        c = [p-t*.008+x*w, q+t*.008+x*w, q+t*.008-x*w, p-t*.008-x*w]
        y = t.cross(x)
        r = .0042
        lo = [tuple(k-y*r) for k in c]+[tuple(k-y*r+(((p+q)/2)-k)*.36) for k in c]
        hi = [tuple(k+y*r) for k in c]+[tuple(k+y*r+(((p+q)/2)-k)*.36) for k in c]
        fs = []
        for j in range(4):
            m = (j+1) % 4
            fs += [(j, j+4, m+4, m), (8+j, 8+m, 12+m, 12+j), (j, m, 8+m, 8+j), (4+j, 12+j, 12+m, 4+m)]
        P.add(L.CHAIN, lo+hi, fs if x.cross(t).dot(y) < 0 else [k[::-1] for k in fs])


def decks(top):
    P, Q = Shape(), Shape()
    zt = G.DECK
    for name, ring in G.DECKS.items():
        ring = ring if L.G_area(ring) > 0 else ring[::-1]
        a, b = (ring[0], ring[1]) if name == '北岸' else (ring[0], ring[1])
        inner = G.offset(ring, -.05)
        boards(P, L.DECKING, inner, (b[0]-a[0], b[1]-a[1]), zt-.03, zt)
        out = ring
        for i in range(len(ring)):
            j = (i+1) % len(ring)
            P.slab(L.FASCIA, L.mitre(out[i], out[j], inner[j], inner[i]), zt-.17, zt+.006)
        P.slab(L.CEMENT, G.offset(ring, -.10), 2.45, zt-.0305) if name == '北岸' else None
        if name != '北岸':
            for p in G.offset(ring, -.30):
                P.lathe(L.CONCRETE, (*p, 0), [(.12, 2.45), (.12, zt-.1205)], 12)
            r = G.offset(ring, -.12)
            for i in range(4):
                P.beam(L.FASCIA, (*r[i], zt-.0755), (*r[(i+1) % 4], zt-.0755), .06, .088)
    n = 0
    for name, pts in G.POSTS.items():
        tops = []
        for x, y in pts:
            z0 = zt if name != '桥头' else top(x, y)
            Q.box(L.STEEL, (x, y), (1, .02), (-.088, .088), (-.088, .088), (z0-.03 if name == '桥头' else z0+.0065, z0+.10))
            Q.box(L.POST, (x, y), (1, .02), (-.08, .08), (-.08, .08), (z0+.1005, z0+.80))
            tops.append((x, y, z0))
            n += 1
        for run in G.CHAINS[name]:
            for i, j in zip(run, run[1:]):
                a, b = Vector(tops[i]), Vector(tops[j])
                u = Vector((b.x-a.x, b.y-a.y, 0)).normalized()*.088
                for h in (.68, .38):
                    chain(Q, a+u+Vector((0, 0, h)), b-u+Vector((0, 0, h)), .13)
    for x, y, d in G.RINGS:
        s = -1 if d == 'W' else 1
        torus(Q, L.RING, (x+s*.130, y, zt+.50), .29, .055)
    at = (*G.DECKS['北岸'][0], zt)
    put(P, '平台_北岸与西侧木平台', at, '北岸平台由亭上照片、对岸照片和俯拍帧看清；西侧平台由俯拍帧和 2024 年截帧看清，都是木板面', '平面误差约 1 m；西侧平台没有近照，下部支撑为推定', f'{A}（A11、A15）；{O}；{G24}')
    put(Q, '平台_木桩铁链和救生圈', at, '方木桩、白铁链两道、橙色救生圈照片清楚；7 号位是小方石铺地加木桩，不是木平台（A09）', '桩的根数和间距按照片数，西侧和桥头各有一两根看不清', f'{A}（A07、A09、A11、A15）；{O}')
    return n


def torus(P, mat, c, R, r, n=28, m=10):
    vs, fs = [], []
    for i in range(n):
        a = 2*pi*i/n
        for j in range(m):
            b = 2*pi*j/m
            vs.append((c[0]+r*sin(b), c[1]+(R+r*cos(b))*cos(a), c[2]+(R+r*cos(b))*sin(a)))
    for i in range(n):
        for j in range(m):
            a, b, u, v = i*m+j, i*m+(j+1) % m, (i+1) % n*m+j, (i+1) % n*m+(j+1) % m
            fs.append((a, u, v, b))
    P.add(mat, vs, fs, True)


# ---------------------------------------------------------------- 亭子、石台、踏步
def pavilion(log):
    T = Matrix.Translation(Vector((*G.C0, G.TERRACE)))@Matrix.Rotation(G.TURN, 4, 'Z')
    words = {'瓦顶': ('四角攒尖、筒瓦、翘角、宝顶照片清楚；高度按柱距比例量得', '瓦垄数按 27 垄，曲线由照片目测', f'{A}（A10）；{B_}；{C_}'),
             '木构': ('柱距 3.0 m 由 A10 前后柱的比例得出；美人靠、挂落、花牙子、飞椽照片清楚', '梁架在亭内看不全，花牙子雕花简化成轮廓，构件断面由照片估', f'{A}（A10–A12）；{B_}；{C_}；{G24}'),
             '柱础': ('鼓形石础照片清楚', '尺寸由照片估', A),
             '匾额楹联': ('匾“勞勞亭”南北各一块；楹联“長風破浪會有時／直挂雲帆濟滄海”在北面两柱', '字用系统字库的隶书和行楷代替，不是原来的书法；落款和印章没有做', f'{A}（A10–A12）；{B_}')}
    for k, s in L.pavilion().items():
        q = Shape()
        q.merge(s, T)
        put(q, '亭_'+k, (*G.C0, G.TERRACE), *words[k])
        log.setdefault('亭子面数', {})[k] = len(s.f)


def terrace(land, log):
    P = Shape()
    x0, x1, y0, y1 = G.SLAB
    z = G.TERRACE
    q = lambda a, b, c, d: [G.own(*p) for p in ((a, c), (b, c), (b, d), (a, d))]
    P.slab(L.CONCRETE, q(x0+.03, x1-.03, y0+.03, y1-.03), z-.40, z-.0305)
    e = .14
    n = 7
    for i in range(n):                                        # 南面和两侧的花岗岩封边
        a, b = x0+(x1-x0)*i/n, x0+(x1-x0)*(i+1)/n
        P.slab(L.GRANITE, q(a+.002, b-.002, y0, y0+e), z-.42, z)
    for s in (0, 1):
        a = x0 if s == 0 else x1-e
        for i in range(6):
            c, d = y0+e+(y1-y0-e)*i/6, y0+e+(y1-y0-e)*(i+1)/6
            P.slab(L.GRANITE, q(a, a+e, c+.002, d-.002), z-.42, z)
    w, h = .90, .30
    row = 0
    y = y0+e
    while y < y1-1e-6:                                        # 条石错缝
        d = min(y+h, y1)
        a = x0+e-(.45 if row % 2 else 0)
        while a < x1-e-1e-6:
            c0, c1 = max(a, x0+e), min(a+w, x1-e)
            if c1-c0 > .02:
                P.slab(L.GRANITE, q(c0+.002, c1-.002, y+.002, d-.002), z-.03, z)
            a += w
        y, row = d, row+1
    P.slab(L.CONCRETE, q(x0+.75, x1-.75, y0+.85, y1-.9), 5.9, z-.4005)      # 石台下的支墙，藏在石头后面
    put(P, '石台', (*G.C0, z), '条石铺面和灰色花岗岩厚边照片清楚；台面 32.95 由亭上三张照片的视线高度得出，误差约 0.3 m', '大小按 5.4 × 7.8 m，北边被石头围住看不到边；支墙为推定', f'{A}（A10、A12）；{C_}；{G24}')
    rnd = random.Random(61)
    S = Shape()
    info = {}
    for k, f in land.flights.items():                         # 自然石踏步，每级一整块
        line, run = f['line'], [0.]
        for a, b in zip(line, line[1:]):
            run.append(run[-1]+hypot(b[0]-a[0], b[1]-a[1]))

        def at(s):
            i = max(0, min(len(run)-2, next((i for i in range(len(run)-1) if run[i+1] >= s), len(run)-2)))
            t = (s-run[i])/(run[i+1]-run[i])
            a, b = line[i], line[i+1]
            u = Vector((b[0]-a[0], b[1]-a[1])).normalized()
            return Vector((a[0]+(b[0]-a[0])*t, a[1]+(b[1]-a[1])*t)), Vector((-u.y, u.x))
        for i in range(f['n']-1):
            zt = z-f['rise']*(i+1)
            (a, na), (b, nb_) = at(f['tread']*i-(.02 if i else .10)), at(f['tread']*(i+1)+.05)
            l, r = [f['w']/2+rnd.uniform(-.09, .09) for _ in 'ab']
            m = (a+b)/2
            nm = (na+nb_).normalized()
            ring = [a-na*r, m-nm*(r+rnd.uniform(-.03, .06)), b-nb_*(r+rnd.uniform(-.08, .04)), b-nb_*(r*.35)+(b-a).normalized()*rnd.uniform(.0, .03), b+nb_*(l*.35)+(b-a).normalized()*rnd.uniform(.0, .03), b+nb_*(l+rnd.uniform(-.08, .04)), m+nm*(l+rnd.uniform(-.03, .06)), a+na*l]
            S.slab(L.FLAG, [tuple(p) for p in ring], zt-f['rise']-.80, zt)
        info[k] = dict(级数=f['n'], 级高=round(f['rise'], 3), 踏面=round(f['tread'], 3))
    put(S, '上亭踏步', (*G.C0, z), '两处缺口照片清楚：西北角（2024 年截帧）、东南侧（A12）', f'级数看不清，按高差推：{info}；踏步样子和走向为推定，误差 2 至 3 m', f'{G24}；{A}（A12）；{SAID} 同意')
    log['踏步'] = info


def flags(land, top):
    """小路里的天然大石板：随机点的泰森多边形，留缝。"""
    from stream_v6_9_2 import clip
    P = Shape()
    rnd = random.Random(7)
    n = 0
    for ring in land.slabs:
        x0, x1, y0, y1 = min(p[0] for p in ring), max(p[0] for p in ring), min(p[1] for p in ring), max(p[1] for p in ring)
        seeds = []
        for _ in range(4000):
            p = (rnd.uniform(x0, x1), rnd.uniform(y0, y1))
            if G.inside(p, ring) and all(hypot(p[0]-q[0], p[1]-q[1]) > .62 for q in seeds):
                seeds.append(p)
        inner = G.offset(ring, .05)
        for s in seeds:
            cell = [(s[0]-1.2, s[1]-1.2), (s[0]+1.2, s[1]-1.2), (s[0]+1.2, s[1]+1.2), (s[0]-1.2, s[1]+1.2)]
            for q in seeds:
                d = hypot(q[0]-s[0], q[1]-s[1])
                if 0 < d < 2.6:
                    u = ((q[0]-s[0])/d, (q[1]-s[1])/d)
                    cell = half(cell, u, s, d/2-.028)
                    if len(cell) < 3:
                        break
            if len(cell) < 3:
                continue
            cell = [p for p in cell if True]
            if not all(G.inside(p, inner) for p in cell):     # 边上的石板往里收
                cell = [p if G.inside(p, inner) else pull(p, s, inner) for p in cell]
            if abs(L.G_area(cell)) < .06 or any(G.inside(p, r) for r, _ in land.pools for p in cell):
                continue
            if any(f_near(s, f) for f in land.flights.values()):
                continue
            P.slab(L.FLAG, cell, lambda x, y: top(x, y)-.10, lambda x, y: top(x, y)+.024)
            n += 1
    put(P, '天然石板路', (62, 85, 3.9), '亭子西面的大石板路 2024 年截帧清楚', '往南跨过两池之间接到车道的一段由影像和 A03 推；石板形状随机生成', f'{G24}（G4）；{A}（A03）；{SAT}')
    return n


def f_near(p, f):
    d, s = near(p, f['line'], closed=False)
    return d < f['w']/2+.1 and s < f['tread']*(f['n']-1)-.05


def half(ring, u, o, d):
    out = []
    g = lambda p: d-((p[0]-o[0])*u[0]+(p[1]-o[1])*u[1])
    for p, q in zip(ring, ring[1:]+ring[:1]):
        a, b = g(p), g(q)
        if a >= 0:
            out.append(p)
        if a*b < 0:
            t = a/(a-b)
            out.append((p[0]+(q[0]-p[0])*t, p[1]+(q[1]-p[1])*t))
    return out


def pull(p, s, ring):
    lo, hi = 0., 1.
    for _ in range(14):
        m = (lo+hi)/2
        if G.inside((s[0]+(p[0]-s[0])*m, s[1]+(p[1]-s[1])*m), ring):
            lo = m
        else:
            hi = m
    return s[0]+(p[0]-s[0])*lo, s[1]+(p[1]-s[1])*lo


# ---------------------------------------------------------------- 叠石和跌水
def stones(land, top, log):
    kinds = []
    for i in range(12):
        s = L.boulder(i+1)
        for tag, mat in (('黄', L.ROCK), ('青', L.ROCK2)):
            s.names = [mat]
            me = s.mesh(f'ME_{PRE}石_{tag}{i+1:02d}')
            me.set_sharp_from_angle(angle=radians(34))
            kinds.append((tag, me))
    yellow, grey = [k for t, k in kinds if t == '黄'], [k for t, k in kinds if t == '青']
    rnd = random.Random(20260327)
    n = {}
    count = 0

    def place(group, x, y, z, a, b, h, turn, pool, sure, todo, basis):
        nonlocal count
        count += 1
        n[group] = n.get(group, 0)+1
        o = bpy.data.objects.new(f'{PRE}石_{group}_{n[group]:03d}', pool[rnd.randrange(len(pool))])
        o.matrix_world = M@Matrix.Translation(Vector((x, y, z)))@Matrix.Rotation(radians(turn), 4, 'Z')@Matrix.Diagonal((a, b, h, 1))
        bpy.data.collections[COL+'_石'].objects.link(o)
        note(o, basis, sure, todo)

    seen = ('位置和大小由照片逐块估，误差约 0.5 至 1 m', '石块形状由程序生成，不是逐块照做', f'{A}；{G24}')
    auto = ('岸边和土石堆满布毛石，照片清楚', '这一块的位置和大小为推定排布', f'{A}；{G24}；{SAID} 同意')
    spots = []
    for x, y, a, b, h, t in G.CREST:                          # 石台四周
        X, Y = G.own(x, y)
        z0 = max(min(G.TERRACE-.45, top(X, Y)-.25), G.TERRACE-.80)
        place('石台边', X, Y, z0, a, b, G.TERRACE+h-z0, t+degrees_(G.TURN), grey if x > 2.9 else yellow, *seen)
        spots.append((X, Y, max(a, b)/2))
    for x, y, a, b, h, t in G.SHORE:
        z = top(x, y)
        place('岸边', x, y, z-.22, a, b, h+.22, t, yellow, *seen)
        spots.append((x, y, max(a, b)/2))
    for x, y, a, b, zt, t in G.WEIR:
        place('踏石', x, y, 2.6, a, b, zt-2.6, t, yellow, '两池之间一排平石，A03 和俯拍帧看得到', '块数和大小为推定', f'{A}（A03）；{O}')
    # 跌水：一层层毛石，水从石台下流出
    x0, x1 = -2.55, 2.55
    zt, zb = 6.42, G.UPPER-.30
    dz = (zt-zb)/G.TIERS
    fall = Shape()
    for k in range(G.TIERS):
        ztop = zt-dz*k
        yf = -2.28-.27*k                                      # 这一层前沿
        x = x0-.12*k+rnd.uniform(-.2, 0)
        while x < x1+.12*k:
            a = rnd.uniform(.85, 1.45)
            X, Y = G.own(x+a/2, yf+.42)
            place('跌水', X, Y, ztop-dz-.12, a*1.06, .95+rnd.uniform(0, .12), dz+.12+rnd.uniform(-.03, .03), degrees_(G.TURN)+rnd.uniform(-4, 4), grey, '五六层层状石叠成，水帘照片清楚', '每块石头的位置为推定', C_)
            x += a
        for _ in range(8):                                   # 水帘：从上一层沿口落到下一层
            s = rnd.uniform(-2.1, 1.5)
            w = rnd.uniform(.25, .75)
            yw = yf-.075
            pts = [(yw+.16, ztop+.028), (yw+.02, ztop+.018), (yw-.035, ztop-.06), (yw-.05, ztop-dz*.55), (yw-.06, ztop-dz+.015 if k < G.TIERS-1 else G.UPPER+.004)]
            ring = [[(*G.own(s+e, y), h) for e in (0, w)]+[(*G.own(s+e, y-.006), h+.004) for e in (w, 0)] for y, h in pts]
            fall.rings(L.FALL, [r[::-1] for r in ring])
    for i, (x, h, a) in enumerate(((-1.75, .55, 1.25), (-.2, .72, 1.05), (1.15, .50, 1.15), (2.25, .42, .9))):      # 石台下沿露出的几块
        X, Y = G.own(x, -2.35)
        place('跌水', X, Y, zt-.12, a, .8, h+.12-.05, degrees_(G.TURN), grey, *seen)
    for sgn in (-1, 1):                                       # 跌水两侧往上码的大石
        for k in range(4):
            for j in range(3):
                x = sgn*(3.35+.95*j+.12*k*0+rnd.uniform(-.12, .12))
                y = -3.55+.62*k+.25*j+rnd.uniform(-.12, .12)
                zt_ = 4.35+.92*k-.55*j
                if zt_ < 3.9 or y > -1.5 and j == 0:
                    continue
                X, Y = G.own(x, y)
                a, b = rnd.uniform(1.1, 1.6), rnd.uniform(.95, 1.25)
                if any(G.inside((X, Y), q) for q in land.lanes+land.slabs) or any(near((X, Y), f['line'], closed=False)[0] < 1.2 for f in land.flights.values()):
                    continue
                z0 = max(2.9, zt_-1.25)
                place('跌水两侧', X, Y, z0, a, b, zt_-z0, degrees_(G.TURN)+rnd.uniform(-25, 25), grey if sgn > 0 or rnd.random() < .4 else yellow, '跌水两侧叠石照片清楚', '每块的位置为推定', f'{C_}；{B_}（B01）')
                spots.append((X, Y, .6))
    put(fall, '跌水水帘', (*G.own(0, -3), 5), '跌水五六层，照片清楚', '做成静止的半透明薄片；喷雾按用户意见不做', f'{C_}；{SAID}')
    # 土石堆：绕石台三面往下码
    k = 0
    for ring_d, size in ((.55, 1.25), (1.5, 1.35), (2.5, 1.4), (3.4, 1.3)):
        r = G.offset(G.TERR if L.G_area(G.TERR) > 0 else G.TERR[::-1], ring_d)
        run = [Vector(a).lerp(Vector(b), t/8) for a, b in zip(r, r[1:]+r[:1]) for t in range(8)]
        run = resample([tuple(p) for p in run], size*.92)
        for p in run:
            p = (p[0]+rnd.uniform(-.2, .2), p[1]+rnd.uniform(-.2, .2))
            X, Y = G.into(p)
            if (-2.9 < X < 2.9 and Y < -2.2) or any(near(p, f['line'], closed=False)[0] < f['w']/2+.62 for f in land.flights.values()):
                continue
            if any(G.inside(p, G.offset(q, .3)) for q, _ in land.pools) or any(G.inside(p, G.offset(q, .55)) for q in land.lanes+land.slabs+[land.east]):
                continue
            if any(hypot(p[0]-s[0], p[1]-s[1]) < s[2]+.35 for s in spots):
                continue
            if ring_d > 2 and rnd.random() < .35:
                continue
            a, b, h = size*rnd.uniform(.75, 1.15), rnd.uniform(.7, 1.05), rnd.uniform(.6, 1.05)
            place('土石堆', *p, top(*p)-.32, a, b, h, rnd.uniform(0, 180), grey if X > 1.5 or Y < 0 else yellow, *auto)
            spots.append((*p, max(a, b)/2-.15))
    for key, f in land.flights.items():                       # 踏步两侧压边的石头
        line = f['line']
        run = f['tread']*(f['n']-1)
        for sgn in (-1, 1):
            s = .15
            while s < run-.2:
                a = rnd.uniform(.75, 1.25)
                i = min(range(len(line)-1), key=lambda i: abs(i*f['size']/(len(line)-1)-(s+a/2)))
                u = Vector((line[i+1][0]-line[i][0], line[i+1][1]-line[i][1])).normalized()
                b = rnd.uniform(.55, .8)
                k = f['w']/2+b/2+rnd.uniform(.02, .12)
                q = (line[i][0]-u.y*sgn*k, line[i][1]+u.x*sgn*k)
                zs = G.TERRACE-f['rise']*((s+a/2)/f['tread'])
                s += a*rnd.uniform(1.0, 1.35)
                if G.inside(q, G.offset(G.TERR if L.G_area(G.TERR) > 0 else G.TERR[::-1], .25)) or any(G.inside(q, G.offset(o_, .2)) for o_ in land.lanes+land.slabs+[land.east]) or any(hypot(q[0]-p[0], q[1]-p[1]) < p[2]+.1 for p in spots):
                    continue
                z0 = min(top(*q)-.3, zs-.5)
                place('踏步边', *q, z0, a, b, zs+rnd.uniform(.05, .42)-z0, degrees_(atan2(u.y, u.x))+rnd.uniform(-12, 12), yellow if key == '西北' else grey, *auto)
                spots.append((*q, .4))
    # 岸线：影像里亮的地方密一些
    for ring, w in land.pools:
        r = G.offset(ring, .75)
        for p in resample(r, 1.12):
            p = (p[0]+rnd.uniform(-.25, .25), p[1]+rnd.uniform(-.25, .25))
            if any(G.inside(p, G.offset(q, .75)) for q in land.lanes+land.slabs+[G.QUAY, land.east]+list(G.DECKS.values())) or any(G.inside(p, q) for q, _ in land.pools):
                continue
            if any(hypot(p[0]-s[0], p[1]-s[1]) < s[2]+.45 for s in spots) or near(p, G.BRIDGE, closed=False)[0] < 1.9 or G.inside(p, G.offset(G.TERR, 2.2)):
                continue
            if near(p, G.FLIGHTS['西北']['line'], closed=False)[0] < 1.5 or rnd.random() < .12:
                continue
            a, b, h = rnd.uniform(.7, 1.7), rnd.uniform(.6, 1.05), rnd.uniform(.22, .52)
            t = degrees_(atan2(*[(lambda u: (u[1], u[0]))(tangent(p, ring))][0]))
            place('岸边散石', *p, top(*p)-.18, a, b, h+.18, t+rnd.uniform(-20, 20), yellow, *auto)
            u = Vector(tangent(p, ring)).normalized()           # 后面再压一块
            q = (p[0]+u.y*rnd.uniform(.75, 1.0), p[1]-u.x*rnd.uniform(.75, 1.0))
            if L.G_area(ring) < 0:
                q = (2*p[0]-q[0], 2*p[1]-q[1])
            if rnd.random() < .55 and not any(G.inside(q, G.offset(o_, .6)) for o_ in land.lanes+land.slabs+[G.QUAY, land.east]+list(G.DECKS.values())) and not any(G.inside(q, r_) for r_, _ in land.pools) and near(q, G.BRIDGE, closed=False)[0] > 1.8 and all(hypot(q[0]-s[0], q[1]-s[1]) > s[2]+.3 for s in spots) and not (G.SHELTER['x'][0]-2.6 < q[0] < G.SHELTER['x'][1]+.8 and q[1] < G.SHELTER['y'][1]+.8):
                place('岸边散石', *q, top(*q)-.15, a*rnd.uniform(.6, .95), b, h*rnd.uniform(1.0, 1.6)+.15, t+rnd.uniform(-30, 30), yellow, *auto)
                spots.append((*q, max(a, b)/2.2))
            spots.append((*p, max(a, b)/2))
    # 石峰
    x, y, h = G.PEAK
    P = Shape()
    rr = []
    from mathutils import noise
    for i in range(15):
        t = i/14
        rr.append([(x+(.42-.16*t+.10*sin(5*t))*(1+.45*noise.noise(Vector((cos(q)*1.3, sin(q)*1.3, t*3.4))))*cos(q)*1.15+.22*sin(3.2*t), y+(.30-.10*t)*(1+.45*noise.noise(Vector((cos(q)*1.3+5, sin(q)*1.3, t*3.4))))*sin(q), top(x, y)-.15+(h+.15)*t) for q in [2*pi*j/16 for j in range(16)]])
    P.rings(L.ROCK2, rr)
    put(P, '石峰', (x, y, 4), '水池北面一座立着的太湖石样石峰，照片和俯拍帧都有', '高 2.6 m 由俯拍帧估，孔洞没有做', f'{A}（A01）；{O}；{G24}（G5）')
    log['石头'] = n


def tangent(p, ring):
    best = min(range(len(ring)), key=lambda i: hypot(ring[i][0]-p[0], ring[i][1]-p[1]))
    a, b = ring[best-1], ring[(best+1) % len(ring)]
    return b[0]-a[0], b[1]-a[1]


def degrees_(r):
    return r*180/pi


def resample(ring, step):
    out, left = [], 0.
    for a, b in zip(ring, ring[1:]+ring[:1]):
        s = hypot(b[0]-a[0], b[1]-a[1])
        t = left
        while t < s:
            out.append((a[0]+(b[0]-a[0])*t/s, a[1]+(b[1]-a[1])*t/s))
            t += step
        left = t-s
    return out


def pebbles(land, top):
    """池边外侧一圈卵石，分段并成几份网格重复用。"""
    rnd = random.Random(33)
    kinds = []
    for k in range(5):
        P = Shape()
        for _ in range(34):
            x, y = rnd.uniform(-.5, .5), rnd.uniform(-.21, .21)
            a, b, c, t = rnd.uniform(.045, .085), rnd.uniform(.035, .06), rnd.uniform(.022, .038), rnd.uniform(0, pi)
            P.rings(L.PEBBLE, [[(x+a*r*cos(q)*cos(t)-b*r*sin(q)*sin(t), y+a*r*cos(q)*sin(t)+b*r*sin(q)*cos(t), c*h) for q in [2*pi*j/7 for j in range(7)]] for r, h in ((.45, -.9), (.95, -.25), (.92, .45), (.5, .95))], True)
        kinds.append(P.mesh(f'ME_{PRE}卵石_{k+1}'))
    n = 0
    ring = land.pools[0][0]
    for p in resample(G.offset(ring, .25), .98):
        skip = near(p, G.BRIDGE, closed=False)[0] < 1.3 or any(G.inside(p, G.offset(q, .35)) for q in land.lanes+land.slabs+[G.QUAY]+list(G.DECKS.values())) or p[0] > 57
        if skip:
            continue
        u = tangent(p, ring)
        n += 1
        o = bpy.data.objects.new(f'{PRE}卵石_{n:03d}', kinds[rnd.randrange(5)])
        o.matrix_world = M@Matrix.Translation(Vector((*p, top(*p)+.012)))@Matrix.Rotation(atan2(u[1], u[0]), 4, 'Z')
        bpy.data.collections[COL+'_石'].objects.link(o)
        note(o, f'{A}（A06、A07、A15）', '水泥池边外侧的卵石带照片清楚；2024 年还没有，按新的做', '哪几段有卵石看不全，除大池东头外都做；卵石为程序排布')
    return n


# ---------------------------------------------------------------- 周边
def shelter(top):
    s = G.SHELTER
    (x0, x1), (y0, y1), xm = s['x'], s['y'], s['split']
    g = 3.72
    z = g+s['steps']*s['rise']
    P = Shape()
    k = s['steps']
    for i in range(k):                                        # 踏步朝西
        a = x0-s['tread']*(k-1-i)
        P.slab(L.CONCRETE, [(a, y0), (a+s['tread']-.0005 if i < k-1 else x0+.02, y0), (a+s['tread']-.0005 if i < k-1 else x0+.02, y1), (a, y1)], g-.45, g+s['rise']*(i+1))
    P.slab(L.CONCRETE, [(x0+.0205, y0), (xm, y0), (xm, y1), (x0+.0205, y1)], g-.45, z)
    w = .22
    for a, b in ((y0, y0+w), (y1-w, y1)):
        P.slab(L.CONCRETE, [(x0+.35, a), (xm-.0005, a), (xm-.0005, b), (x0+.35, b)], z+.0005, z+1.12)
    P.slab(L.CONCRETE, [(xm, y0), (x1, y0), (x1, y1), (xm, y1)], g-.45, z+1.75)      # 东半截封闭的箱体
    P.slab(L.CONCRETE, [(xm-.15, y0-.18), (x1+.18, y0-.18), (x1+.18, y1+.18), (xm-.15, y1+.18)], z+1.7505, z+1.90)
    for i in range(9):                                        # 北面和南面的百叶
        h = z+.62+i*.105
        for y, d in ((y1+.0005, 1), (y0-.0005, -1)):
            P.slab(L.LAMP, [(xm+.6, y), (x1-.6, y), (x1-.6, y+d*.045), (xm+.6, y+d*.045)][::d], h, h+.055)
    P.slab(L.CONCRETE, [(xm-.0305, y0+w+.3), (xm-.0005, y0+w+.3), (xm-.0005, y1-w-.3), (xm-.0305, y1-w-.3)], z+.05, z+1.70)      # 封着的门
    P.slab(L.RING, [(xm-.0405, y0+1.55), (xm-.031, y0+1.55), (xm-.031, y0+2.35), (xm-.0405, y0+2.35)], z+1.18, z+1.50)
    Q = Shape()
    h = z+2.75
    xs = [x0+.45, (x0+xm)/2, xm-.45]
    for x in xs:                                              # 钢花架
        for y in (y0+w/2, y1-w/2):
            Q.slab(L.STEELGREY, sq(x, y, .06), z+1.1205, h-.1405)
        Q.slab(L.STEELGREY, [(x-.05, y0-.25), (x+.05, y0-.25), (x+.05, y1+.25), (x-.05, y1+.25)], h-.14, h)
    for y in (y0+w/2, y1-w/2):
        Q.slab(L.STEELGREY, [(xs[0]-.35, y-.04), (xs[-1]+.35, y-.04), (xs[-1]+.35, y+.04), (xs[0]-.35, y+.04)], h+.0005, h+.08)
    n = 9
    for i in range(n):
        y = y0+.35+(y1-y0-.7)*i/(n-1)
        Q.slab(L.STEELGREY, [(xs[0]-.3, y-.02), (xs[-1]+.3, y-.02), (xs[-1]+.3, y+.02), (xs[0]-.3, y+.02)], h+.0005, h+.05)
    for y in (y0+.11, y1-.11):                                # 踏步扶手
        a = x0-s['tread']*(k-1)
        Q.tube(L.STEEL, [(a-.05, y, g+.02), (a-.05, y, g+.95), (x0+.25, y, z+.95), (x0+.25, y, z+.001)], .024, 10)
        for t in (.33, .66):
            x = a+(x0-a)*t
            zz = g+s['rise']*(int((x-a)/s['tread'])+1)
            Q.tube(L.STEEL, [(x, y, zz-.02), (x, y, g+.95+(z-g)*(x-a+.05)/(x0+.25-a+.05))], .014, 8)
    a, b = y0+w+.25, y1-w-.25                                 # 栅栏门
    x = x0+.62
    Q.tube(L.STEEL, [(x, a, z+.001), (x, a, z+1.05), (x, b, z+1.05), (x, b, z+.001)], .02, 10)
    Q.tube(L.STEEL, [(x, a+.02, z+.12), (x, b-.02, z+.12)], .013, 8)
    m = round((b-a)/.13)
    for i in range(1, m):
        y = a+(b-a)*i/m
        Q.tube(L.STEEL, [(x, y, z+.13), (x, y, z+1.035)], .008, 6)
    at = (x0, y0, z)
    basis = f'{A}（A02、A04、A11）；{G24}（G2、G8）；stream_40（2022）'
    put(P, '人防口_墙和踏步', at, '五级踏步、矮墙、东边带百叶的箱体照片清楚', '平面由三张照片的视线交会，误差约 2 m；长 10 m、宽 3 m 为估计；门后没有做', basis)
    put(Q, '人防口_花架栏杆', at, '灰色钢花架、不锈钢扶手和栅栏门照片清楚', '根数和断面由照片估；“人防工程”牌只做色块', basis)


def sq(x, y, h):
    return [(x-h, y-h), (x+h, y-h), (x+h, y+h), (x-h, y+h)]


def lounge():
    """架空层下的木地板露台和一组桌椅。"""
    d = G.TERRACE_DECK
    r, z = d['ring'], d['z']
    P = Shape()
    P.slab(L.KERB, r, 3.55, z-.0305)
    inner = G.offset(r, -.06)
    boards(P, L.GREYDECK, inner, (1, 0), z-.03, z, .15, .008, 2.9)
    for i in range(4):
        j = (i+1) % 4
        P.slab(L.KERB, L.mitre(r[i], r[j], inner[j], inner[i]), z-.0302, z)
    cols = [(p[0], p[1]) for p in ((67.7, 74.5), (67.7, 67.56), (77.18, 74.5))]
    put(P, '露台_木地板', (*r[0], z), '灰褐色条纹木地板、浅色收边照片清楚', '东西和南边到哪里照片里看不到，按架空层范围推定；高出地面 0.12 m 为推定', f'{C_}（C01、C04、C05）')
    Q = Shape()
    x, y = G.TABLE
    Q.box(L.LAMP, (x, y), (1, .12), (-.35, .35), (-.35, .35), (z+.72, z+.735))
    Q.lathe(L.LAMP, (x, y, z), [(.035, .0125), (.035, .7195)], 14)
    Q.box(L.LAMP, (x, y), (1, .12), (-.26, .26), (-.26, .26), (z+.0005, z+.012))
    for a in (0, 90, 180, 270):
        c = chair()
        t = radians(a+7)
        T = Matrix.Translation(Vector((x+.72*sin(t), y-.72*cos(t), z)))@Matrix.Rotation(t, 4, 'Z')
        Q.merge(c, T)
    put(Q, '露台_桌椅', (x, y, z), '一张方桌、四把编织椅，照片清楚', '只做拍到的一组，数量和其他位置不清楚', f'{C_}；{SAID} 同意')


def chair():
    """编织椅，人朝 +y（桌子）坐。"""
    c = Shape()
    F = L.GREYDECK
    w, d = .28, .26
    for s in (-1, 1):
        c.tube(F, [(s*w, d, .0), (s*w, d, .43), (s*w, d-.02, .64), (s*w, d-.06, .665), (s*w, -d+.02, .665)], .014, 8)
        c.tube(F, [(s*w, -d-.05, .0), (s*w, -d, .43), (s*w, -d-.05, .80), (s*(w-.03), -d-.055, .835)], .014, 8)
        c.tube(F, [(s*w, d, .43), (s*w, -d, .43)], .013, 8)
    for y, z in ((d, .43), (-d, .43)):
        c.tube(F, [(-w, y, z), (w, y, z)], .013, 8)
    c.tube(F, [(-w+.03, -d-.055, .835), (w-.03, -d-.055, .835)], .014, 8)
    for i in range(9):                                        # 靠背竖带、扶手竖带、座面横带
        x = -w+.05+(2*w-.10)*i/8
        c.rings(L.WEAVE, [[(x-.017, -d-.005+q, z), (x+.017, -d-.005+q, z), (x+.017, -d+.003+q, z), (x-.017, -d+.003+q, z)] for z, q in ((.445, -.004), (.63, -.030), (.822, -.054))])
        c.slab(L.WEAVE, [(x-.021, -d+.015), (x+.021, -d+.015), (x+.021, d-.015), (x-.021, d-.015)], .440, .447)
    for i in range(8):
        y = -d+.05+(2*d-.10)*i/7
        c.slab(L.WEAVE, [(-w+.014, y-.018), (w-.014, y-.018), (w-.014, y+.018), (-w+.014, y+.018)], .4475, .4545)
        if i > 0:
            for s in (-1, 1):
                a, b = sorted((s*w-.004, s*w+.004))
                c.slab(L.WEAVE, [(a, y-.016), (b, y-.016), (b, y+.016), (a, y+.016)], .4435, .6505)
    return c


def lane_kerbs(log):
    """STREAM 北侧车道：路缘石，路面换成沥青色。"""
    (x0, x1), (y0, y1) = G.LANE['x'], G.LANE['y']
    P = Shape()
    o = bpy.data.objects['场地_西区_STREAM北路']
    me = o.data
    T = I@o.matrix_world
    tree = BVHTree.FromPolygons([T@v.co for v in me.vertices], [tuple(p.vertices) for p in me.polygons if p.normal.z > .3])
    z = lambda x, y: tree.ray_cast(Vector((min(max(x, x0+.01), x1-.01), min(max(y, y0+.01), y1-.01), 30)), Vector((0, 0, -1)))[0].z
    gaps = [(11.8, 13.6), (29.0, 30.8), (G.SHELTER['x'][0]-2.2, G.SHELTER['x'][0]+.2)]
    n = 0
    for y, d, a0 in ((y1, 1, 9.75), (y0, -1, 8.0)):
        x = a0
        while x < x1-.2:
            b = min(x+1.0, x1)
            if not (d > 0 and any(p < (x+b)/2 < q for p, q in gaps[:2])):
                q = [(x+.004, y), (b-.004, y), (b-.004, y+d*.13), (x+.004, y+d*.13)]
                P.slab(L.KERB, q, lambda u, v: z(u, y)-.20, lambda u, v: z(u, y)+.12)
                n += 1
            x = b
    put(P, '北侧车道路缘石', (x0, y1, 3.6), '车道两侧浅灰路缘石照片清楚', '起止和缺口按小路位置推定，高 0.12 m 为估计', f'{A}（A02、A11）；{SAT}')
    names = [m.name for m in me.materials]
    log['车道'] = dict(路缘石=n, 材质=names)


def lamps(top):
    P = Shape()
    for x, y, kind in G.LAMPS:
        z = top(x, y)
        P.lathe(L.LAMP, (x, y, z), [(.13, -.05), (.13, .03)], 16)
        if kind == '柱灯':
            P.lathe(L.LAMP, (x, y, z), [(.045, .0305), (.045, 4.2)], 12)
            P.lathe(L.SHADE, (x, y, z), [(.09, 4.2005), (.09, 4.42)], 14)
        elif kind == '方灯':
            for a, b in ((-.11, -.11), (.11, -.11), (.11, .11), (-.11, .11)):
                P.slab(L.LAMP, sq(x+a, y+b, .02), z+.0305, z+3.0)
            P.slab(L.SHADE, sq(x, y, .085), z+2.45, z+2.98)
            P.slab(L.LAMP, sq(x, y, .15), z+3.0005, z+3.06)
        else:
            P.lathe(L.LAMP, (x, y, z), [(.04, .0305), (.04, 3.1)], 12)
            P.lathe(L.SHADE, (x, y, z), [(.05, 3.1005), (.26, 3.38)], 18)
            P.lathe(L.LAMP, (x, y, z), [(.29, 3.3805), (.29, 3.42), (.06, 3.47)], 18)
    for x, y in G.BOLLARDS:
        z = top(x, y)
        P.lathe(L.LAMP, (x, y, z), [(.028, -.08), (.028, .58)], 10)
        P.lathe(L.LAMP, (x, y, z), [(.085, .5805), (.085, .605), (.03, .62)], 14)
    put(P, '灯', (17, 90, 3.8), '灯柱、倒锥灯和蘑菇草坪灯的样式照片清楚', '每盏灯只有一张照片，沿视线方向误差约 2 m；草坪灯只有露台前一盏看得清，其余为推定', f'{A}（A05、A11）；{C_}（C01、C03）；{O}；{G24}')
    Q = Shape()
    for x, y, t in G.SIGNS:
        z = top(x, y)
        u = (cos(radians(t)), sin(radians(t)))
        for s in (-.18, .18):
            Q.box(L.LAMP, (x, y), u, (s-.012, s+.012), (-.012, .012), (z-.1, z+.34))
        Q.box(L.SIGN, (x, y), u, (-.25, .25), (.0125, .022), (z+.30, z+.62))
        n = Vector((-u[1], u[0]))
        for body, h, size, mat in (('禁止戏水', .505, .095, L.PLAQUE), ('No play water', .41, .052, L.PLAQUE)):
            put_ = lambda a, b, c, h=h: (x-u[0]*a+n.x*(.0222+c), y-u[1]*a+n.y*(.0222+c), z+h+b)
            L.text(Q, mat, body, 'msyhbd.ttc', size, put_, .003, 2)
    put(Q, '警示牌', (G.SIGNS[0][0], G.SIGNS[0][1], 4), '黄色“禁止戏水”牌照片清楚，俯拍帧里西侧平台边也有', '亭前那块的位置误差约 2 m；英文按常见写法，牌下红条没有做', f'{B_}（B01）；{O}')
    R = Shape()
    for x, y in G.POTS:
        z = top(x, y)
        R.lathe(L.POT, (x, y, z), [(.15, -.02), (.17, .05), (.24, .26), (.25, .38), (.28, .40), (.28, .46), (.24, .46), (.23, .40), (.12, .39)], 22)
    put(R, '白花盆', (*G.POTS[0], 4), '南岸几只白色花盆照片清楚', '位置误差约 1.5 m；植物没有建', f'{A}（A04、A06、A11）；{B_}（B06）')


def pending():
    with (ROOT/'previews/Campus_0_5_1/pending.csv').open(encoding='utf-8-sig', newline='') as f:
        rows = list(csv.reader(f))
    n = max(int(r[0][1:]) for r in rows[1:])
    add = [['上劳劳亭的踏步', '70', '95', '西北缺口（2024 截帧）和东南缺口（A12）看得到，级数和踏步样子看不清', '西北 21 级、东南 20 级左右，自然石，走向误差 2 至 3 m', '两处踏步各一张照片，数一下级数'],
           ['劳劳亭的位置和高度', '71', '90', '由亭上四张照片与 STREAM 东北体块平差', '中心误差约 1 m，石台面 32.95 误差约 0.3 m；檐高按柱距比例', '量一下柱距和石台离车道的高度'],
           ['匾额和楹联的字', '71', '92', '照片看得清内容', '用系统字库的隶书和行楷代替，没有落款印章', '同意用照片描字，或保留现状'],
           ['花园小路', '30', '99', '北面一条被树遮住，只在俯拍帧露出几段；南面接车道的两处看不到', '按露出的几段连起来，宽 1.5 m', '沿小路走一圈的视频'],
           ['西侧木平台', '20', '91', '只有俯拍帧和 2024 年截帧，没有近照', '4 × 3.5 m 木板面，桩 6 根', '近照'],
           ['人防工程出入口', '38', '78', '三张照片视线交会，误差约 2 m；长宽为估计', '10 × 3 m，五级踏步朝西，东半截是带百叶的箱体', '从车道上拍一张正面'],
           ['架空层木地板露台的范围', '69', '74', 'C01、C04、C05 只看得到北边一段', '14 × 9.3 m，高出地面 0.12 m；只放一组桌椅', '架空层下从西往东拍一张'],
           ['STREAM 架空层现状', '58', '74', '2026 年圆柱是红底白花纹，旁边有“中华博物工坊”牌、红色吉祥物和室内咖啡座；模型还是 2022 年的样子', '用户同意这次不改', '要不要出 STREAM 新版本'],
           ['STREAM 北面藕红挑窗的高度', '30', '64', 'A06、A11 两张照片都量出挑窗高约 7.1 m（z 12.3 至 19.4）；模型是 5.1 m（13.2 至 18.25）', '只记录，STREAM 没有改', '要不要出 STREAM 新版本'],
           ['两个水池的高差和深度', '62', '86', '跌水池在石头后面，看不出高差', '跌水池高 0.20 m，水深 0.55 m', '踏石处的近照'],
           ['花园里没做的东西', '45', '95', '植物、临竹苑路的围栏和灯柱、地库坡道顶棚、STREAM 东北角草地（用户同意不做）；喷泉、睡莲、鱼也没有做', '植物只留草地和土面', '植物什么时候摆']]
    rows += [[f'G{n+1+i}', *r] for i, r in enumerate(add)]
    PREV.mkdir(parents=True, exist_ok=True)
    with (PREV/'pending.csv').open('w', encoding='utf-8-sig', newline='') as f:
        csv.writer(f).writerows(rows)
    return len(rows)-1


def main():
    args = sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
    out = Path(args[0]).resolve() if args else OUT
    bpy.ops.wm.open_mainfile(filepath=os.environ.get('GARDEN_BASE', str(BASE)))
    log = {}
    t0 = time.time()
    tick = lambda k: log.setdefault('秒', {}).__setitem__(k, round(time.time()-t0, 1))
    L.materials()
    L.STEELGREY = 'ST_金属_银灰栏杆五金'
    parent = next(q for q in bpy.data.collections if '场地_食堂周边' in q.children)
    a, b = bpy.data.collections.new(COL), bpy.data.collections.new(COL+'_石')
    parent.children.link(a)
    a.children.link(b)
    land, tree = ground(log)
    tick('地面')
    top = Top(tree)
    water(land)
    log['桥栏立柱'] = bridge(top)
    log['木桩'] = decks(top)
    pavilion(log)
    tick('桥和亭子')
    terrace(land, log)
    log['石板'] = flags(land, top)
    stones(land, top, log)
    log['卵石段'] = pebbles(land, top)
    tick('石头')
    shelter(top)
    lounge()
    lane_kerbs(log)
    lamps(top)
    bpy.data.scenes.remove(bpy.data.scenes['写字'])
    dup = [m.name for m in bpy.data.materials if m.name[-4:-3] == '.' and m.name[-3:].isdigit()]
    assert not dup, dup
    s = bpy.context.scene
    s.name = f'南京市中华中学 · 雨花校区 {VERSION}'
    s['全校版本'] = VERSION
    s['范围'] = s['范围']+'、STREAM 北面的劳劳亭花园（植物未建）'
    tick('全部')
    log['待核'] = pending()
    print('LOG', json.dumps(log, ensure_ascii=False), flush=True)
    bpy.data.orphans_purge(do_local_ids=True, do_linked_ids=True, do_recursive=True)
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(out), compress=not args)
    print('SAVED', out, flush=True)


if __name__ == '__main__':
    main()
