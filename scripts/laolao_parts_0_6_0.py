"""劳劳亭花园的网格工具、材质、亭子和石头，由 campus_0_6_0.py 调用。

亭子尺寸：柱距 3.0 m 由 A10 前柱、后柱的比例得出；其余高度按 C03（几乎正对南面）以柱距换算，视线从露台往上看：檐口瓦面中段约 3.4 m、翼角 3.7 m、角尖 4.2 m、宝顶 6.0 m。
"""
from math import atan2, ceil, cos, floor, hypot, pi, radians, sin
import random

import bpy
import numpy as np
from mathutils import Matrix, Vector, noise

from campus_0_3_0 import M
import laolao_plan_0_6_0 as G
import stream_v6_9_2 as V

UV, PITCH = V.UV, V.PITCH

REDWOOD, TILE, DARKTILE, GOLD, PLAQUE = 'CC_木_亭子红褐', 'CC_瓦_青灰筒瓦', 'CC_瓦_青灰屋脊', 'CC_涂料_字金', 'CC_木_匾额黑漆'
ROCK, ROCK2, PEBBLE, CEMENT, SETT, FLAG = 'CC_石材_黄褐叠石', 'CC_石材_青灰叠石', 'CC_石材_卵石', 'CC_水泥_池边', 'CC_石材_小方石路面', 'CC_石材_天然石板'
DECKING, FASCIA, RAILWOOD, POST = 'CC_木_塑木地板', 'CC_木_塑木封边', 'CC_木_桥栏深褐', 'CC_木_矮桩红褐'
WATER, FALL, CHAIN, RING, SIGN, GREYDECK = 'CC_水_花园池水', 'CC_水_跌水', 'CC_专项_白链', 'CC_专项_救生圈橙红', 'CC_专项_警示牌黄', 'CC_木_露台灰褐'
CONCRETE, GRANITE, WEAVE = 'CC_混凝土_人防口', 'CC_石材_石台花岗岩', 'CC_专项_编织椅面'
SOIL, LAWN, ASPHALT = 'JX_专项_院子种植土', '场地_草坪', '场地_道路'
LAMP, SHADE, STEEL, KERB, POT = 'JX_金属_灯柱深灰蓝', 'ST_涂料_石膏_暖白', 'ST_金属_南立面_拉丝不锈钢', 'JX_石材_池边浅灰', 'ST_涂料_石膏_暖白'


