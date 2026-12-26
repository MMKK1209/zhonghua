"""全校 0.4.0：从 0.3.5 增量构建操场。STREAM V6.9.4、行政楼 0.2.1、教学楼 0.2.4 不变。

blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P scripts/campus_0_4_0.py [-- 输出.blend [输入.blend]]

做法：把操场范围（field_plan_0_4_0.RING）内原来的地面和矮挡墙挖掉，用一张平面三角网重新分区，画线也是分区，不叠面。
范围边上的点与外面的场地逐点相同，所以没有缝。立在地面上的构件另成对象，前缀 CC_，在集合「操场」里。
主席台、校园围栏、植物没有动。
"""
import csv
import json
from math import atan2, cos, hypot, pi, sin
from pathlib import Path
import sys

import bmesh
import bpy
import numpy as np
from mathutils import Vector
from mathutils.geometry import delaunay_2d_cdt
from mathutils.kdtree import KDTree

sys.path.insert(0, str(Path(__file__).resolve().parent))
import campus_0_3_0 as C
import field_plan_0_4_0 as F
from campus_0_3_0 import EPS, I, M, MODEL, ROOT
from campus_0_3_5 import cut

BASE, OUT = MODEL/'Zhonghua_Yuhua_0_3_5.blend', MODEL/'Zhonghua_Yuhua_0_4_0.blend'
PREV = ROOT/'previews/Campus_0_4_0'
VERSION, REVIEW = '0.4.0', '全校 0.4.0 复核'
SAT = 'Esri 卫星影像 2025-06-05'
PHOTO = '小红书“璀璨雨花”视频截图 cc01–cc12（2025-11 至 2026-12），见 references/操场/来源索引.md'
SITE = '总平面 zhzx_yuhua_site_0d.jpg'
GROUNDS = ('场地_地面', '场地_挡墙')
BESIDE = ('场地_台阶', '场地_各楼预留位置', '场地_STREAM基座')         # 只在边上补点，不挖


# ---------------------------------------------------------------- 材质
def tone(h):
    return [(int(h[i:i+2], 16)/255)**2.2 for i in (0, 2, 4)]


COLORS = {'塑胶_红': ('96544B', .9, .10), '塑胶_绿': ('52736A', .85, .06), '场线_白': ('EDEDE6', .7, 0), '场线_黄': ('D8A62C', .7, 0), '排水缝': ('17181A', .9, 0),
          '人造草_浅': ('7AA436', .95, .22), '人造草_深': ('35652D', .95, .22), '人造草_边': ('2F6A3A', .95, .22), '沙坑': ('D6C198', 1, .12),
          '网球_外': ('6298AC', .8, .05), '网球_内': ('4B6688', .8, .05), '器械区_浅灰': ('C9C6CC', .9, .06), '器械区_米黄': ('DCCDA6', .9, .06), '器械区_蓝': ('7C8CBE', .9, .06),
          '步道_灰紫': ('9C94AC', .95, .10), '花园_紫': ('B7A6C6', .9, .06), '花园_浅紫': ('D9CEDC', .9, .06), '池边石': ('8E908F', .8, .05),
          '钢_白': ('E9EBEC', .45, 0), '钢_绿': ('1F8A68', .45, 0), '钢_深绿': ('1E4F44', .5, 0), '钢_藏蓝': ('27346B', .45, 0), '钢_黄': ('E0B23A', .45, 0), '钢_蓝': ('2F6CC0', .45, 0),
          '钢_灰': ('5B6468', .45, 0), '篮筐_橙': ('D4552A', .5, 0), '膜_白': ('F1F2F0', .6, 0), '储物箱_蓝': ('2C6FA8', .55, 0), '灯面': ('F4F1E2', .3, 0), '底座_黑蓝': ('1C2440', .7, 0),
          '说明牌': ('C9CFD2', .6, 0)}


def material(name):
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    col, rough, noise = COLORS[name[3:]]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    rgb = tone(col)
    m.diffuse_color = (*rgb, 1)
    N, L = m.node_tree.nodes, m.node_tree.links
    b = next(n for n in N if n.type == 'BSDF_PRINCIPLED')
    b.inputs['Base Color'].default_value = (*rgb, 1)
    b.inputs['Roughness'].default_value = rough
    if name[3:].startswith('钢') or name.endswith('篮筐_橙'):
        b.inputs['Metallic'].default_value = .2
    if name.endswith('膜_白'):                               # 顶棚膜透光
        t, mix, out = N.new('ShaderNodeBsdfTranslucent'), N.new('ShaderNodeMixShader'), next(n for n in N if n.type == 'OUTPUT_MATERIAL')
        t.inputs[0].default_value = (*rgb, 1)
        mix.inputs[0].default_value = .45
        L.new(b.outputs[0], mix.inputs[1])
        L.new(t.outputs[0], mix.inputs[2])
        L.new(mix.outputs[0], out.inputs['Surface'])
    if noise:                                               # 颗粒：米制 UV 上的噪声，只改明暗
        uv, tx, mr, mx = N.new('ShaderNodeUVMap'), N.new('ShaderNodeTexNoise'), N.new('ShaderNodeMapRange'), N.new('ShaderNodeVectorMath')
        uv.uv_map = 'UVMap'
        tx.inputs['Scale'].default_value = 60 if '草' in name else 90
        tx.inputs['Detail'].default_value = 3
        mr.inputs['From Min'].default_value, mr.inputs['From Max'].default_value = .3, .7
        mr.inputs['To Min'].default_value, mr.inputs['To Max'].default_value = 1-noise, 1+noise
        mx.operation = 'SCALE'
        mx.inputs[0].default_value = rgb
        L.new(uv.outputs[0], tx.inputs['Vector'])
        L.new(tx.outputs['Fac'] if 'Fac' in tx.outputs else tx.outputs[0], mr.inputs['Value'])
        L.new(mr.outputs[0], mx.inputs['Scale'])
        L.new(mx.outputs[0], b.inputs['Base Color'])
    return m


def net_material(name, col, kind, tile):
    """带透明通道的网：一小块无缝贴图，内嵌。UV 单位是米，tile 是贴图覆盖的边长。"""
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    n = 64
    y, x = np.mgrid[0:n, 0:n]
    if kind == '菱形':
        d = np.minimum((x+y) % n, n-(x+y) % n)
        e = np.minimum((x-y) % n, n-(x-y) % n)
        a = np.minimum(d, e) < 3.2
    else:
        a = (np.minimum(x, n-x) < 2.4) | (np.minimum(y, n-y) < 2.4)
    rgb = tone(col)
    im = bpy.data.images.new(name, n, n, alpha=True)
    px = np.ones((n, n, 4), np.float32)
    px[..., :3] = [int(col[i:i+2], 16)/255 for i in (0, 2, 4)]
    px[..., 3] = a
    im.pixels.foreach_set(px.ravel())
    im.pack()
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    m.diffuse_color = (*rgb, .35)
    N, L = m.node_tree.nodes, m.node_tree.links
    b = next(k for k in N if k.type == 'BSDF_PRINCIPLED')
    uv, mp, tx = N.new('ShaderNodeUVMap'), N.new('ShaderNodeMapping'), N.new('ShaderNodeTexImage')
    uv.uv_map = 'UVMap'
    mp.inputs['Scale'].default_value = (1/tile, 1/tile, 1)
    tx.image = im
    L.new(uv.outputs[0], mp.inputs['Vector'])
    L.new(mp.outputs[0], tx.inputs['Vector'])
    L.new(tx.outputs['Color'], b.inputs['Base Color'])
    L.new(tx.outputs['Alpha'], b.inputs['Alpha'])
    b.inputs['Roughness'].default_value = .7
    return m


