"""西大门的材质和构件，由 campus_0_7_0.py 调用。网格工具沿用 laolao_parts_0_6_0.py 的 Shape，每个零件都是封闭体。"""
from math import cos, hypot, pi, radians, sin

import bpy
import numpy as np
from mathutils import Vector, noise
from mathutils.geometry import delaunay_2d_cdt

import gate_plan_0_7_0 as G
import laolao_parts_0_6_0 as L
from laolao_parts_0_6_0 import Shape, mitre

UV, PITCH = L.UV, L.PITCH
STONE, JOINT, METAL, DARK, SLAT, VOID = 'CC_石材_西门浅灰石材', 'CC_石材_西门石缝', 'CC_金属_西门浅灰铝板', 'CC_金属_西门深灰收边', 'CC_涂料_西门格栅米白', 'CC_涂料_西门顶盖内黑'
ROOFING, GLOW, GOLD, RED, MAROON, WHITE = 'CC_金属_西门顶面白板', 'CC_专项_西门灯带', 'CC_金属_西门字金', 'CC_涂料_西门字红', 'CC_涂料_西门校徽深红', 'CC_涂料_西门校徽白'
PAVE, REDWAY, BAND, CURB, BOULDER, SOIL = 'CC_石材_门前石板', 'CC_沥青_慢行道红', 'CC_石材_慢行道灰条', 'CC_石材_路缘石', 'CC_石材_浪纹景石', 'JX_专项_院子种植土'
FRAME, GLASS, STEEL, BLACK, ORANGE, SCREEN = 'ST_涂料_深灰铝型材', 'ST_玻璃_透明玻璃', 'ST_金属_南立面_拉丝不锈钢', 'ST_专项_石墨橡胶', 'CC_专项_防撞柱橙带', 'CC_专项_伸缩门红屏'
PLASTER, TILE, LAMP, BOARD, GREEN = 'ST_涂料_石膏_暖白', 'JX_水磨石_教室浅灰', 'ST_金属_亚光铝板', 'JX_涂料_圆牌白面', 'CC_涂料_标识牌绿'


# ---------------------------------------------------------------- 材质
def materials():
    def new(name, rgb, rough, metal=0., glow=0.):
        m = bpy.data.materials.new(name)
        assert m.name == name, m.name
        m.use_nodes = True
        nt = m.node_tree
        p = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
        p.inputs['Base Color'].default_value = (*rgb, 1)
        p.inputs['Roughness'].default_value, p.inputs['Metallic'].default_value = rough, metal
        m.diffuse_color, m.roughness, m.metallic = (*rgb, 1), rough, metal
        m['依据'], m['未核实'] = '照片目测', '颜色由照片目测，没有引擎贴图'
        uv, s = nt.nodes.new('ShaderNodeUVMap'), nt.nodes.new('ShaderNodeMapping')
        uv.uv_map = UV
        s.inputs['Scale'].default_value = (PITCH,)*3
        nt.links.new(uv.outputs[0], s.inputs[0])
        return nt, p, s

    def speckle(q, size, a, b, detail=3, bump=0.):
        nt, p, s = q
        t, r = nt.nodes.new('ShaderNodeTexNoise'), nt.nodes.new('ShaderNodeValToRGB')
        t.inputs['Scale'].default_value, t.inputs['Detail'].default_value = 1/size, detail
        r.color_ramp.elements[0].position, r.color_ramp.elements[1].position = .32, .70
        r.color_ramp.elements[0].color, r.color_ramp.elements[1].color = (*a, 1), (*b, 1)
        nt.links.new(s.outputs[0], t.inputs['Vector'])
        nt.links.new(t.outputs[0], r.inputs[0])
        nt.links.new(r.outputs[0], p.inputs['Base Color'])
        if bump:
            n = nt.nodes.new('ShaderNodeBump')
            n.inputs['Strength'].default_value, n.inputs['Distance'].default_value = .5, bump
            nt.links.new(t.outputs[0], n.inputs['Height'])
            nt.links.new(n.outputs[0], p.inputs['Normal'])

    speckle(new(STONE, (.60, .60, .585), .72), .02, (.55, .55, .535), (.65, .65, .635))
    new(JOINT, (.055, .055, .055), .9)
    new(METAL, (.40, .415, .43), .42, .35)
    new(DARK, (.105, .11, .118), .45, .5)
    new(SLAT, (.64, .555, .44), .55)
    new(VOID, (.012, .012, .012), .9)
    new(ROOFING, (.66, .67, .68), .45, .2)
    new(GLOW, (.80, .70, .50), .4)
    new(GOLD, (.80, .47, .06), .32, .45)
    new(RED, (.42, .012, .018), .42)
    new(MAROON, (.155, .016, .024), .45)
    new(WHITE, (.80, .80, .78), .5)
    new(GREEN, (.36, .46, .20), .5)
    new(ORANGE, (.80, .20, .01), .4)
    new(SCREEN, (.45, .03, .05), .3)
    speckle(new(REDWAY, (.235, .045, .042), .9), .008, (.19, .034, .032), (.29, .060, .055), 1, .001)
    speckle(new(BAND, (.40, .41, .41), .8), .3, (.34, .35, .35), (.46, .465, .46))
    speckle(new(CURB, (.36, .37, .37), .8), .015, (.25, .26, .26), (.47, .475, .47), 2)
    nt, p, s = new(PAVE, (.44, .44, .43), .8)                 # 石板 0.9 × 0.3，通缝；x 向东是进深，贴图要转 90 度
    k, t, n = nt.nodes.new('ShaderNodeMapping'), nt.nodes.new('ShaderNodeTexBrick'), nt.nodes.new('ShaderNodeBump')
    k.inputs['Rotation'].default_value = (0, 0, pi/2)
    t.offset = 0.
    for key, v in (('Color1', (.38, .385, .38, 1)), ('Color2', (.50, .495, .48, 1)), ('Mortar', (.12, .12, .12, 1)), ('Scale', 1.), ('Mortar Size', .004), ('Mortar Smooth', .2), ('Brick Width', G.SLAB[0]), ('Row Height', G.SLAB[1])):
        t.inputs[key].default_value = v
    n.inputs['Strength'].default_value, n.inputs['Distance'].default_value, n.invert = .4, .003, True
    for a, b in ((s.outputs[0], k.inputs[0]), (k.outputs[0], t.inputs[0]), (t.outputs[0], p.inputs['Base Color']), (t.outputs[1], n.inputs['Height']), (n.outputs[0], p.inputs['Normal'])):
        nt.links.new(a, b)
    nt, p, s = new(BOULDER, (.38, .385, .38), .75)            # 黑白相间的浪纹，用物体坐标，不随面转折断开
    c, k, d, v, w, r, n = (nt.nodes.new('ShaderNode'+q) for q in ('TexCoord', 'Mapping', 'TexNoise', 'VectorMath', 'TexWave', 'ValToRGB', 'Bump'))
    u = nt.nodes.new('ShaderNodeVectorMath')
    k.inputs['Scale'].default_value = (.8, .55, 1.25)
    d.inputs['Scale'].default_value, d.inputs['Detail'].default_value = 1.15, 3
    v.operation, u.operation = 'MULTIPLY_ADD', 'ADD'
    v.inputs[1].default_value, v.inputs[2].default_value = (1.1, 1.1, 1.1), (-.55, -.55, -.55)
    w.wave_type, w.bands_direction = 'BANDS', 'Z'
    for key, q in (('Scale', 2.1), ('Distortion', 11.), ('Detail', 8.), ('Detail Scale', 3.4), ('Detail Roughness', .74)):
        w.inputs[key].default_value = q
    e = r.color_ramp.elements
    e[0].position, e[1].position = .02, .98
    e[0].color, e[1].color = (.165, .17, .172, 1), (.60, .605, .595, 1)
    for q, g in ((.40, .27), (.74, .37)):
        m = e.new(q)
        m.color = (g, g*1.01, g*1.005, 1)
    n.inputs['Strength'].default_value, n.inputs['Distance'].default_value = .5, .02
    for a, b in ((c.outputs['Object'], k.inputs[0]), (k.outputs[0], d.inputs['Vector']), (d.outputs['Color'], v.inputs[0]), (k.outputs[0], u.inputs[0]), (v.outputs[0], u.inputs[1]), (u.outputs[0], w.inputs[0]),
                 (w.outputs[0], r.inputs[0]), (r.outputs[0], p.inputs['Base Color']), (w.outputs[1], n.inputs['Height']), (n.outputs[0], p.inputs['Normal'])):
        nt.links.new(a, b)


