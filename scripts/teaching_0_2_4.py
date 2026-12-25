"""教学楼单体 0.2.4：从 0.2.3 增量，南北两个院子的铺装、水池、小路、平台和小品。

blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P scripts/teaching_0_2_4.py [-- 输出.blend]

用户 2026-12-25 同意的计划（布局图 references/教学楼/标注_院子_图17）：
1 条石铺装加深灰路缘；种植区只做平整土面，不种植物。
2 两个院子的水池和水渠各自连通，有池底、池壁、池边和静止水面。
3 小路跨水处搭石板；三个平台临水一侧做深色石材侧面和木色栏杆。
4 石面坐凳、灯柱、矮草坪灯、长椅、景石、踏步石、北院指示牌。
红鼓凳、垃圾桶、遮阳伞、黑天鹅、喷泉水柱和北院的绿色围栏不做。数据和来历在 teaching_yard_0_2_4.py。原有对象一个不改。
"""
from collections import defaultdict
import json
from math import cos, pi, radians, sin
from pathlib import Path
import sys

import bmesh
import bpy
from mathutils import Matrix, Vector, noise
from mathutils.geometry import delaunay_2d_cdt

sys.path.insert(0, str(Path(__file__).resolve().parent))
import teaching_0_2_3 as Z
import teaching_yard_0_2_4 as G
from stream_v6_9_2 import Build

W, N, B = Z.W, Z.N, Z.B
ROOT = Path(__file__).resolve().parents[1]
BASE, OUT = Z.OUT, ROOT/'models/blender/Teaching_0_2_4.blend'
PREV = ROOT/'previews/Teaching_0_2_4'
VERSION, REVIEW = '0.2.4', '教学楼 0.2.4 复核'
TAG = '教学楼 '+VERSION
N.REVIEW, W.REVIEW, Z.REVIEW, B.TAG, W.TAG, Z.TAG = REVIEW, REVIEW, REVIEW, TAG, TAG, TAG

SAT = 'Esri World Imagery 卫星影像 2025-06-05 references/教学楼/jx37'
SWAN, SNOWN = '抖音“华雨视界”2024-12-16 references/教学楼/jx30–jx34', '抖音“华雨视界”2026-12-16 references/教学楼/jx35、jx36'
SNOW = '抖音雪景视频 references/export_1798181436318.MP4'
SAID = '用户 2026-12-25 确认水面范围和连通关系，同意布局'
PAVING, KERB, LANE, RIM = 'JX_石材_院子条石', 'JX_石材_院子路缘深灰', 'JX_石材_院子小路浅色', 'JX_石材_池边浅灰'
WALL, BOTTOM, WATER, SOIL = 'JX_瓷砖_池壁黑', 'JX_瓷砖_池底浅色', 'JX_水_院子池水', 'JX_专项_院子种植土'
WOOD, ROCK, LAMP, SHADE = 'JX_木饰面_水边栏杆棕', 'JX_石材_景石青灰', 'JX_金属_灯柱深灰蓝', 'JX_亚克力_灯罩白'
SEAT, PLANK, FRAME, SIGN = 'JX_石材_坐凳灰', 'JX_木饰面_长椅红棕', 'JX_金属_长椅米白', 'JX_金属_指示牌白'
YARDS = ('南院', '北院')
SHORE = {'南院': '水渠两侧池边由照片逐段量得，外沿到外沿 1.2 至 1.5 m，误差约 0.2 m；其余轮廓按卫星影像，误差约 1 m',
         '北院': '轮廓按卫星影像，误差约 1 至 2 m；水渠宽没有照片，照南院取 1.3 m'}
GUESS = '水面比池边低 0.15 m、水深 0.40 m 是用户同意的推定'