# ---------------------------------------------------------------- 地面
def inside(P, poly):
    x, y = P[:, 0], P[:, 1]
    r = np.zeros(len(P), bool)
    for (a, b), (c, d) in zip(poly, [*poly[1:], poly[0]]):
        if b != d:
            m = (b > y) != (d > y)
            r ^= m & (x < (c-a)*(y-b)/(d-b)+a)
    return r


def on_ring(p, tol=2e-3):
    for a, b in zip(F.RING, F.RING[1:]+F.RING[:1]):
        L = hypot(b[0]-a[0], b[1]-a[1])
        t = ((p[0]-a[0])*(b[0]-a[0])+(p[1]-a[1])*(b[1]-a[1]))/L
        if -tol < t < L+tol and abs((p[0]-a[0])*(b[1]-a[1])-(p[1]-a[1])*(b[0]-a[0]))/L < tol:
            return True
    return False


def dig(log):
    """挖开范围内的地面和矮挡墙。返回外面的网格和范围边上的点。"""
    B = {}
    X, Y = zip(*F.RING)
    side = {o.name for g in BESIDE for o in bpy.data.collections[g].objects}
    for o in [o for g in GROUNDS+BESIDE for o in bpy.data.collections[g].objects]:       # 不要用 users_collection，对象多时很慢
        if o.type == 'MESH':
            b = bmesh.new()
            b.from_mesh(o.data)
            assert max(abs(c-k) for r, q in zip(o.matrix_world, M) for c, k in zip(r, q)) < 1e-5, o.name      # 都用场地坐标，不必换算，坐标原样保留
            v = [k.co for k in b.verts]
            if min(k.x for k in v) < max(X)+30 and max(k.x for k in v) > min(X)-30 and min(k.y for k in v) < max(Y)+30 and max(k.y for k in v) > min(Y)-30:
                B[o.name] = b
            else:
                b.free()
    area, gone = {}, []
    k3 = lambda c: tuple(round(x, 3) for x in c)
    had = {k3(v.co): v.co.copy() for b in B.values() for v in b.verts}
    before = {n: len(b.verts) for n, b in B.items()}
    old = KDTree(len(had))
    for i, c in enumerate(had.values()):
        old.insert(c, i)
    old.balance()
    for n, b in B.items():
        if n in side:
            continue
        for p, q in zip(F.RING, F.RING[1:]+F.RING[:1]):
            cut(b, p, q, lambda f: True)
        c = np.array([f.calc_center_median()[:2] for f in b.faces])
        fs = [f for f, k in zip(b.faces, inside(c, F.RING)) if k]
        if not fs:
            continue
        area[n] = round(sum(f.calc_area() for f in fs), 1)
        bmesh.ops.delete(b, geom=fs, context='FACES')
        if not b.faces:
            gone.append(n)
    # 切割会把旧面切穿到范围以外，切出来的点在相邻网格的边上也要有，不留 T 形接缝
    fresh = {}
    for v in [v for b in B.values() for v in b.verts if k3(v.co) not in had]:
        c, _, d = old.find(v.co)                             # 两张网格各算各的交点，差几微米，统一成同一坐标
        k = c if d < 1e-3 else next((q for q in fresh.values() if (q-v.co).length < 1e-3), None)
        if k is None:
            fresh[k3(v.co)] = v.co.copy()
        else:
            v.co = k
    log['相邻网格补点'] = dots = {}
    for n, b in B.items():
        for q in fresh.values():
            for e in list(b.edges):
                a, c = e.verts[0].co, e.verts[1].co
                if min(a.x, c.x)-.001 < q.x < max(a.x, c.x)+.001 and min(a.y, c.y)-.001 < q.y < max(a.y, c.y)+.001:
                    d = c-a
                    L = d.length
                    t = (q-a).dot(d)/L/L if L > 1e-5 else -1
                    if 1e-3/L < t < 1-1e-3/L and (a+d*t-q).length < 3e-3:
                        bmesh.utils.edge_split(e, e.verts[0], t)[1].co = q
                        dots[n] = dots.get(n, 0)+1
    for n, b in B.items():                                   # 只被切了一刀的也算，否则不会写回
        if n not in area and len(b.verts) != before[n]:
            dots.setdefault(n, len(b.verts)-before[n])
    log['挖开'] = area
    log['整个移除'] = gone
    return B, area, gone


def rim(B, area):
    """外面网格在范围边上的点：平面位置（毫米取整作键）-> 标高、原坐标。"""
    P, at = {}, {}
    for n in area:
        for v in B[n].verts:
            if on_ring(v.co):
                k = (round(v.co.x, 3), round(v.co.y, 3))
                k = next((q for q in ((k[0]+i*.001, k[1]+j*.001) for i in (0, -1, 1) for j in (0, -1, 1)) if (round(q[0], 3), round(q[1], 3)) in P), k)
                k = (round(k[0], 3), round(k[1], 3))
                P.setdefault(k, set()).add(v.co.z)
                at.setdefault(k, (v.co.x, v.co.y))
    many = {k: v for k, v in P.items() if max(v)-min(v) > 2e-3}
    assert not many, many
    return {k: sum(v)/len(v) for k, v in P.items()}, at


def ring_points(P):
    """范围边按顺序排好的点。"""
    out = []
    for a, b in zip(F.RING, F.RING[1:]+F.RING[:1]):
        L = hypot(b[0]-a[0], b[1]-a[1])
        d = ((b[0]-a[0])/L, (b[1]-a[1])/L)
        q = []
        for p in P:
            t, s = (p[0]-a[0])*d[0]+(p[1]-a[1])*d[1], (p[0]-a[0])*d[1]-(p[1]-a[1])*d[0]
            if abs(s) < 2e-3 and -2e-3 < t < L-2e-3:
                q.append((t, p))
        assert q and q[0][0] is not None and min(t for t, _ in q) < 2e-3, ('范围转角没有落在场地网格上', a)
        out += [p for _, p in sorted(q)]
    return out