# ---------------------------------------------------------------- 贴面
class Face:
    """一片墙面：s 沿 a→b，h 往上，d 往外（a→b 的右手边）。lean 是往上每 1 m 往外倾多少。"""

    def __init__(self, a, b, lean=0.):
        self.a, self.b, self.w = a, b, hypot(b[0]-a[0], b[1]-a[1])
        self.u = ((b[0]-a[0])/self.w, (b[1]-a[1])/self.w)
        self.n, self.lean = (self.u[1], -self.u[0]), lean

    def at(self, s, z, d=0.):
        d += self.lean*(z-3.9)
        return (self.a[0]+self.u[0]*s+self.n[0]*d, self.a[1]+self.u[1]*s+self.n[1]*d, z)


def clip(poly, cuts):
    """凸多边形按半平面 a·s + b·z ≤ c 裁。"""
    for a, b, c in cuts:
        out = []
        for p, q in zip(poly, poly[1:]+poly[:1]):
            f, g = a*p[0]+b*p[1]-c, a*q[0]+b*q[1]-c
            if f <= 0:
                out.append(p)
            if (f < 0 < g) or (g < 0 < f):
                t = f/(f-g)
                out.append((p[0]+(q[0]-p[0])*t, p[1]+(q[1]-p[1])*t))
        poly = out
        if len(poly) < 3:
            return []
    return poly


def area(p):
    return abs(sum(a[0]*b[1]-b[0]*a[1] for a, b in zip(p, p[1:]+p[:1]))/2)


def tidy(p, e=.004):
    out = []
    for q in p:
        if not out or hypot(q[0]-out[-1][0], q[1]-out[-1][1]) > e:
            out.append(q)
    while len(out) > 2 and hypot(out[0][0]-out[-1][0], out[0][1]-out[-1][1]) <= e:
        out.pop()
    return out


def prism(S, mat, F, poly, d0, d1):
    S.rings(mat, [[F.at(s, z, d0) for s, z in poly], [F.at(s, z, d1) for s, z in poly]])


def minus(rect, holes):
    todo = [rect]
    for a0, a1, b0, b1 in holes:
        out = []
        for s0, s1, z0, z1 in todo:
            if a0 >= s1 or a1 <= s0 or b0 >= z1 or b1 <= z0:
                out.append((s0, s1, z0, z1))
                continue
            if a0 > s0:
                out.append((s0, a0, z0, z1))
            if a1 < s1:
                out.append((a1, s1, z0, z1))
            m0, m1 = max(s0, a0), min(s1, a1)
            if b0 > z0:
                out.append((m0, m1, z0, b0))
            if b1 < z1:
                out.append((m0, m1, b1, z1))
        todo = out
    return todo


def tiles(S, mat, F, ss, zs, cuts=(), holes=(), d=(-G.SKIN, 0.), gap=G.GAP):
    n = 0
    for s0, s1 in zip(ss, ss[1:]):
        for z0, z1 in zip(zs, zs[1:]):
            for a0, a1, b0, b1 in minus((s0, s1, z0, z1), holes):
                g = gap/2
                p = tidy(clip([(a0+g, b0+g), (a1-g, b0+g), (a1-g, b1-g), (a0+g, b1-g)], cuts)) if a1-a0 > 3*g and b1-b0 > 3*g else []
                if len(p) > 2 and area(p) > 2e-4:
                    prism(S, mat, F, p, *d)
                    n += 1
    return n


def rows(top):
    return [z for z in G.ROWS if z < top-.05]+[top]


def span(a, b, step):
    n = max(1, round((b-a)/step))
    return [a+(b-a)*i/n for i in range(n+1)]


# ---------------------------------------------------------------- 顶盖
def soffit(x):
    return G.ZLOW+(G.ZFAS-G.ZLOW)*max(0., (abs(x-G.XM)-G.THROAT/2)/(G.XF-G.XT))


def shell(h, x0, x1):
    """顶盖断面里格栅外皮往里 h 的折线，东→西四个点（x, z），两头截在 x1、x0。"""
    k = (G.ZFAS-G.ZLOW)/(G.XF-G.XT)
    up = h*hypot(1, k)
    xt = G.XT+(h-up)/k                                        # 平段标高 ZLOW + h，斜线往上平移 up，在这里相交
    f = lambda x: G.ZLOW+up+k*(abs(x-G.XM)-G.THROAT/2)
    return [(x1, f(x1)), (xt, G.ZLOW+h), (2*G.XM-xt, G.ZLOW+h), (x0, f(x0))]