# ---------------------------------------------------------------- 材质
def materials():
    link = lambda nt, a, b: nt.links.new(a, b)

    def new(name, rgb, rough, metal=0., why='照片目测'):
        m = bpy.data.materials.new(name)
        assert m.name == name, m.name
        m.use_nodes = True
        nt = m.node_tree
        p = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
        p.inputs['Base Color'].default_value = (*rgb, 1)
        p.inputs['Roughness'].default_value, p.inputs['Metallic'].default_value = rough, metal
        m.diffuse_color, m.roughness = (*rgb, 1), rough
        m['依据'], m['未核实'] = why, '颜色由照片目测，没有引擎贴图'
        uv, s = nt.nodes.new('ShaderNodeUVMap'), nt.nodes.new('ShaderNodeMapping')
        uv.uv_map = UV
        s.inputs['Scale'].default_value = (PITCH,)*3
        link(nt, uv.outputs[0], s.inputs[0])
        return m, nt, p, s

    def mottle(q, size, a, b, bump=.0, stretch=(1, 1, 1), detail=6):
        m, nt, p, s = q
        t, r = nt.nodes.new('ShaderNodeTexNoise'), nt.nodes.new('ShaderNodeValToRGB')
        k = nt.nodes.new('ShaderNodeMapping')
        k.inputs['Scale'].default_value = stretch
        t.inputs['Scale'].default_value, t.inputs['Detail'].default_value = 1/size, detail
        r.color_ramp.elements[0].position, r.color_ramp.elements[1].position = .32, .70
        r.color_ramp.elements[0].color, r.color_ramp.elements[1].color = (*a, 1), (*b, 1)
        link(nt, s.outputs[0], k.inputs[0])
        link(nt, k.outputs[0], t.inputs['Vector'])
        link(nt, t.outputs[0], r.inputs[0])
        link(nt, r.outputs[0], p.inputs['Base Color'])
        if bump:
            n = nt.nodes.new('ShaderNodeBump')
            n.inputs['Strength'].default_value, n.inputs['Distance'].default_value = .7, bump
            link(nt, t.outputs[0], n.inputs['Height'])
            link(nt, n.outputs[0], p.inputs['Normal'])

    def brick(q, w, h, gap, a, b, mortar, deep, offset=.5):
        m, nt, p, s = q
        t, n = nt.nodes.new('ShaderNodeTexBrick'), nt.nodes.new('ShaderNodeBump')
        t.offset = offset
        for k, v in (('Color1', (*a, 1)), ('Color2', (*b, 1)), ('Mortar', (*mortar, 1)), ('Scale', 1.), ('Mortar Size', gap), ('Mortar Smooth', .25), ('Brick Width', w), ('Row Height', h)):
            t.inputs[k].default_value = v
        n.inputs['Strength'].default_value, n.inputs['Distance'].default_value, n.invert = .8, deep, True
        link(nt, s.outputs[0], t.inputs[0])
        link(nt, t.outputs[0], p.inputs['Base Color'])
        link(nt, t.outputs[1], n.inputs['Height'])
        link(nt, n.outputs[0], p.inputs['Normal'])

    mottle(new(REDWOOD, (.27, .075, .028), .38), .22, (.20, .050, .020), (.33, .100, .038), stretch=(1, 1, .12))
    mottle(new(TILE, (.105, .112, .12), .72), .10, (.075, .080, .088), (.15, .158, .165))
    new(DARKTILE, (.062, .067, .073), .6)
    new(GOLD, (.62, .40, .08), .35, .6)
    new(PLAQUE, (.012, .012, .013), .28)
    mottle(new(ROCK, (.40, .275, .165), .9), .34, (.19, .125, .075), (.54, .40, .255), .07, (.7, .7, 3.6))
    mottle(new(ROCK2, (.23, .215, .195), .9), .36, (.085, .080, .074), (.38, .355, .32), .07, (.7, .7, 3.6))
    mottle(new(PEBBLE, (.42, .37, .31), .6), .16, (.24, .19, .155), (.60, .555, .49), detail=1)
    mottle(new(CEMENT, (.56, .545, .51), .85), .7, (.46, .445, .41), (.64, .625, .59), .004)
    brick(new(SETT, (.36, .345, .315), .9), .20, .20, .022, (.30, .285, .255), (.215, .20, .18), (.085, .075, .06), .02, .35)
    mottle(new(FLAG, (.37, .315, .245), .88), .5, (.27, .225, .17), (.46, .40, .315), .012)
    mottle(new(DECKING, (.145, .092, .072), .65), .2, (.120, .074, .058), (.175, .112, .088), stretch=(1, .1, 1))
    new(FASCIA, (.165, .085, .062), .6)
    new(RAILWOOD, (.078, .061, .051), .5)
    mottle(new(POST, (.135, .045, .026), .5), .15, (.095, .030, .018), (.17, .060, .034), stretch=(1, 1, .15))
    m, nt, p, s = new(WATER, (.10, .125, .055), .05)
    p.inputs['Transmission Weight'].default_value, p.inputs['IOR'].default_value = .45, 1.33
    m.diffuse_color = (.10, .13, .06, .8)
    m, nt, p, s = new(FALL, (.82, .86, .88), .18)
    t, r, k = (nt.nodes.new('ShaderNode'+q) for q in ('TexNoise', 'ValToRGB', 'Mapping'))      # 竖向水纹
    k.inputs['Scale'].default_value = (26, 26, 1.1)
    k.inputs['Scale'].default_value[1] = 1.1
    t.inputs['Scale'].default_value, t.inputs['Detail'].default_value = 1., 4
    r.color_ramp.elements[0].position, r.color_ramp.elements[1].position = .46, .66
    r.color_ramp.elements[0].color, r.color_ramp.elements[1].color = (.03, .03, .03, 1), (.85, .85, .85, 1)
    link(nt, s.outputs[0], k.inputs[0])
    link(nt, k.outputs[0], t.inputs['Vector'])
    link(nt, t.outputs[0], r.inputs[0])
    link(nt, r.outputs[0], p.inputs['Alpha'])
    m.diffuse_color = (.85, .9, .92, .42)
    new(CHAIN, (.70, .70, .68), .45)
    new(RING, (.72, .085, .025), .5)
    new(SIGN, (.72, .50, .03), .4)
    mottle(new(GREYDECK, (.17, .145, .13), .7), .2, (.135, .113, .10), (.205, .178, .16), stretch=(.1, 1, 1))
    mottle(new(CONCRETE, (.215, .22, .23), .85), .8, (.18, .185, .195), (.25, .255, .265))
    mottle(new(GRANITE, (.44, .44, .425), .75), .06, (.36, .36, .35), (.51, .51, .495))
    new(WEAVE, (.33, .245, .165), .7)


