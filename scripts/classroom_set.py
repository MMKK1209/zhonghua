"""中华中学通用课桌椅。Blender 5.3 后台生成。

blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P scripts/classroom_set.py
参数:-- draft 只出低采样草图,不写模型;-- saveonly 只写模型,不渲染。
单位米。原点在落地中心,+Y 朝讲台,学生坐在 -Y 一侧。
"""
import math
import sys
from pathlib import Path

import bmesh
import bpy
import numpy as np
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[1]
BLEND = ROOT/'models/blender/Classroom_Set.blend'
GLB = ROOT/'models/export'
OUT = ROOT/'previews/Classroom_Set'
DRAFT, SAVEONLY = 'draft' in sys.argv, 'saveonly' in sys.argv

# 外形尺寸。桌面高与座面高取 GB/T 3976-2014 的 2 号,其余按照片比例估算。
TOP_W, TOP_D, TOP_H, TOP_T = .600, .400, .730, .025
SEAT_H, BACK_H = .420, .820
BIN_W, BIN_H, BIN_Y0, BIN_Y1 = .470, .145, -.172, .165
COL_X, COL_Y, SLEEVE_Z = .277, .140, .370
RAIL_X = .150
HOLE_PX, HOLE_PS, HOLE_NX, HOLE_NS, HOLE_R = .00665, .0080, 28, 14, .0025
SEAT_HOLE_Y, SEAT_HOLE_NS = -.030, 14    # 座面孔区中心的前后位置和行数

NOTES = {
    '课桌': ('雨花校区教室照片(听江苏 2022-08、三菱重工空调案例),初一课堂照片(南京艺术学院 2024-05)',
            '直接可见:单人桌面、灰色书斗、侧面双挂钩、立柱、横梁、网篮。估算:全部尺寸。'
            '推定:落地脚管、桌面下的连接件、雨花校区课桌的内凹弧边。'),
    '课椅': ('雨花校区教室照片(听江苏 2022-08、三菱重工空调案例),初一课堂照片(南京艺术学院 2024-05)',
            '直接可见:弧顶靠背、交错圆孔、背后双支撑、弯管、套管斜腿、低位横杆。估算:全部尺寸和孔区下沿。'
            '使用者说明:座面有通风孔。推定:座面孔的位置和数量、椅壳的人机曲线、座面下的连接件、脚垫形状。'),
}


def srgb(*c):
    return tuple(((v/255+.055)/1.055)**2.4 if v > 10 else v/255/12.92 for v in c)


PALETTE = {
    'top': ('桌面 · 浅灰白', srgb(214, 211, 205), .42, 0),
    'bin': ('书斗 · 浅灰塑料', srgb(172, 169, 163), .52, 0),
    'shell': ('椅壳 · 灰塑料', srgb(143, 140, 135), .50, 0),
    'pad': ('靠背支撑 · 浅灰', srgb(187, 185, 181), .48, 0),
    'frame': ('钢架 · 灰白喷塑', srgb(160, 162, 157), .38, .0),
    'black': ('脚垫 · 黑塑料', srgb(30, 30, 31), .62, 0),
    'hook': ('挂钩 · 深灰钢丝', srgb(62, 64, 68), .34, .8),
    'steel': ('螺钉', srgb(150, 150, 150), .30, 1.),
}


def materials():
    mats = {}
    for key, (name, color, rough, metal) in PALETTE.items():
        m = bpy.data.materials.new('课桌椅 | '+name)
        m.use_nodes = True
        m.diffuse_color = (*color, 1)
        bs = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
        bs.inputs['Base Color'].default_value = m.diffuse_color
        bs.inputs['Roughness'].default_value = rough
        bs.inputs['Metallic'].default_value = metal
        mats[key] = m
    # 低模不做真孔,用一张 2×2 单元的循环贴图表示交错圆孔。
    n = 64
    y, x = (np.mgrid[:n, :n]+.5)/n*2
    ink = np.zeros((n, n))
    for cx, cy in ((.5, .5), (1.5, 1.5)):
        d = np.hypot((x-cx)*HOLE_PX, (y-cy)*HOLE_PS)
        ink = np.maximum(ink, np.clip((HOLE_R-d)/.0003+.5, 0, 1))
    px = np.ones((n, n, 4), np.float32)
    px[:, :, :3] = (np.array([143, 140, 135])*(1-ink[..., None])+34*ink[..., None])/255
    im = bpy.data.images.new('课桌椅_孔纹', n, n, alpha=False)
    im.pixels.foreach_set(px.ravel())
    im.update()
    im.pack()
    m = mats['shell'].copy()
    m.name = '课桌椅 | 椅壳孔纹(LOD1)'
    nt = m.node_tree
    tex = nt.nodes.new('ShaderNodeTexImage')
    tex.image = im
    tex.location = (-400, 250)
    nt.links.new(tex.outputs[0], next(q for q in nt.nodes if q.type == 'BSDF_PRINCIPLED').inputs['Base Color'])
    mats['dots'] = m
    return mats