# ---------------------------------------------------------------- 材质
def materials():
    note = {PAVING: (f'{SWAN}；jx02；有方照片 20230106205821youfang64', '颜色目测；条石 0.25 × 0.75 m 由三张照片量得'), KERB: ('jx02、jx30', '颜色目测，没有分块'), LANE: ('jx30', '颜色目测，没有分缝'),
            RIM: ('jx30、jx33、jx34', '颜色目测'), WALL: ('jx32、jx33', '砖格 0.60 × 0.30 m 为推定'), BOTTOM: ('jx30 所在视频开头能看到池底分格', '颜色和砖格 0.30 m 为推定'), WATER: ('jx32–jx34', '颜色和透明度目测，静止水面'),
            SOIL: ('用户 2026-12-25 定：植被先不建，只做土面', '实景是草地、灌木和树，没有做'), WOOD: ('jx21、jx32、jx33', '颜色目测'), ROCK: ('jx33', '颜色目测'), LAMP: ('jx30、雪景视频', '颜色目测'), SHADE: ('jx30、雪景视频', '没有做发光'),
            SEAT: ('jx36、雪景视频', '颜色目测'), PLANK: ('jx33、jx24', '颜色目测'), FRAME: ('jx33', '颜色目测'), SIGN: ('jx36', '牌面文字没有做')}

    def new(name, colour, rough, metal=0.):
        m = bpy.data.materials.new(name)
        assert m.name == name, m.name
        m.use_nodes = True
        p = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
        p.inputs['Base Color'].default_value, p.inputs['Roughness'].default_value, p.inputs['Metallic'].default_value = (*colour, 1), rough, metal
        m.diffuse_color, m.roughness, m.metallic = (*colour, 1), rough, metal
        m['依据'], m['未核实'] = note[name][0], note[name][1]+'；没有引擎贴图'
        return m, p

    def uv(m):
        nt = m.node_tree
        a, s = nt.nodes.new('ShaderNodeUVMap'), nt.nodes.new('ShaderNodeMapping')
        a.uv_map = B.V.UV
        s.inputs['Scale'].default_value = (B.V.PITCH,)*3           # 贴图坐标换成米
        nt.links.new(a.outputs[0], s.inputs[0])
        return s.outputs[0]

    def tiles(m, p, w, h, gap, a, b, mortar, deep=.3):
        nt = m.node_tree
        q, bump = nt.nodes.new('ShaderNodeTexBrick'), nt.nodes.new('ShaderNodeBump')
        for k, v in (('Color1', (*a, 1)), ('Color2', (*b, 1)), ('Mortar', (*mortar, 1)), ('Scale', 1.), ('Mortar Size', gap/2), ('Mortar Smooth', .1), ('Brick Width', w), ('Row Height', h)):
            q.inputs[k].default_value = v
        q.offset = 0.
        bump.inputs['Strength'].default_value, bump.inputs['Distance'].default_value, bump.invert = deep, .003, True
        nt.links.new(uv(m), q.inputs[0])
        nt.links.new(q.outputs[0], p.inputs['Base Color'])
        nt.links.new(q.outputs[1], bump.inputs['Height'])
        nt.links.new(bump.outputs[0], p.inputs['Normal'])

    def mottle(m, p, size, a, b, depth):
        nt = m.node_tree
        t, r, bump = nt.nodes.new('ShaderNodeTexNoise'), nt.nodes.new('ShaderNodeMixRGB'), nt.nodes.new('ShaderNodeBump')
        t.inputs['Scale'].default_value, t.inputs['Detail'].default_value = 1/size, 6.
        r.inputs[1].default_value, r.inputs[2].default_value = (*a, 1), (*b, 1)
        bump.inputs['Strength'].default_value, bump.inputs['Distance'].default_value = .5, depth
        nt.links.new(uv(m), t.inputs[0])
        nt.links.new(t.outputs[0], r.inputs[0])
        nt.links.new(r.outputs[0], p.inputs['Base Color'])
        nt.links.new(t.outputs[0], bump.inputs['Height'])
        nt.links.new(bump.outputs[0], p.inputs['Normal'])
    tiles(*new(PAVING, (.42, .42, .415), .82), *G.STONE, .006, (.46, .46, .455), (.36, .365, .37), (.13, .13, .13))
    new(KERB, (.105, .11, .115), .8)
    new(LANE, (.47, .465, .45), .8)
    new(RIM, (.50, .49, .465), .75)
    tiles(*new(WALL, (.022, .024, .027), .28), .60, .30, .004, (.024, .026, .029), (.018, .020, .023), (.06, .06, .06))
    tiles(*new(BOTTOM, (.40, .43, .36), .6), .30, .30, .006, (.42, .45, .38), (.37, .40, .33), (.24, .25, .20))
    mottle(*new(SOIL, (.085, .058, .036), .95), .35, (.06, .04, .024), (.13, .09, .058), .02)
    new(WOOD, (.120, .068, .052), .6)
    mottle(*new(ROCK, (.15, .165, .185), .85), .45, (.055, .063, .078), (.27, .285, .30), .03)
    new(LAMP, (.032, .040, .055), .45, .3)
    new(SHADE, (.78, .78, .76), .4)
    new(SEAT, (.17, .175, .185), .7)
    new(PLANK, (.33, .115, .05), .55)
    new(FRAME, (.66, .63, .55), .45)
    new(SIGN, (.76, .76, .75), .35)
    m, p = new(WATER, (.17, .24, .12), .06)
    p.inputs['Transmission Weight'].default_value, p.inputs['IOR'].default_value = .82, 1.33
    m.diffuse_color = (.12, .19, .12, .75)


