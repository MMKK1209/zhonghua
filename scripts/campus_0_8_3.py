"""全校 0.8.3：从 0.8.2 增量，按照片重做教学区的内部道路（用户 2026-12-27 批准，见 references/道路/计划_全校0.8.3_道路.md）。

blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P scripts/campus_0_8_3.py [-- 输出.blend]

地面：把道路和路边碰到的旧面整块取出来，加上新的边线重新剖分。范围外的面高度和归属不变，只是边上多了顶点；高差处按新标高重做立面。
路缘石、平石、收边石、植草砖、标线、井盖、台阶是另外的封闭体，放在地面上。平面、标高和依据在 road_plan_0_8_3.py。
"""
from math import atan2, ceil, hypot
from pathlib import Path
import csv, json, sys, time

import bpy
import numpy as np
from mathutils import Matrix, Vector
from mathutils.geometry import delaunay_2d_cdt

sys.path.insert(0, str(Path(__file__).resolve().parent))
import campus_0_8_2 as OLD
import laolao_parts_0_6_0 as L
import road_plan_0_8_3 as R
from laolao_parts_0_6_0 import Shape

I, M, MODEL, ROOT = OLD.I, OLD.M, OLD.MODEL, OLD.ROOT
BASE, OUT = MODEL/'Zhonghua_Yuhua_0_8_2.blend', MODEL/'Zhonghua_Yuhua_0_8_3.blend'
PREV = ROOT/'previews/Campus_0_8_3'
VERSION, REVIEW = '0.8.3', '全校 0.8.3 复核'
COL, PRE = '场地_校内道路', 'CC_道路_'
is_ground, ground_tree = OLD.is_ground, OLD.ground_tree
SOIL, PAVING, HOLES = '场地_西区_花坛土面', '场地_西区_花坛边铺地', '场地_西区_植草砖地面'
NEW = (*R.NEW_ROADS, SOIL, PAVING, HOLES)
BANK, RISER = '场地_西区_坡地', '场地_挡墙_西区_坡地'
ASPHALT, STONE, BAND, BRICK, YELLOW, IRON, COVER = 'CC_沥青_校内路面', 'CC_石材_路缘石灰', 'CC_石材_平石浅灰', 'CC_砖_植草砖灰绿', 'CC_涂料_路面标线黄', 'CC_金属_井盖铸铁', 'CC_混凝土_井盖板'
COLORS = {STONE: ('AEB3B5', .82), BAND: ('C9C9C4', .85), BRICK: ('8FA59A', .92), YELLOW: ('D9A63C', .75), IRON: ('4A4C4E', .6), COVER: ('B5B3AC', .9)}
AIR = 'references/微信图片_20261224174537_90_16.jpg（航拍，约 2022）'
EAST = 'references/微信图片_20261224174539_92_16.jpg（航拍，约 2022）'
NORTH = 'references/ref_17.jpg（航拍，约 2022）'
SAT = 'Esri 影像 2025-06-05'
FILM = 'references/560B56F7….png、EA6F72A3….png（2025-05 扫描）'
NEAR = '小红书璀璨雨花 2026-03-25（references/道路/dl01）'
SAID = '用户 2026-12-27'
SURE = {'场地_西区_西环路': (f'{AIR}；{NORTH}', '南段边线误差约 0.2 m，北段约 0.6 m', '北段两边被树挡住的地方'), '场地_西区_北环路': (f'{NORTH}；总平面', '转角由照片反算，误差约 0.6 m；中段沿用总平面', '路面近照'),
        '场地_西区_北门内路口': (f'{NORTH}；总平面', '北头转角由照片反算，误差约 0.6 m；宽度往南按同宽推定', '路面近照'), '场地_西区_教学楼与STREAM间路': (f'{AIR}；{SAID}（靠 STREAM 一侧有花坛）', '东边线南段误差约 0.3 m，y = 20 以北照直推定', '西边线推定：让开连桥柱，柱子到墙根做成齐平铺地'),
        '场地_西区_STREAM北路': ('0.6.0 的依据', '沿用 0.6.0，西头接上 3、4 号路', '路面近照'), '场地_西区_STREAM东路': (f'{SAT}；总平面', '由卫星影像量，误差约 1.5 m', '地面照片；北头怎么接 STREAM 东北角'),
        '场地_西区_食堂东路': (f'{EAST}；{SAT}', '边线误差约 0.3 至 0.6 m，往南逐渐变大', '训练馆前的铺地范围；2025 年影像里停着的白色帐篷没有做'), '场地_西区_南环路': (f'{SAT}；总平面', '沿用总平面，2025 年影像里有这条灰色路面', '两边是不是路缘石'),
        '场地_西区_西门': (f'{AIR}；{NORTH}；{SAT}', '北段误差约 0.2 m；y = -14 以南由另两张照片定，约 0.8 m', '西门现状照片'),
        '场地_西区_行政楼北路': (f'{AIR}；{SAT}；{FILM}', '西段误差约 0.2 m；中段由卫星影像量，约 1 m；东段 0.5 m', '中段南北两边的近照'), '场地_西区_行政楼西路': (AIR, '误差约 0.2 m，y = -28 以南照直推定', '南头怎么接跑道')}


def note(o, basis, sure, todo, what='新建'):
    o['全校版本'], o['依据'], o['可信度'], o['未核实'], o[REVIEW] = VERSION, basis, sure, todo, what


def materials():
    lin = lambda h: tuple((c/12.92 if c <= .04045 else ((c+.055)/1.055)**2.4) for c in (int(h[i:i+2], 16)/255 for i in (0, 2, 4)))
    for n, (h, r) in COLORS.items():
        assert n not in bpy.data.materials, n
        m = bpy.data.materials.new(n)
        m.use_nodes = True
        p = next(q for q in m.node_tree.nodes if q.type == 'BSDF_PRINCIPLED')
        p.inputs['Base Color'].default_value, p.inputs['Roughness'].default_value = (*lin(h), 1), r
        m.diffuse_color, m.roughness = (*lin(h), 1), r
        m['依据'], m['未核实'] = f'{AIR}；{NEAR}', '颜色由照片目测，没有引擎贴图'
    m = bpy.data.materials.new(ASPHALT)                       # 沥青：细颗粒加大块深浅，按物体坐标（米）
    m.use_nodes = True
    t = m.node_tree
    p = next(q for q in t.nodes if q.type == 'BSDF_PRINCIPLED')
    c = t.nodes.new('ShaderNodeTexCoord')
    a, b = t.nodes.new('ShaderNodeTexNoise'), t.nodes.new('ShaderNodeTexNoise')
    a.inputs['Scale'].default_value, a.inputs['Detail'].default_value = 90., 2.
    b.inputs['Scale'].default_value, b.inputs['Detail'].default_value = .45, 4.
    mix = t.nodes.new('ShaderNodeMath')
    mix.operation, mix.use_clamp = 'MULTIPLY_ADD', True
    mix.inputs[1].default_value = .55
    half = t.nodes.new('ShaderNodeMath')
    half.operation = 'MULTIPLY'
    half.inputs[1].default_value = .45
    ramp = t.nodes.new('ShaderNodeValToRGB')
    ramp.color_ramp.elements[0].position, ramp.color_ramp.elements[1].position = .32, .68
    ramp.color_ramp.elements[0].color, ramp.color_ramp.elements[1].color = (*lin('5B5D60'), 1), (*lin('7A7B7C'), 1)
    bump = t.nodes.new('ShaderNodeBump')
    bump.inputs['Strength'].default_value, bump.inputs['Distance'].default_value = .25, .003
    for x, y in ((c.outputs['Object'], a.inputs['Vector']), (c.outputs['Object'], b.inputs['Vector']), (b.outputs[0], half.inputs[0]), (a.outputs[0], mix.inputs[0]), (half.outputs[0], mix.inputs[2]),
                 (mix.outputs[0], ramp.inputs[0]), (ramp.outputs[0], p.inputs['Base Color']), (a.outputs[0], bump.inputs['Height']), (bump.outputs[0], p.inputs['Normal'])):
        t.links.new(x, y)
    p.inputs['Roughness'].default_value = .92
    m.diffuse_color, m.roughness = (*lin('6A6C6E'), 1), .92
    m['依据'], m['未核实'] = f'{AIR}；{FILM}；{NEAR}', '程序纹理，导入引擎前要烘焙；颜色由照片目测'