def fillet(points, radii, steps):
    """折线转圆角。radii 与中间点一一对应。"""
    P = [Vector(p) for p in points]
    out = [P[0]]
    for i, r in enumerate(radii, 1):
        a, b = (P[i-1]-P[i]).normalized(), (P[i+1]-P[i]).normalized()
        half = a.angle(b)/2
        cut = r/math.tan(half)
        c = P[i]+(a+b).normalized()*(r/math.sin(half))
        u, v = P[i]+a*cut-c, P[i]+b*cut-c
        arc = u.angle(v)
        for k in range(steps+1):
            t = k/steps
            out.append(c+(u*math.sin((1-t)*arc)+v*math.sin(t*arc))/math.sin(arc))
    return out+[P[-1]]


class Build:
    """逐个构件写入同一个 bmesh。每个构件自身封闭,因此可以单独校正法线。"""

    def __init__(self, low=False):
        self.low = low
        self.bm = bmesh.new()
        self.uv = self.bm.loops.layers.uv.new('UVMap')
        self.keys = []

    def n(self, high, low):
        return low if self.low else high

    def slot(self, key):
        if key not in self.keys:
            self.keys.append(key)
        return self.keys.index(key)

    def part(self, key, verts, faces, uvs=None, keys=None):
        vs = [self.bm.verts.new(v) for v in verts]
        fs = []
        for i, f in enumerate(faces):
            q = self.bm.faces.new([vs[j] for j in f])
            q.material_index = self.slot(keys[i] if keys else key)
            q.smooth = True
            fs.append(q)
            if uvs:
                for loop, w in zip(q.loops, uvs[i], strict=True):
                    loop[self.uv].uv = w
        bmesh.ops.recalc_face_normals(self.bm, faces=fs)
        # 自动判断内外对开口的薄壳会出错,改用有向体积确认朝外。
        vol = 0
        for q in fs:
            v = [w.co for w in q.verts]
            vol += sum(v[0].dot(v[i].cross(v[i+1])) for i in range(1, len(v)-1))
        if vol < 0:
            bmesh.ops.reverse_faces(self.bm, faces=fs)
        if not uvs:
            for q in fs:
                q.normal_update()
                a = max(range(3), key=lambda i: abs(q.normal[i]))
                i, j = [(1, 2), (0, 2), (0, 1)][a]
                for loop in q.loops:
                    loop[self.uv].uv = loop.vert.co[i], loop.vert.co[j]

    def rings(self, key, rings, caps=True):
        n = len(rings[0])
        verts = [v for r in rings for v in r]
        faces = [(i*n+j, i*n+(j+1) % n, (i+1)*n+(j+1) % n, (i+1)*n+j)
                 for i in range(len(rings)-1) for j in range(n)]
        if caps:
            faces += [tuple(range(n)), tuple((len(rings)-1)*n+j for j in range(n))]
        self.part(key, verts, faces)

    def tube(self, key, path, b, rb, rn, n=None, soft=0):
        """沿路径扫掠椭圆截面。b 为固定副法线,rb/rn 为两向半径,soft 为端部圆角。"""
        n = n or self.n(16, 8)
        P = [Vector(p) for p in path]
        b = Vector(b).normalized()
        T = []
        for i in range(len(P)):
            T.append(((P[i+1]-P[i]).normalized() if i < len(P)-1 else Vector())
                     + ((P[i]-P[i-1]).normalized() if i else Vector()))
            T[-1].normalize()
        spec = [(P[i], T[i], 1.) for i in range(len(P))]
        if soft:
            k = self.n(3, 1)
            def end(p, t):
                return [(p+t*soft*(1-math.cos(a)), t, 1-soft/min(rb, rn)*(1-math.sin(a)))
                        for a in (q*math.pi/2/k for q in range(k))]
            spec = end(P[0], T[0])+[(P[0]+T[0]*soft, T[0], 1.)]+spec[1:-1] \
                + [(P[-1]-T[-1]*soft, T[-1], 1.)]+end(P[-1], -T[-1])[::-1]
        rings = []
        for p, t, s in spec:
            m = b.cross(t if t.dot(T[0]) > -2 else -t)
            rings.append([p+b*(rb*s*math.cos(a))+m*(rn*s*math.sin(a))
                          for a in (math.tau*q/n for q in range(n))])
        # end() 的尾端切线取反只影响偏移方向,不能翻转截面。
        if soft:
            k = self.n(3, 1)
            for r in range(len(rings)-k, len(rings)):
                p, t, s = spec[r]
                m = b.cross(-t)
                rings[r] = [p+b*(rb*s*math.cos(a))+m*(rn*s*math.sin(a))
                            for a in (math.tau*q/n for q in range(n))]
        self.rings(key, rings)

    def wire(self, key, path, b, r, n=None):
        self.tube(key, path, b, r, r, n or self.n(6, 4))

    def slab(self, key, outline, z0, z1, r, steps):
        """平面轮廓拉伸成板,上下棱做圆角。"""
        P = [Vector(p) for p in outline]
        n = len(P)
        N = []
        for i in range(n):
            t = (P[(i+1) % n]-P[i]).normalized()+(P[i]-P[i-1]).normalized()
            N.append(Vector((t.y, -t.x)).normalized())
        def ring(inset, z):
            return [Vector((*(p-q*inset), z)) for p, q in zip(P, N)]
        A = [k*math.pi/2/steps for k in range(steps+1)]
        low = [ring(r*(1-math.sin(a)), z0+r*(1-math.cos(a))) for a in A]
        high = [ring(r*(1-math.sin(a)), z1-r*(1-math.cos(a))) for a in A[::-1]]
        self.rings(key, low+high)

    def block(self, key, x0, x1, y0, y1, z0, z1, r=.002):
        x0, x1 = sorted((x0, x1))
        c = min(r*2, (x1-x0)/2.5, (y1-y0)/2.5)
        self.slab(key, rounded(x0, x1, y0, y1, c, 1), z0, z1, min(r, (z1-z0)/2.5), 1)

    def object(self, name, mats, col, note):
        mesh = bpy.data.meshes.new(name)
        self.bm.to_mesh(mesh)
        self.bm.free()
        for k in self.keys:
            mesh.materials.append(mats[k])
        mesh.set_sharp_from_angle(angle=math.radians(38))
        o = bpy.data.objects.new(name, mesh)
        col.objects.link(o)
        o['依据'], o['可信度'] = NOTES[note]
        o['未核实'] = '厂家、型号、实测尺寸、实际大小型号。'
        return o