# ---------------------------------------------------------------- 地面分区
LEVEL = dict(deck=G.DECK, inlay=G.DECK, lane=G.PAVE, edge=G.PAVE, kerb=G.PAVE, pave=G.PAVE, soil=G.SOIL, rim=G.RIM, pool=G.BED, span=G.BED)
TOP = dict(deck=LANE, inlay=KERB, lane=LANE, edge=KERB, kerb=KERB, pave=PAVING, soil=SOIL, rim=RIM, pool=BOTTOM, span=BOTTOM)
WET = ('pool', 'span')


class Yard:
    """按全部轮廓线做约束三角剖分，每个三角形归到一种地面。"""

    def __init__(self, name):
        self.name = name
        pool = G.smooth(G.POOL[name])
        inner = G.offset(pool, -G.RIM_W)
        beds = [G.smooth(r, .35) for r in G.BEDS[name]]
        kerbs = [G.offset(r, G.KERB_W) for r in beds]
        lanes = [G.lane(r) for r in G.LANES[name]]
        cores = [G.offset(r, -G.EDGE_W) for r in lanes]
        treads = [G.box(r) for r in G.TREADS] if name == '南院' else []
        decks = [G.box(r) for r in G.DECKS[name]]
        i = G.INLAY
        lines = [G.box(i[:4]), G.box((i[0]+i[4], i[1]-i[4], i[2]+i[4], i[3]-i[4]))] if name == '南院' else []
        site = G.SITE[name]
        rings = [site, pool, inner, *beds, *kerbs, *lanes, *cores, *treads, *decks, *lines]
        o = self.o = Vector((sum(p[0] for p in site)/len(site), sum(p[1] for p in site)/len(site)))
        pts, edges = [], []
        for r in rings:
            k = len(pts)
            pts += [Vector(p)-o for p in r]
            edges += [(k+j, k+(j+1) % len(r)) for j in range(len(r))]
        v, _, f, *_ = delaunay_2d_cdt(pts, edges, [], 0, 3e-3)
        has = lambda p, rs: any(G.inside(p, r) for r in rs)

        def kind(p):
            if has(p, decks):
                return 'inlay' if lines and G.inside(p, lines[0]) and not G.inside(p, lines[1]) else 'deck'
            bed = has(p, beds)
            path = has(p, lanes) and has(p, kerbs)
            if G.inside(p, pool):
                if G.inside(p, inner):
                    return 'span' if path else 'pool'
                return 'lane' if path else 'rim'
            if path:
                return 'lane' if has(p, cores) else 'edge'
            if has(p, treads):
                return 'lane'
            return 'soil' if bed else 'kerb' if has(p, kerbs) else 'pave'
        self.v = [(p.x+o.x, p.y+o.y) for p in v]
        self.f = []
        for t in f:
            assert len(t) == 3
            c = sum((v[k] for k in t), Vector((0, 0)))/3+o
            a = (v[t[1]]-v[t[0]]).cross(v[t[2]]-v[t[0]])
            if abs(a) < 1e-7 or not G.inside(c, site):
                assert abs(a) < 1e-4 or not G.inside(c, site), (tuple(c), a)
                if not G.inside(c, site):
                    continue
            thin = abs(a)/max((v[t[i]]-v[t[i-1]]).length for i in range(3))
            assert thin > .003, (self.name, tuple(c), thin)          # 太细的三角形会被当成重合面，挪一点轮廓就能避开
            self.f.append((tuple(t) if a > 0 else (t[0], t[2], t[1]), kind(c)))
        self.area = defaultdict(float)
        for t, k in self.f:
            a, b, c = (self.v[i] for i in t)
            self.area[k] += ((b[0]-a[0])*(c[1]-a[1])-(c[0]-a[0])*(b[1]-a[1]))/2
        rim = defaultdict(int)
        for t, _ in self.f:
            for a, b in zip(t, t[1:]+t[:1]):
                rim[min(a, b), max(a, b)] += 1
        assert sum(n == 1 for n in rim.values()) == len(site), (sum(n == 1 for n in rim.values()), len(site))       # 外边不能多出点，否则与场地对不上
        whole = abs(G.area(site))
        assert abs(sum(self.area.values())-whole) < .01, (sum(self.area.values()), whole)

    def ground(self):
        """一整块封闭实体，各区顶面标高不同，高差处是竖直面。"""
        P = Build()
        bm = P.bm
        P.names += [m for m in dict.fromkeys([*TOP.values(), WALL])]
        slot = P.names.index
        V, levels, side = {}, defaultdict(set), defaultdict(list)

        def at(i, z):
            if (i, z) not in V:
                V[i, z] = bm.verts.new((*self.v[i], z))
            return V[i, z]
        for t, k in self.f:
            for a, b in zip(t, t[1:]+t[:1]):
                side[min(a, b), max(a, b)].append((k, a < b))
        rise = {}
        for e, s in side.items():
            z = sorted([(LEVEL[k], k, d) for k, d in s]+([(G.UNDER, None, None)] if len(s) == 1 else []), key=lambda q: q[0])
            if z[0][0] != z[-1][0]:
                rise[e] = z
                for i in e:
                    levels[i] |= {z[0][0], z[-1][0]}
        for t, k in self.f:
            bm.faces.new([at(i, LEVEL[k]) for i in t]).material_index = slot(TOP[k])
            bm.faces.new([at(i, G.UNDER) for i in reversed(t)]).material_index = slot(KERB)
        for (a, b), ((lo, kl, _), (hi, kh, d)) in rise.items():
            if not d:                                        # 高的一侧三角形里这条边是 b→a
                a, b = b, a
            down = lambda i: sorted((z for z in levels[i] if lo <= z <= hi), reverse=True)
            ring = [at(b, z) for z in reversed(down(b))]+[at(a, z) for z in down(a)]
            m = WALL if kl in WET else TOP[kh] if kh in ('deck', 'inlay', 'soil') else KERB
            bm.faces.new(ring[::-1]).material_index = slot(m)
        return P

    def sheet(self, kinds, z0, z1, mat, shrink):
        """把几类三角形拉成薄片，四周收进一点，不与池壁重合。"""
        P = Build()
        P.names.append(mat)
        bm, tri = P.bm, [t for t, k in self.f if k in kinds]
        out = {}
        used = {(a, b) for t in tri for a, b in zip(t, t[1:]+t[:1])}
        push = defaultdict(lambda: Vector((0, 0)))
        for a, b in used:
            if (b, a) not in used:
                d = (Vector(self.v[b])-Vector(self.v[a])).normalized()
                for i in (a, b):
                    push[i] += Vector((-d.y, d.x))
        for i in {i for t in tri for i in t}:
            p = Vector(self.v[i])
            if i in push and push[i].length > 1e-6:
                p = p+push[i].normalized()*shrink
            out[i] = [bm.verts.new((*p, z)) for z in (z0, z1)]
        for t in tri:
            bm.faces.new([out[i][1] for i in t])
            bm.faces.new([out[i][0] for i in reversed(t)])
        for a, b in used:
            if (b, a) not in used:
                bm.faces.new((out[a][0], out[b][0], out[b][1], out[a][1]))
        return P