def canopy():
    S = Shape()
    y0, y1 = G.YS, G.YN
    # 骨架：托着格栅和顶板
    a, b = G.XB+.025, G.XF-.025
    r = shell(G.SLATDEEP-.005, a, b)
    under = lambda x, y=0: G.roof(x)-.13                       # 顶板下 0.13，就是排水缝的沟底
    ring = lambda y: [(b, y, under(b)), *[(x, y, z) for x, z in r], (a, y, under(a)), (G.XM, y, under(G.XM))]
    lo, hi = ring(y0+.025), ring(y1-.025)                     # 七边形不凸，端面拆成三块
    v = lo+hi
    n = len(lo)
    f = [(i, (i+1) % n, n+(i+1) % n, n+i) for i in range(n)]
    for q in ((2, 1, 0, 6), (3, 2, 6), (5, 4, 3, 6)):
        f += [q, tuple(n+i for i in q[::-1])]
    S.add(VOID, v, f)
    # 檐口铝板：两头斜切，与石材相接
    for F in (Face((G.XF, y0), (G.XF, y1)), Face((G.XB, y1), (G.XB, y0))):
        e = G.FASCIA if F.a[1] == y0 else [y0+y1-y for y in G.FASCIA][::-1]
        ss = [0]+[y-y0 for y in e]+[F.w]
        k = (G.ZTOP-G.ZFAS)/G.STRIP
        cuts = [(-k, -1, -(G.ZTOP+.004)), (k, -1, -(G.ZTOP-k*F.w+.004))]
        l0, l1, l2, l3 = G.LIP
        tiles(S, METAL, F, ss, [G.ZFAS, l0+.004], cuts, gap=.008)
        prism(S, METAL, F, [(.004, l0), (F.w-.004, l0), (F.w-.004, l1), (.004, l1)], -.03, .010)      # 下肋
        prism(S, VOID, F, [(.03, l1-.006), (F.w-.03, l1-.006), (F.w-.03, l2+.006), (.03, l2+.006)], -.03, -.018)      # 槽底和灯带
        prism(S, GLOW, F, [(.05, l1-.004), (F.w-.05, l1-.004), (F.w-.05, l1+.012), (.05, l1+.012)], -.019, -.006)
        # 同一块铝板折到坡面上，缝对着缝
        s = 1 if F.a[1] == y0 else -1
        q = lambda y, v, h, s=s: slope(y, v, h, s)
        w = lambda v: G.STRIP+(G.REACH-G.STRIP)*v/G.SLOPE
        yy = [y0+.02, *G.FASCIA, y1-.02]
        for ya, yb in zip(yy, yy[1:]):
            p = tidy(trim([(ya+.002, .004), (yb-.002, .004), (yb-.002, G.BORDER), (ya+.002, G.BORDER)], w))
            if len(p) > 2 and area(p) > 2e-4:
                S.rings(METAL, [[q(y, v, -G.SLATDEEP) for y, v in p], [q(y, v, 0) for y, v in p]])
    # 顶面：白板四列，往中间凹成浅谷，谷底一道排水缝
    m = G.SLOT[1]/2
    xs = [G.XB+.03, (G.XB+G.XM-m)/2, G.XM-m, G.XM+m, (G.XF+G.XM+m)/2, G.XF-.03]
    ys = [y0+.05, *G.FASCIA, y1-.05]
    s0, s1 = y0+G.SLOT[0], y1-G.SLOT[0]
    low = lambda d: (lambda x, y: G.roof(x)-d)
    flat = lambda d: (lambda x, y: G.roof(G.XM-m)-d)          # 中间一条是平的
    for a, b in ((xs[0], xs[2]), (xs[3], xs[5])):              # 顶板下的垫层，缝里没有
        S.slab(VOID, [(a, ys[0]), (b, ys[0]), (b, ys[-1]), (a, ys[-1])], low(.14), low(.025))
    for a, b in ((ys[0], s0), (s1, ys[-1])):
        S.slab(VOID, [(xs[2]-.02, a+.004), (xs[3]+.02, a+.004), (xs[3]+.02, b-.004), (xs[2]-.02, b-.004)], flat(.15), flat(.028))
    for i, (a, b) in enumerate(zip(xs, xs[1:])):
        for c, d in zip(ys, ys[1:]):
            for c, d in ([(c, min(d, s0)), (max(c, s1), d)] if i == 2 else [(c, d)]):
                if d-c > .05:
                    z = flat if i == 2 else low
                    S.slab(ROOFING, [(a+.008, c+.008), (b-.008, c+.008), (b-.008, d-.008), (a+.008, d-.008)], z(.035), z(0.))
    for y in (y0, y1):                                        # 两端女儿墙的里皮，谷底处露出来
        k = 1 if y == y0 else -1
        S.slab(METAL, [(G.XB+.03, y+k*.028), (G.XF-.03, y+k*.028), (G.XF-.03, y+k*.049), (G.XB+.03, y+k*.049)], 11.05, G.LIP[2]+.006)
    edge = [(G.XB, y0), (G.XF, y0), (G.XF, y1), (G.XB, y1)]    # 压顶条
    c = [(-1, -1), (1, -1), (1, 1), (-1, 1)]
    o = [(p[0]+.012*q[0], p[1]+.012*q[1]) for p, q in zip(edge, c)]
    i = [(p[0]-.05*q[0], p[1]-.05*q[1]) for p, q in zip(edge, c)]
    for k in range(4):
        j = (k+1) % 4
        S.slab(METAL, mitre(o[k], o[j], i[j], i[k]), G.LIP[2], G.LIP[3])
    for x, y in G.FLOOD:                                      # 两端的投光灯
        S.box(DARK, (x, y), (0, 1), (-.20, .20), (-.05, .05), (G.roof(x)-.02, 11.72))      # 支架立在顶板上
        S.rings(DARK, [[(x+a+b*.25, y+c, z+b) for a, c in ((-.10, -.25), (.10, -.25), (.10, .25), (-.10, .25))] for z, b in ((11.71, 0), (11.71, .34))])
        S.rings(WHITE, [[(x+.098+d+b*.25, y+c, 11.71+b) for c, b in ((-.21, .04), (.21, .04), (.21, .30), (-.21, .30))] for d in (0, .012)])
    return S


def slope(y, v, h, s):
    """坡面坐标：v 从檐口往里，h 往外。s = 1 是东坡。"""
    dx, dz = (G.XF-G.XT)/G.SLOPE, (G.ZFAS-G.ZLOW)/G.SLOPE
    x = G.XF-dx*v+dz*h
    return (x if s > 0 else 2*G.XM-x, y, G.ZFAS-dz*v-dx*h)


def trim(poly, w, e=.004):
    """坡面上的多边形（y, v）按两头的斜接线裁。w(v) 是离门端的距离。"""
    k = w(1)-w(0)
    return clip(poly, [(-1, k, -(G.YS+w(0)+e)), (1, k, G.YN-w(0)-e)])


def slats():
    S = Shape()
    a, b = G.YS+G.REACH, G.YN-G.REACH
    step = (b-a)/G.SLATS
    w = lambda v: G.STRIP+(G.REACH-G.STRIP)*v/G.SLOPE
    inner = shell(G.SLATDEEP, G.XB, G.XF)
    n = 0
    for i in range(-20, G.SLATS+20):
        y0, y1 = a+i*step+G.SLATGAP/2, a+(i+1)*step-G.SLATGAP/2
        if 0 <= i < G.SLATS:                                  # 门洞上方：东坡、中缝、西坡连成一条
            e0, e1 = slope(0, G.BORDER+.004, 0, 1), slope(0, G.BORDER+.004, -G.SLATDEEP, 1)
            out = [(e0[0], e0[2]), (G.XT, G.ZLOW), (G.XW, G.ZLOW), (2*G.XM-e0[0], e0[2])]
            ins = [(e1[0], e1[2]), inner[1], inner[2], (2*G.XM-e1[0], e1[2])]
            S.rings(SLAT, [[(p[0], y0, p[1]), (p[0], y1, p[1]), (q[0], y1, q[1]), (q[0], y0, q[1])] for p, q in zip(out, ins)])
            n += 1
            continue
        p = tidy(trim([(y0, G.BORDER+.004), (y1, G.BORDER+.004), (y1, G.SLOPE), (y0, G.SLOPE)], w))
        if len(p) > 2 and area(p) > 2e-3:
            for s in (1, -1):
                S.rings(SLAT, [[slope(y, v, -G.SLATDEEP, s) for y, v in p], [slope(y, v, 0, s) for y, v in p]])
            n += 1
    return S, n