# ---------------------------------------------------------------- 网格
class Shape:
    """顶点、面、材质三张表，每个部件都是封闭体。"""

    def __init__(self):
        self.v, self.f, self.m, self.names, self.smooth = [], [], [], [], []

    def add(self, mat, verts, faces, smooth=False):
        if mat not in self.names:
            self.names.append(mat)
        k, s = len(self.v), self.names.index(mat)
        if volume(verts, faces) < 0:                          # 一次加一个封闭体，朝里就翻过来
            faces = [tuple(f)[::-1] for f in faces]
        self.v += [tuple(p) for p in verts]
        self.f += [[k+i for i in f] for f in faces]
        self.m += [s]*len(faces)
        self.smooth += [smooth]*len(faces)

    def rings(self, mat, rings, smooth=False, caps=True):
        """一摞点数相同的环，首尾封口。环按从轴向前看逆时针排。"""
        n, vs, fs = len(rings[0]), [], []
        for r in rings:
            vs += r
        for i in range(len(rings)-1):
            for j in range(n):
                a, b = i*n+j, i*n+(j+1) % n
                fs.append((a, b, b+n, a+n))
        if caps:
            fs += [tuple(range(n))[::-1], tuple(range((len(rings)-1)*n, len(rings)*n))]
        self.add(mat, vs, fs, smooth)

    def slab(self, mat, ring, z0, z1):
        if G_area(ring) < 0:
            ring = ring[::-1]
        f, g = [z if callable(z) else (lambda x, y, z=z: z) for z in (z0, z1)]
        self.rings(mat, [[(x, y, f(x, y)) for x, y in ring], [(x, y, g(x, y)) for x, y in ring]])

    def box(self, mat, o, u, s, d, z):
        """沿 u 方向的盒子：s 顺着、d 往左、z 往上，各是一对数。"""
        L = hypot(*u)
        u = (u[0]/L, u[1]/L)
        at = lambda a, b: (o[0]+u[0]*a-u[1]*b, o[1]+u[1]*a+u[0]*b)
        self.slab(mat, [at(s[0], d[0]), at(s[1], d[0]), at(s[1], d[1]), at(s[0], d[1])], *z)

    def beam(self, mat, a, b, w, h, up=(0, 0, 1)):
        a, b = Vector(a), Vector(b)
        t = (b-a).normalized()
        x = t.cross(Vector(up)).normalized()*w/2
        y = x.cross(t).normalized()*h/2
        self.rings(mat, [[tuple(p+s*x+q*y) for s, q in ((-1, -1), (1, -1), (1, 1), (-1, 1))] for p in (a, b)])

    def tube(self, mat, pts, r, n=8, smooth=True):
        """圆管。r 可以是一个数，也可以每点一个。"""
        pts = [Vector(p) for p in pts]
        rs = r if isinstance(r, (list, tuple)) else [r]*len(pts)
        out, x = [], None
        for i, p in enumerate(pts):
            t = (pts[min(i+1, len(pts)-1)]-pts[max(i-1, 0)]).normalized()
            if x is None:
                x = t.cross(Vector((0, 0, 1)))
                x = x if x.length > .1 else Vector((1, 0, 0))
            x = (x-t*x.dot(t)).normalized()
            y = t.cross(x)
            out.append([tuple(p+rs[i]*(cos(2*pi*k/n)*x+sin(2*pi*k/n)*y)) for k in range(n)])
        self.rings(mat, out, smooth)

    def lathe(self, mat, at, prof, n=16, smooth=True):
        self.rings(mat, [[(at[0]+r*cos(2*pi*k/n), at[1]+r*sin(2*pi*k/n), at[2]+z) for k in range(n)] for r, z in prof], smooth)

    def merge(self, other, T=None):
        k = len(self.v)
        self.v += [tuple(T@Vector(p)) if T else p for p in other.v]
        self.f += [[k+i for i in f] for f in other.f]
        for s, q in zip(other.m, other.smooth):
            n = other.names[s]
            if n not in self.names:
                self.names.append(n)
            self.m.append(self.names.index(n))
            self.smooth.append(q)

    def mesh(self, name, origin=(0, 0, 0)):
        me = bpy.data.meshes.new(name)
        co = np.array(self.v, float)-np.array(origin)
        me.from_pydata(co.tolist(), [], self.f)
        for n in self.names:
            me.materials.append(bpy.data.materials[n])
        me.polygons.foreach_set('material_index', self.m)
        me.polygons.foreach_set('use_smooth', self.smooth)
        me.update()
        box_uv(me, co+np.array(origin))
        return me