def rounded(x0, x1, y0, y1, r, steps):
    """逆时针圆角矩形。r 可为一个值,或按 右上、左上、左下、右下 给四个值。"""
    R = r if isinstance(r, tuple) else (r,)*4
    out = []
    for i, (x, y, sx, sy) in enumerate([(x1, y1, -1, -1), (x0, y1, 1, -1), (x0, y0, 1, 1), (x1, y0, -1, 1)]):
        for k in range(steps+1):
            a = (i+k/steps)*math.pi/2
            out.append(Vector((x+sx*R[i]+R[i]*math.cos(a), y+sy*R[i]+R[i]*math.sin(a))))
    return out


def screw(b, p, d, r=.0045):
    p, d = Vector(p), Vector(d)
    side = Vector((0, 0, 1)) if abs(d.z) < .5 else Vector((1, 0, 0))
    b.tube('steel', [p-d*.002, p+d*.0022], side, r, r, b.n(10, 6), soft=.001)


def desk(b):
    under = TOP_H-TOP_T
    # 桌面。学生侧边中部内凹 22 mm。
    r, k = .032, b.n(6, 3)
    out = rounded(-TOP_W/2, TOP_W/2, -TOP_D/2, TOP_D/2, r, k)
    m = b.n(24, 10)
    reach = .245
    dip = [Vector((x, -TOP_D/2+.011*(1+math.cos(math.pi*x/reach))))
           for x in (-reach+2*reach*i/m for i in range(m+1))]
    cut = 3*(k+1)                      # 左下角之后、右下角之前
    b.slab('top', out[:cut]+dip+out[cut:], under, TOP_H, .005, b.n(3, 1))

    # 书斗。朝学生侧敞开,底部两角大圆角,后壁略收。
    z1, z0 = under-.0005, under-BIN_H
    def section(y, inset, shrink=0):
        w = BIN_W/2-inset-shrink
        rr = max(.022-inset, .004)
        pts = rounded(-w, w, z0+inset+shrink, z1-inset, (.005, .005, rr, rr), b.n(5, 2))
        return [Vector((p.x, y, p.y)) for p in pts]
    w = .005
    rings = [section(BIN_Y0+.004, 0), section(BIN_Y1-.014, 0, .004),
             section(BIN_Y1-.004, 0, .008), section(BIN_Y1, 0, .016),
             section(BIN_Y1-w, w, .014), section(BIN_Y1-.02, w, .004),
             section(BIN_Y0+.004, w), section(BIN_Y0, .0035), section(BIN_Y0, .0012)]
    # 首尾相接成封闭壳体:外壁 → 后壁 → 内壁 → 袋口。
    n = len(rings[0])
    verts = [v for q in rings for v in q]
    faces = []
    for i, j in [(0, 1), (1, 2), (2, 3), (4, 5), (5, 6), (6, 7), (7, 8), (8, 0)]:
        faces += [(i*n+q, i*n+(q+1) % n, j*n+(q+1) % n, j*n+q) for q in range(n)]
    faces += [tuple(3*n+q for q in range(n)), tuple(4*n+q for q in range(n))[::-1]]
    b.part('bin', verts, faces)

    X, Y, Z = Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1))
    for s in (-1, 1):
        x = s*COL_X
        # 桌面下的纵向连接条,把桌面、书斗和立柱连在一起。
        b.block('frame', s*(BIN_W/2+.0005), s*(COL_X+.017), .070, .172, under-.013, under-.0004)
        # 立柱:上段内管插入下段套管。
        b.tube('frame', [(x, COL_Y, SLEEVE_Z-.05), (x, COL_Y, under-.012)], X, .0120, .0170)
        b.tube('frame', [(x, COL_Y, .030), (x, COL_Y, SLEEVE_Z)], X, .0160, .0215, soft=.002)
        for z in (SLEEVE_Z-.028, SLEEVE_Z-.062):
            screw(b, (x+s*.016, COL_Y, z), X*s)
        # 落地脚管与黑色端套。
        foot = .0265
        b.tube('frame', [(x, -.165, foot), (x, .165, foot)], X, .0150, .0150)
        for y0, y1 in ((-.192, -.138), (.122, .190)):
            b.tube('black', [(x, y0, .0215), (x, y1, .0215)], X, .0190, .0215, soft=.007)
        # 双 J 形挂钩,弯头朝外。
        hx = s*(BIN_W/2+.0032)
        for y in (.004, .052):
            J = [(hx+s*.010*(1-math.cos(a)), y, under-.092-.010*math.sin(a))
                 for a in (math.pi*i/b.n(8, 4) for i in range(b.n(8, 4)+1))]
            b.wire('hook', [(hx, y, under-.012), *J, (hx+s*.020, y, under-.083)], Y, .0021)
        b.wire('hook', [(hx, .004, under-.016), (hx, .052, under-.016)], Z, .0021)
        b.block('black', s*(BIN_W/2-.001), s*(BIN_W/2+.0006), -.050, -.034, under-.040, under-.014, .0004)
        b.block('bin', s*(BIN_W/2-.001), s*(BIN_W/2+.003), .072, .112, under-.042, under-.017, .001)
    inner = COL_X-.008
    b.tube('frame', [(-inner, COL_Y, SLEEVE_Z-.030), (inner, COL_Y, SLEEVE_Z-.030)], Y, .0110, .0138)

    # 网篮:U 形竖丝加通长横丝,两端顶到套管。
    y0, y1, z0, z1 = .095, .168, .118, .262
    w = COL_X-.0165
    for z, y in ((z1, y0), (z1, y1)):
        b.wire('frame', [(-w, y, z), (w, y, z)], Y, .0025)
    for x in (-w, w):
        b.wire('frame', [(x, y0, z1), (x, y0, z0), (x, y1, z0), (x, y1, z1)], X, .0025)
        b.wire('frame', [(x, y0, z1), (x, y1, z1)], X, .0025)
        for z in (z0+.058, z0+.116):
            b.wire('frame', [(x, y0, z), (x, y1, z)], X, .0016, 4)
    m = b.n(10, 5)
    for i in range(1, m):
        x = -w+2*w*i/m
        b.wire('frame', [(x, y0, z1), (x, y0, z0), (x, y1, z0), (x, y1, z1)], X, .0016, 4)
    for z in (z0+.029*i for i in range(1, 5)):
        for y in (y0, y1):
            b.wire('frame', [(-w, y, z), (w, y, z)], Y, .0016, 4)
    for y in (y0, (y0+y1)/2, y1):
        b.wire('frame', [(-w, y, z0), (w, y, z0)], Y, .0016, 4)