# ---------------------------------------------------------------- 两墩
def pier(side):
    S = Shape()
    o = G.outline(side)
    q = 1 if side == 'S' else -1
    y = lambda t: (G.YS+t) if q > 0 else (G.YN-t)
    c = .025
    # 芯子：平面往里收，顶面顺着坡面伸进顶盖
    xs = [G.XB+c, G.XW, G.XT, G.XF-c]
    t = [G.STRIP, G.REACH-c, G.REACH-c, G.STRIP]
    top = [soffit(x)+.13 for x in xs]
    v = [(x, y(c), z) for z0 in (0, 1) for x, z in zip(xs, top) for z in ((3.30, z)[z0],)]+[(x, y(d), z) for z0 in (0, 1) for x, d, zz in zip(xs, t, top) for z in ((3.30, zz)[z0],)]
    A, B, C, D = 0, 4, 8, 12                                  # 端墙底、端墙顶、里侧底、里侧顶
    f = []
    for i in range(3):
        f += [(A+i, A+i+1, B+i+1, B+i), (C+i+1, C+i, D+i, D+i+1), (B+i, B+i+1, D+i+1, D+i), (A+i+1, A+i, C+i, C+i+1)]
    f += [(A+3, C+3, D+3, B+3), (C, A, B, D)]
    S.add(JOINT, v, f)
    n = 0
    k = (G.ZFAS-G.ZLOW)/G.BEVEL
    m = (G.ZTOP-G.ZFAS)/G.STRIP
    for i, (a, b) in enumerate(zip(o, o[1:]+o[:1])):
        F = Face(a, b)
        if abs(a[1]-b[1]) < 1e-6 and abs(a[1]-y(0)) < 1e-6:    # 端墙
            holes = [(0, G.XF-G.GUARD[0][0], 0, G.GTOP-.02)] if side == 'N' else []
            n += tiles(S, STONE, F, span(0, F.w, 1.083), rows(11.61), holes=holes)
        elif abs(a[1]-b[1]) < 1e-6 or abs(a[0]-b[0]) < 1e-6 and F.w < 1:
            if abs(F.w-G.STRIP) < 1e-6:                        # 外侧平条，上边斜切到檐口
                out = (abs(a[1]-y(0)) < 1e-6)                 # s = 0 是不是外角
                cuts = [(m, 1, G.ZTOP-.004)] if out else [(-m, 1, G.ZFAS-.004)]
                holes = [(0, F.w, 0, G.GTOP-.02)] if side == 'N' and a[0] == G.XF else []
                n += tiles(S, STONE, F, [.105, F.w] if out else [0, F.w-.105], rows(11.65), cuts, holes)
            else:                                             # 喉部
                n += tiles(S, STONE, F, [0, F.w], rows(9.9), [(0, 1, G.ZLOW-.004)])
        else:                                                 # 斜面
            fold = abs(a[1]-y(G.STRIP)) < 1e-6
            cuts = [(k, 1, G.ZFAS-.004)] if fold else [(-k, 1, G.ZLOW-.004)]
            n += tiles(S, STONE, F, span(0, F.w, 1.017), G.ROWS, cuts)
    for x, h in ((G.XB, 0), (G.XF, 1)):                        # 外角的金属竖槽：两道肋夹一道深缝，接檐口上的槽
        sx = 1 if h else -1
        z0 = G.GTOP+.05 if side == 'N' and h else 3.52
        for t0, t1, o, mat in ((-.010, .046, .012, METAL), (.045, .068, -.012, VOID), (.067, .105, .010, METAL)):
            S.slab(mat, [(x+sx*o, y(t0)), (x-sx*.034, y(t0)), (x-sx*.034, y(t1)), (x+sx*o, y(t1))], z0, 11.60)
    p, s = G.ARMS[0 if q > 0 else 1]                           # 监控横臂
    a, b = (p[0], p[1]-s*.05, G.ARM_Z), (p[0], p[1]+s*.95, G.ARM_Z+.05)
    S.box(DARK, p, (1, 0), (-.06, .06), tuple(sorted((-.004*s, .014*s))), (G.ARM_Z-.34, G.ARM_Z+.09))
    S.beam(DARK, a, b, .05, .05)
    S.beam(DARK, (p[0], p[1], G.ARM_Z-.30), (p[0], p[1]+s*.45, G.ARM_Z+.01), .025, .025)
    for d in (.62, .88):
        S.box(BLACK, (p[0], p[1]+s*d), (1, 0), (-.10, .14), (-.05, .05), (G.ARM_Z+.05, G.ARM_Z+.17))
    return S, n


# ---------------------------------------------------------------- 门卫
def inset(poly, d):
    n, out = len(poly), []
    for i in range(n):
        a, b, c = (Vector(poly[j]) for j in ((i-1) % n, i, (i+1) % n))
        e, f = (b-a).normalized(), (c-b).normalized()
        p, q = Vector((-e.y, e.x)), Vector((-f.y, f.x))
        out.append(tuple(b+(p+q)*d/(1+p.dot(q))))
    return out


def guard():
    S, T = Shape(), Shape()
    o = [G.GUARD[2], G.GUARD[3], G.GUARD[4], G.GUARD[5], G.GUARD[0]]     # 斜面、东、北、西四片外墙
    zs = G.ROWS[:7]+[G.GTOP]
    w0, w1, w2, w3 = G.WINDOW
    ds0, ds1 = G.GUARD[5][1]-G.DOOR[1], G.GUARD[5][1]-G.DOOR[0]
    core = inset([*o, (G.XF, G.YN)], .025)
    back = inset([*o, (G.XF, G.YN)], G.GWALL)
    n = 0
    for i in range(4):
        F = Face(o[i], o[i+1])
        hole = [(w0, w1, w2, w3)] if i == 0 else [(ds0, ds1, 3.0, G.DOOR[3])] if i == 3 else []
        n += tiles(S, STONE, F, span(0, F.w, 1.06 if i == 0 else 1.0), zs, holes=hole)
        # 墙芯按洞口切开，两头斜接
        a, b, c, d = core[i], core[i+1], back[i+1], back[i]
        if i == 0:
            a, d = F.at(.03, 0, -.025)[:2], (G.XF+.004, -17.60)
        if i == 3:
            b, c = (o[4][0]+.025, G.YN+.004), (o[4][0]+G.GWALL, G.YN+.004)
        cut = lambda s, d: F.at(s, 0, -d)[:2]
        parts = [([a, b, c, d], 3.30, G.GTOP-.01)] if not hole else []
        for s0, s1, z0, z1 in hole:
            parts += [([a, cut(s0, .025), cut(s0, G.GWALL), d], 3.30, G.GTOP-.01), ([cut(s1, .025), b, c, cut(s1, G.GWALL)], 3.30, G.GTOP-.01), ([cut(s0, .025), cut(s1, .025), cut(s1, G.GWALL), cut(s0, G.GWALL)], z1, G.GTOP-.01)]
            if z0 > 3.5:
                parts.append((parts[-1][0], 3.30, z0))
        for r, z0, z1 in parts:
            S.slab(JOINT, mitre(*r), z0, z1)
    # 室内：白墙、地面、平顶，没有家具
    x0, x1, y1 = G.GUARD[0][0]+G.GWALL, 87.5-G.GWALL, -11.45-G.GWALL
    s = Face(o[0], o[1])
    k = next(t for t in np.arange(.5, 1.2, .001) if s.at(t, 0, -G.GWALL)[0] >= 85.42)
    e = next(t for t in np.arange(3, 4.4, .001) if s.at(t, 0, -G.GWALL)[0] >= x1)
    p0, p1 = s.at(k, 0, -G.GWALL)[:2], s.at(e, 0, -G.GWALL)[:2]
    room = [(x0, -16.98), (85.42, -16.98), p0, p1, (x1, y1), (x0, y1)]
    S.slab(TILE, [(p[0], p[1]) for p in inset(room, -.03)], 3.50, G.GFLOOR)
    lid = [(80.80, -17.06), (85.34, -17.06), (85.34, -17.72), (87.44, -14.36), (87.44, -11.50), (80.80, -11.50)]
    S.slab(PLASTER, lid, G.GCEIL, G.GROOF)
    m = len(room)
    for i in range(m):
        F = Face(room[(i+1) % m], room[i])                    # 朝里
        t = .108 if i in (0, 1) else .012
        hole = [(F.w-(w1-k), F.w-max(w0-k, 0), w2, w3)] if i == 2 else [(G.DOOR[0]+16.98, G.DOOR[1]+16.98, 0, G.DOOR[3])] if i == 5 else []
        for s0, s1, z0, z1 in minus((.0125, F.w-.0125, G.GFLOOR-.01, G.GCEIL+.01), hole):
            prism(S, PLASTER, F, [(s0, z0), (s1, z0), (s1, z1), (s0, z1)], -t, .012)
    for x, y in ((82.6, -14.2), (85.6, -14.2)):                # 平顶灯
        S.slab(WHITE, [(x-.6, y-.15), (x+.6, y-.15), (x+.6, y+.15), (x-.6, y+.15)], G.GCEIL-.02, G.GCEIL+.005)
    # 压顶
    cap, r = [*o], inset([*o, (G.XF, G.YN)], G.GWALL+.04)
    out = inset([*o, (G.XF, G.YN)], -.015)
    for i in range(4):
        a, b, c, d = out[i], out[i+1], r[i+1], r[i]
        if i == 0:
            a, d = Face(o[0], o[1]).at(.0, 0, .015)[:2], (G.XF+.004, -17.52)
        if i == 3:
            b, c = (out[4][0], G.YN+.004), (r[4][0], G.YN+.004)
        S.slab(DARK, mitre(a, b, c, d), G.GTOP-.012, G.GTOP+.035)
    # 横窗：深灰铝框，三根竖梃
    F = Face(o[0], o[1])
    d0, d1 = -.15, -.07
    for s0, s1, z0, z1 in ((w0-.01, w1+.01, w2-.01, w2+.05), (w0-.01, w1+.01, w3-.05, w3+.01), (w0-.01, w0+.05, w2+.0495, w3-.0495), (w1-.05, w1+.01, w2+.0495, w3-.0495)):
        T.rings(FRAME, [[F.at(s, z, d) for s, z in ((s0, z0), (s1, z0), (s1, z1), (s0, z1))] for d in (d0, d1)])
    ss = span(w0+.05, w1-.05, .6)
    for s in ss[1:-1]:
        T.rings(FRAME, [[F.at(q, z, d) for q, z in ((s-.025, w2+.049), (s+.025, w2+.049), (s+.025, w3-.049), (s-.025, w3-.049))] for d in (d0+.01, d1-.01)])
    T.rings(GLASS, [[F.at(s, z, d) for s, z in ((w0+.03, w2+.03), (w1-.03, w2+.03), (w1-.03, w3-.03), (w0+.03, w3-.03))] for d in (-.113, -.107)])
    # 玻璃门
    F = Face(o[3], o[4])
    z0, z1 = G.DOOR[2], G.DOOR[3]
    box = lambda mat, a, b, c, d, e, f: T.rings(mat, [[F.at(s, z, q) for s, z in ((a, c), (b, c), (b, d), (a, d))] for q in (e, f)])
    box(FRAME, ds0-.01, ds0+.06, z0-.05, z1+.01, -.16, -.04)
    box(FRAME, ds1-.06, ds1+.01, z0-.05, z1+.01, -.16, -.04)
    box(FRAME, ds0+.0595, ds1-.0595, z1-.06, z1+.01, -.16, -.04)
    a, b, c, d = ds0+.066, ds1-.066, z0+.01, z1-.066
    for q in ((a, a+.09, c, d), (b-.09, b, c, d), (a+.0895, b-.0895, c, c+.16), (a+.0895, b-.0895, d-.09, d), (a+.0895, b-.0895, z0+.86, z0+1.02)):
        box(FRAME, *q, -.125, -.080)
    box(GLASS, a+.05, b-.05, c+.05, d-.05, -.106, -.099)
    T.beam(STEEL, F.at(a+.045, z0+.80, -.035), F.at(a+.045, z0+1.65, -.035), .025, .025, up=(1, 0, 0))
    for z in (.90, 1.55):
        T.beam(STEEL, F.at(a+.045, z0+z, -.085), F.at(a+.045, z0+z, -.03), .018, .018)
    T.slab(DARK, [(80.40, G.DOOR[0]), (80.95, G.DOOR[0]), (80.95, G.DOOR[1]), (80.40, G.DOOR[1])], 3.55, G.GFLOOR-.012)      # 门口踏板
    # 门上窄雨棚
    y0, y1_, out_, z0, z1 = G.AWNING
    T.slab(DARK, [(80.76, y0), (80.76, y1_), (80.75-out_, y1_), (80.75-out_, y0)], z0, z1)
    for y in (y0+.15, y1_-.15):
        T.beam(DARK, (80.77, y, z0-.03), (80.75-out_+.1, y, z0-.03), .05, .07)
    # 绿色标识牌：只做牌子
    F = Face((G.XB, G.YN), (G.XB, G.YN-G.STRIP))
    p = lambda a, b: [(a, 6.02-b), (G.STRIP-a, 6.02-b), (G.STRIP-a, 6.02+b), (a, 6.02+b)]
    prism(T, GREEN, F, p(.11, .415), -.004, .028)
    prism(T, WHITE, F, p(.15, .375), .026, .034)
    return S, T, n