def volume(verts, faces):
    o = Vector(verts[0])
    v = [Vector(p)-o for p in verts]
    return sum(v[f[0]].dot(v[f[i]].cross(v[f[i+1]])) for f in faces for i in range(1, len(f)-1))


def mitre(a, b, c, d, e=.0006):
    """收边条的一段：外边 a→b、内边 d→c，两头各让 0.6 mm，免得斜接面重合。"""
    k = lambda p, q: (p[0]+(q[0]-p[0])*e/hypot(q[0]-p[0], q[1]-p[1]), p[1]+(q[1]-p[1])*e/hypot(q[0]-p[0], q[1]-p[1]))
    return [k(a, b), k(b, a), k(c, d), k(d, c)]


def G_area(r):
    return sum(a[0]*b[1]-b[0]*a[1] for a, b in zip(r, list(r[1:])+[r[0]]))/2


def box_uv(me, co):
    """按面的主轴投影，1 个 UV 单位是 PITCH 米。"""
    n = np.empty(len(me.polygons)*3)
    me.polygons.foreach_get('normal', n)
    ax = np.abs(n.reshape(-1, 3)).argmax(1)
    li, tot = np.empty(len(me.loops), int), np.empty(len(me.polygons), int)
    me.loops.foreach_get('vertex_index', li)
    me.polygons.foreach_get('loop_total', tot)
    a = np.repeat(ax, tot)
    p = co[li]
    u = np.where((a == 0), p[:, 1], p[:, 0])
    v = np.where((a == 2), p[:, 1], p[:, 2])
    me.uv_layers.new(name=UV).data.foreach_set('uv', (np.stack([u, v], 1)/PITCH).ravel())


def text(shape, mat, body, font, size, place, depth=.012, res=3):
    """写字。place(x, y, z)：字面坐标（x 往右、y 往上、z 朝外）→ 局部坐标。字是封闭的薄片。"""
    c = bpy.data.curves.new('字', 'FONT')
    c.body, c.font, c.size, c.align_x, c.align_y, c.resolution_u, c.extrude = body, bpy.data.fonts.load('C:/Windows/Fonts/'+font, check_existing=True), size, 'CENTER', 'CENTER', res, depth/2
    o = bpy.data.objects.new('字', c)
    s = bpy.data.scenes.get('写字') or bpy.data.scenes.new('写字')      # 单独的空场景，免得每个字都重算整校
    s.collection.objects.link(o)
    g = s.view_layers[0].depsgraph
    s.view_layers[0].update()
    me = bpy.data.meshes.new_from_object(o.evaluated_get(g or s.view_layers[0].depsgraph))
    import bmesh
    b = bmesh.new()
    b.from_mesh(me)
    bmesh.ops.remove_doubles(b, verts=b.verts, dist=2e-6)
    bmesh.ops.triangulate(b, faces=[f for f in b.faces if len(f.verts) > 4])
    gap = [e for e in b.edges if len(e.link_faces) == 1]
    if gap:
        bmesh.ops.holes_fill(b, edges=gap, sides=0)
    bmesh.ops.recalc_face_normals(b, faces=b.faces)
    b.verts.index_update()
    shape.add(mat, [place(v.co.x, v.co.y, v.co.z+depth/2) for v in b.verts], [[v.index for v in f.verts] for f in b.faces])
    b.free()
    bpy.data.objects.remove(o)
    bpy.data.curves.remove(c)
    bpy.data.meshes.remove(me)