class Shell:
    """一体椅壳。s 为从座面前缘到靠背上缘的弧长,x 为横向坐标。"""
    # 侧面中线 (y, 相对座面高的 z)、半宽、左右两侧相对中线的翘起量(在 x=±0.2 处)。
    # 座面后倾约 2°,前缘下垂;骶骨处让空;腰部支撑点在座面上方 220 mm,再往上后倾约 10°。
    LINE = [(.216, -.036, .184, .002), (.2125, -.0215, .187, .002), (.200, -.0075, .191, .003), (.178, -.0012, .194, .004),
            (.150, 0, .197, .005), (.090, -.0015, .200, .007), (.020, -.0045, .201, .011), (-.050, -.0070, .198, .014),
            (-.105, -.0030, .193, .015), (-.146, .0100, .188, .016), (-.171, .0370, .185, .018), (-.181, .0750, .184, .021),
            (-.181, .1200, .186, .026), (-.173, .1700, .191, .031), (-.164, .2200, .196, .034), (-.167, .2750, .200, .033),
            (-.177, .3350, .203, .030), (-.191, BACK_H-SEAT_H, .205, .026)]
    T, EDGE, R, FRONT = .0055, .011, .046, .062

    def __init__(self):
        P = np.array(self.LINE)
        P[:, 1] += SEAT_H
        Q = np.vstack([2*P[0]-P[1], P, 2*P[-1]-P[-2]])
        out = []
        for i in range(1, len(Q)-2):
            a, p, q, d = Q[i-1:i+3]
            for t in np.linspace(0, 1, 40, endpoint=False):
                out.append(.5*(2*p+(q-a)*t+(2*a-5*p+4*q-d)*t*t+(3*p-a-3*q+d)*t**3))
        self.p = np.array(out+[P[-1]])
        self.s = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(self.p[:, :2], axis=0).T))])
        self.L = float(self.s[-1])

    def at(self, s):
        return np.array([np.interp(s, self.s, self.p[:, i]) for i in range(4)])

    def width(self, s):
        w = self.at(s)[2]
        e, r = (s, self.FRONT) if s < self.L/2 else (self.L-s, self.R)
        if e < r:
            w -= r-math.sqrt(max(r**2-(r-e)**2, 0))
        return w

    def lift(self, x, s):
        """上缘与座面前缘做成弧形。"""
        top = max(0, 1-(self.L-s)/.062)
        front = max(0, 1-s/.09)
        return s-.034*(x/.205)**2*top+.010*(x/.185)**2*front

    def frame(self, x, s):
        s = self.lift(x, s)
        h = .003
        (y, z, w, bow), a, c = self.at(s), self.at(max(s-h, 0)), self.at(min(s+h, self.L))
        t = Vector((0, c[0]-a[0], c[1]-a[1])).normalized()
        n = Vector((0, t.z, -t.y))
        lean = 2*bow*x/.2**2
        p = Vector((x, y, z))+n*(bow*(x/.2)**2)
        return p, (n-Vector((lean, 0, 0))).normalized()

    def seat(self, y):
        """座面上前后位置 y 对应的弧长。"""
        k = int(np.argmin(self.p[:, 0]))
        return float(np.interp(-y, -self.p[:k, 0], self.s[:k]))

    def fields(self):
        """两片孔区的起点弧长和行数:座面在坐骨下方,靠背在上部。"""
        return [(self.seat(SEAT_HOLE_Y)-HOLE_PS*SEAT_HOLE_NS/2, SEAT_HOLE_NS),
                (self.L-.066-HOLE_PS*HOLE_NS, HOLE_NS)]

    def under(self, x, y):
        """座面底面在 (x, y) 处的高度。"""
        p, n = self.frame(x, self.seat(y))
        return (p-n*self.T).z

    def build(self, b):
        hx = HOLE_PX*HOLE_NX/2
        # 横向:孔区内为固定列,孔区外按半宽插值,最外两列做翻边。
        fine = [-hx+HOLE_PX*i for i in range(HOLE_NX+1)]
        step = b.n(4, 14)
        coarse = fine[::step]
        outer = b.n(4, 2)
        def row(s, xs):
            w = self.width(s)
            # 圆角处最窄,翻边宽度随之收窄,避免列线交叉。
            lip = w-.009
            side = [hx+(lip-hx)*i/outer for i in range(1, outer+1)]+[w]
            return [-x for x in side[::-1]]+xs+side
        def arc(r):
            return [r*(1-math.cos(a)) for a in np.linspace(0, math.pi/2, b.n(8, 4))]
        # 孔区之间按弯曲程度分配行数,弯折处加密。
        def spread(s0, s1):
            q = np.linspace(s0, s1, 400)
            P = np.array([self.at(v)[:2] for v in q])
            turn = np.abs(np.diff(np.unwrap(np.arctan2(*np.diff(P, axis=0).T[::-1]))))
            turn = np.convolve(np.pad(turn, 8, 'edge'), np.ones(17)/17, 'valid')
            cost = np.concatenate([[0], np.cumsum(turn+(q[1]-q[0])*4)])
            # cost 近似转角(弧度)加长度项,每行承担固定份额。
            n = max(2, math.ceil(cost[-1]/b.n(.085, .19)))
            return list(np.interp(np.linspace(0, cost[-1], n+1), cost, q[:-1]))[1:-1]
        lines = [(s, coarse) for s in arc(self.FRONT)]
        starts, last = {}, self.FRONT
        for s0, ns in self.fields():
            lines += [(s, coarse) for s in spread(last, s0)]
            last = s0+HOLE_PS*ns
            for i in ((0, ns) if b.low else range(ns+1)):
                if i < ns:
                    starts[len(lines)] = s0
                lines.append((s0+HOLE_PS*i, coarse if b.low else fine))
        tail = list(np.linspace(last, self.L-self.R, b.n(3, 2)))[1:-1]
        lines += [(s, coarse) for s in tail+[self.L-a for a in arc(self.R)[::-1]]]

        verts, uvco, index = [], [], {}
        def vert(x, s, side, edge):
            key = (round(x, 6), round(s, 6), side)
            if key not in index:
                p, n = self.frame(x, s)
                index[key] = len(verts)
                verts.append(p-n*((self.EDGE if edge else self.T) if side else 0))
                uvco.append((x, s))
            return index[key]
        faces, keys, uvs = [], [], []
        def face(ids, key='shell', s0=0):
            faces.append(ids)
            keys.append(key)
            uvs.append([(uvco[i][0]/(2*HOLE_PX)+HOLE_NX/4, (uvco[i][1]-s0)/(2*HOLE_PS)) if key == 'dots'
                        else uvco[i] for i in ids])

        R = len(lines)
        loops = {}
        for side in (0, 1):
            for i, (s, xs) in enumerate(lines):
                r = row(s, xs)
                edge = [i in (0, R-1) or j in (0, len(r)-1) for j in range(len(r))]
                loops[side, i] = [vert(x, s, side, e) for x, e in zip(r, edge)]
            for i in range(R-1):
                A, B = loops[side, i], loops[side, i+1]
                na, nb = len(lines[i][1]), len(lines[i+1][1])
                k = outer+1
                for j in range(k):
                    face((A[j], A[j+1], B[j+1], B[j]))
                    face((A[-2-j], A[-1-j], B[-1-j], B[-2-j]))
                a, c = A[k:k+na], B[k:k+nb]
                holes, s0 = i in starts, starts.get(i, 0)
                if na != nb:
                    # 疏密过渡:一条长边对四条短边。
                    if na > nb:
                        for j in range(nb-1):
                            face((*a[j*step:(j+1)*step+1], c[j+1], c[j]))
                    else:
                        for j in range(na-1):
                            face((a[j], a[j+1], *c[j*step:(j+1)*step+1][::-1]))
                elif holes and b.low:
                    for j in range(na-1):
                        face((a[j], a[j+1], c[j+1], c[j]), 'dots', s0)
                elif holes:
                    h = round((lines[i][0]-s0)/HOLE_PS)
                    for j in range(na-1):
                        if (j+h) % 2:
                            face((a[j], a[j+1], c[j+1], c[j]))
                            continue
                        cx, cs = fine[j]+HOLE_PX/2, lines[i][0]+HOLE_PS/2
                        o = [vert(cx+HOLE_R*math.cos(t), cs+HOLE_R*math.sin(t), side, False)
                             for t in (math.radians(-135+45*q) for q in range(8))]
                        q4 = [a[j], a[j+1], c[j+1], c[j]]
                        for q in range(4):
                            face((q4[q], q4[(q+1) % 4], o[(2*q+2) % 8], o[2*q+1], o[2*q]))
                        if side:
                            f = [vert(cx+HOLE_R*math.cos(t), cs+HOLE_R*math.sin(t), 0, False)
                                 for t in (math.radians(-135+45*q) for q in range(8))]
                            for q in range(8):
                                face((f[q], f[(q+1) % 8], o[(q+1) % 8], o[q]))
                else:
                    for j in range(na-1):
                        face((a[j], a[j+1], c[j+1], c[j]))
        # 外沿:中间加一圈略外鼓的点,让边缘呈圆边。
        def rim(side):
            g = [loops[side, i] for i in range(R)]
            return g[0]+[q[-1] for q in g[1:-1]]+g[-1][::-1]+[q[0] for q in g[-2:0:-1]]
        f, r = rim(0), rim(1)
        n = len(f)
        mid = []
        for i in range(n):
            t = (verts[f[(i+1) % n]]-verts[f[i-1]]).normalized()
            d = (verts[f[i]]-verts[r[i]]).normalized()
            mid.append(len(verts))
            verts.append((verts[f[i]]+verts[r[i]])/2+t.cross(d)*.0028)
            uvco.append(uvco[f[i]])
        for i in range(n):
            j = (i+1) % n
            face((f[i], f[j], mid[j], mid[i]))
            face((mid[i], mid[j], r[j], r[i]))
        b.part('shell', verts, faces, uvs, keys)