def ground(log):
    B, area, gone = dig(log)
    P0, AT = rim(B, area)
    order = ring_points(P0)
    Z = F.zones()
    V, E, idx = [], [], {}

    def vid(p):
        k = (round(p[0], 3), round(p[1], 3))
        if k not in idx:
            idx[k] = len(V)
            V.append(Vector(AT.get(k, k)))
        return idx[k]

    def seg(a, b, step=8.):
        n = max(1, int(hypot(a[0]-b[0], a[1]-b[1])/step+.999))
        q = [vid((a[0]+(b[0]-a[0])*i/n, a[1]+(b[1]-a[1])*i/n)) for i in range(n+1)]
        E.extend((i, j) for i, j in zip(q, q[1:]) if i != j)
    for a, b in zip(order, order[1:]+order[:1]):
        seg(a, b, 1e9)
    for _, _, p, z in Z[1:]:
        for a, b in zip(p, [*p[1:], p[0]]):
            seg(a, b)
    g = np.array([(x, y) for x in np.arange(-131.3, 14, 5) for y in np.arange(-246.7, -42, 5)])
    top = np.zeros(len(g), int)
    for i, z in enumerate(Z):
        top[inside(g, z[2])] = i
    for p, i in zip(g[inside(g, F.RING)], top[inside(g, F.RING)]):
        if i == 0:
            vid(p)
    v, _, f, src, *_ = delaunay_2d_cdt(V, E, [], 0, 1e-4)
    P = np.array(v, float)
    names = {i: k for k, i in idx.items()}
    KEY = {}
    for i, q in enumerate(src):                             # 剖分输出是单精度，凡是输入点都换回原坐标
        if q:
            j = next((j for j in q if names[j] in P0), q[0])
            P[i], KEY[i] = V[j], names[j]
    T = np.array([list(t) for t in f])
    a, b, c = P[T[:, 0]], P[T[:, 1]], P[T[:, 2]]
    ar = (b[:, 0]-a[:, 0])*(c[:, 1]-a[:, 1])-(b[:, 1]-a[:, 1])*(c[:, 0]-a[:, 0])
    T[ar < 0] = T[ar < 0][:, ::-1]
    T = T[np.abs(ar) > 1e-8]
    ctr = P[T].mean(1)
    T = T[inside(ctr, [AT[k] for k in order])]              # 用实际的边点围，不用理想直线，否则边上会留下不到 1 mm 宽的三角形
    ctr = P[T].mean(1)
    own = np.zeros(len(T), int)
    for i, z in enumerate(Z):
        own[inside(ctr, z[2])] = i
    # 同一对象里标高算法相同的分区共用一组点；坡地的点由周围推出来
    fun = [z[3] for z in Z]
    H = lambda i, k: fun[i](*P[k]) if callable(fun[i]) else fun[i]
    # 范围边上外面的标高
    R = {}
    for k in range(len(P)):
        if on_ring(P[k]):
            if KEY.get(k) in P0:
                R[k] = P0[KEY[k]]
                continue
            for p, q in zip(order, order[1:]+order[:1]):         # 分区边与范围边的交点，在两端之间插值
                L = hypot(q[0]-p[0], q[1]-p[1])
                t = ((P[k][0]-p[0])*(q[0]-p[0])+(P[k][1]-p[1])*(q[1]-p[1]))/L/L
                if -1e-6 < t < 1+1e-6 and abs((P[k][0]-p[0])*(q[1]-p[1])-(P[k][1]-p[1])*(q[0]-p[0]))/L < 2e-3:
                    R[k] = P0[p]+(P0[q]-P0[p])*t
                    break
    fixed = dict(R)
    for t, i in zip(T, own):
        if i:
            for k in t:
                if k not in R:
                    fixed[k] = max(fixed.get(k, -99), H(i, k))
    tri = [t for t, i in zip(T, own) if i == 0]
    vs = sorted({int(k) for t in tri for k in t})
    pos = {k: i for i, k in enumerate(vs)}
    A, y = np.zeros((len(vs),)*2), np.zeros(len(vs))
    for e in {tuple(sorted((int(t[i]), int(t[i-1])))) for t in tri for i in range(3)}:
        i, j = pos[e[0]], pos[e[1]]
        w = 1/max(.05, np.linalg.norm(P[e[0]]-P[e[1]]))
        A[i, i] += w
        A[j, j] += w
        A[i, j] -= w
        A[j, i] -= w
    for k in vs:
        if k in fixed:
            i = pos[k]
            A[i], A[i, i], y[i] = 0, 1, fixed[k]
    s = np.linalg.solve(A, y)
    z_at = lambda i, k: float(s[pos[int(k)]]) if i == 0 else H(i, k)
    mesh = {}

    def put(name, pts, mat):
        o = mesh.setdefault(name, dict(k={}, v=[], f=[], m=[]))
        ids = []
        for p in pts:
            q = tuple(round(float(c), 5) for c in p)
            if q not in o['k']:
                o['k'][q] = len(o['v'])
                o['v'].append(tuple(map(float, p)))
            if o['k'][q] not in ids:
                ids.append(o['k'][q])
        if len(ids) > 2:
            o['f'].append(ids)
            o['m'].append(mat)
    edges = {}
    for t, i in zip(T, own):
        put(Z[i][0], [(*P[k], z_at(i, k)) for k in t], Z[i][1])
        for p, q in zip(t, np.roll(t, -1)):
            edges.setdefault((min(p, q), max(p, q)), []).append((i, p, q))
    low = 0
    for e in edges.values():
        i, p, q = e[0]
        hi = z_at(i, p), z_at(i, q)
        if len(e) == 1:
            assert p in R and q in R, ('范围里有洞', P[p], P[q])
            lo = R[p], R[q]
        else:
            j = e[1][0]
            if i == j:
                continue
            lo = z_at(j, p), z_at(j, q)
        d = hi[0]-lo[0], hi[1]-lo[1]
        if max(map(abs, d)) < 1e-4:
            continue
        assert d[0]*d[1] > -1e-6, ('一端高一端低', P[p], P[q], d)
        if sum(d) < 0:
            p, q, hi, lo = q, p, lo[::-1], hi[::-1]
        put('挡墙', [(*P[p], lo[0]), (*P[q], lo[1]), (*P[q], hi[1]), (*P[p], hi[0])], '场地_立面')
        low += 1
    # 外面的网格：范围边上新出来的点也加上
    new = [Vector((*P[k], R[k])) for k in R if KEY.get(k) not in P0]
    dots = set(log['相邻网格补点'])-set(area)
    for n, b in B.items():
        hit = 0
        for q in new:
            for e in list(b.edges):
                a, d = e.verts[0].co, e.verts[1].co-e.verts[0].co
                L = d.length
                t = (q-a).dot(d)/L/L if L > 1e-5 else -1
                if EPS/L < t < 1-EPS/L and (a+d*t-q).length < 2e-3:
                    bmesh.utils.edge_split(e, e.verts[0], t)[1].co = q
                    hit += 1
        if hit and n not in area:
            dots.add(n)
    log['范围边上加点'] = len(new)
    log['原边点'] = len(P0)
    log['只加点'] = sorted(dots)
    for n, b in B.items():
        o = bpy.data.objects[n]
        if n in gone:
            b.free()
            me = o.data
            bpy.data.objects.remove(o)
            bpy.data.meshes.remove(me)
            continue
        if n in area or n in dots:
            bmesh.ops.triangulate(b, faces=[f for f in b.faces if len(f.verts) > 4])
            b.normal_update()
            b.to_mesh(o.data)
            o.data.update()
            o[REVIEW] = '操场范围挖开，改由「场地_操场_…」接上' if n in area else '接操场的边上加点，形状不变'
        b.free()
    info = {'坡地': (SITE+'；'+SAT, '无标高，按四周地面顺接推定', '绿化坡面的实际起伏；绿化没有建'), '铺装': (SITE+'；'+SAT, '范围按影像描，树池按总平面', '铺装样式；树没有建'),
            '跑道与红色塑胶': (SITE+'；'+PHOTO, '跑道按总平面，照片核对过外圈和东直道；球场线位置由机位反算', '起终点和分道标记没有做；球场线误差约 1 m'),
            '足球场': (SAT+'；'+PHOTO, '草坪和场线由影像量，照片反算核对过北边和东边', '小场地的细线没有做'), '篮球场': (SITE+'；'+PHOTO, '六片对齐，端线按总平面，照片反算相符；半宽 7.0 m 为推定', '场地实际尺寸'),
            '网球场': (SAT+'；'+PHOTO, '按标准网球场尺寸，位置由照片反算', '场地实际尺寸'), '小花园': (SAT+'；用户 2026-12-25 说明：低一段，像小花园', '粗略：轮廓按影像描；低 1.5 m 沿用总平面 24.10', '粗略做，未核实。标高、台阶或坡道、铺地分格、小品都没有照片'),
            '器械区': (SAT+'；'+PHOTO, '轮廓按影像描，误差 1 至 2 m', '地面样式'), '西侧步道': (SAT+'；xhs_回忆录2_07.jpg', '位置按影像描，误差 1 至 2 m', '树下看不到的部分'), '挡墙': (SITE, '高差由两侧地面定', '有没有压顶和护栏')}
    col = {c.name: c for c in bpy.data.collections}
    count = {}
    for n, d in mesh.items():
        me = bpy.data.meshes.new('ME_场地_操场_'+n)
        me.from_pydata(d['v'], [], d['f'])
        ks = sorted(set(d['m']))
        for k in ks:
            me.materials.append(material(k) if k.startswith('CC_') else bpy.data.materials[k])
        me.polygons.foreach_set('material_index', [ks.index(k) for k in d['m']])
        uv = me.uv_layers.new(name='UVMap')
        for p in me.polygons:
            for li, vi in zip(p.loop_indices, p.vertices):
                c = me.vertices[vi].co
                uv.data[li].uv = (c.x, c.y) if n != '挡墙' else (c.x+c.y, c.z)
        me.update()
        o = bpy.data.objects.new('场地_操场_'+n, me)
        o.matrix_world = M
        col['场地_挡墙' if n == '挡墙' else '场地_地面'].objects.link(o)
        o['全校版本'], o['依据'], o['可信度'], o['未核实'] = VERSION, *info[n]
        o[REVIEW] = '新建'
        count[n] = len(d['f'])
    log['地面三角形'] = count
    log['高差处'] = low