# ---------------------------------------------------------------- 字和校徽
def contour(strokes, px):
    """把粗细不一的笔画并成轮廓。返回像素坐标的闭合折线，外圈逆时针（y 往上看）。"""
    P = np.array([p[:2] for s in strokes for p in s], float)
    R = max(p[2] for s in strokes for p in s)+8
    lo, hi = P.min(0)-R, P.max(0)+R
    nx, ny = (np.ceil((hi-lo)/px)).astype(int)+1
    X, Y = np.meshgrid(lo[0]+np.arange(nx)*px, lo[1]+np.arange(ny)*px)
    f = np.full(X.shape, -1e9)
    for s in strokes:
        for a, b in zip(s, s[1:] or s):
            d = np.array(b[:2], float)-a[:2]
            q = max(d@d, 1e-9)
            t = np.clip(((X-a[0])*d[0]+(Y-a[1])*d[1])/q, 0, 1)
            f = np.maximum(f, a[2]+(b[2]-a[2])*t-np.hypot(X-a[0]-d[0]*t, Y-a[1]-d[1]*t))
    b = f > 0
    c = b[:-1, :-1]*8+b[:-1, 1:]*4+b[1:, 1:]*2+b[1:, :-1]*1
    lerp = lambda u, v: -u/(v-u)
    nxt = {}
    case = {1: 'SB', 2: 'BR', 3: 'SR', 4: 'RT', 5: 'STRB', 6: 'BT', 7: 'ST', 8: 'TS', 9: 'TB', 10: 'TRBS', 11: 'TR', 12: 'RS', 13: 'RB', 14: 'BS'}
    for i, j in np.argwhere((c > 0) & (c < 15)):
        p, q, r, s = f[i, j], f[i, j+1], f[i+1, j+1], f[i+1, j]
        at = {'T': lambda: (j+lerp(p, q), i), 'R': lambda: (j+1, i+lerp(q, r)), 'B': lambda: (j+lerp(s, r), i+1), 'S': lambda: (j, i+lerp(p, s))}
        k = case[int(c[i, j])]
        for m in range(0, len(k), 2):
            u, v = ((round(float(x), 4), round(float(y), 4)) for x, y in (at[k[m]](), at[k[m+1]]()))
            nxt.setdefault(u, []).append(v)
    loops = []
    while nxt:
        cur, l = next(iter(nxt)), []
        while cur in nxt:
            l.append(cur)
            n = nxt[cur].pop()
            if not nxt[cur]:
                del nxt[cur]
            cur = n
        if len(l) > 8:
            l = np.array(l)
            for _ in range(2):
                l = (np.roll(l, 1, 0)+2*l+np.roll(l, -1, 0))/4
            loops.append(simplify(l*px+lo, .55))
    return [l for l in loops if len(l) > 3 and abs(turn(l)) > 40]


def turn(p):
    x, y = p[:, 0], p[:, 1]
    return float((x*np.roll(y, -1)-np.roll(x, -1)*y).sum()/2)


def simplify(p, e):
    def rec(a, b):
        if b-a < 2:
            return []
        d = q[b]-q[a]
        m = np.hypot(*d)
        r = q[a+1:b]-q[a]
        h = np.abs(d[0]*r[:, 1]-d[1]*r[:, 0])/m if m > 1e-9 else np.hypot(r[:, 0], r[:, 1])
        i = int(h.argmax())
        return [] if h[i] < e else rec(a, a+1+i)+[a+1+i]+rec(a+1+i, b)
    k = int(np.hypot(*(p-p[0]).T).argmax())
    q = np.vstack([p, p[:1]])
    return p[[0]+rec(0, k)+[k]+rec(k, len(p)-1)]