# ---------------------------------------------------------------- 石头
def boulder(seed, flat=.5):
    """单位大小的层状毛石：底面在 z = 0，长宽高各约为 1。平顶、崩角、几道水平裂隙，层间只错开一点。"""
    rnd = random.Random(seed*17+5)
    n, m = 18, 11
    off = Vector((seed*7.31, seed*3.17, seed*1.73))
    N = lambda p, k: noise.noise(p*k+off)
    cuts = [(rnd.uniform(0, 2*pi), rnd.uniform(.36, .50), rnd.uniform(-.35, .25)) for _ in range(rnd.randint(5, 7))]      # 几个削平的侧面，各有倾斜
    seams = sorted(rnd.uniform(.18, .86) for _ in range(rnd.randint(1, 3)))
    shift = [(rnd.uniform(-.035, .035), rnd.uniform(-.035, .035)) for _ in range(len(seams)+1)]
    tilt = (rnd.uniform(-.05, .05), rnd.uniform(-.05, .05))
    zs = sorted([i/(m-1) for i in range(m)]+[s+d for s in seams for d in (-.022, .0, .022)])
    zs = [z for i, z in enumerate(zs) if i == 0 or z-zs[i-1] > .008]
    rings = []
    for z in zs:
        k = sum(z > s for s in seams)
        sx, sy = shift[k]
        groove = min((abs(z-s) for s in seams), default=1)
        r = []
        for i in range(n):
            a = 2*pi*i/n
            d = Vector((cos(a), sin(a)))
            R = .60
            for t_, c, lean in cuts:
                q = cos(a-t_)
                if q > .05:
                    R = min(R, (c+lean*.22*(z-.5))/q)
            p3 = Vector((d.x*R, d.y*R, z*.8))
            R *= 1+.13*N(p3, 2.1)+.07*N(Vector((p3.x*2, p3.y*2, z*7)), 1.6)
            R *= 1-(.055 if groove < .012 else 0)
            top = max(0, (z-.86)/.14)
            R *= 1-.13*top**2-.10*max(0, (.10-z)/.10)
            h = z*(1+tilt[0]*d.x*R*2*z+tilt[1]*d.y*R*2*z)+.05*N(p3+Vector((9, 0, 0)), 2.7)*z
            r.append((d.x*R+sx, d.y*R+sy, h))
        rings.append(r)
    vs, fs = [q for r in rings for q in r], []
    for i in range(len(rings)-1):
        for j in range(n):
            a, b = i*n+j, i*n+(j+1) % n
            fs += [(a, b, b+n), (a, b+n, a+n)] if (i+j) % 2 else [(a, b, a+n), (b, b+n, a+n)]
    e = (len(rings)-1)*n                                      # 顶面收四圈，带起伏
    last, zc = rings[-1], sum(p[2] for p in rings[-1])/n
    for g in (.80, .56, .30):
        k = len(vs)
        for p in last:
            q = Vector((p[0]*g, p[1]*g, 4.))
            vs.append((p[0]*g, p[1]*g, zc+(p[2]-zc)*g+.030*N(q*1., 3.2)+.012*N(q, 9.)))
        for j in range(n):
            q = (j+1) % n
            fs += [(e+j, e+q, k+q), (e+j, k+q, k+j)] if j % 2 else [(e+j, e+q, k+j), (e+q, k+q, k+j)]
        e = k
    k = len(vs)
    vs += [(0, 0, 0), (0, 0, zc)]
    for j in range(n):
        q = (j+1) % n
        fs += [(e+j, e+q, k+1), (k, q, j)]
    s = Shape()
    s.add(ROCK, vs, fs, True)
    return s


# ---------------------------------------------------------------- 亭子（自身坐标，z = 0 是石台面）
EAVE, CORNER = 2.42, 2.96                                     # 檐口中段、翼角离中心的距离
Z_EAVE, Z_LIFT, Z_TOP = 3.37, .42, 5.46


def rim(u):
    return EAVE+(CORNER-EAVE)*abs(u)**2.6


def roof(u, v):
    """北面一坡。u 从 -1 到 1 沿檐口，v 从 0（檐口）到 1（宝顶）。"""
    y = rim(u)*(1-v)+.10*v
    x = u*(CORNER*(1-v)+.10*v)
    z = Z_EAVE+Z_LIFT*abs(u)**3.2
    g = .30*v+.70*v**2.9
    return x, y, z+(Z_TOP-z)*g


def quarter(k, p):
    """把北面的点转到第 k 面。"""
    c, s = ((1, 0), (0, 1), (-1, 0), (0, -1))[k]
    return c*p[0]-s*p[1], s*p[0]+c*p[1], p[2]