def grounds(log):
    for name in YARDS:
        y = Yard(name)
        n = 14 if name == '南院' else 68
        at = (G.JOINT0[0]-.25*40, G.JOINT0[1]+.75*n, 0.)       # 原点落在条石缝上，贴图坐标就对齐
        B.make(y.ground(), f'JX_{name}_地面与水池', '院子', at, SHORE[name]+'；条石规格由照片量得',
               f'{GUESS}；平台比铺装高 0.15 m 由平台侧面露出水面约 0.43 m 推得；靠长廊约 11 m 影像里看不到，按同样条石；种植区只有土面，不含植物；路缘没有分块', f'{SAID}；{SAT}；{SWAN if name == "南院" else SNOWN}；{SNOW if name == "南院" else "jx24"}')
        B.make(y.sheet(WET, G.WATER-G.SHEET, G.WATER, WATER, .003), f'JX_{name}_水面', '院子', at, '水面范围和连通关系由用户确认', GUESS+'；做成静止薄片，没有流动和喷泉', f'{SAID}；{SAT}')
        B.make(y.sheet(('span',), G.PAVE-G.SLAB_T, G.PAVE, LANE, .001), f'JX_{name}_跨水石板', '院子', at,
               '南院 11 号小路跨水处是整块石板，照片可见' if name == '南院' else '小路位置按卫星影像', '石板厚 0.10 m 为推定'+('' if name == '南院' else '；跨水做法照南院推定'), f'{SAT}；{SWAN}')
        log[name] = {k: round(v, 1) for k, v in sorted(y.area.items())}
        log[name]['三角形'] = len(y.f)