def plate(S, mat, loops, place, d0, d1):
    """闭合折线（可带孔）做成薄片。place(x, y, d) → 局部坐标。"""
    pts, edges = [], []
    for l in loops:
        k, n = len(pts), len(l)
        pts += [Vector((float(p[0]), float(p[1]))) for p in l]
        edges += [(k+i, k+(i+1) % n) for i in range(n)]
    v, _, f, *_ = delaunay_2d_cdt(pts, edges, [], 0, 1e-7)

    def odd(x, y):
        n = 0
        for a, b in edges:
            a, b = pts[a], pts[b]
            if (a.y > y) != (b.y > y) and x < (b.x-a.x)*(y-a.y)/(b.y-a.y)+a.x:
                n += 1
        return n % 2 == 1
    keep = []
    for t in f:
        c = sum((v[i] for i in t), Vector((0, 0)))/len(t)
        a, b, d = (v[i] for i in t[:3])
        z = (b-a).cross(d-a)
        if abs(z) > 1e-10 and odd(c.x, c.y):
            keep.append(tuple(t) if z > 0 else tuple(t)[::-1])
    used = sorted({i for t in keep for i in t})
    m = {i: k for k, i in enumerate(used)}
    n = len(used)
    e = {(a, b) for t in keep for a, b in zip(t, t[1:]+t[:1])}
    vs = [place(v[i].x, v[i].y, d) for d in (d0, d1) for i in used]
    fs = [tuple(m[i] for i in t)[::-1] for t in keep]+[tuple(m[i]+n for i in t) for t in keep]
    fs += [(m[a], m[b], m[b]+n, m[a]+n) for a, b in e if (b, a) not in e]
    S.add(mat, vs, fs)
    up = list(range(n))                                       # 每一片不相连的笔画给一个钉脚位置：最大三角形的中心

    def root(i):
        while up[i] != i:
            up[i] = up[up[i]]
            i = up[i]
        return i
    for t in keep:
        for i in t[1:]:
            up[root(m[i])] = root(m[t[0]])
    best = {}
    for t in keep:
        a, b, c = (v[i] for i in t[:3])
        q = (abs((b-a).cross(c-a)), tuple((a+b+c)/3))
        k = root(m[t[0]])
        best[k] = max(best.get(k, q), q)
    return [q[1] for q in best.values()]


def pins(S, at, place):
    for x, y in at:
        S.rings(STEEL, [[place(x+a, y+b, d) for a, b in ((-.006, -.006), (.006, -.006), (.006, .006), (-.006, .006))] for d in (-.012, .02)])


def word(S, mat, body, font, size, place, d0, d1, wide=1.):
    """字体写的字，字心在原点。"""
    c = bpy.data.curves.new('字', 'FONT')
    c.body, c.font, c.size, c.align_x, c.align_y, c.resolution_u, c.fill_mode = body, bpy.data.fonts.load('C:/Windows/Fonts/'+font, check_existing=True), size, 'CENTER', 'CENTER', 4, 'FRONT'
    o = bpy.data.objects.new('字', c)
    s = bpy.data.scenes.get('写字') or bpy.data.scenes.new('写字')
    s.collection.objects.link(o)
    s.view_layers[0].update()
    me = bpy.data.meshes.new_from_object(o.evaluated_get(s.view_layers[0].depsgraph))
    co = [v.co.copy() for v in me.vertices]
    key = lambda i: (round(co[i].x, 5), round(co[i].y, 5))
    count, nb = {}, {}
    for p in me.polygons:
        v = list(p.vertices)
        for a, b in zip(v, v[1:]+v[:1]):
            count[(key(a), key(b))] = count.get((key(a), key(b)), 0)+1
    for a, b in count:
        if (b, a) not in count and a != b:
            nb[a] = b
    loops = []
    while nb:
        cur = next(iter(nb))
        l = []
        while cur in nb:
            l.append(cur)
            cur = nb.pop(cur)
        if len(l) > 3:
            loops.append(l)
    x = [p[0] for l in loops for p in l]
    y = [p[1] for l in loops for p in l]
    cx, cy = (min(x)+max(x))/2, (min(y)+max(y))/2
    loops = [q for q in (tidy([((p[0]-cx)*wide, p[1]-cy) for p in l], size*.008) for l in loops) if len(q) > 2]
    at = plate(S, mat, loops, place, d0, d1)
    bpy.data.objects.remove(o)
    bpy.data.curves.remove(c)
    bpy.data.meshes.remove(me)
    return at


def letters():
    """正面金字和北墩背面红字，厚 5 cm，离墙留 1 cm，由短钉连着。"""
    gold, red = Shape(), Shape()
    n = G.outline('N')
    F = Face(n[4], n[5])                                      # 东斜面：喉部 → 折线
    for k, (top, strokes) in G.GOLD.items():
        put = lambda x, y, d, t=top: F.at(F.w-(G.GOLD_S0-x), t+y, d)
        pins(gold, plate(gold, GOLD, [[(x/600, -y/600) for x, y in l] for l in contour(strokes, 2.)], put, .012, .062), put)
    F = Face(n[2], n[3])                                      # 西斜面：折线 → 喉部
    w, h = G.RED_SIZE
    for r, pair in enumerate(G.MOTTO):
        for c, ch in enumerate(pair):
            s, z = G.RED_COLS[c], G.RED_ROWS[r]
            put = lambda x, y, d: F.at(s+x, z+y, d)
            if ch in G.RED:
                cx, cy = G.RED_AT[ch]
                at = plate(red, RED, [[((x-cx)/456, -(y-cy)/600) for x, y in l] for l in contour(G.RED[ch], 2.)], put, .012, .052)
            else:
                at = word(red, RED, ch, 'SIMLI.TTF', .60, put, .012, .052, 1.32)
            pins(red, at, put)
    return gold, red


def badge():
    S = Shape()
    o = G.outline('S')
    F = Face(o[2], o[3])
    B = G.BADGE
    R = B['r']
    put = lambda x, y, d: F.at(B['s']+x, B['z']+y, d)
    disc = lambda r, n=72: [(r*cos(2*pi*k/n), r*sin(2*pi*k/n)) for k in range(n)]
    S.rings(MAROON, [[put(x*k, y*k, d) for x, y in disc(R)] for d, k in ((-.004, .985), (.045, .985), (.052, 1.), (.066, 1.), (.072, .99))])
    f = .072
    for a, b in (G.BADGE_RINGS['白外圈'], G.BADGE_RINGS['白内圈']):
        n = 72
        r = [[put(x, y, d) for x, y in disc(R*q, n)] for q, d in ((a, f-.003), (b, f-.003), (b, f+.006), (a, f+.006))]
        S.add(WHITE, [p for q in r for p in q], [(i*n+j, i*n+(j+1) % n, ((i+1) % 4)*n+(j+1) % n, ((i+1) % 4)*n+j) for i in range(4) for j in range(n)])
    S.rings(WHITE, [[put(x, y, d) for x, y in disc(R*G.BADGE_RINGS['白底'])] for d in (f-.003, f+.005)])
    q = lambda x, y, d: put((x-610)/1244, -(y-697)/1244, d)
    for p in G.GLYPH_RED:
        plate(S, MAROON, [p], q, f+.002, f+.011)
    for l in contour_groups(G.GLYPH_WHITE):
        plate(S, WHITE, l, q, f+.008, f+.015)
    for ch, a, out in [(c, a, 1) for c, a in G.BADGE_TEXT]+[(c, a, -1) for c, a in G.BADGE_YEAR]:
        t = radians(a)
        u = (sin(t)*out, -cos(t)*out)                         # 字的右方向
        v = (cos(t)*out, sin(t)*out)
        r = R*(.822 if out > 0 else .815)
        word(S, WHITE, ch, 'STXINGKA.TTF', .185 if not ch.isdigit() else .165, lambda x, y, d: put(r*cos(t)+u[0]*x+v[0]*y, r*sin(t)+u[1]*x+v[1]*y, d), f-.003, f+.006)
    for a in G.STARS:
        t = radians(a)
        plate(S, WHITE, [[(R*.815*cos(t)+x, R*.815*sin(t)+y) for x, y in G.sstar(.066)]], put, f-.003, f+.006)
    return S