# ---------------------------------------------------------------- 构件
class Solid:
    """一组封闭体。都用局部坐标。"""
    def __init__(self):
        self.v, self.f, self.m, self.uv = [], [], [], {}

    def add(self, v, f, mat):
        k = len(self.v)
        self.v += [tuple(p) for p in v]
        self.f += [[k+i for i in q] for q in f]
        self.m += [mat]*len(f)

    def box(self, x0, y0, z0, x1, y1, z1, mat):
        v = [(x, y, z) for z in (z0, z1) for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))]
        self.add(v, [(3, 2, 1, 0), (4, 5, 6, 7), *[(i, (i+1) % 4, (i+1) % 4+4, i+4) for i in range(4)]], mat)

    def tube(self, a, b, r, mat, n=8, r1=None):
        a, b = Vector(a), Vector(b)
        d = (b-a).normalized()
        u = d.cross(Vector((0, 0, 1)) if abs(d.z) < .9 else Vector((1, 0, 0))).normalized()
        w = d.cross(u)
        r1 = r if r1 is None else r1
        t = [2*pi*(i+.5)/n for i in range(n)]
        v = [a+(u*cos(k)+w*sin(k))*r for k in t]+[b+(u*cos(k)+w*sin(k))*r1 for k in t]
        self.add(v, [tuple(range(n))[::-1], tuple(range(n, 2*n)), *[(i, (i+1) % n, (i+1) % n+n, i+n) for i in range(n)]], mat)

    def path(self, p, r, mat, n=8):
        """连续弯管，转角处截面沿角平分面。"""
        p = [Vector(q) for q in p]
        rings = []
        u = None
        for i, q in enumerate(p):
            a = (q-p[i-1]).normalized() if i else (p[1]-q).normalized()
            b = (p[i+1]-q).normalized() if i < len(p)-1 else a
            d = (a+b).normalized()
            if u is None:
                u = d.cross(Vector((0, 0, 1)) if abs(d.z) < .9 else Vector((1, 0, 0))).normalized()
            u = (u-d*u.dot(d)).normalized()
            w = d.cross(u)
            rings.append([q+(u*cos(2*pi*(j+.5)/n)+w*sin(2*pi*(j+.5)/n))*r for j in range(n)])
        v = [c for k in rings for c in k]
        f = [tuple(range(n))[::-1], tuple(range(len(v)-n, len(v)))]
        for i in range(len(p)-1):
            f += [(i*n+j, i*n+(j+1) % n, (i+1)*n+(j+1) % n, (i+1)*n+j) for j in range(n)]
        self.add(v, f, mat)

    def prism(self, poly, axis, a, b, mat):
        """截面沿 x 或 y 拉伸。poly 是 (另一水平轴, z)。"""
        at = (lambda s, p: (s, p[0], p[1])) if axis == 'x' else (lambda s, p: (p[0], s, p[1]))
        n = len(poly)
        v = [at(a, p) for p in poly]+[at(b, p) for p in poly]
        self.add(v, [tuple(range(n))[::-1], tuple(range(n, 2*n)), *[(i, (i+1) % n, (i+1) % n+n, i+n) for i in range(n)]], mat)

    def net(self, quad, mat):
        """单面网，UV 是网面上的米数。"""
        q = [Vector(p) for p in quad]
        e = (q[1]-q[0]).normalized()
        g = (q[3]-q[0])-e*(q[3]-q[0]).dot(e)
        g.normalize()
        self.uv[len(self.f)] = [((p-q[0]).dot(e), (p-q[0]).dot(g)) for p in q]
        self.add(q, [(0, 1, 2, 3)], mat)

    def mesh(self, name):
        me = bpy.data.meshes.new('ME_'+name)
        me.from_pydata(self.v, [], self.f)
        ks = sorted(set(self.m))
        for k in ks:
            me.materials.append(NETS[k]() if k in NETS else material('CC_'+k))
        me.polygons.foreach_set('material_index', [ks.index(k) for k in self.m])
        solid = [i for i in range(len(self.f)) if i not in self.uv]
        b = bmesh.new()                                     # 封闭体统一朝外，网面不动
        b.from_mesh(me)
        b.faces.ensure_lookup_table()
        bmesh.ops.recalc_face_normals(b, faces=[b.faces[i] for i in solid])
        b.to_mesh(me)
        b.free()
        uv = me.uv_layers.new(name='UVMap')
        for i, p in enumerate(me.polygons):
            if i in self.uv:
                co = {tuple(round(c, 4) for c in self.v[k]): t for k, t in zip(self.f[i], self.uv[i])}
                for li, vi in zip(p.loop_indices, p.vertices):
                    uv.data[li].uv = co[tuple(round(c, 4) for c in me.vertices[vi].co)]
            else:
                n = p.normal
                k = max(range(3), key=lambda j: abs(n[j]))
                for li, vi in zip(p.loop_indices, p.vertices):
                    c = me.vertices[vi].co
                    uv.data[li].uv = ((c.y, c.z), (c.x, c.z), (c.x, c.y))[k]
        me.update()
        return me