def fret(P, mat, at, w, h, t=.032, depth=.03, kind='gua'):
    """花格的直条。at(s, z, d)：沿宽、沿高、厚度 → 坐标。"""
    def bar(s0, s1, z0, z1):
        q = [at(s, z, d) for d in (-depth/2, depth/2) for s, z in ((s0, z0), (s1, z0), (s1, z1), (s0, z1))]
        P.rings(mat, [q[:4], q[4:]] if flip(q) else [q[:4][::-1], q[4:][::-1]])

    def flip(q):
        a, b, c = Vector(q[0]), Vector(q[1]), Vector(q[3])
        return (b-a).cross(c-a).dot(Vector(q[4])-a) > 0
    H, V_ = [], []
    if kind == 'gua':                                         # 挂落（A10、P3）：一串方环，四角各套一个小方框，环与环之间两道横条加一根通高竖条
        n = max(2, round(w/.54))
        q = w/n
        for i in range(n):
            o = i*q
            for z in (.43, .69):
                H += [(o, o+.32*q, z*h), (o+.68*q, o+q, z*h)]
            for z in (.23, .91):
                H.append((o+.16*q, o+.84*q, z*h))
            for x in (.16, .84):
                V_ += [(o+x*q, .23*h, .43*h), (o+x*q, .69*h, .91*h)]
            for x in (.32, .68):
                V_ += [(o+x*q, 0, .43*h), (o+x*q, .69*h, h)]
            if i:
                V_.append((o, 0, h))
    else:                                                     # 桥栏一块花板（A07、A08）：左右两个相对的 C 形方框，扣着中间一个扁长方框
        for m in (lambda x: x*w, lambda x: (1-x)*w):
            s = lambda a, b, m=m: tuple(sorted((m(a), m(b))))
            H += [(*s(.135, .42), .79*h), (*s(.135, .42), .185*h), (*s(0, .135), .615*h), (*s(0, .135), .415*h)]
            V_ += [(m(.135), .185*h, .79*h), (m(.42), .585*h, .79*h), (m(.42), .185*h, .385*h), (m(.275), .385*h, .585*h), (m(.29), .79*h, h), (m(.26), 0, .185*h)]
        H += [(.275*w, .725*w, .585*h), (.275*w, .725*w, .385*h)]
    e = t/2
    H = joined(H)
    for a, b, z in H:                                         # 横条通长，拐角处多出半个断面
        bar(a-(e if a > 1e-6 else 0), b+(e if b < w-1e-6 else 0), z-e, z+e)
    for s, a, b in V_:                                        # 竖条在横条处断开，不互相穿
        cut = sorted({z for x0, x1, z in H if x0-1e-6 <= s <= x1+1e-6 and a-1e-6 <= z <= b+1e-6})
        lo = a
        for z in [*cut, None]:
            hi = b if z is None else z-e-.0003
            if hi-lo > .004:
                bar(s-e, s+e, lo, hi)
            if z is not None:
                lo = z+e+.0003


def joined(H):
    """同一高度上首尾相接的横条并成一根。"""
    out = []
    for z in sorted({round(z, 6) for *_, z in H}):
        run = sorted((a, b) for a, b, q in H if abs(q-z) < 1e-5)
        cur = list(run[0])
        for a, b in run[1:]:
            if a <= cur[1]+1e-6:
                cur[1] = max(cur[1], b)
            else:
                out.append((*cur, z))
                cur = [a, b]
        out.append((*cur, z))
    return out