def contour_groups(strokes):
    """白线各自成片，不相连的分开做；同一片里的孔跟着外圈走。"""
    loops = contour(strokes, 2.5)
    outer = [l for l in loops if turn(l) > 0] if sum(turn(l) for l in loops) > 0 else [l for l in loops if turn(l) < 0]
    rest = [l for l in loops if not any(l is k for k in outer)]

    def has(o, p):
        n = 0
        for a, b in zip(o, np.roll(o, -1, 0)):
            if (a[1] > p[1]) != (b[1] > p[1]) and p[0] < (b[0]-a[0])*(p[1]-a[1])/(b[1]-a[1])+a[0]:
                n += 1
        return n % 2 == 1
    return [[o]+[h for h in rest if has(o, h[0])] for o in outer]


# ---------------------------------------------------------------- 景石
PEAKS = [(1.62, .55, 2.9, .10), (1.18, .52, 2.3, .45), (.78, .50, 2.6, .80), (.42, .42, 1.9, .25), (.12, .34, 2.2, .60)]      # 各层山形：谷底高、峰高、峰距、错位


def boulder(ground):
    """一块长石：顶边照 IMG_7453 的天际线，正面起伏成层层山脊，背面粗糙。"""
    ys, zs = zip(*G.RIDGE)
    st = list(np.linspace(ys[0]+.02, ys[-1]-.02, 170))
    x0, x1 = G.STONE_X
    n = 64
    f = lambda y: float(np.interp(y, ys, zs))
    v, face = [], []
    for y in st:
        t = (y-ys[0])/(ys[-1]-ys[0])
        plump = min(1, sin(pi*t)**.42+.05)                    # 两头收窄
        cx = (x0+x1)/2-.10*sin(2.2*y)
        a = (x1-x0)/2*plump*(1+.07*noise.noise(Vector((y*.8, 3.1, 0))))
        base = 3.60
        H = f(y)-base
        for j in range(n):
            q = pi*j/(n-1)                                    # 从街面脚往上翻到背面脚
            cs, sn = cos(q), sin(q)
            lx = a*(1 if cs > 0 else -1)*abs(cs)**.80
            h = H*max(sn, 0)**.55
            p = Vector((lx*.9, y*.9, h*1.3))
            d = .09*noise.noise(p*1.1)+.03*noise.noise(p*2.7+Vector((7, 1, 3)))
            if cs > -.2:                                      # 正面是一层层叠着的山形，每一层的上沿是一串尖峰，越往下越靠前（xd01）
                for i, (b0, amp, wave, off) in enumerate(PEAKS):
                    g = (y/wave+off+.12*noise.noise(Vector((y*.9, i*3.7, 0)))) % 1
                    top = b0+amp*(1-abs(2*g-1))**1.25+.05*noise.noise(Vector((y*3, i, 2)))
                    e = max(0., min(1., (top-h)/.055+.5))
                    d += .095*e*e*(3-2*e)-.020
            else:
                d += .05*noise.noise(p*5.3)
            k = Vector((cs, 0, sn*.55))
            v.append((cx+lx+k.x*d, y+.06*noise.noise(p*1.7+Vector((0, 9, 0)))*(1 if 0 < t < 1 else 0), base+h+k.z*d*(1 if h > .2 else 0)))
    r = len(st)
    for i in range(r-1):
        for j in range(n-1):
            a = i*n+j
            face += [(a, a+1, a+n+1), (a, a+n+1, a+n)] if (i+j) % 2 else [(a, a+1, a+n), (a+1, a+n+1, a+n)]
        face.append((i*n+n-1, i*n, (i+1)*n, (i+1)*n+n-1))     # 底
    for i, s in ((0, 1), (r-1, -1)):                           # 两头收口
        k = len(v)
        c = np.mean(v[i*n:(i+1)*n], 0)
        v.append((float(c[0]), float(c[1])-s*.10, float(c[2])))
        for j in range(n):
            a, b = i*n+j, i*n+(j+1) % n
            face.append((a, b, k)[::-1] if s > 0 else (a, b, k))
    S = Shape()
    S.add(BOULDER, v, face, True)
    return S


# ---------------------------------------------------------------- 矮墙、花池、伸缩门、闸机、防撞柱
def store():
    """矮墙：伸缩门的收纳仓，两头各开一个口。"""
    S = Shape()
    W = G.WALL
    (xa, xb), (ta, tb), (fa, fb), z1 = W['x'], W['top'], W['foot'], W['z']
    w, zs, deep = W['slot']
    zg = 3.90
    lean = (fa-ta)/(z1-zg)
    end = lambda z, side: (fa-lean*(z-zg)) if side < 0 else (fb+lean*(z-zg))
    c, z0 = .025, 3.30
    x0, x1 = xa+c, xb-c
    m0, m1 = G.GATE_X-w/2, G.GATE_X+w/2
    S.slab(JOINT, [(x0, fa+deep), (x1, fa+deep), (x1, fb-deep), (x0, fb-deep)], z0, z1-.01)
    for s in (-1, 1):
        inner = fa+deep-.01 if s < 0 else fb-deep+.01
        block = lambda a, b, p, q: S.rings(JOINT, [[(a, end(z, s)-s*c, z), (b, end(z, s)-s*c, z), (b, inner, z), (a, inner, z)] for z in (p, q)])
        block(x0+.0005, m0, z0, z1-.0105)
        block(m1, x1-.0005, z0, z1-.0105)
        block(m0+.0005, m1-.0005, zs, z1-.011)
        S.slab(VOID, [(m0+.001, inner-s*.0), (m1-.001, inner), (m1-.001, inner-s*.02), (m0+.001, inner-s*.02)], z0, zs+.01)
        F = Face((xa, fa), (xb, fa), lean) if s < 0 else Face((xb, fb), (xa, fb), lean)
        hole = (m0-xa, m1-xa) if s < 0 else (xb-m1, xb-m0)
        tiles(S, STONE, F, [0, hole[0], hole[1], F.w], [3.52, 4.47, 5.07, zs, z1-.03], holes=[(*hole, 0, zs)])
    k = lean
    for x, y0, y1 in ((xb, ta, tb), (xa, tb, ta)):
        F = Face((x, y0), (x, y1))
        q = abs(fa-ta)
        cuts = [(-1, -k, -(q+k*zg)), (1, -k, F.w-q-k*zg)]
        tiles(S, STONE, F, span(0, F.w, 1.0), [3.52, 4.47, 5.07, 5.67, z1-.03], cuts)
    for a, b in zip(span(ta, tb, 1.0), span(ta, tb, 1.0)[1:]):  # 压顶石
        S.slab(STONE, [(xa, a+.004), (xb, a+.004), (xb, b-.004), (xa, b-.004)], z1-.03, z1)
    return S


def carpet(S, mat, x0, x1, ys, top, dz):
    """顺着地面起伏的薄板：底在地面下 0.12，顶高 dz。"""
    S.rings(mat, [[(x0, y, top(x0, y)-.12), (x1, y, top(x1, y)-.12), (x1, y, top(x1, y)+dz), (x0, y, top(x0, y)+dz)] for y in ys])


def planter(ground):
    S = Shape()
    x0, x1, y0, y1 = G.PLANTER
    r = G.RIM
    ys = [y0+r]+[y for y in np.arange(-36, -26.6, 1.5)]+[y1-r]
    e = .0006
    carpet(S, BAND, x1-r, x1, [y0]+ys+[y1], ground, .040)
    carpet(S, BAND, x0, x1-r-e, [y0, y0+r], ground, .040)
    carpet(S, BAND, x0, x1-r-e, [y1-r, y1], ground, .040)
    carpet(S, SOIL, x0+.004, x1-r-e, [y0+r+e]+ys[1:-1]+[y1-r-e], ground, .025)
    return S