NETS = {'围网': lambda: net_material('CC_围网_绿', '1F5B4C', '菱形', .10), '球门网': lambda: net_material('CC_球网_白', 'E8E8E4', '方格', .12), '排球网': lambda: net_material('CC_球网_黑', '22252A', '方格', .10),
        '羽毛球网': lambda: net_material('CC_球网_酒红', '7A2233', '方格', .06)}


def hoop():
    """篮球架。原点在立柱脚，伸臂朝 +x。立柱高 3.9 由照片反算。"""
    s = Solid()
    s.box(-.30, -.30, 0, .30, .30, .03, '钢_白')
    s.box(-.17, -.17, .03, .17, .17, 2.0, '钢_深绿')
    s.box(-.12, -.12, 2.0, .12, .12, 3.9, '钢_绿')
    for y in (-.09, .09):
        s.path([(.10, y, 3.05), (1.72, y, 3.05)], .035, '钢_绿')
        s.path([(.10, y, 3.80), (1.72, y, 3.80)], .035, '钢_绿')
        s.path([(.10, y, 3.78), (.95, y, 3.08)], .025, '钢_绿')
        s.path([(.95, y, 3.08), (1.72, y, 3.72)], .025, '钢_绿')
    s.box(1.70, -.30, 2.98, 1.78, .30, 3.88, '钢_绿')
    x = F.POST+1.2                                          # 篮板前沿在端线内 1.2
    s.box(x-.10, -.90, 2.90, x-.04, .90, 3.95, '钢_白')
    s.box(x-.045, -.82, 2.98, x-.02, .82, 3.87, '说明牌')
    s.box(x-.025, -.30, 3.02, x-.005, .30, 3.07, '篮筐_橙')
    s.box(x-.025, -.30, 3.45, x-.005, .30, 3.50, '篮筐_橙')
    for y in (-.275, .275):
        s.box(x-.025, y-.025, 3.07, x-.005, y+.025, 3.45, '篮筐_橙')
    c = x+.375
    p = [(c+.225*cos(2*pi*i/16), .225*sin(2*pi*i/16), 3.05) for i in range(17)]
    for a, b in zip(p, p[1:]):
        s.tube(a, b, .010, '篮筐_橙', 6)
    s.box(x-.02, -.05, 3.03, c-.21, .05, 3.06, '篮筐_橙')
    for i in range(10):
        a, b = 2*pi*i/10, 2*pi*(i+1)/10
        s.net([(c+.13*cos(a), .13*sin(a), 2.62), (c+.13*cos(b), .13*sin(b), 2.62), (c+.22*cos(b), .22*sin(b), 3.04), (c+.22*cos(a), .22*sin(a), 3.04)], '球门网')
    return s


def goal(w, h, d):
    """球门。原点在门线中点，开口朝 +y，网在 -y。"""
    s = Solid()
    r = .06
    a = w/2+r
    s.path([(-a, 0, 0), (-a, 0, h+r), (a, 0, h+r), (a, 0, 0)], r, '钢_白', 10)
    t = d*.45
    for x in (-a, a):
        s.path([(x, -.05, h+r), (x, -t, h+r), (x, -d, .03), (x, -.05, .03)], .025, '钢_白')
    s.path([(-a, -d, .03), (a, -d, .03)], .025, '钢_白')
    s.path([(-a, -t, h+r), (a, -t, h+r)], .02, '钢_白')
    s.net([(-a, -.02, h+r), (a, -.02, h+r), (a, -t, h+r), (-a, -t, h+r)], '球门网')
    s.net([(-a, -d, .03), (a, -d, .03), (a, -t, h+r), (-a, -t, h+r)], '球门网')
    for x in (-a, a):
        s.net([(x, -d, .03), (x, -.02, .03), (x, -.02, h+r), (x, -t, h+r)], '球门网')
    return s


def volley():
    """排球网。原点在网中点地面，网沿 y。立柱高约 2.3 由照片反算。"""
    s = Solid()
    for y in (-5.0, 5.0):
        s.tube((0, y, 0), (0, y, 2.5), .05, '钢_藏蓝', 12)
        s.tube((0, y, 0), (0, y, .02), .13, '钢_藏蓝', 12)
    s.box(-.012, -4.95, 2.36, .012, 4.95, 2.43, '膜_白')
    s.box(-.008, -4.95, 1.43, .008, 4.95, 1.47, '膜_白')
    s.net([(0, -4.75, 1.47), (0, 4.75, 1.47), (0, 4.75, 2.36), (0, -4.75, 2.36)], '排球网')
    return s


def badminton():
    s = Solid()
    for y in (-3.05, 3.05):
        k = 1 if y > 0 else -1
        s.box(-.35, y-.13+k*.10, 0, .35, y+.13+k*.10, .12, '底座_黑蓝')
        s.tube((0, y, .12), (0, y, 1.55), .02, '钢_黄', 10)
        s.path([(0, y+k*.02, .55), (0, y+k*.18, .12)], .012, '钢_黄', 6)
    s.box(-.006, -3.03, 1.49, .006, 3.03, 1.55, '膜_白')
    s.net([(0, -3.03, .79), (0, 3.03, .79), (0, 3.03, 1.49), (0, -3.03, 1.49)], '羽毛球网')
    return s