# ---------------------------------------------------------------- 平台栏杆和小品
def turned(P, build, x, y, z, angle):
    """在局部原点做好，再转到位。"""
    had = set(P.bm.verts)
    build(P)
    m = Matrix.Translation((x, y, z))@Matrix.Rotation(radians(angle), 4, 'Z')
    for v in P.bm.verts:
        if v not in had:
            v.co = m@v.co


def railing(P, line):
    """木色栏杆：方立柱、顶横杆、两道细横杆。沿 y 的一段让开转角。"""
    z, h, t = G.DECK, G.RAIL_H, .045
    posts = []
    for i, ((x0, y0), (x1, y1)) in enumerate(zip(line, line[1:])):
        flat = abs(y1-y0) < 1e-6
        a, b = sorted((x0, x1) if flat else (y0, y1))
        n = max(int(round((b-a)/G.RAIL_STEP)), 1)
        p = [a+(b-a)*i/n for i in range(n+1)]
        posts += [(q, y0) if flat else (x0, q) for q in p]
        box = (lambda s0, s1, w, z0, z1: P.box(WOOD, s0, s1, y0-w, y0+w, z0, z1)) if flat else (lambda s0, s1, w, z0, z1: P.box(WOOD, x0-w, x0+w, s0, s1, z0, z1))
        c = t+.01
        free = {(y0 if i == 0 else None), (y1 if i == len(line)-2 else None)}          # 整条栏杆的两头；转角归沿 x 的一段
        s0, s1 = ((c, c) if flat else (c if q in free else -c for q in (a, b)))
        box(a-s0, b+s1, c, z+h-.05, z+h)
        for u, v in zip(p, p[1:]):
            for q in (.10, .52):
                box(u+t, v-t, .025, z+q, z+q+.06)
    seen = []
    for x, y in posts:
        if all(abs(x-u)+abs(y-v) > .01 for u, v in seen):
            seen.append((x, y))
            P.box(WOOD, x-t, x+t, y-t, y+t, z, z+h-.05)
    return len(seen)


def seat(P, a, b, w, h):
    """石面坐凳，约 1 m 一块。"""
    a, b = Vector(a), Vector(b)
    d = b-a
    n = max(int(round(d.length/1.05)), 1)
    u = d.normalized()
    v = Vector((-u.y, u.x))*w
    for i in range(n):
        p, q = a+d*i/n+u*(.002 if i else 0), a+d*(i+1)/n-u*(.002 if i < n-1 else 0)
        P.slab(SEAT, [p, q, q+v, p+v], G.PAVE, G.PAVE+h)