def folding(ground, k):
    """伸缩门：一道机头加若干拱形架和交叉杆，关着。"""
    S = Shape()
    head, end, s = G.GATES[k]
    X = G.GATE_X
    w, d, h = G.HEAD
    a = head+s*w
    z = ground(X, a)
    y0, y1 = sorted((head, a))
    q = lambda x0, x1, g=0: [(x0, y0+g), (x1, y0+g), (x1, y1-g), (x0, y1-g)]
    S.slab(BLACK, q(X-d/2+.01, X+d/2-.01, .01), z+.03, z+.20)
    S.slab(METAL, q(X-d/2, X+d/2), z+.195, z+h)
    S.slab(SCREEN, q(X+d/2-.005, X+d/2+.008, .04), z+h-.34, z+h-.10)
    S.slab(SCREEN, q(X-d/2-.008, X-d/2+.005, .04), z+h-.34, z+h-.10)
    S.slab(BLACK, q(X+d/2-.005, X+d/2+.006, .11), z+.62, z+.76)
    S.slab(BLACK, q(X-d/2+.02, X+d/2-.02, .05), z+h-.005, z+h+.05)
    for x in (X-d/2+.08, X+d/2-.08):
        for y in (y0+.08, y1-.08):
            S.rings(BLACK, [[(x+t, y+.045*cos(2*pi*i/12), z+.045+.045*sin(2*pi*i/12)) for i in range(12)] for t in (-.02, .02)])
    n = max(2, round(abs(end-a)/G.PITCH))
    ys = [a+s*(.10+(abs(end-a)-.10)*i/n) for i in range(n+1)]
    g = .19
    H = G.ARCH
    for i, y in enumerate(ys):
        zz = ground(X, y)
        arc = [(X-g, y, zz+.09), (X-g, y, zz+H-.17)]+[(X-g*cos(t), y, zz+H-.17+.17*sin(t)) for t in np.linspace(.35, pi-.35, 6)]+[(X+g, y, zz+H-.17), (X+g, y, zz+.09)]
        S.tube(STEEL, arc, .020, 8)
        S.beam(STEEL, (X-g, y, zz+.22), (X+g, y, zz+.22), .02, .02)
        for x in (X-g, X+g):
            S.rings(BLACK, [[(x+t, y+.05*cos(2*pi*j/12), zz+.05+.05*sin(2*pi*j/12)) for j in range(12)] for t in (-.015, .015)])
            if i < n:
                b = ys[i+1]
                zb = ground(X, b)
                for p, r in ((.30, .72), (.72, 1.14)):          # 交叉杆，两根错开 1 cm、上下两层错开 2 mm，免得同面
                    o = (.012 if x < X else -.012)*(1 if p < .5 else 1.17)
                    S.beam(STEEL, (x+o, y, zz+p), (x+o, b, zb+r), .028, .007, up=(1, 0, 0))
                    S.beam(STEEL, (x-o*.2, y, zz+r), (x-o*.2, b, zb+p), .028, .007, up=(1, 0, 0))
    S.beam(STEEL, (X, a-s*.01, ground(X, a)+.22), (X, ys[0], ground(X, ys[0])+.22), .03, .03)      # 机头连第一架
    return S, n+1


def turnstiles(ground):
    S = Shape()
    x0, x1 = G.POSTX
    for i, y in enumerate(G.POSTS):
        z = ground((x0+x1)/2, y)
        w = G.POSTW/2
        ring = lambda a, b, g, z: [(a+g, y-b+g, z), ((x0+x1)-a-g, y-b+g, z), ((x0+x1)-a-g, y+b-g, z), (a+g, y+b-g, z)]
        S.rings(STEEL, [ring(x0, w, .0, z-.10), ring(x0, w, .0, z+G.POSTH-.04), ring(x0, w, .015, z+G.POSTH)])
        S.rings(BLACK, [ring(x0+.10, w, .02, z+G.POSTH-.004), ring(x0+.10, w, .025, z+G.POSTH+.006)])
        for x, s in ((x0+.10, -1), (x1-.10, 1)):               # 两头各一块人脸屏，朝外
            S.tube(DARK, [(x, y, z+G.POSTH-.01), (x, y, z+G.POSTH+.16)], .016, 10)
            S.rings(BLACK, [[(x+s*(d+b*-.25), y+a, z+G.POSTH+.13+b) for a, b in ((-.065, 0), (.065, 0), (.065, .27), (-.065, .27))] for d in (-.012, .014)])
        for q in (-1, 1):                                     # 玻璃翼，收着
            if (i == 0 and q > 0) or (i == len(G.POSTS)-1 and q < 0):
                continue
            xm = (x0+x1)/2
            S.box(GLASS, (xm, y+q*w), (1, 0), (-.006, .006), (-.02, .12) if q > 0 else (-.12, .02), (z+.32, z+.90))
    return S


def bollards(ground):
    S = Shape()
    B = G.BOLLARDS
    r, h = B['r'], B['h']
    for i in range(B['n']):
        x, y = B['x'], B['y0']+B['step']*i
        z = ground(x, y)
        S.lathe(BLACK, (x, y, z), [(r+.055, -.04), (r+.055, .006), (r+.01, .014)], 24)
        S.lathe(STEEL, (x, y, z), [(r, .010), (r, h-.115)], 24)
        S.lathe(ORANGE, (x, y, z), [(r+.003, h-.118), (r+.003, h-.045)], 24)
        S.lathe(WHITE, (x, y, z), [(r+.001, h-.048), (r+.001, h-.022)], 24)
        S.lathe(STEEL, (x, y, z), [(r, h-.025), (r, h-.006), (r-.012, h)], 24)
    return S


def stations():
    """慢行道顺街方向的断点。"""
    lo, hi = G.ENDS
    r = G.RAMP
    return [lo+.02, lo+r/4, lo+r/2, lo+r*3/4, lo+r]+[float(y) for y in np.arange(lo+r+1.2, hi-r-.6, 1.5)]+[hi-r, hi-r*3/4, hi-r/2, hi-r/4, hi-.02]


def lane(ground):
    """铺地外边、窄红带、浅灰石条、慢行道、路缘石：一整块压在原路面上的薄板，路面没有动。ground 是顶面标高，两头放坡。"""
    e = G.BANDS
    xs = [G.ROAD, *e]
    mats = [PAVE, REDWAY, BAND, REDWAY, CURB]
    lo, hi = G.ENDS
    ys = stations()
    n, m = len(xs), len(ys)
    v = [(x, y, ground(x, y)) for y in ys for x in xs]+[(x, y, road(y)-.10) for y in ys for x in xs]
    k = n*m
    f, mat = [], []
    for j in range(m-1):
        for i in range(n-1):
            a = j*n+i
            f += [(a, a+1, a+n+1, a+n), (k+a, k+a+n, k+a+n+1, k+a+1)]
            mat += [mats[i]]*2
        a, b = j*n, j*n+n-1
        f += [(a, a+n, k+a+n, k+a), (b, k+b, k+b+n, b+n)]
        mat += [PAVE, CURB]
    for i in range(n-1):
        b = (m-1)*n
        f += [(i, k+i, k+i+1, i+1), (b+i, b+i+1, k+b+i+1, k+b+i)]
        mat += [mats[i]]*2
    S = Shape()
    S.names = list(dict.fromkeys(mats))
    S.v, S.f, S.m, S.smooth = v, [list(q) for q in f], [S.names.index(q) for q in mat], [False]*len(f)
    assert L.volume(v, f) > 0
    return S


ROADZ = []                                                    # 原路面西边各点（y, z），由 campus_0_7_0.py 填


def road(y):
    a, b = zip(*ROADZ)
    return float(np.interp(y, a, b))