def mast():
    """高杆灯：四排灯。灯头朝 +x。"""
    s = Solid()
    h = F.MAST_H
    s.tube((0, 0, -.35), (0, 0, .05), .45, '钢_灰', 16)      # 坡地上，脚往下埋
    s.tube((0, 0, .05), (0, 0, h), .26, '钢_灰', 16, .13)
    s.box(-.35, -2.2, h-3.25, .35, 2.2, h-3.17, '钢_灰')
    for x in (-.32, .32):
        s.path([(x, -2.15, h-3.17), (x, -2.15, h-2.4), (x, 2.15, h-2.4), (x, 2.15, h-3.17)], .02, '钢_灰', 6)
    for i in range(4):
        z = h-2.1+i*.68
        s.box(.10, -2.1, z-.04, .18, 2.1, z+.04, '钢_灰')
        for j in range(6):
            y = -1.8+j*.72
            s.add([(.18, y-.24, z-.24), (.18, y+.24, z-.24), (.18, y+.24, z+.24), (.18, y-.24, z+.24), (.36, y-.27, z-.33), (.36, y+.27, z-.33), (.50, y+.27, z+.17), (.50, y-.27, z+.17)],
                  [(3, 2, 1, 0), *[(k, (k+1) % 4, (k+1) % 4+4, k+4) for k in range(4)], (4, 5, 6, 7)], '钢_灰')
            s.add([(.365, y-.23, z-.29), (.365, y+.23, z-.29), (.485, y+.23, z+.13), (.485, y-.23, z+.13), (.385, y-.23, z-.297), (.385, y+.23, z-.297), (.505, y+.23, z+.123), (.505, y-.23, z+.123)],
                  [(3, 2, 1, 0), *[(k, (k+1) % 4, (k+1) % 4+4, k+4) for k in range(4)], (4, 5, 6, 7)], '灯面')
    return s


def court_lamp():
    s = Solid()
    s.tube((0, 0, 0), (0, 0, .03), .16, '钢_深绿', 12)
    s.tube((0, 0, .03), (0, 0, 6.0), .06, '钢_深绿', 12, .045)
    s.path([(-.55, 0, 6.0), (.55, 0, 6.0)], .03, '钢_深绿')
    for x in (-.45, .45):
        for y in (-.16, .16):
            k = 1 if y > 0 else -1
            s.add([(x-.14, y-.02, 6.03), (x+.14, y-.02, 6.03), (x+.14, y+.02, 6.03), (x-.14, y+.02, 6.03), (x-.16, y+k*.16-.03, 6.20), (x+.16, y+k*.16-.03, 6.20), (x+.16, y+k*.16+.03, 6.20), (x-.16, y+k*.16+.03, 6.20)],
                  [(3, 2, 1, 0), *[(i, (i+1) % 4, (i+1) % 4+4, i+4) for i in range(4)], (4, 5, 6, 7)], '灯面')
    return s


def garden_lamp():
    """园林高杆灯：顶上四个伸臂，下面两层方灯笼。高 15 m 为推定。"""
    s = Solid()
    s.tube((0, 0, -.35), (0, 0, .04), .35, '钢_灰', 16)
    s.tube((0, 0, .04), (0, 0, 14.6), .16, '钢_灰', 16, .09)
    for z in (11.4, 12.6):
        s.box(-.55, -.55, z, .55, .55, z+.08, '钢_灰')
        s.box(-.45, -.45, z+.08, .45, .45, z+.90, '灯面')
        s.box(-.55, -.55, z+.90, .55, .55, z+.98, '钢_灰')
    for i in range(4):
        a = pi/4+i*pi/2
        c, d = cos(a), sin(a)
        s.path([(.05*c, .05*d, 14.4), (.7*c, .7*d, 15.0), (1.5*c, 1.5*d, 15.15)], .04, '钢_灰')
        s.tube((1.5*c, 1.5*d, 15.02), (1.5*c, 1.5*d, 15.13), .22, '灯面', 12)
    return s


def truss():
    """顶棚的一榀，原点在跨中地面，跨度沿 y，两坡。"""
    s = Solid()
    h = (F.SHED[3]-F.SHED[1])/2
    r = .035
    n = 8
    top = [(0, -h+2*h*i/n, F.EAVE+(F.RIDGE-F.EAVE)*(1-abs(1-2*i/n))) for i in range(n+1)]
    bot = [(0, p[1]*(1-.35/h), p[2]-.42) for p in top]
    s.path(top, r, '钢_白', 6)
    s.path(bot, r, '钢_白', 6)
    for i in range(n):
        s.path([bot[i], tuple((a+b)/2 for a, b in zip(top[i], top[i+1]))], .018, '钢_白', 5)
        s.path([tuple((a+b)/2 for a, b in zip(top[i], top[i+1])), bot[i+1]], .018, '钢_白', 5)
    for k in (-1, 1):
        s.path([(0, k*h, 0), (0, k*h, F.EAVE)], r, '钢_白', 6)
        s.path([(0, k*(h-.35), 0), (0, k*(h-.35), F.EAVE-.42)], r, '钢_白', 6)
        for i in range(7):
            z = .35+i*.72
            s.path([(0, k*h, z), (0, k*(h-.35), z+.36)], .015, '钢_白', 5)
            s.path([(0, k*(h-.35), z+.36), (0, k*h, z+.72)], .015, '钢_白', 5)
    return s


def shed():
    """顶棚的膜和檩条。"""
    s = Solid()
    x0, y0, x1, y1 = F.SHED
    ym, r = (y0+y1)/2, .037
    up = [(y0-.05, F.EAVE+r), (ym, F.RIDGE+r), (y1+.05, F.EAVE+r)]
    s.prism([*up, *[(y, z+.02) for y, z in up[::-1]]], 'x', x0-.15, x1+.15, '膜_白')
    n = F.FRAMES-1
    for i in range(1, 8):
        y = y0+(y1-y0)*i/8
        z = F.EAVE+(F.RIDGE-F.EAVE)*(1-abs(1-i/4))-.20
        s.path([(x0, y, z), (x1, y, z)], .02, '钢_白', 5)
    return s


def fence():
    """网球场围网：高 4 m，中间一道横杆，北面东头留门洞。"""
    s = Solid()
    x0, y0, x1, y1 = F.FENCE
    H, r = F.FENCE_H, .03
    door = (x1-3.0, x1-1.8)
    for a, b, n in (((x0, y0), (x1, y0), 9), ((x1, y0), (x1, y1), 4), ((x1, y1), (x0, y1), 9), ((x0, y1), (x0, y0), 4)):
        L = Vector((b[0]-a[0], b[1]-a[1], 0))
        for i in range(n):
            p = Vector((*a, 0))+L*(i/n)
            s.tube(p, p+Vector((0, 0, H)), r+.008, '钢_深绿', 8)
        d = L.normalized()
        spans = [(0, L.length)]
        if a[1] == b[1] == y1:                              # 北面：东头 1.2 m 宽的门洞，高 2.1
            spans = [(0, x1-door[1]), (x1-door[0], L.length)]
        at = lambda t, z: Vector((*a, z))+d*t
        s.path([at(r, H-.03), at(L.length-r, H-.03)], r, '钢_深绿')
        for u, v in spans:
            for z in (.08, 1.9):
                s.path([at(u+r, z), at(v-r, z)], r*.8, '钢_深绿')
        if len(spans) == 2:
            u, v = spans[0][1], spans[1][0]
            for t in (u, v):
                s.tube(at(t, 0), at(t, H-.05), r, '钢_深绿', 8)
            s.path([at(u, 2.13), at(v, 2.13)], r*.8, '钢_深绿')
            s.net([at(0, .08), at(u, .08), at(u, H-.03), at(0, H-.03)], '围网')
            s.net([at(u, 2.13), at(v, 2.13), at(v, H-.03), at(u, H-.03)], '围网')
            s.net([at(v, .08), at(L.length, .08), at(L.length, H-.03), at(v, H-.03)], '围网')
        else:
            s.net([at(0, .08), at(L.length, .08), at(L.length, H-.03), at(0, H-.03)], '围网')
    return s