def lamp(P, x, y, h):
    w = .08 if h > 2 else .14
    z = G.SOIL
    P.box(LAMP, x-w, x+w, y-w, y+w, z, G.PAVE+h)
    a, b = G.PAVE+h*(.42 if h > 2 else .60), G.PAVE+h-.10
    s = w-.03
    P.box(SHADE, x-w-.006, x-w, y-s, y+s, a, b)
    P.box(SHADE, x+w, x+w+.006, y-s, y+s, a, b)
    P.box(SHADE, x-s, x+s, y-w-.006, y-w, a, b)
    P.box(SHADE, x-s, x+s, y+w, y+w+.006, a, b)


def low(P, x, y):
    z = G.SOIL
    P.box(LAMP, x-.055, x+.055, y-.055, y+.055, z, z+.30)
    P.box(SHADE, x-.045, x+.045, y-.045, y+.045, z+.30, z+.45)
    P.box(LAMP, x-.055, x+.055, y-.055, y+.055, z+.45, z+.50)


def chair(P):
    """长 1.5 m，朝 +x。"""
    for s in (-.62, .62):
        P.box(FRAME, -.24, -.20, s-.025, s+.025, 0, .80)
        P.box(FRAME, .18, .22, s-.025, s+.025, 0, .40)
        P.box(FRAME, -.20, .22, s-.025, s+.025, .40, .43)
    for i in range(4):
        P.box(PLANK, -.17+i*.10, -.08+i*.10, -.75, .75, .43, .455)
    for i in range(3):
        P.box(PLANK, -.20, -.178, -.75, .75, .50+i*.11, .59+i*.11)


def rock(P, x, y, h, w, seed):
    if ROCK not in P.names:
        P.names.append(ROCK)
    g = bmesh.new()
    bmesh.ops.create_icosphere(g, subdivisions=3, radius=1.)
    off = Vector((seed*7.31, seed*3.17, seed*5.03))
    turn = Matrix.Rotation(seed*1.9, 3, 'Z')
    M = {}
    for v in g.verts:
        d = v.co.normalized()
        r = 1+.34*noise.noise(d*1.3+off)+.16*noise.noise(d*3.1+off)+.05*noise.noise(d*7+off)
        taper = 1-.28*max(d.z, 0)
        p = turn@Vector((d.x*r*w/2*taper, d.y*r*w*.36*taper, 0))
        z = max((d.z*r+.62)/1.62*h, -.08)                     # 底下埋一点
        M[v] = P.bm.verts.new((x+p.x, y+p.y, G.SOIL+z))
    k = P.names.index(ROCK)
    for f in g.faces:
        P.bm.faces.new([M[v] for v in f.verts]).material_index = k
    g.free()


def board(P):
    """白色指示牌：两根圆头立柱夹一块牌。"""
    w, h = G.BOARD[3]/2, G.BOARD[4]
    for s in (-1, 1):
        x = s*(w+.03)
        ring = [(x-.03, 0), (x+.03, 0), (x+.03, h-.03)]+[(x+.03*cos(pi*i/6), h-.03+.03*sin(pi*i/6)) for i in range(1, 6)]+[(x-.03, h-.03)]
        P.solid(SIGN, [(a, -.05, z) for a, z in ring], [(a, .05, z) for a, z in ring])
    P.box(SIGN, -w, w, -.03, .03, .80, h-.12)