def chair(b):
    sh = Shell()
    sh.build(b)
    X, Y = Vector((1, 0, 0)), Vector((0, 1, 0))
    k = b.n(7, 3)
    for s in (-1, 1):
        x = s*RAIL_X
        # 靠背后的支撑壳,上端圆头。照片里是直条,所以只取两端贴住椅背,中间随腰部曲线留缝。
        line = []
        for d in (.052, .232):
            p, n = sh.frame(x, sh.L-d)
            n = Vector((0, n.y, n.z)).normalized()
            line.append(p-n*(sh.T+.0075)+Vector((x-p.x, 0, 0)))
        b.tube('pad', line, X, .0140, .0115, b.n(16, 8), soft=.008)
        for i in (0, -1):
            t = (line[-1]-line[0]).normalized()
            p = line[i]+t*(.024 if i == 0 else -.030)
            screw(b, p+Vector((0, -.0112, 0)), Vector((0, -1, 0)), .0040)
        # 立管在座面后下方弯成 J 形,再向前托住座面。
        end = line[-1]
        low = SEAT_H-.062
        path = fillet([line[-2], end, (x, -.203, low-.002), (x, .150, low+.026), (x, .172, low+.034)],
                      [.20, .052, .03], k)
        b.tube('frame', path, X, .0095, .0095, b.n(12, 8), soft=.003)
        # 座面与托管之间的连接条。
        b.tube('frame', fillet([(x, -.112, low+.010), (x, -.092, sh.under(x, -.092)-.0025), (x, -.010, sh.under(x, -.010)-.0025),
                                (x, .070, sh.under(x, .070)-.0025), (x, .124, low+.026)],
                               [.02, .30, .04], b.n(4, 2)), X, .0090, .0035, b.n(8, 6))
        # 斜腿:上段细管插入下段套管,套管落地后折向前方。
        top, knee = Vector((x, -.012, low+.012)), Vector((x, .034, low-.020))
        heel, toe = Vector((x, -.142, .0255)), Vector((x, .172, .0255))
        joint = knee.lerp(heel, .34)
        b.tube('frame', fillet([top, knee, knee.lerp(heel, .5)], [.024], k), X, .0095, .0125, b.n(12, 8))
        foot = fillet([joint, heel, toe], [.052], k)
        b.tube('frame', foot, X, .0130, .0165, b.n(16, 8), soft=.002)
        d = (heel-knee).normalized()
        for q in (.022, .050):
            screw(b, joint+d*q+Vector((s*.013, 0, 0)), X*s, .0040)
        # 黑色脚垫:前端整套,后弯处只包住下半边。
        b.tube('black', [(x, .128, .0215), (x, .190, .0215)], X, .0165, .0215, soft=.007)
        bend = [foot[1+i] for i in range(k//3, k+1)]+[Vector((x, -.030, heel.z))]
        b.tube('black', [p-Vector((0, 0, .0075)) for p in bend], X, .0148, .0180, b.n(16, 8), soft=.003)
    inner = RAIL_X-.006
    a, c = Vector((0, .034, SEAT_H-.082)), Vector((0, -.142, .0255))
    p = a.lerp(c, .80)
    b.tube('frame', [(-inner, p.y, p.z), (inner, p.y, p.z)], Y, .0095, .0095, b.n(12, 8))
    b.tube('frame', [(-RAIL_X, -.012, SEAT_H-.0465), (RAIL_X, -.012, SEAT_H-.0465)], Y, .0120, .0065, b.n(12, 8))


def collection(name, parent=None):
    c = bpy.data.collections.new(name)
    (parent or bpy.context.scene.collection).children.link(c)
    return c


def copies(col, pairs):
    for o, (x, y) in pairs:
        q = bpy.data.objects.new(o.name.split('_LOD')[0]+'.实例', o.data)
        q.location = x, y, 0
        col.objects.link(q)


PITCH, TUCK = .604, -.400         # 双人并排间距、椅子相对桌子的前后位置


def build():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.unit_settings.system = 'METRIC'
    mats = materials()
    src = collection('课桌椅 | 单体')
    low = collection('课桌椅 | LOD1')
    made = {}
    for lod, col in ((0, src), (1, low)):
        for name, fn in (('课桌', desk), ('课椅', chair)):
            b = Build(low=bool(lod))
            fn(b)
            o = b.object(f'SM_中华中学{name}_LOD{lod}', mats, col, name)
            o.location.x = {'课桌': -.45, '课椅': .45}[name]
            made[name, lod] = o
            if not lod:
                o.asset_mark()
                o.asset_data.description = '原点在落地中心,+Y 朝讲台。'+o['可信度']
                for t in ('课桌椅', '教室', '中华中学'):
                    o.asset_data.tags.new(t)
    pair = collection('课桌椅 | 双人组')
    D, C = made['课桌', 0], made['课椅', 0]
    copies(pair, [(D, (s*PITCH/2, 0)) for s in (-1, 1)]+[(C, (s*PITCH/2, TUCK)) for s in (-1, 1)])
    pair.asset_mark()
    pair.asset_data.description = '两桌两椅并排,原点在双人桌的落地中心。'
    for c in (low, pair):
        c.hide_render = True
        layer = sc.view_layers[0].layer_collection.children[c.name]
        layer.hide_viewport = True
    return made, pair


def save(made):
    BLEND.parent.mkdir(parents=True, exist_ok=True)
    GLB.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(BLEND), compress=True)
    for (name, lod), o in made.items():
        for q in bpy.context.scene.objects:
            q.select_set(False)
        c = o.users_collection[0]
        layer = bpy.context.view_layer.layer_collection.children[c.name]
        was, layer.hide_viewport = layer.hide_viewport, False
        home, o.location = o.location.copy(), (0, 0, 0)
        o.select_set(True)
        bpy.ops.export_scene.gltf(filepath=str(GLB/f'Classroom_{"Desk" if name == "课桌" else "Chair"}_LOD{lod}.glb'),
                                  use_selection=True, export_extras=True, export_apply=True)
        o.location = home
        layer.hide_viewport = was


def studio(made, pair):
    """只用于出图,不写入交付模型。"""
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'
    sc.cycles.samples = 24 if DRAFT else 160
    sc.cycles.use_denoising = True
    try:
        pr = bpy.context.preferences.addons['cycles'].preferences
        for kind in ('OPTIX', 'CUDA'):
            pr.compute_device_type = kind
            pr.get_devices()
            hit = [d for d in pr.devices if d.type == kind]
            if hit:
                for d in pr.devices:
                    d.use = d.type == kind
                sc.cycles.device = 'GPU'
                break
    except (KeyError, TypeError) as e:
        print('GPU 不可用,改用 CPU', e)
    sc.view_settings.view_transform = 'AgX'
    sc.view_settings.exposure = .35
    w = bpy.data.worlds.new('棚')
    sc.world = w
    w.use_nodes = True
    bg = next(n for n in w.node_tree.nodes if n.type == 'BACKGROUND')
    bg.inputs[0].default_value, bg.inputs[1].default_value = (.95, .97, 1, 1), .6
    stage = collection('出图')
    def area(p, target, size, power):
        l = bpy.data.lights.new('灯', 'AREA')
        l.size, l.energy = size, power
        o = bpy.data.objects.new('灯', l)
        o.location = p
        o.rotation_euler = (Vector(target)-Vector(p)).to_track_quat('-Z', 'Y').to_euler()
        stage.objects.link(o)
    area((-2.6, -2.2, 3.0), (0, 0, .4), 2.0, 130)
    area((2.8, 1.2, 2.4), (0, 0, .4), 2.4, 60)
    m = bpy.data.materials.new('地')
    m.use_nodes = True
    bs = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    bs.inputs['Base Color'].default_value = (*srgb(150, 150, 149), 1)
    bs.inputs['Roughness'].default_value = .6
    me = bpy.data.meshes.new('地')
    # 地面向外翻成弧形背景墙,避免地平线切过家具。墙不参与间接光。
    prof = [(0, 0), (4.5, 0)]+[(4.5+2*math.sin(a), 2-2*math.cos(a)) for a in np.linspace(.1, math.pi/2, 16)]+[(6.5, 9)]
    ring = 72
    me.from_pydata([(r*math.cos(q*math.tau/ring), r*math.sin(q*math.tau/ring), z) for r, z in prof for q in range(ring)], [],
                   [(i*ring+q, i*ring+(q+1) % ring, (i+1)*ring+(q+1) % ring, (i+1)*ring+q)
                    for i in range(len(prof)-1) for q in range(ring)])
    me.shade_smooth()
    me.materials.append(m)
    ground = bpy.data.objects.new('地', me)
    ground.visible_shadow = ground.visible_diffuse = False
    stage.objects.link(ground)
    cam = bpy.data.objects.new('机位', bpy.data.cameras.new('机位'))
    stage.objects.link(cam)
    sc.camera = cam
    D, C = made['课桌', 0], made['课椅', 0]
    show = collection('摆放')
    def shot(name, items, p, t, lens, size=(1280, 960)):
        for o in list(show.objects):
            bpy.data.objects.remove(o)
        copies(show, items)
        cam.location = p
        cam.rotation_euler = (Vector(t)-Vector(p)).to_track_quat('-Z', 'Y').to_euler()
        cam.data.lens = lens
        f = .5 if DRAFT else 1
        sc.render.resolution_x, sc.render.resolution_y = int(size[0]*f), int(size[1]*f)
        sc.render.filepath = str(OUT/(('draft_' if DRAFT else '')+name+'.png'))
        bpy.ops.render.render(write_still=True)
    for c in (D, C):
        c.hide_render = True
    OUT.mkdir(parents=True, exist_ok=True)
    one = [(D, (0, 0)), (C, (0, TUCK))]
    shot('Set', [(D, (0, 0)), (C, (0, -.52))], (1.75, -2.05, 1.30), (.0, -.20, .40), 55)
    shot('Set_Front', one, (-1.55, 2.05, 1.25), (0, -.12, .40), 55)
    shot('Desk_Student', [(D, (0, 0))], (.10, -1.75, 1.22), (0, 0, .42), 62)
    shot('Desk_Side', [(D, (0, 0))], (1.95, -.75, .98), (0, 0, .39), 62)
    shot('Chair_Back', [(C, (0, 0))], (1.20, -1.75, 1.10), (0, -.02, .41), 60)
    shot('Chair_Front', [(C, (0, 0))], (-1.25, 1.70, 1.12), (0, -.02, .40), 60)
    shot('Chair_Side', [(C, (0, 0))], (3.2, -.02, .52), (0, -.02, .41), 95)
    shot('Detail_Hook', one, (.95, -.50, .92), (.20, -.04, .62), 70)
    shot('Chair_Seat', [(C, (0, 0))], (.42, 1.05, 1.45), (0, -.03, .50), 62)
    shot('Detail_Seat', [(C, (0, 0))], (.85, .75, .62), (.12, .08, .40), 70)
    # 对照照片①:从后排看向讲台,4 组双人位、6 排。
    room = []
    for gx in range(4):
        for r in range(6):
            for s in (-1, 1):
                x, y = (gx-1.5)*1.85+s*PITCH/2, r*.92
                room += [(D, (x, y)), (C, (x, y-.36))]
    ground.scale = 3, 3, 1
    area((0, 2.5, 3.2), (0, 2.5, 0), 6, 170)
    shot('Classroom', room, (.95, -1.02, 1.17), (.10, 3.2, .60), 32, (1440, 900))


if __name__ == '__main__':
    made, pair = build()
    for (name, lod), o in made.items():
        o.data.calc_loop_triangles()
        print(f'{name} LOD{lod}: {len(o.data.loop_triangles)} 三角面,尺寸 '
              + ' × '.join(f'{v*1000:.0f}' for v in o.dimensions)+' mm')
    if not DRAFT:
        save(made)
    if not SAVEONLY:
        studio(made, pair)