def tennis_net():
    s = Solid()
    x, y = F.TENNIS
    for k in (-1, 1):
        s.tube((x, y+k*6.4, 0), (x, y+k*6.4, 1.07), .04, '钢_深绿', 12)
    s.box(x-.015, y-6.36, .93, x+.015, y+6.36, 1.0, '膜_白')
    s.net([(x, y-6.36, .02), (x, y+6.36, .02), (x, y+6.36, .93), (x, y-6.36, .93)], '排球网')
    return s


def storage(b):
    """蓝色储物箱，压型板墙、双坡盖。"""
    s = Solid()
    x0, y0, x1, y1 = b
    s.box(x0+.04, y0+.04, 0, x1-.04, y1-.04, 1.62, '储物箱_蓝')
    n = int((x1-x0)/.2)
    for i in range(n):
        x = x0+.12+i*.2
        for y, k in ((y0, 0), (y1-.04, 0)):
            s.box(x, y, .05, x+.09, y+.04, 1.60, '储物箱_蓝')
    ym = (y0+y1)/2
    s.prism([(y0-.05, 1.62), (y1+.05, 1.62), (y1+.05, 1.70), (ym, 1.92), (y0-.05, 1.70)], 'x', x0-.05, x1+.05, '储物箱_蓝')
    return s


def gym():
    """西北角器械：两副天梯、三片肋木、一副高低杠、说明牌。尺寸由照片估。"""
    s = Solid()
    d = Vector((cos(.95), sin(.95), 0))                     # 场地长轴
    e = Vector((-d.y, d.x, 0))
    c = Vector((-100.0, -55.4, 0))
    at = lambda u, v, z: c+d*u+e*v+Vector((0, 0, z))
    for u0 in (-5.2, .6):                                   # 天梯：四根蓝柱，两根两头下弯的黄梁，中间横档
        for v in (-.5, .5):
            for u in (0, 3.6):
                s.tube(at(u0+u, v, 0), at(u0+u, v, 2.15), .057, '钢_蓝', 12)
            s.path([at(u0, v, 2.10), at(u0+.05, v, 2.30), at(u0+.25, v, 2.42), at(u0+3.35, v, 2.42), at(u0+3.55, v, 2.30), at(u0+3.6, v, 2.10)], .04, '钢_黄')
        for i in range(9):
            s.tube(at(u0+.4+i*.35, -.5, 2.42), at(u0+.4+i*.35, .5, 2.42), .017, '钢_黄', 8)
    for i in range(3):                                      # 肋木
        u = -5.0+i*1.25
        for k in (0, 1.0):
            s.tube(at(u+k, 1.9, 0), at(u+k, 1.9, 2.4), .03, '钢_蓝', 8)
        for j in range(11):
            s.tube(at(u, 1.9, .28+j*.2), at(u+1.0, 1.9, .28+j*.2), .016, '钢_蓝', 8)
    for u, z in ((1.0, 1.45), (2.4, 1.45), (3.8, 1.9)):      # 高低杠的柱
        s.tube(at(u, 1.9, 0), at(u, 1.9, max(z, 1.9)), .045, '钢_蓝', 12)
    s.tube(at(1.0, 1.9, 1.40), at(2.4, 1.9, 1.40), .02, '钢_黄', 8)
    s.tube(at(2.4, 1.9, 1.84), at(3.8, 1.9, 1.84), .02, '钢_黄', 8)
    p, q = at(-1.4, -2.0, 0), at(-.8, -2.0, 0)
    n = Vector((d.y, -d.x, 0))                              # 牌面朝跑道一侧
    w = (q-p)
    s.add([p, q, q-n*.45, p-n*.45, p+Vector((0, 0, .30)), q+Vector((0, 0, .30)), q-n*.45+Vector((0, 0, .72)), p-n*.45+Vector((0, 0, .72))],
          [(3, 2, 1, 0), (4, 5, 6, 7), *[(i, (i+1) % 4, (i+1) % 4+4, i+4) for i in range(4)]], '说明牌')
    assert w.length > .5
    return s


def objects(log):
    top = bpy.data.collections.new('操场')
    bpy.context.scene.collection.children.link(top)
    cols = {}

    def put(name, group, me, at=(0, 0, 0), turn=0, basis=PHOTO, sure='', todo=''):
        if group not in cols:
            cols[group] = bpy.data.collections.new('操场_'+group)
            top.children.link(cols[group])
        from mathutils import Matrix
        o = bpy.data.objects.new(name, me)
        o.matrix_world = M@Matrix.Translation(at)@Matrix.Rotation(turn, 4, 'Z')
        cols[group].objects.link(o)
        o['全校版本'], o['依据'], o['可信度'], o['未核实'] = VERSION, basis, sure, todo or '无'
        o[REVIEW] = '新建'
        return o
    me = hoop().mesh('CC_篮球架')
    for n, y in F.HOOPS_Y.items():
        for side, x, t in (('西', F.COURT[0]-F.POST, 0), ('东', F.COURT[1]+F.POST, pi)):
            put(f'CC_篮球架_{n}_{side}', '球架球门', me, (x, y, 0), t, SITE+'；'+PHOTO, '位置由照片反算，误差约 0.3 m；立柱高 3.9 m 为量得；细部按照片' if side == '西' else '与西侧对称，照片只看到一部分', '伸臂和配重的细部')
    small = None
    for n, (c, d, w, h, dp) in F.GOALS.items():
        if n == '南大门':
            g = goal(w, h, dp).mesh('CC_足球门_大')
        else:
            g = small = small or goal(w, h, dp).mesh('CC_足球门_小')
        put('CC_足球门_'+n, '球架球门', g, (*c, 0), atan2(d[1], d[0])-pi/2, sure='南大门由照片反算' if n == '南大门' else ('位置由照片反算，误差 1 至 3 m；球门可搬动' if n[0] == '西' else '按影像与西侧对称；球门可搬动'), todo='平时摆放的位置')
    me = volley().mesh('CC_排球网')
    for n, (x, y) in F.VOLLEY.items():
        put('CC_排球网_'+n, '球网', me, (x, y, 0), sure='网的位置和方向由照片反算，误差约 1 m', todo='立柱样式')
    me = badminton().mesh('CC_羽毛球网')
    for n, (x, y) in F.BADMINTON.items():
        put('CC_羽毛球网_'+n, '球网', me, (x, y, 0), sure='位置由照片反算，误差约 1 m；移动网架，数量各张照片不同', todo='平时摆放的数量和位置')
    x0, y0, x1, y1 = F.SHED
    me = truss().mesh('CC_顶棚_桁架')
    for i in range(F.FRAMES):
        put(f'CC_顶棚_桁架_{i+1:02d}', '网球场', me, (x0+(x1-x0)*i/(F.FRAMES-1), (y0+y1)/2, 0), sure='檐高 6.0 m、东西长 37.6 m 由照片反算；进深按标准场地', todo='榀数、杆件尺寸、脊高 7.0 m 为推定')
    put('CC_顶棚_膜与檩条', '网球场', shed().mesh('CC_顶棚_膜与檩条'), sure='外形由照片反算，两坡为推定', todo='膜的分格和两端收边')
    put('CC_网球场_围网', '网球场', fence().mesh('CC_网球场_围网'), sure='高约 4 m、立柱约 4 m 一根，按照片估', todo='门的位置和样式为推定，只留洞口')
    put('CC_网球场_球网', '网球场', tennis_net().mesh('CC_网球场_球网'), sure='标准网球网，照片可见', todo='场内长椅没有做')
    for n, b in F.BOXES.items():
        put('CC_储物箱_'+n, '网球场', storage(b).mesh('CC_储物箱_'+n), sure='位置由照片反算，误差约 0.5 m', todo='门和内部')
    me = mast().mesh('CC_高杆灯')
    for n, (x, y) in F.MASTS.items():
        put('CC_高杆灯_'+n, '灯', me, (x, y, HEIGHT(x, y)), atan2(F.CY-y, F.CX-x), sure={'东南': '位置由照片反算，与影子相符，误差约 2 m', '西': '两张照片交会，误差约 5 m', '东北': '照片可见，柱脚被挡，位置误差约 5 m'}[n], todo='高 20 m 由照片估；灯具细部')
    put('CC_园林高杆灯', '灯', garden_lamp().mesh('CC_园林高杆灯'), (*F.GARDEN_LAMP, HEIGHT(*F.GARDEN_LAMP)), sure='照片可见，位置按影子推定', todo='位置和高度')
    me = court_lamp().mesh('CC_球场灯')
    for i, (x, y) in enumerate(F.LAMPS):
        put(f'CC_球场灯_{i+1:02d}', '灯', me, (x, y, 0), sure='南三片由照片反算，立在两片球场之间' if y < -150 else '北三片照南侧推定', todo='北三片的灯位')
    put('CC_器械', '器械区', gym().mesh('CC_器械'), sure='种类和颜色按照片，位置按影像里的蓝色地面，误差约 2 m', todo='件数、间距和尺寸')
    log['构件'] = {k: len(c.objects) for k, c in cols.items()}