# ---------------------------------------------------------------- 取旧地面
class Old:
    """旧地面：每个面的平面形状、平面方程、归属、材质和 UV；立面单独记。"""

    def __init__(self):
        self.top, self.wall, self.obj, self.poly = [], [], {}, {}
        for o in bpy.data.objects:
            if not is_ground(o):
                continue
            T, me = I@o.matrix_world, o.data
            co = [T@v.co for v in me.vertices]
            uv = me.uv_layers[0].data if me.uv_layers else None
            self.obj[o.name] = dict(co=co, raw=[tuple(v.co) for v in me.vertices], inv=T.inverted(), uv=uv is not None)
            me.calc_loop_triangles()
            split = {}                                        # 多边形可能不平或内凹，朝上的一律拆成三角形；立面整块记
            for t in me.loop_triangles:
                split.setdefault(t.polygon_index, []).append((list(t.vertices), list(t.loops)))
            for p, ids, loops in ((p, i, l) for p in me.polygons for i, l in (split[p.index] if len(p.vertices) > 3 and p.normal.z > .3 else [(list(p.vertices), list(p.loop_indices))])):
                q = [co[i] for i in ids]
                n = sum(((a-q[0]).cross(b-q[0]) for a, b in zip(q[1:], q[2:])), Vector())
                f = dict(o=o.name, k=p.index, v=ids, mat=me.materials[p.material_index].name, uv=[tuple(uv[i].uv) for i in loops] if uv else None)
                if n.length and n.z/n.length > .3:
                    self.poly[o.name, p.index] = np.array([(co[i].x, co[i].y) for i in p.vertices])
                    f['xy'], f['pl'] = np.array([(c.x, c.y) for c in q]), (-n.x/n.z, -n.y/n.z, q[0].z+(n.x*q[0].x+n.y*q[0].y)/n.z)
                    self.top.append(f)
                elif n.length and abs(n.z/n.length) < .3:
                    x = np.array([(c.x, c.y) for c in q])
                    i, j = max(((i, j) for i in range(len(q)) for j in range(i)), key=lambda e: hypot(*(x[e[0]]-x[e[1]])))
                    f['a'], f['b'] = x[i], x[j]
                    self.wall.append(f)
        self.lo = np.array([f['xy'].min(0) for f in self.top])
        self.hi = np.array([f['xy'].max(0) for f in self.top])


height = lambda f, x, y: f['pl'][0]*x+f['pl'][1]*y+f['pl'][2]


def cross2(a, b):
    return a[..., 0]*b[..., 1]-a[..., 1]*b[..., 0]


def touches(tri, ring, tol=2e-3):
    """三角形（凸多边形）和多边形有没有重叠或贴着。"""
    P, Q = np.asarray(tri, float), np.asarray(ring, float)
    if (P.max(0) < Q.min(0)-tol).any() or (P.min(0) > Q.max(0)+tol).any():
        return False
    if R.inside(P[:, 0], P[:, 1], [tuple(q) for q in Q]).any():
        return True
    if R.inside(Q[:, 0], Q[:, 1], [tuple(q) for q in P]).any():
        return True
    a, b, c, d = P, np.roll(P, -1, 0), Q, np.roll(Q, -1, 0)
    r, s = (b-a)[:, None], (d-c)[None]
    w = c[None]-a[:, None]
    k = cross2(r, s)
    with np.errstate(all='ignore'):
        t, u = cross2(w, s)/k, cross2(w, r)/k
        if ((abs(k) > 1e-12) & (t > 0) & (t < 1) & (u > 0) & (u < 1)).any():
            return True

    def near(p, s0, s1):
        e = s1-s0
        t = np.clip(((p[:, None]-s0)*e).sum(2)/np.maximum((e*e).sum(1), 1e-12), 0, 1)
        return (np.hypot(*np.moveaxis(p[:, None]-s0-t[..., None]*e, 2, 0)) < tol).any()
    return near(P, c, d) or near(Q, a, b)


# ---------------------------------------------------------------- 新的分区
def strips():
    """路缘石、收边石占的条带和土面接坡的条带。[(折线, 往右的宽, 抬高, 接坡宽)]"""
    out = [(c['pts'], R.KERB['w'], R.SOIL if c['lift'] else 0., c['verge']) for c in R.CH.values() if c['kind'] == 'K']
    return out+[(p, R.EDGE_W, R.SOIL, 0.) for p in R.EDGE.values()]


def quads(line, a, b):
    p, q = R.offset(line, a) if a else [tuple(c) for c in line], R.offset(line, b)
    return [[p[i], p[i+1], q[i+1], q[i]] for i in range(len(p)-1)]


class Zones:
    def __init__(self):
        self.kerb = [(q, k) for k, (l, w, *_ ) in enumerate(strips()) for q in quads(l, 0, w)]
        self.verge = [q for l, w, _, v in strips() if v for q in quads(l, w, w+v)]
        self.parts = [('坡', r) for r in self.verge]+[('土', r) for r in R.BED.values()]+[('砖', R.PAVER)]+[('铺', r) for r in R.PAVE.values()]+[('缘', q) for q, _ in self.kerb]
        self.all = [r for _, r in self.parts]+list(R.RINGS.values())
        self.wide = [r for r in (*R.BED.values(), R.PAVER, *R.PAVE.values())]+[R.RINGS[n] for n in R.RINGS]      # 找碰到哪些旧面时，条带整条算一个多边形
        self.wide += [[tuple(c) for c in l]+R.offset(l, w+v)[::-1] for l, w, _, v in strips()]

    def kind(self, X, Y):
        """每个点属于哪种面，后写的盖住先写的。空串是范围外。"""
        out = np.full(np.shape(X), '', dtype='<U1')
        for k, r in self.parts:
            q = np.array(r)
            m = (X >= q[:, 0].min()) & (X <= q[:, 0].max()) & (Y >= q[:, 1].min()) & (Y <= q[:, 1].max())
            if m.any():
                i = np.nonzero(m)[0]
                out[i[R.inside(X[i], Y[i], r)]] = k
        road = np.zeros(np.shape(X), bool)
        for n, r in R.RINGS.items():
            if n not in R.HOLES:
                road |= R.inside(X, Y, r)
        for n in R.HOLES:
            road &= ~R.inside(X, Y, R.RINGS[n])
        out[road] = '路'
        return out