def pavilion():
    """返回 {部件名: Shape}。"""
    c = G.COL
    # 瓦面
    T = Shape()
    N, K = 24, 14
    for k in range(4):
        top = [[quarter(k, roof((-1+2*i/N)*.9985, j/K)) for i in range(N+1)] for j in range(K+1)]
        low = [[(x, y, z-.09) for x, y, z in r] for r in top]
        vs = [p for r in top for p in r]+[p for r in low for p in r]
        n, q = N+1, (N+1)*(K+1)
        fs = []
        for j in range(K):
            for i in range(N):
                a = j*n+i
                fs += [(a, a+n, a+n+1, a+1), (q+a, q+a+1, q+a+n+1, q+a+n)]
        for i in range(N):
            a, b = i, K*n+i
            fs += [(a, a+1, q+a+1, q+a), (b, q+b, q+b+1, b+1)]
        for j in range(K):
            a, b = j*n, j*n+N
            fs += [(a, q+a, q+a+n, a+n), (b, b+n, q+b+n, q+b)]
        T.add(TILE, vs, fs)
        m = 13                                                # 每面 27 垄筒瓦
        for i in range(-m, m+1):
            x = i*.2105
            f = lambda v: x/(CORNER*(1-v)+.10*v)
            vmax = 1.
            while abs(f(vmax)) > .985 and vmax > 0:
                vmax -= .01
            if vmax < .06:
                continue
            vmax = min(vmax, .97)
            L = max(3, round(11*vmax))
            pts = []
            for j in range(L+1):
                p = Vector(quarter(k, roof(f(vmax*j/L), vmax*j/L)))
                pts.append(p+Vector((0, 0, .028)))
            d = (pts[0]-pts[1]).normalized()
            pts[0] = pts[0]+d*.05
            T.tube(TILE, pts, .052, 8)
            T.tube(DARKTILE, [pts[0]+d*.0005, pts[0]+d*.018], .062, 12, False)     # 瓦当
            if i < m:                                         # 两垄之间的滴水
                x2 = x+.099
                if abs(x2/CORNER) < .97:
                    a = Vector(quarter(k, roof(x2/CORNER, 0)))
                    o = Vector(quarter(k, (0, 1, 0)))
                    s = Vector(quarter(k, (1, 0, 0)))
                    ring = [a+s*u*.045+Vector((0, 0, w)) for u, w in ((-1, -.005), (-.75, -.05), (0, -.085), (.75, -.05), (1, -.005))]
                    T.rings(DARKTILE, [[tuple(p+o*.002) for p in ring][::-1], [tuple(p+o*.018) for p in ring][::-1]])
    for k in range(4):                                        # 垂脊和翘起的戗角
        hip = [Vector(quarter(k, roof(1, j/16))) for j in range(17)]
        out = Vector(quarter(k, (1, 1, 0))).normalized()
        body = [p+Vector((0, 0, .075)) for p in hip]
        T.tube(DARKTILE, body, .085, 10)
        T.tube(DARKTILE, [p+Vector((0, 0, .085)) for p in body], .045, 8)
        t = body[0]
        horn = [t+out*(-.05), t+out*.08+Vector((0, 0, .02)), t+out*.24+Vector((0, 0, .12)), t+out*.36+Vector((0, 0, .26)), t+out*.42+Vector((0, 0, .41)), t+out*.44+Vector((0, 0, .52))]
        T.tube(DARKTILE, horn, [.082, .072, .056, .042, .030, .016], 10)
    T.lathe(DARKTILE, (0, 0, Z_TOP-.10), [(.18, 0), (.18, .10), (.12, .15), (.105, .20), (.16, .31), (.19, .41), (.18, .50), (.12, .56), (.04, .575)], 18)
    # 木构
    W = Shape()
    S = Shape()
    for sx in (-1, 1):
        for sy in (-1, 1):
            S.lathe(GRANITE, (sx*c, sy*c, 0), [(.19, .0), (.225, .05), (.225, .10), (.18, .15)], 20)
            W.lathe(REDWOOD, (sx*c, sy*c, 0), [(.142, .1505), (.142, 3.21)], 20)
    for k in range(4):
        R = lambda p, k=k: quarter(k, p)

        def bx(x0, x1, y0, y1, z0, z1, mat=REDWOOD, P=W):
            r = [R((x, y, 0))[:2] for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))]
            P.slab(mat, r, z0, z1)
        bx(-c+.143, c-.143, c-.05, c+.05, 2.856, 3.17)        # 额枋
        bx(-c-.32, c+.32, c-.075, c+.075, 3.212, 3.38) if k % 2 == 0 else bx(-c+.0755, c-.0755, c-.075, c+.075, 3.212, 3.38)
        if k % 2:
            for s in (-1, 1):
                bx(*sorted((s*(c+.0755), s*(c+.32))), c-.075, c+.075, 3.212, 3.38)
        e = c+.32 if k % 2 == 0 else c-.0605                  # 檐檩，坐在枋上，托住椽子
        bx(-e, e, c-.06, c+.06, 3.3795, 3.492)
        if k % 2:
            for s in (-1, 1):
                bx(*sorted((s*(c+.0605), s*(c+.32))), c-.06, c+.06, 3.3795, 3.492)
        bx(-c+.143, c-.143, c-.03, c+.03, 2.46, 2.515)        # 挂落下框
        at = lambda s, z, d, R=R: R((-c+.143+s, c+d, 2.5155+z))
        bx(-c+.143, c-.143, c-.03, c+.03, 2.801, 2.8555)      # 挂落上框
        fret(W, REDWOOD, at, 2*c-.286, .285, .022)
        for s in (-1, 1):                                     # 花牙子
            x = s*(c-.143)
            pr = [(0, 2.46), (-.34*s, 2.46), (-.30*s, 2.41), (-.16*s, 2.40), (-.11*s, 2.32), (-.04*s, 2.28), (0, 2.20)]
            a, b = [[R((x+u, c+d, z)) for u, z in pr] for d in (-.018, .018)]
            W.rings(REDWOOD, [a, b] if s > 0 else [a[::-1], b[::-1]])
        for i in range(-11, 12):                              # 飞椽，靠角处斜出
            t = i/11.5
            x0, x1 = t*(c-.02), t*(CORNER-.10)
            r = rim(t)
            z1 = Z_EAVE+Z_LIFT*abs(t)**3.2-.110            # 椽头顶住瓦顶底面
            W.beam(REDWOOD, R((x0, c-.45, 3.66)), R((x1, r-.06, z1)), .07, .085)
        bx(-c-.32, c+.32, c-.60, c-.46, 3.57, 3.70) if k % 2 == 0 else bx(-c+.602, c-.602, c-.60, c-.46, 3.57, 3.70)
        W.beam(REDWOOD, R((c-.1, c-.1, 3.62)), R((CORNER-.06, CORNER-.06, Z_EAVE+Z_LIFT-.150)), .13, .16)      # 角梁
        s = R((c+.36, c+.36, 0))
        W.rings(REDWOOD, [[(s[0]+r*cos(2*pi*j/8), s[1]+r*sin(2*pi*j/8), z) for j in range(8)] for r, z in ((.03, 2.74), (.065, 2.80), (.05, 2.92), (.065, 3.04), (.05, 3.10), (.05, 3.58))])      # 垂莲
        # 美人靠：座板、脚、弯椽、两道扶手
        spans = [(-c-.36, c+.36)] if k else [(-c-.36, -.56), (.56, c+.36)]
        for a, b in spans:
            if k in (0, 2):
                bx(a+(.12 if a < -1 else -.02), b-(.12 if b > 1 else -.02), c-.24, c+.17, .43, .49)      # 开口一头伸到扶手外 2 cm
            else:
                bx(-c+.2401, c-.2401, c-.24, c+.17, .43, .49)
            m = 3 if len(spans) == 1 else 2
            for j in range(m):
                q = (max(a, -c)+.32)+((min(b, c)-.32)-(max(a, -c)+.32))*j/(m-1)
                bx(q-.035, q+.035, c-.18, c+.10, .0, .4295)
            e = .0 if k % 2 == 0 else -.071
            bx(a-(e if a < -1 else 0), b+(e if b > 1 else 0), c+.36, c+.43, .915, .985)
            bx(a-(e if a < -1 else 0)+(.02 if e else 0), b+(e if b > 1 else 0)-(.02 if e else 0), c+.325, c+.375, .755, .81)
            n = max(2, round((b-a)/.155))
            for j in range(n+1):
                q = a+.05+(b-a-.10)*j/n
                foot = max(-c-.13, min(c+.13, q))             # 转角处座板短，椽脚往里收，上头斜出去
                prof = [(c+.12, .4895, 0), (c+.20, .56, .35), (c+.27, .66, .70), (c+.35, .7560, 1)]
                W.tube(REDWOOD, [R((foot+(q-foot)*s, y, z)) for y, z, s in prof], .026 if abs(abs(q)-.61) < .01 else .020, 6)
                W.tube(REDWOOD, [R((q, c+.355, .8095)), R((q, c+.385, .9160))], .018, 6)
    # 石台上的字
    Q = Shape()
    for k in (0, 2):
        r = [quarter(k, (x, y, 0))[:2] for x, y in ((-.63, c+.0505), (.63, c+.0505), (.63, c+.10), (-.63, c+.10))]
        Q.slab(PLAQUE, r, 2.62, 3.10)
        d = quarter(k, (0, 1, 0))
        rt = (-d[1], d[0])                                    # 面对牌匾时往右的方向
        put = lambda x, y, z, d=d, rt=rt: (d[0]*(c+.1002+z)+rt[0]*x, d[1]*(c+.1002+z)+rt[1]*x, 2.86+y)
        for x, ch in ((-.30, '亭'), (.03, '勞'), (.35, '勞')):     # 位置按 A10，左边空着落款；字必须收在匾里
            k0 = len(Q.v)
            text(Q, GOLD, ch, 'SIMLI.TTF', .30, lambda a, b, z, x=x, put=put: put(a+x, b, z))
            u = [p[0]*rt[0]+p[1]*rt[1] for p in Q.v[k0:]]
            assert -.60 < min(u) and max(u) < .60 and 2.65 < min(p[2] for p in Q.v[k0:]) and max(p[2] for p in Q.v[k0:]) < 3.07, ch
    for sx, body in ((-1, '長風破浪會有時'), (1, '直挂雲帆濟滄海')):       # 楹联，弧面，朝北
        r0, r1, half = .146, .172, 1.25
        arc = [pi/2-half+2*half*i/12 for i in range(13)]
        ring = [(sx*c+r1*cos(a), c+r1*sin(a)) for a in arc]+[(sx*c+r0*cos(a), c+r0*sin(a)) for a in arc[::-1]]
        Q.slab(PLAQUE, ring, 1.05, 2.30)
        for i, ch in enumerate(body):
            zc = 2.20-.172*i
            put = lambda x, y, z, zc=zc, sx=sx: (sx*c+(r1+.0004+z)*cos(pi/2+x/r1), c+(r1+.0004+z)*sin(pi/2+x/r1), zc+y)
            text(Q, GOLD, ch, 'STKAITI.TTF', .19, put, .005, 2)
    return dict(瓦顶=T, 木构=W, 柱础=S, 匾额楹联=Q)