def HEIGHT(x, y):
    """场地在该点的标高。"""
    from mathutils.bvhtree import BVHTree
    if not hasattr(HEIGHT, 'tree'):
        v, f = [], []
        for o in bpy.data.collections['场地_地面'].objects:
            if o.type == 'MESH':
                k, m = len(v), I@o.matrix_world
                v += [m@p.co for p in o.data.vertices]
                f += [[k+i for i in p.vertices] for p in o.data.polygons]
        HEIGHT.tree = BVHTree.FromPolygons(v, f)
    return HEIGHT.tree.ray_cast(Vector((x, y, 30)), Vector((0, 0, -1)))[0].z


def pending():
    with (ROOT/'previews/Campus_0_3_5/pending.csv').open(encoding='utf-8-sig', newline='') as f:
        rows = list(csv.reader(f))
    by = {r[0]: r for r in rows}
    by['G08'][1:] = ['小花园与田径场的连接', '-107', '-213', '总平面上的两片网球场已改成小花园，比操场低一段，没有地面照片', '东北口做坡道，12.7%；低 1.5 m 沿用总平面 24.10', '小花园照片']
    by['G09'][1:] = ['小花园', '-118', '-222', '只有卫星影像，用户同意先粗略做', '只做铺地、种植池土面、坡道和高差，弧带、小品、台阶没有做', '小花园照片']
    n = max(int(r[0][1:]) for r in rows[1:])
    new = [('操场主席台', 0, -141, '膜顶、看台、旗杆和通往食堂的连接，用户 2026-12-25 定这一版不做', '保持 0.3.5 的台阶和台面', '用户通知后做'),
           ('校园围栏', -122, -150, '跑道西侧、南侧的围栏照片可见，用户同意留到以后', '未建', '不急'),
           ('球门数量和位置', -64, -140, '照片里北球门线上没有大门，西北角多一副小门；球门可搬动', '南端一副大门，东西两侧各两副小门', '平时的摆放'),
           ('球网数量和位置', -66, -76, '各张照片里不一样，2026-12 雪景里又挪动过', '两副排球网、两副羽毛球网，按 2025-11 的位置', '平时的摆放'),
           ('跑道标记', -64, -52, '照片里有起跑线、接力区等短线，没有近照', '只画分道线和内侧排水缝', '跑道近照'),
           ('足球场细线', -64, -140, '照片里另有横向小场地的细线', '只画大场地的线', '俯拍近照'),
           ('网球场顶棚', -64, -202, '两坡、脊高、榀数、围网门的位置为推定', '脊高 7.0 m，17 榀，门洞在北面东头', '顶棚近照或侧面照片'),
           ('西侧、东北高杆灯', -115, -190, '柱脚被树和平台挡住，位置误差约 5 m；另有没有第四座不清楚', '三座，高 20 m', '灯杆照片'),
           ('器械区', -100, -55, '只有一张照片，件数和间距看不全；地面按影像', '两副天梯、三片肋木、一副高低杠、一块说明牌', '器械区照片'),
           ('北三片球场灯', 2, -105, '南三片由照片反算，北三片没有看清柱脚', '照南侧推定', '北侧球场照片'),
           ('西北黄色棚子', -111, -97, '2025-11 照片里跑道西北有一座黄色棚子，不知道是不是临时的', '未建', '现场情况')]
    rows += [[f'G{n+1+i}', *map(str, r)] for i, r in enumerate(new)]
    PREV.mkdir(parents=True, exist_ok=True)
    with (PREV/'pending.csv').open('w', encoding='utf-8-sig', newline='') as f:
        csv.writer(f).writerows(rows)
    return len(rows)-1


def main():
    args = sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
    out = Path(args[0]).resolve() if args else OUT
    trial = len(args) > 1
    bpy.ops.wm.open_mainfile(filepath=str(Path(args[1]).resolve() if trial else BASE))
    log = {}
    ground(log)
    bpy.context.view_layer.update()
    objects(log)
    s = bpy.context.scene
    s.name = f'南京市中华中学 · 雨花校区 {VERSION}'
    s['全校版本'], s['操场版本'] = VERSION, VERSION
    s['范围'] = s['范围']+'操场（跑道、足球场、网球场、篮球场、器械区；小花园粗略，主席台未做）。'
    if not trial:
        dup = [m.name for m in bpy.data.materials if m.name[-4:-3] == '.' and m.name[-3:].isdigit()]
        assert not dup, dup
        log['待核'] = pending()
    print('LOG', json.dumps(log, ensure_ascii=False), flush=True)
    bpy.data.orphans_purge(do_local_ids=True, do_linked_ids=True, do_recursive=True)
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(out), compress=not trial)
    print('SAVED', out, flush=True)


if __name__ == '__main__':
    main()