def rebuild(log):
    T0 = time.time()
    old, Z = Old(), Zones()
    take = set()
    rings = [np.array(r, float) for r in Z.all]
    for r in [np.array(r, float) for r in Z.wide]:
        a, b = r.min(0)-.01, r.max(0)+.01
        for k in np.nonzero((old.lo <= b).all(1) & (old.hi >= a).all(1))[0]:
            if k not in take and touches(old.top[k]['xy'], r):
                take.add(int(k))
    take |= {k for k, f in enumerate(old.top) if f['o'] in R.OLD_ROADS}      # 旧路面全部取出，剩下的边角归到坡地
    part = {(old.top[k]['o'], old.top[k]['k']) for k in take}      # 同一个多边形拆出来的三角形一起取
    take = [k for k, f in enumerate(old.top) if (f['o'], f['k']) in part]
    D = [old.top[k] for k in take]
    pts, seen, cons = [], {}, set()

    def vid(p):
        k = round(float(p[0]), 4), round(float(p[1]), 4)
        if k not in seen:
            seen[k] = len(pts)
            pts.append(Vector((float(p[0]), float(p[1]))))
        return seen[k]

    def line(a, b):
        i, j = vid(a), vid(b)
        if i != j:
            cons.add((min(i, j), max(i, j)))
    A0, A1 = np.concatenate(rings), np.concatenate([np.roll(r, -1, 0) for r in rings])
    done, segs = set(), []

    def clip(segs, within):
        """在新分区的边线处断开，只留范围里（或范围外）的部分。"""
        bits = []
        for a, b in segs:
            a, b = np.array(a, float), np.array(b, float)
            r, s, w = b-a, A1-A0, A0-a
            k = cross2(r, s)
            with np.errstate(all='ignore'):
                t, u = cross2(w, s)/k, cross2(w, r)/k
            t = np.unique(np.r_[0, t[(abs(k) > 1e-12) & (t > 1e-6) & (t < 1-1e-6) & (u > -1e-9) & (u < 1+1e-9)], 1].round(9))
            bits += [(a+r*t0, a+r*t1) for t0, t1 in zip(t, t[1:])]
        m = np.array([(a+b)/2 for a, b in bits])
        for k, (a, b) in zip(Z.kind(m[:, 0], m[:, 1]), bits):
            if (k in '路铺' and k != '') if within else k == '':
                line(a, b)
    for q in [f['xy'] for f in D]+[old.poly[k] for k in sorted(part)]:      # 旧边线：只留新分区以外的部分。多边形原来的边也加，边上可能有共线的点
        for a, b in zip(q, np.roll(q, -1, 0)):
            key = tuple(sorted((tuple(a.round(4)), tuple(b.round(4)))))
            if key not in done and hypot(*(b-a)) > 1e-5:
                done.add(key)
                segs.append((a, b))
    clip(segs, False)
    for r in rings:
        for a, b in zip(r, np.roll(r, -1, 0)):
            n = max(1, ceil(hypot(*(b-a))/4.))
            for i in range(n):
                line(a+(b-a)*i/n, a+(b-a)*(i+1)/n)
    guide = [((78.85 if y > -113 else 73.35, y), (92.2, y)) for y in (-163.8, -125, -94, -66)]      # 纵坡变坡和曲面过渡的地方加密，只加在范围里
    guide += [((-12.65, 66), (-4.55, 66)), ((-12.65, -1.5), (-4.55, -1.5)), ((-103.2, -2.7), (-96, -2.7)), ((-90, 108), (-83, 108)), ((-80, 111), (-80, 116.5))]
    guide += [((-97, y), (-86, y)) for y in np.arange(-3, 6.1, 1.)]+[((x, -3), (x, 6)) for x in (-97, -94, -91.5, -89, -86)]
    guide += [((x, -94), (x, -84.3)) for x in (90, 90.5, 91, 91.6)]+[((-93.05, R.STAIR['foot']), (-90.5, R.STAIR['foot']))]+[((x, 60), (x, 72.5)) for x in np.arange(78.5, 86, 1.)]+[((73, -178), (73, -168))]
    guide += [((-10.7, y), (0, y)) for y in (67, 68, 69, 70, 71, 72)]+[((x, 66), (x, 74.6)) for x in (-4.55, -3, -1.5)]
    clip(guide, True)
    g = np.concatenate([[(x, y) for x in np.arange(a[0]+1, b[0], 2.) for y in np.arange(a[1]+1, b[1], 2.)] or np.zeros((0, 2)) for a, b in ((np.array(r).min(0), np.array(r).max(0)) for r in R.BED.values())])
    g = g[Z.kind(g[:, 0], g[:, 1]) == '土']
    for p in g:
        vid(p)
    grid = {}                                                 # 旧面按 4 m 格子索引，找归属用
    for n, f in enumerate(D):
        a, b = (f['xy'].min(0)//4).astype(int), (f['xy'].max(0)//4).astype(int)
        for i in range(a[0], b[0]+1):
            for j in range(a[1], b[1]+1):
                grid.setdefault((i, j), []).append(n)

    def owner(x, y):
        best, d = None, -1e-4
        for n in grid.get((int(x//4), int(y//4)), ()):
            q = D[n]['xy']
            e = np.roll(q, -1, 0)-q
            s = (cross2(e, np.array((x, y))-q)/np.hypot(*e.T)).min()
            if s > d:
                best, d = n, s
        return best
    lifts = [(l, w, up, R.offset(l, w)) for l, w, up, _ in strips()]
    LB = [(np.min(np.r_[np.array(l), np.array(o)], 0)-.02, np.max(np.r_[np.array(l), np.array(o)], 0)+.02) for l, _, _, o in lifts]

    def lift(x, y):
        """路缘石条带里：靠路一边与路面齐，往后抬到土面高。返回 None 表示不在条带上。"""
        best = None
        for (l, w, up, o), (a, b) in zip(lifts, LB):
            if a[0] <= x <= b[0] and a[1] <= y <= b[1]:
                d0, d1 = R.dist((x, y), l), R.dist((x, y), o)
                if min(d0, d1) < .002 or d0+d1 < w*1.12:
                    best = max(best or 0., up*d0/(d0+d1))
        return best
    ground = lambda x, y: R.pave(x, y) if any(R.dist((x, y), p) < .3 for p in R.EDGE.values()) else R.road(x, y)
    memo = {}

    def once(tag, f, x, y):
        k = tag, round(x, 5), round(y, 5)
        if k not in memo:
            memo[k] = f(x, y)
        return memo[k]
    extra = []
    for turn in range(8):
        base = len(pts)
        for p in extra:
            vid(p)
        vo, _, fa, *_ = delaunay_2d_cdt(pts, sorted(cons), [], 0, 5e-5)
        P = np.array([tuple(p) for p in vo])
        T = np.array([t for t in fa])
        a, b, c = P[T[:, 0]], P[T[:, 1]], P[T[:, 2]]
        s = cross2(b-a, c-a)
        T[s < 0] = T[s < 0][:, ::-1]
        T = T[abs(s) > 1e-8]
        C = P[T].mean(1)
        own = np.array([-1 if (k := once('o', owner, *q)) is None else k for q in C])
        T, C, own = T[own >= 0], C[own >= 0], own[own >= 0]
        K = Z.kind(C[:, 0], C[:, 1])
        H, fix, was = {}, {}, {}                              # (三角形, 顶点) -> 高
        for t, (tri, k, n) in enumerate(zip(T, K, own)):
            for v in tri:
                x, y = P[v]
                if k == '':
                    H[t, v] = z = height(D[n], x, y)
                    fix.setdefault(v, []).append(z)
                elif k == '路':
                    H[t, v] = R.road(x, y)
                elif k == '砖':
                    H[t, v] = R.road(x, y)-.03
                    fix.setdefault(v, []).append(R.road(x, y))
                elif k == '铺':
                    H[t, v] = R.pave(x, y)
                elif k == '缘':
                    H[t, v] = once('g', ground, x, y)+(once('l', lift, x, y) or 0.)
                else:
                    was.setdefault(v, []).append(height(D[n], x, y))
        soil = [t for t in range(len(T)) if K[t] in '土坡' and K[t]]
        vs = sorted({v for t in soil for v in T[t]})
        ix = {v: i for i, v in enumerate(vs)}
        A, B = np.zeros((len(vs), len(vs))), np.zeros(len(vs))
        for i, j in {tuple(sorted((T[t][q], T[t][q-1]))) for t in soil for q in range(3)}:
            p, q = ix[i], ix[j]
            w = 1/max(.05, hypot(*(P[i]-P[j])))
            A[p, p] += w
            A[q, q] += w
            A[p, q] -= w
            A[q, p] -= w
        A[np.diag_indices(len(vs))] += 1e-9
        held = 0
        for v, i in ix.items():
            up, z = once('l', lift, *P[v]), None
            if up is not None:
                z = once('g', ground, *P[v])+up
            else:
                same = [h for h in fix.get(v, ()) if any(abs(h-g) < .02 for g in was[v])]
                z = max(same) if same else None
            if z is None and (abs(P[v][0]+93.05) < 1e-3 and 2.5 < P[v][1] < 5.48 or abs(P[v][0]+90.5) < 1e-3 and 1 < P[v][1] < R.STAIR['foot']-.2):      # 台阶前铺地两边的土面与它齐平
                z = R.pave(*P[v])
            if z is not None:
                A[i], B[i] = 0, z
                A[i, i] = 1
                held += 1
        S = np.linalg.solve(A, B)
        for t in soil:
            for v in T[t]:
                H[t, v] = S[ix[v]]
        E = {}
        for t, tri in enumerate(T):
            for i in range(3):
                p, q = tri[i], tri[(i+1) % 3]
                E.setdefault((min(p, q), max(p, q)), []).append((t, p, q))
        more = []
        for e in E.values():
            if len(e) == 2:
                (t, p, q), (r, _, _) = e
                d0, d1 = H[t, p]-H[r, p], H[t, q]-H[r, q]
                if d0*d1 < 0 and min(abs(d0), abs(d1)) > 2e-3:
                    m = P[p]+(P[q]-P[p])*d0/(d0-d1)
                    if min(hypot(*(m-P[p])), hypot(*(m-P[q]))) > 3e-3:      # 离端点太近就不加点了
                        more.append(tuple(m))
                        if turn > 2: print('  没收敛', P[p].tolist(), P[q].tolist(), [round(H[n, v], 4) for n in (t, r) for v in (p, q)], [K[t], K[r]], P[np.hypot(*(P-m).T) < .05].tolist())
        print('重剖', turn, '顶点', len(P), '三角形', len(T), '等高点', [tuple(round(float(c), 2) for c in q) for q in more[:3]], round(time.time()-T0, 1), flush=True)
        if not more:
            break
        extra += more
    assert not more
    write(old, D, set(take), P, T, K, own, C, H, E, log)
    log['地面'] = dict(取出=len(D), 三角形=len(T), 土面控制点=held)


def write(old, D, take, P, T, K, own, C, H, E, log):
    """把剖好的面分给各对象，补立面，换网格。"""
    out = {}                                                  # 对象 -> [(顶点, 材质, uv)]
    known = {}                                                # 旧顶点一律用原来的坐标，和没动的面严丝合缝
    for f in D:
        for i in f['v']:
            c = tuple(old.obj[f['o']]['co'][i])
            known.setdefault(tuple(int(x//.001) for x in c), []).append(c)

    level = {}

    def exact(c):
        a = [int(x//.001) for x in c]
        for i in (0, -1, 1):
            for j in (0, -1, 1):
                for k in (0, -1, 1):
                    for q in known.get((a[0]+i, a[1]+j, a[2]+k), ()):
                        if max(abs(x-y) for x, y in zip(q, c)) < 3e-4:
                            return q
        c = tuple(round(float(x), 3) for x in c)              # 新顶点取到毫米；同一处高差不到 2 mm 的并成一个，各对象写出来完全一样
        for z in level.setdefault(c[:2], []):
            if abs(z-c[2]) < .0021:
                return (*c[:2], z)
        level[c[:2]].append(c[2])
        return c
    used = {f['o'] for f in D}
    soil = '场地_种植土'

    def add(o, q, mat, uv=None):
        out.setdefault(o, []).append((q, mat, uv))
    name = []
    for t, (tri, k, n) in enumerate(zip(T, K, own)):
        q = [exact((P[v][0], P[v][1], H[t, v])) for v in tri]
        f, uv = D[n], None
        if k == '':
            o, mat = f['o'], f['mat']
            if o == '场地_西区_西门' and C[t][1] > -28.31 and C[t][0] > -92.71 or o == '场地_西区_STREAM北路':
                mat = ASPHALT
            elif o in R.OLD_ROADS:                            # 旧路面剩下的边角归到坡地
                o, mat = BANK, '场地_坡地'
            if f['uv'] and o == f['o']:
                x = np.c_[f['xy'], np.ones(len(f['xy']))]
                m = np.linalg.lstsq(x, np.array(f['uv']), rcond=None)[0]
                uv = [tuple(np.array((c[0], c[1], 1.))@m) for c in q]
        elif k == '路':
            o, mat = R.owner(*C[t]), ASPHALT
        elif k == '铺':
            o, mat, uv = PAVING, '场地_石板', [(c[0]/1.6, c[1]/1.6) for c in q]
        elif k == '砖':
            o, mat = HOLES, soil
        else:
            o, mat = SOIL, '场地_坡地' if k == '坡' else soil      # 接坡的窄条和外面的坡地同色
        name.append(o)
        add(o, q, mat, uv)
    # 立面：取出来的范围里旧立面全部不要，按新的高差重做，材质和归属照旧
    gone, seg, hold = {}, [], []
    size = {}
    for f in D:
        size[f['o']] = size.get(f['o'], 0)+1
    cell = {}
    for n, f in enumerate(D):
        a, b = (f['xy'].min(0)//4).astype(int), (f['xy'].max(0)//4).astype(int)
        for i in range(a[0], b[0]+1):
            for j in range(a[1], b[1]+1):
                cell.setdefault((i, j), []).append(n)

    def covered(p):
        for n in cell.get((int(p[0]//4), int(p[1]//4)), ()):
            q = D[n]['xy']
            e = np.roll(q, -1, 0)-q
            if (cross2(e, p-q)/np.hypot(*e.T)).min() > -1e-6:
                return True
        return False
    for f in old.wall:
        d = f['b']-f['a']
        n = hypot(*d)
        if n < 1e-6:
            continue
        s = np.array((-d[1], d[0]))/n*.004
        both = [covered(f['a']+d*t+s) and covered(f['a']+d*t-s) for t in (.03, .27, .5, .73, .97)]
        if any(both) and not all(both):                       # 只有一段在取出的范围里：整块留着，那一段不另做
            hold.append((f['a'], d/n, n))
        elif all(both):
            gone.setdefault(f['o'], set()).add(f['k'])
            seg.append((f['a'], d/n, n, f['o'], f['mat']))
    count = 0
    for e in E.values():
        if len(e) != 2:
            continue
        (t, a, b), (r, _, _) = e
        d0, d1 = H[t, a]-H[r, a], H[t, b]-H[r, b]
        if max(abs(d0), abs(d1)) < .002:
            continue
        if d0+d1 < 0:
            t, r, a, b = r, t, b, a
        p, q = P[a], P[b]
        ring = [(*p, H[r, a]), (*q, H[r, b]), (*q, H[t, b]), (*p, H[t, a])]
        ring = [c for i, c in enumerate(ring) if abs(c[2]-ring[i-1][2]) > 1e-5 or hypot(c[0]-ring[i-1][0], c[1]-ring[i-1][1]) > 1e-6]
        m = (p+q)/2
        if any(abs(cross2(u, m-s)) < .003 and 0 < (m-s)@u < n for s, u, n in hold):
            continue
        hit = [(o, mat) for s, u, n, o, mat in seg if abs(cross2(u, m-s)) < .003 and -.003 < (m-s)@u < n+.003]
        o, mat = hit[0] if hit else (RISER, '场地_立面')
        add(o, [exact(c) for c in ring], '场地_立面' if mat == '场地_道路' else mat)
        count += 1
    for n in NEW:
        me = bpy.data.meshes.new('ME_'+n)
        o = bpy.data.objects.new(n, me)
        o.matrix_world = bpy.data.objects[BANK].matrix_world
        bpy.data.objects[BANK].users_collection[0].objects.link(o)
        old.obj[n] = dict(co=[], raw=[], inv=(I@o.matrix_world).inverted(), uv=n == PAVING)
    changed = sorted(used | set(out) | set(gone))
    data = {}
    for n in changed:
        o, info = bpy.data.objects[n], old.obj[n]
        me = o.data
        mats = [m.name for m in me.materials]
        uvname = me.uv_layers[0].name if me.uv_layers else 'V64_Surface'
        drop = {f['k'] for f in D if f['o'] == n} | gone.get(n, set()) if n not in R.OLD_ROADS else set(range(len(me.polygons)))
        key, V, W, F, mi, uvs = {}, [], [], [], [], []

        def vert(c, raw=None):
            k = tuple(round(float(x), 4)+0. for x in c)
            if k not in key:
                key[k] = len(V)
                V.append(raw or tuple(info['inv']@Vector(c)))
                W.append(tuple(float(x) for x in c))
            return key[k]

        def face(ids, mat, uv):
            keep = [i for i in range(len(ids)) if ids[i] != ids[i-1]]
            if len({ids[i] for i in keep}) < 3:
                return
            if mat not in mats:
                mats.append(mat)
            F.append([ids[i] for i in keep])
            mi.append(mats.index(mat))
            uvs.append([uv[i] for i in keep] if uv else [(0., 0.)]*len(keep))
        same = {tuple(round(float(x), 4)+0. for x in c): r for c, r in zip(info['co'], info['raw'])}
        for p in me.polygons:
            if p.index not in drop:
                ids = [vert(info['co'][i], info['raw'][i]) for i in p.vertices]
                face(ids, me.materials[p.material_index].name, [tuple(me.uv_layers[0].data[i].uv) for i in p.loop_indices] if info['uv'] else None)
        for q, mat, uv in out.get(n, ()):
            face([vert(c, same.get(tuple(round(float(x), 4)+0. for x in c))) for c in q], mat, uv)
        assert F, n
        data[n] = dict(V=V, W=W, F=F, mi=mi, uvs=uvs, mats=mats, uvname=uvname)
    log['补点'] = heal(old, data)
    for n in changed:
        o, info = bpy.data.objects[n], old.obj[n]
        me = o.data
        V, F, mi, uvs, mats, uvname = (data[n][k] for k in ('V', 'F', 'mi', 'uvs', 'mats', 'uvname'))
        ks = [m for i, m in enumerate(mats) if i in set(mi)]
        nm = bpy.data.meshes.new(me.name.split('_0_')[0]+'_0_8_3')
        nm.from_pydata(V, [], F)
        for m in ks:
            nm.materials.append(bpy.data.materials[m])
        nm.polygons.foreach_set('material_index', [ks.index(mats[i]) for i in mi])
        if info['uv']:
            nm.uv_layers.new(name=uvname).data.foreach_set('uv', [c for u in uvs for p in u for c in p])
        nm.update()
        o.data = nm
        bpy.data.meshes.remove(me)
        z = [(I@o.matrix_world@v.co).z+25.6 for v in nm.vertices]
        if n in SURE:
            note(o, *SURE[n], '按照片重做' if n in R.OLD_ROADS else '新建')
        elif n in NEW:
            note(o, *{SOIL: (f'{AIR}；{EAST}；{SAT}；{SAID}', '花坛轮廓由照片量；土面标高为推定，比路缘石顶低 2 cm，往外接原有地面', '植物按约定没有做'), PAVING: (f'{AIR}；{SAT}；{FILM}', '行政楼北面两条小路由卫星影像量，误差约 1 m', '石材分缝；教学楼东墙根一条和训练馆前的铺地范围为推定'),
                      HOLES: (f'{AIR}；{SAID}（镂空植草砖）', '范围误差约 0.2 m，y = -25 以南照直推定', '孔里的草没有做')}[n])
        else:
            note(o, o.get('依据') or '沿用', o.get('可信度') or '沿用', o.get('未核实') or '无', '道路范围内的部分让给新的路面和花坛，其余的面高度不变')
        if '挡墙' not in n:
            o['绝对标高'] = f'{min(z):.3f} 至 {max(z):.3f}'
    log['改动地面'], log['立面'] = changed, count


def heal(old, data):
    """把只有一个面用到的边找出来，边中间如果有别的顶点就补进那个面，免得留下看不见的细缝。"""
    total = 0
    for _ in range(8):
        E, k3 = {}, lambda c: tuple(round(x, 3)+0. for x in c)
        for n, d in data.items():
            for i, f in enumerate(d['F']):
                for j, a in enumerate(f):
                    p, q = k3(d['W'][a]), k3(d['W'][f[(j+1) % len(f)]])
                    if p != q:
                        E.setdefault((min(p, q), max(p, q)), []).append((n, i, j))
        for n, info in old.obj.items():
            if n not in data:
                for p in bpy.data.objects[n].data.polygons:
                    c = [k3(info['co'][i]) for i in p.vertices]
                    for a, b in zip(c, c[1:]+c[:1]):
                        E.setdefault((min(a, b), max(a, b)), []).append((None, 0, 0))
        one = {e: w[0] for e, w in E.items() if len(w) == 1}
        flat = set()                                          # 旧网格里没有面积的三角形，边对不上的去掉
        for n, i, _ in one.values():
            if n:
                q = [Vector(data[n]['W'][k]) for k in data[n]['F'][i]]
                if sum(((a-q[0]).cross(b-q[0]) for a, b in zip(q[1:], q[2:])), Vector()).length < 2e-4*max((a-b).length for a in q for b in q):
                    flat.add((n, i))
        for n, i in sorted(flat, reverse=True):
            for k in ('F', 'mi', 'uvs'):
                del data[n][k][i]
        if flat:
            continue
        cell = {}
        for e in one:
            for c in e:
                cell.setdefault((int(c[0]//2), int(c[1]//2)), set()).add(c)
        todo = {}
        for (p, q), (n, i, j) in one.items():
            a, b = np.array(p), np.array(q)
            L = float(np.linalg.norm(b-a))
            if n is None or hypot(b[0]-a[0], b[1]-a[1]) < .002:
                continue
            f, d = data[n]['F'][i], data[n]
            if k3(d['W'][f[j]]) != p:
                a, b = b, a
            lo, hi = np.minimum(a, b)//2, np.maximum(a, b)//2
            hit = []
            for x in range(int(lo[0]), int(hi[0])+1):
                for y in range(int(lo[1]), int(hi[1])+1):
                    for c in cell.get((x, y), ()):
                        t = float((np.array(c)-a)@(b-a))/L**2
                        if .001/L < t < 1-.001/L and np.linalg.norm(np.array(c)-a-(b-a)*t) < .0016:
                            hit.append((t, c))
            if hit:
                todo.setdefault((n, i), {})[j] = sorted(hit)
        if not todo:
            break
        for (n, i), at in todo.items():
            d, inv = data[n], old.obj[n]['inv']
            f, u, F2, U2 = d['F'][i], d['uvs'][i], [], []
            for j, a in enumerate(f):
                F2.append(a)
                U2.append(u[j])
                v = u[(j+1) % len(f)]
                for t, c in at.get(j, ()):
                    F2.append(len(d['W']))
                    d['W'].append(c)
                    d['V'].append(tuple(inv@Vector(c)))
                    U2.append(tuple(x+(y-x)*t for x, y in zip(u[j], v)))
                    total += 1
            d['F'][i], d['uvs'][i] = F2, U2
    return total


# ---------------------------------------------------------------- 路缘石、平石
def stations(line, unit, gaps=(), ends=(None, None)):
    """沿折线分块。每块给出沿线各站的 (点, 右法线)，gaps 是要断开的沿线区间。"""
    P = np.array(line, float)
    N = R.normals(P)
    for i, u, v in ((0, ends[0], P[1]-P[0]), (-1, ends[1], P[-1]-P[-2])):
        if u is not None:                                     # 和接着的那一段斜接
            m = u+v/hypot(*v)
            m /= hypot(*m)
            N[i] = np.array((m[1], -m[0]))/(m@u)
    s = np.r_[0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))]

    def at(t):
        i = min(max(int(np.searchsorted(s, t, 'right'))-1, 0), len(P)-2)
        k = (t-s[i])/(s[i+1]-s[i])
        return P[i]*(1-k)+P[i+1]*k, N[i]*(1-k)+N[i+1]*k
    n = max(1, round(s[-1]/unit))
    cut = np.linspace(0, s[-1], n+1)
    j = R.KERB['joint']/2
    for a, b in zip(cut, cut[1:]):
        runs = [(a+(j if a > 0 else 0), b-(j if b < s[-1] else 0))]
        for g0, g1 in gaps:
            runs = [r for x, y in runs for r in ((x, min(y, g0)), (max(x, g1), y)) if r[1]-r[0] > .05]
        for x, y in runs:
            cuts, more = [x, *[t for t in s if x+.02 < t < y-.02], y], []
            for a0, b0 in zip(cuts, cuts[1:]):                # 路面变坡的地方加密，免得石块中间沉到路面下
                z0, z1 = R.road(*at(a0)[0]), R.road(*at(b0)[0])
                q = np.linspace(a0, b0, max(2, ceil((b0-a0)/.08))+1)[1:-1]
                if max(abs(R.road(*at(t)[0])-z0-(z1-z0)*(t-a0)/(b0-a0)) for t in q) > .0008:
                    more += [float(t) for t in q]
            yield [at(t) for t in sorted(cuts+more)]


def bar(S, mat, sec, st, z):
    """沿各站拉一段封闭体。sec：[(往右, 往上)]。"""
    S.rings(mat, [[(*(p+n*o), z(*p)+h) for o, h in sec] for p, n in st])


def kerbs(col, log):
    K, f = R.KERB, R.FLAT
    land = ground_tree()

    def lie(w):
        """平石贴着做好的沥青网格放：变坡处网格和设计标高差几毫米，取高的。"""
        return lambda x, y: max(R.road(x, y), *(h for h in (land(x+a, y+b) for a, b in ((0, 0), (w/2, 0), (-w/2, 0), (0, w/2), (0, -w/2))) if abs(h-R.road(x, y)) < .012), -99)
    face = lambda w: [(0, -K['deep']), (w, -K['deep']), (w, K['h']), (K['bevel'], K['h']), (0, K['h']-K['bevel'])]
    n = 0
    groups = {'西门内环路': ('1西', '9南', '18东', '19西', '19东1', '19东2', '1东南', '台阶口', '1东', '1东北'), '教学楼北和东': ('2北', '2南', '2南东', '3东', '3西', '4西', '4东', '5北', '5南'), '行政楼北': ('17南1', '17南2', '17南3', '17南4', '17南5', '17南6', '17北'),
              '食堂东': [c for c in R.CH if c[0] in '78'], 'STREAM东': [c for c in R.CH if c[0] == '6']}
    assert sorted(c for g in groups.values() for c in g if R.CH[c]['kind'] != 'O') == sorted(c for c in R.CH if R.CH[c]['kind'] != 'O')
    for g, names in groups.items():
        S = Shape()
        for c in names:
            q = R.CH[c]
            if q['kind'] == 'O':
                continue
            gaps = []
            P = np.array(q['pts'])
            s = np.r_[0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))]
            for k, x, y, w in R.GATE_GAPS:
                if k == c:
                    d = np.diff(P, axis=0)
                    t = np.clip(((np.array((x, y))-P[:-1])*d).sum(1)/(d*d).sum(1), 0, 1)
                    i = int(np.hypot(*(np.array((x, y))-P[:-1]-t[:, None]*d).T).argmin())
                    at = float(s[i]+t[i]*(s[i+1]-s[i]))
                    gaps.append((at-w, at+w))
            if q['kind'] == 'K':
                bend = max(abs(np.diff(np.unwrap(np.arctan2(*np.diff(P, axis=0).T[::-1])))), default=0) if len(P) > 2 else 0
                for st in stations(q['pts'], .5 if bend > .04 else K['unit'], gaps, R.ends(c)):
                    bar(S, STONE, face(K['w']), st, R.road)
                    n += 1
            w = q['flat']
            for st in stations(q['pts'], K['unit'], gaps, R.ends(c)):
                bar(S, BAND, [(-w, -f['deep']), (-.004, -f['deep']), (-.004, f['up']), (-w, f['up'])], st, lie(w))
                n += 1
        p = R.CH[names[0]]['pts'][0]
        put(col, '路缘石和平石_'+g, S, (*p, R.road(*p)), f'{NEAR}；{AIR}；{EAST}；{FILM}', '样子近照清楚；位置见各条路', '宽 0.15、高出 0.12、每块 1 m、平石宽 0.25 都是按近照估的；弯道里的块长推定')
    S = Shape()
    for name, line in R.EDGE.items():
        for st in stations(line, K['unit']):
            bar(S, STONE, face(R.EDGE_W), st, R.pave)
            n += 1
    put(col, '花坛收边石', S, (-67.2, -15.6, 0.), f'{SAT}；{FILM}', '花坛轮廓由卫星影像量，误差约 1 m', '收边做法照路缘石推定')
    log['石块'] = n


def put(col, name, S, at, basis, sure, todo):
    at = tuple(float(c) for c in at)
    o = bpy.data.objects.new(PRE+name, S.mesh('ME_'+PRE+name, at))
    o.matrix_world = M@Matrix.Translation(at)
    col.objects.link(o)
    note(o, basis, sure, todo)
    return o


# ---------------------------------------------------------------- 植草砖、台阶、标线、井盖
def pavers(col, log):
    x0, x1 = R.PAVER[0][0], R.PAVER[1][0]
    y0, y1 = R.PAVER[0][1], R.PAVER[2][1]
    nx, ny = 5, 6                                             # 一片 5 × 6 块，每块约 0.54 × 0.20，两块之间留 8 mm
    w, tiles = (x1-x0)/nx, round((y1-y0)/1.2)
    h = (y1-y0)/tiles/ny
    S, t = Shape(), .032
    for i in range(nx):
        for j in range(ny):
            a, b, c, d = i*w+.004, (i+1)*w-.004, j*h+.004, (j+1)*h-.004
            for q in ((a, b, c, c+t), (a, b, d-t, d)):
                OLD.block(S, BRICK, q[:2], q[2:], (-.08, .004))
            for m in (a+t/2, (a*2+b)/3, (a+b*2)/3, b-t/2):
                OLD.block(S, BRICK, (m-t/2, m+t/2), (c+t-.004, d-t+.004), (-.079, .003))
    me = S.mesh('ME_'+PRE+'植草砖_一片', (0, 0, 0))
    for k in range(tiles):
        o = bpy.data.objects.new(f'{PRE}植草砖_{k:02d}', me)
        o.matrix_world = M@Matrix.Translation((x0, y0+k*(y1-y0)/tiles, 0.))
        col.objects.link(o)
        note(o, f'{AIR}；{SAID}（常见的镂空砖）', '范围由照片量，误差约 0.2 m', '砖型和尺寸按常见植草砖推定；颜色由照片目测')
    log['植草砖'] = tiles


def steps(col):
    q, S = R.STAIR, Shape()
    (x0, x1), (c0, c1) = q['x'], q['cheek']
    stone = 'ST_石材_南立面_浅灰花岗岩'
    x0 = -92.90                                               # 西边贴着山墙
    for i in range(q['n']):
        y = q['foot']+i*q['tread']
        b = y+q['tread'] if i < q['n']-1 else q['back']
        OLD.block(S, stone, (x0, x1-(i+1)*.0005), (y, b+(.004 if i < q['n']-1 else 0)), (-.05-i*.002, q['z0']+q['rise']*(i+1)))
    top = lambda x, y: q['z0']+.12+max(0., min(1., (y-q['foot']+.1)/(q['back']-q['foot']-.1)))*(1.18-q['z0']-.12)
    S.slab(stone, [(c0-.004, q['foot']-.25), (c1, q['foot']-.25), (c1, q['back']-.02), (c0-.004, q['back']-.02)], -.06, top)
    put(col, '教学楼西南台阶', S, (x0, q['foot'], q['z0']), AIR, '位置由照片反算，误差约 0.2 m；照片看得到四条踏步线', '级高 0.17 由走廊 26.75 和路面标高推出；台阶前的铺地往路边放坡约 15%，为推定')


def paint(col, log):
    z, B = R.road, R.BOX
    (w, h), t = B['size'], B['line']
    S = Shape()
    for a, b, c, d in ((-w/2, w/2, h/2-t, h/2), (-w/2, w/2, -h/2, -h/2+t)):
        OLD.block(S, YELLOW, (a, b), (c, d), (.0005, .004))
    for a, b in ((-w/2, -w/2+t), (w/2-t, w/2)):
        OLD.block(S, YELLOW, (a, b), (-h/2+t-.002, h/2-t+.002), (.0006, .0039))
    for body, y in zip(B['text'], (B['gap']/2, -B['gap']/2)):
        for i, ch in enumerate(body):
            L.text(S, YELLOW, ch, 'msyhbd.ttc', B['glyph'], lambda a, b, c, i=i, y=y: ((i-1.5)*B['glyph']*.98+a, y+b, .0006+c), .0034, 2)
    me = S.mesh('ME_'+PRE+'黄框', (0, 0, 0))
    for name, x, y, up, _ in R.BOXES:
        e = .5
        gx, gy = (z(x+e, y)-z(x-e, y))/2/e, (z(x, y+e)-z(x, y-e))/2/e
        v = Vector((up[0], up[1], gx*up[0]+gy*up[1])).normalized()
        u = Vector((up[1], -up[0], gx*up[1]-gy*up[0]))
        u = (u-v*u.dot(v)).normalized()
        n = u.cross(v)
        T = Matrix(((u.x, v.x, n.x, x), (u.y, v.y, n.y, y), (u.z, v.z, n.z, z(x, y)), (0, 0, 0, 1)))
        o = bpy.data.objects.new(PRE+'黄框_'+name, me)
        o.matrix_world = M@T
        col.objects.link(o)
        src = FILM if name == '17路东' else EAST if name[0] == '7' else NORTH if name in ('1路北', '1路转角') else AIR
        note(o, src, '位置由照片量，误差约 0.3 m' if src != NORTH else '位置由照片量，误差约 0.8 m', '字由胶片照片认出“车道”“占用”四个字和朝向，“消防”“禁止”按常见写法补；字体推定' if name == '17路东' else '字看不清，照 17 路东那个框推定；字头朝向按行车方向推定')
    G, S, t = R.GRID, Shape(), R.GRID['line']/2
    for i, (a, b) in enumerate(R.grid_lines()):
        a, b = np.array(a), np.array(b)
        u = (b-a)/hypot(*(b-a))
        n = np.array((-u[1], u[0]))
        e = t if i < 8 else 0
        ring = [tuple(a-u*e-n*t), tuple(b+u*e-n*t), tuple(b+u*e+n*t), tuple(a-u*e+n*t)]
        S.slab(YELLOW, ring, lambda x, y: out(x, y)-.004, lambda x, y, i=i: out(x, y)+.003+.0002*(i % 8))
    put(col, '食堂东门外网格线', S, (G['x'][0], G['y'][0], out(G['x'][0], G['y'][0])), EAST, '图案照片清楚，位置误差约 0.4 m', '中间框里有字，看不清，没有写')
    log['黄框'] = len(R.BOXES)


out = lambda x, y: float(R.lerp(y, (-166, 2.64), (-128, 2.91), (-35, 3.50)))      # 育德路路面


def covers(col):
    S = Shape()
    for kind, x, y, d in R.COVERS:
        z = R.road(x, y)
        g = lambda e: (lambda a, b: R.road(a, b)+e)
        if kind == '圆':
            ring = lambda r: [(x+r*np.cos(a), y+r*np.sin(a)) for a in np.linspace(0, 2*np.pi, 33)[:-1]]
            S.slab(COVER, ring(d+.07), g(-.05), g(.0025))
            S.slab(IRON, ring(d), g(-.04), g(.0055))
        else:
            sq = lambda r: [(x-r, y-r), (x+r, y-r), (x+r, y+r), (x-r, y+r)]
            S.slab(COVER, sq(d/2), g(-.05), g(.004))
    bars = lambda o, u, l, w, z, n: [S.box(IRON, o, u, (-l/2, l/2), (s*w/2-(.02 if s > 0 else 0), s*w/2+(.02 if s < 0 else 0)), (z-.03, z+.006)) for s in (-1, 1)]+[S.box(IRON, o, u, (-l/2+(l-.02)*i/n, -l/2+(l-.02)*i/n+.02), (-w/2+.018, w/2-.018), (z-.029, z+.005)) for i in range(n+1)]
    for _, o, u, l, w in R.GRATES:
        z = R.road(*o)
        S.box(R_DARK, o, u, (-l/2+.005, l/2-.005), (-w/2+.005, w/2-.005), (z-.035, z+.0015))
        bars(o, u, l, w, z, 12)
    c = R.CHANNEL
    y0, y1 = c['y']
    o, l = (c['x'], (y0+y1)/2), y1-y0
    S.box(R_DARK, o, (0, 1), (-l/2+.005, l/2-.005), (-c['w']/2+.005, c['w']/2-.005), (-.035, .0015))
    bars(o, (0, 1), l, c['w'], 0., 60)
    put(col, '井盖和雨水篦子', S, (-79.5, -5.7, 0.), f'{AIR}；{EAST}；{FILM}', '只做照片里看得到的几处，误差约 0.5 m', '盖板样式、篦子条数推定；其余井盖没有照片，没有做')


R_DARK = 'CC_涂料_洞口黑'


def pending():
    with (ROOT/'previews/Campus_0_8_2/pending.csv').open(encoding='utf-8-sig', newline='') as f:
        rows = list(csv.reader(f))
    by = {r[0]: r for r in rows}
    n = max(int(r[0][1:]) for r in rows[1:])
    assert by['G27'][1].startswith('教学楼南面西端台阶') and by['G83'][1].startswith('食堂东院内的花坛')
    rows.remove(by['G27'])                                    # 已做
    rows.remove(by['G83'])
    by['G26'][5] += '；0.8.3 起靠 STREAM 一侧做了花坛（只有土面）'
    add = [['路缘石和平石的尺寸', '-45', '-5', '近照只有正面，没有比例物', '宽 0.15、高出路面 0.12、每块 1 m，平石宽 0.25', '拿尺子量一处'],
           ['4 号路的西边', '-11', '30', '只知道靠 STREAM 一侧有花坛（用户说明）；连桥柱立在 x = -10.3', '车道让到柱子东边，宽约 5.2 m，柱子到墙根做成齐平铺地', '站在路中间拍一张'],
           ['STREAM 东面的路', '88', '35', '只有卫星影像，拍得很斜', '宽约 3.7 m，北头弯到 STREAM 东北角；误差约 1.5 m', '地面照片'],
           ['2、3、5、8 号路的路边', '-45', '110', '2、3 只看得到转角，5、8 没有近照', '照 1 号路的路缘石做', '每条路中间拍一张'],
           ['黄框里的字', '-27', '-7.5', '胶片照片只露出每行后两个字：车道、占用', '写成“消防车道 禁止占用”，八处都一样；“禁止”也可能是“严禁”', '站在框边拍一张'],
           ['食堂东门外网格线里的字', '94', '-89.6', '看得到有两列字，认不出', '没有写', '站在门口往外拍'],
           ['行政楼北面的花坛和小路', '-57', '-12', '总平面画的是 11 个车位，2025-06 影像里是花坛和两条小路', '按影像做，误差约 1 m；北面门的位置没有对上过', '行政楼北面近照'],
           ['教学楼西南角台阶的级数', '-91.9', '4.8', '航拍看得到四条踏步线；按图上标高差要 1.05 m', '四个踏面，级高 0.17，台阶前的铺地往路边放坡', '正面拍一张'],
           ['4 号和 17 号路交接处', '-12', '-6', '外侧弯道由照片量，内侧的教学楼东南入口坡沿用总平面和一层平面', '净宽约 2.9 m，消防车拐弯偏紧；入口坡没有动', '从平台下往 4 号路拍一张'],
           ['8 号路西头的高杆灯', '-7', '-206.2', '东南高杆灯（0.4.x 由航拍反算）的底座落在原来的路面里', '路缘石从灯的南边绕过去，净宽约 3.1 m；灯没有动', '球场东南角往路上拍'],
           ['19 号路的南头', '-79', '-41', '照片只到 y = -28，再往南没有拍到', '照直做到跑道北面的铺地', '站在行政楼西南角往北拍'],
           ['植草砖的砖型', '-82.5', '-25', '用户说是常见的镂空砖；航拍只看得到颜色', '约 0.54 × 0.20 m，每块三个孔', '俯拍一块']]
    rows += [[f'G{n+1+i}', *r] for i, r in enumerate(add)]
    PREV.mkdir(parents=True, exist_ok=True)
    with (PREV/'pending.csv').open('w', encoding='utf-8-sig', newline='') as f:
        csv.writer(f).writerows(rows)
    return len(rows)-1


def main():
    args = sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
    path = Path(args[0]).resolve() if args else OUT
    bpy.ops.wm.open_mainfile(filepath=str(BASE))
    log, t0 = {}, time.time()
    materials()
    rebuild(log)
    print('地面用时', round(time.time()-t0, 1), flush=True)
    parent = next(q for q in bpy.data.collections if OLD.COL in q.children)
    col = bpy.data.collections.new(COL)
    parent.children.link(col)
    kerbs(col, log)
    pavers(col, log)
    steps(col)
    paint(col, log)
    covers(col)
    if '写字' in bpy.data.scenes:
        bpy.data.scenes.remove(bpy.data.scenes['写字'])
    dup = [m.name for m in bpy.data.materials if m.name[-4:-3] == '.' and m.name[-3:].isdigit()]
    assert not dup, dup
    s = bpy.context.scene
    s.name = f'南京市中华中学 · 雨花校区 {VERSION}'
    s['全校版本'] = VERSION
    log['待核'], log['秒'] = pending(), round(time.time()-t0, 1)
    print('LOG', json.dumps(log, ensure_ascii=False), flush=True)
    bpy.data.orphans_purge(do_local_ids=True, do_linked_ids=True, do_recursive=True)
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(path), compress=not args)
    print('SAVED', path, flush=True)


if __name__ == '__main__':
    main()