def furnish(log):
    src = {'南院': f'{SNOW}；{SWAN}', '北院': f'{SNOWN}；jx24'}
    far = {'南院': '位置由照片反算，误差约 0.5 m', '北院': '位置由照片反算，误差可能有 2 m'}
    mid = lambda n: (-60., 36., 0.) if n == '南院' else (-60., 76., 0.)

    def put(P, tail, sure, unknown, n, kind=None):
        o = B.make(P, f'JX_{n}_{tail}', '院子', mid(n), sure, unknown, src[n])
        o['类别'] = kind or tail
    for n in YARDS:
        P = Build()
        k = [railing(P, line) for line in G.RAILS[n]]
        put(P, '平台栏杆', '栏杆样式和高约 1.0 m 按照片' if n == '南院' else '有栏杆，按照片', '断面和立柱间距目测'+('' if n == '南院' else '；样式照南院推定'), n)
        P = Build()
        for a, b, w, h in G.SEATS[n]:
            seat(P, a, b, w, h)
        put(P, '石面坐凳', far['南院']+'；高由照片量得', '分块按约 1 m；宽 0.50 m 目测；2022 年照片里是木面坐凳，位置也不同，按较新的照片', n)
        P = Build()
        for q in G.LAMPS[n]:
            lamp(P, *q)
        for q in G.LOW[n]:
            low(P, *q)
        put(P, '灯柱与草坪灯', far[n]+'；高由照片量得，误差约 0.2 m', '断面目测；'+('转角平台附近还有三根灯柱，照片里看不到柱脚，位置定不下来，没有做' if n == '南院' else '只做了照片里看得到的'), n)
        P = Build()
        for x, y, turn in G.CHAIRS[n]:
            turned(P, chair, x, y, G.SOIL if n == '南院' else G.DECK, turn)
        put(P, '长椅', far[n], '尺寸和构造目测', n)
        P = Build()
        for i, q in enumerate(G.ROCKS[n]):
            rock(P, *q, i+(1 if n == '南院' else 21))
        put(P, '景石', '两块立石的高由雪景视频量得；水池边和小路边的按照片目测' if n == '南院' else '照片里远处平台旁有一块，大小目测', '只做大致形状', n)
        log[n].update(栏杆立柱=k, 灯柱=len(G.LAMPS[n]), 景石=len(G.ROCKS[n]))
    P = Build()
    for x, y, a, b in G.STEPS['南院']:
        P.box(LANE, x-a/2, x+a/2, y-b/2, y+b/2, G.SOIL-.03, G.PAVE-.01)
    put(P, '踏步石', '水渠边两块由照片反算；水池边一排按照片目测', '水池边的块数和间距为推定', '南院')
    P = Build()
    turned(P, board, G.BOARD[0], G.BOARD[1], G.PAVE, G.BOARD[2]-90)
    put(P, '指示牌', '样式和高度按照片', '位置由牌高反推，误差可能有 2 m；牌面文字没有做', '北院')


def main():
    args = sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
    out = Path(args[0]).resolve() if args else OUT
    bpy.ops.wm.open_mainfile(filepath=str(BASE))
    top = bpy.data.collections['教学楼']
    for c in top.children:
        B.COLL[c.name[3:]] = c
    c = bpy.data.collections.new('JX_院子')
    top.children.link(c)
    B.COLL['院子'] = c
    before = {o.name for o in bpy.data.objects if o.type == 'MESH'}
    N.WHY['now'] = '新增，院子'
    materials()
    log = {}
    grounds(log)
    furnish(log)
    bpy.context.view_layer.update()
    now = {o.name for o in bpy.data.objects if o.type == 'MESH'}
    assert before <= now and not N.CHANGED and not N.REMOVED and now-before == set(N.ADDED), (N.CHANGED, N.REMOVED)
    log['新增'] = sorted(N.ADDED)
    s = bpy.context.scene
    s.name = f'教学楼 {VERSION}'
    assert '0.2.3 |' in s['版本']
    s['版本'] = s['版本'].replace('0.2.3 |', VERSION+' |')+'；南北两个院子的铺装、水池、小路、平台和小品'
    if '未建' in s.keys():
        s['未建'] = s['未建'].replace('院子铺装和水池、', '')
    print('LOG', json.dumps(log, ensure_ascii=False), flush=True)
    if out == OUT:
        PREV.mkdir(parents=True, exist_ok=True)
        (PREV/'changes.json').write_text(json.dumps(log, ensure_ascii=False, indent=1)+'\n', encoding='utf-8')
    bpy.data.orphans_purge(do_recursive=True)
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(out), compress=True)
    print('SAVED', out, flush=True)


if __name__ == '__main__':
    main()
