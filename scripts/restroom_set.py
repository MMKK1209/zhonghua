"""中华中学通用厕所内饰资产。Blender 5.3 后台生成。

blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P scripts/restroom_set.py
参数:-- draft 只出低采样草图,不写模型;-- items 只做单件;-- demo 只做示范间;-- items 0/3 只做三份中的第一份(可并行);
再写英文名只做指定的几件,如 -- items Stall Urinal。
每件资产单独存一个 .blend(models/restroom/assets),示范间另存一个文件。
单位米。靠墙的构件以墙面为 y=0,朝 -Y 伸出,原点在墙根地面。
"""
import math
import sys
from pathlib import Path

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
import classroom_set as C

ROOT = Path(__file__).resolve().parents[1]
HOME = ROOT/'models/restroom'
ASSETS, GLB, DEMO = HOME/'assets', HOME/'glb', HOME/'Restroom_Demo.blend'
OUT = ROOT/'previews/Restroom_Set'
SHARE = next(([int(q) for q in k.split('/')] for k in sys.argv if k[:1].isdigit() and '/' in k), [0, 1])
DRAFT, ONLY = 'draft' in sys.argv, [k for k in ('items', 'demo') if k in sys.argv]
PICK = {k for k in sys.argv[sys.argv.index('--')+1:] if k[:1].isupper()} if '--' in sys.argv else set()
CATALOG = '6d3f0e52-8c1b-4a7e-9d55-2f1c7be0a912'
X, Y, Z = Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1))

# 隔间。宽按平面 0.90;深按平面到门线约 1.13,取外开门常见的 1.20。
W, D = .90, 1.20
PT = .018                                  # 板厚
Z0, Z1 = .13, 1.95                         # 板底、板顶
PX = (.022, .667)                          # 两根立柱
HX, HY = .045, -D-.014                     # 门轴
DOOR = (.054, .650)
LOCK_X, LOCK_Z = .605, 1.00
# 地台。前沿比隔间前面多出 0.08,两级高度按瓷砖格和四皮红砖估算。
STEP = (.13, .24)
STEP_FRONT, STEP_MID = -D-.08, -D+.06       # 第二级贴近门(用户说明),立柱立在第一级上(照片)
# 蹲便器。长宽由照片里的红砖(240 × 115)反推。
PAN_L, PAN_W, PAN_Y = .68, .48, -.46       # PAN_Y 为中心到后墙
# 小便器。宽高由墙砖(600 × 300)反推。
UR_W, UR_H, UR_D, UR_Z = .33, .74, .31, .15
SCREEN_D, SCREEN_CUT = .42, (.23, .97)     # 隔板深;斜边从顶边离墙 0.23 处到前沿离地 0.97 处
TOP_H, TOP_D, CELL = .80, .55, .80         # 台面高、深,每盆宽

P1 = '抖音图文 2025-07(雨花校区卫生间改造),references/厕所 '
PLAN = '教学楼、STREAM、行政楼、食堂平面图'
SRC = {
    '小便器': (P1+'wc01、wc02', '高:外形、感应窗、挂墙。估算:尺寸(按 600 × 300 墙砖反推)。推定:内部曲面、下水口。'),
    '蹲便器': (P1+'wc07、wc08', '高:白瓷、方形外框、长圆角便池。估算:尺寸(按红砖反推)。推定:便池深度、下水口在前端。'),
    '脚踏阀': ('用户 2026-12-30 说明是脚踏', '冲水方式由用户说明。推定:阀体、踏板、管路的样式和尺寸。'),
    '坐便器': (PLAN+'(无障碍间)', '位置有平面依据。推定:样式和尺寸。'),
    '拖把池': (PLAN, '位置有平面依据。推定:样式和尺寸。'),
    '地漏': (PLAN+';'+P1+'wc06', '照片里能看到金属地漏,看不清花纹。推定:样式和尺寸。'),
    '洗手台': (PLAN+';宿舍 106 室台盆 wc10(2022-07)', '盆形和数量有平面依据,台下盆、银色龙头参照寝室。教学楼和 STREAM 用黑色石材台面(用户 2026-12-30 说明);行政楼、食堂的台面颜色没有依据。推定:公共厕所是否同款,全部尺寸。'),
    '隔间': (P1+'wc03 至 wc06;'+PLAN, '高:浅米灰板、银色立柱和支脚、拨杆锁、门外开。宽按平面,深取 1.20(平面约 1.13)。推定:板高、顶部横杆、挂钩、墙角码。'),
    '地台': (P1+'wc03、wc04、wc07', '高:两级、深灰砖贴面。用户 2026-12-30 说明教学楼、行政楼、STREAM 的蹲位都有两级台阶,第二级延伸到贴近门的位置。估算:两级高度、第一级宽 0.14 m。'),
    '挡板': ('用户 2026-12-30 要求示范间装上', '2025-07 的照片里没有挡板,照片是哪栋楼未知。灰色(与地砖相近)和梯形由用户说明,切角按用户画线反算。推定:其余尺寸和固定件。'),
    '镜子': ('宿舍 106 室 wc10 有镜子', '推定:公共厕所镜子的样式和尺寸。'),
    '配件': ('无', '推定:样式和尺寸。'),
    '扶手': (PLAN+'(无障碍间)', '推定:样式和尺寸。'),
    '标识': ('无', '推定:样式、颜色和尺寸。'),
    '示范': ('教学楼一层平面 ref_bd.jpg,南楼南半间;饰面照 references/厕所 wc01 至 wc06',
             '洁具位置按平面量得,误差约 ±0.05 m。推定:层高、灯、门。只供展示,不代表现场。'),
}
srgb = C.srgb
PALETTE = {
    'ceramic': ('陶瓷白', srgb(238, 239, 238), .10, 0), 'panel': ('隔间板 · 浅米灰(可换色)', srgb(217, 211, 204), .45, 0),
    'screen': ('小便器隔板 · 灰(可换色)', srgb(146, 146, 149), .45, 0), 'edge': ('隔间板封边', srgb(196, 190, 183), .5, 0), 'alu': ('银色铝材', srgb(196, 198, 200), .34, 1.),
    'chrome': ('镀铬', srgb(222, 224, 226), .10, 1.), 'steel': ('拉丝不锈钢', srgb(186, 187, 186), .32, 1.),
    'stone': ('台面石材 · 黑', srgb(24, 24, 26), .16, 0), 'stone_light': ('台面石材 · 浅色(备用)', srgb(222, 216, 207), .22, 0), 'mirror': ('镜面', srgb(240, 243, 242), .015, 1.),
    'black': ('黑塑料', srgb(28, 28, 30), .45, 0), 'white': ('白塑料', srgb(232, 232, 230), .38, 0),
    'pipe': ('白色 PVC', srgb(226, 226, 222), .42, 0), 'sign': ('标识底 · 深灰', srgb(58, 62, 67), .45, .0),
    'mark': ('标识图形 · 白', srgb(244, 244, 242), .5, 0), 'paint': ('涂料白', srgb(236, 236, 233), .85, 0),
    'dark': ('孔洞黑', srgb(8, 8, 9), .9, 0),
}
TILE = {'floor': ('地砖 300 × 300 · 深灰', (112, 112, 115), (84, 84, 86), .3, .3, .48),
        'wall': ('墙砖 600 × 300 · 白', (236, 238, 238), (186, 188, 187), .6, .3, .12)}


def materials():
    mats = {}
    for k, (name, color, rough, metal) in PALETTE.items():
        m = bpy.data.materials.new('厕所 | '+name)
        m.use_nodes = True
        m.diffuse_color = (*color, 1)
        bs = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
        bs.inputs['Base Color'].default_value = m.diffuse_color
        bs.inputs['Roughness'].default_value = rough
        bs.inputs['Metallic'].default_value = metal
        mats[k] = m
    rng = np.random.default_rng(7)
    for k, (name, c, joint, w, h, rough) in TILE.items():
        # 2 × 2 块一张,每块明暗略有不同;1 像素约 1.2 mm。
        nx, ny = (512, 512) if w == h else (1024, 512)
        y, x = np.mgrid[:ny, :nx]
        px = np.ones((ny, nx, 4), np.float32)
        tone = rng.normal(0, 3.0 if k == 'floor' else .8, (2, 2))
        grain = rng.normal(0, 2.0 if k == 'floor' else .3, (ny, nx))
        v = tone[(y*2//ny), (x*2//nx)]+grain
        dx = np.minimum(x % (nx//2), nx//2-1-x % (nx//2))
        dy = np.minimum(y % (ny//2), ny//2-1-y % (ny//2))
        line = np.minimum(dx, dy) < 1
        for i in range(3):
            px[..., i] = np.where(line, joint[i], c[i]+v)/255
        im = bpy.data.images.new('厕所_'+k, nx, ny, alpha=False)
        im.pixels.foreach_set(np.clip(px, 0, 1).ravel())
        im.update()
        im.pack()
        m = bpy.data.materials.new('厕所 | '+name)
        m.use_nodes = True
        m.diffuse_color = (*srgb(*c), 1)
        nt = m.node_tree
        bs = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
        t = nt.nodes.new('ShaderNodeTexImage')
        t.image, t.location = im, (-400, 250)
        nt.links.new(t.outputs[0], bs.inputs['Base Color'])
        bs.inputs['Roughness'].default_value = rough
        mats[k] = m
    return mats


class Build(C.Build):
    def object(self, name, mats, col, note, sharp=38):
        me = bpy.data.meshes.new(name)
        # 瓷砖 UV 从米换算到砖格,一张图是 2 × 2 块。
        for f in self.bm.faces:
            k = self.keys[f.material_index]
            if k in TILE:
                for l in f.loops:
                    u = l[self.uv].uv
                    l[self.uv].uv = u.x/(2*TILE[k][3]), u.y/(2*TILE[k][4])
        self.bm.to_mesh(me)
        self.bm.free()
        for k in self.keys:
            me.materials.append(mats[k])
        me.set_sharp_from_angle(angle=math.radians(sharp))
        o = bpy.data.objects.new(name, me)
        col.objects.link(o)
        o['依据'], o['可信度'] = SRC[note]
        o['未核实'] = '厂家、型号、实测尺寸;照片拍的是哪栋楼。'
        return o

    def lathe(self, key, p, axis, prof, n=None):
        """绕轴的旋转体。prof 为 (半径, 沿轴距离),两端封口。"""
        n = n or self.n(28, 12)
        p, a = Vector(p), Vector(axis).normalized()
        u = (Z if abs(a.z) < .9 else X).cross(a).normalized()
        v = a.cross(u)
        self.rings(key, [[p+a*h+(u*math.cos(t)+v*math.sin(t))*r for t in (math.tau*q/n for q in range(n))] for r, h in prof])

    def disc(self, key, p, axis, r, h, e=.002, n=None):
        self.lathe(key, p, axis, [(r, 0), (r, h-e), (r-e, h)], n)

    def pipe(self, key, pts, radii, r, n=None, steps=None):
        """圆角折弯圆管,逐点求正交截面。"""
        P = C.fillet(pts, radii, steps or self.n(8, 3)) if radii else [Vector(q) for q in pts]
        n = n or self.n(16, 8)
        T = [((P[min(i+1, len(P)-1)]-P[max(i-1, 0)]).normalized()) for i in range(len(P))]
        u = T[0].orthogonal().normalized()
        rings = []
        for p, t in zip(P, T):
            u = (u-t*u.dot(t)).normalized()
            w = t.cross(u)
            rings.append([p+(u*math.cos(a)+w*math.sin(a))*r for a in (math.tau*q/n for q in range(n))])
        self.rings(key, rings)

    def loft(self, key, sections, caps=True):
        """水平截面放样。sections 为 (轮廓点列, z)。"""
        self.rings(key, [[Vector((p.x, p.y, z)) for p in ring] for ring, z in sections], caps)

    def plate(self, key, outline, y0, y1, r=.001):
        """x-z 面里的轮廓,沿 y 拉伸成立板。"""
        P = [Vector((p[0], p[1])) for p in outline]
        if sum(a.x*b.y-b.x*a.y for a, b in zip(P, P[1:]+P[:1])) < 0:
            P.reverse()
        self.rings(key, [[Vector((p.x, y, p.y)) for p in P] for y in (y0, y1)])


def rr(cx, cy, w, d, r, k):
    return C.rounded(cx-w/2, cx+w/2, cy-d/2, cy+d/2, r, k)


SLOPE = None


def smooth(points, m):
    """Catmull-Rom 插值,端点重复。"""
    Q = np.array([points[0], *points, points[-1]], float)
    out = []
    for i in range(1, len(Q)-2):
        a, p, q, d = Q[i-1:i+3]
        for t in np.linspace(0, 1, m, endpoint=False):
            out.append(.5*(2*p+(q-a)*t+(2*a-5*p+4*q-d)*t*t+(3*p-a-3*q+d)*t**3))
    return np.array(out+[Q[-1]])


SLOPE = smooth([(0, .606), (.150, .606), (.166, .585), (.174, .520), (.192, .435), (.222, .365), (.262, .310), (.296, .280), (.310, .272)], 12)


# ── 洁具 ─────────────────────────────────────────────

def urinal(b):
    """下部是船头形平面的盆,口沿按侧面轮廓斜切;上部是方正的水箱段。"""
    H, HEAD, HD = UR_H, .606, .168
    n, m = b.n(20, 9), b.n(9, 4)
    # 侧面口沿:离墙距离对应的高度。盆身在各高度的深度和宽度比例。
    rim = lambda y: float(np.interp(y, SLOPE[:, 0], SLOPE[:, 1]))
    deep = lambda z: float(np.interp(z, [0, .03, .095, .175, .235, .270], [.216, .226, .252, .286, .305, UR_D]))
    wide = lambda z: float(np.interp(z, [0, .10, .20, .32, .46, HEAD], [.66, .77, .89, .97, .998, 1]))
    def loop(w, d, back):
        """平面轮廓,从后左经两侧、船头回到后右。"""
        y0, out = .105, []
        for q in range(b.n(4, 2)):
            out.append((-w, back+(y0-back)*q/b.n(4, 2)))
        for q in range(2*n+1):
            a = math.pi*(q/(2*n)-.5)
            out.append((math.copysign(w*abs(math.sin(a))**.80, a), y0+(d-y0)*math.cos(a)**.92 if abs(a) < math.pi/2-1e-9 else y0))
        for q in range(b.n(4, 2)-1, -1, -1):
            out.append((w, back+(y0-back)*q/b.n(4, 2)))
        return out
    def ring(f, e, back=0., dz=0.):
        """f 为从底到口沿的比例;e 为向内收的壁厚。"""
        top = [rim(y) for _, y in loop(UR_W/2, UR_D, 0)]
        out = []
        for j, t in enumerate(top):
            z = .27*f/.5 if f <= .5 else .27+(t-.27)*(f-.5)*2
            x, y = loop(UR_W/2*wide(z)-e, deep(z)-e*1.15, back)[j]
            out.append(Vector((x, -y, UR_Z+z+dz)))
        return out
    R = [ring(.02, .010), *[ring(f, 0) for f in np.linspace(.035, .985, 2*m)], ring(1, .0015, .0015, -.0016), ring(1, .005, .02, 0), ring(1, .010, .045, 0),
         ring(1, .0135, .052, -.004)]
    R += [ring(f, .0145, .054) for f in np.linspace(.97, .42, m+1)]
    c = Vector((0, -.155, UR_Z+.190))
    for q, z in ((.80, .205), (.45, .192), (.16, .188)):
        R.append([Vector((c.x+(p.x-c.x)*q, c.y+(p.y-c.y)*q, UR_Z+z)) for p in R[2*m+4+m]])
    b.rings('ceramic', R)
    # 水箱段与盆身同宽,底面盖住便池上口。
    k = b.n(5, 2)
    box = lambda e, z, r=.020: (C.rounded(-UR_W/2+e, UR_W/2-e, -HD+e, 0, (.0005, .0005, r, r), k), UR_Z+z)
    b.loft('ceramic', [box(.0, HEAD), box(0, H-.004), box(.004, H)])
    b.loft('ceramic', [box(.006, H-.0005, .018), box(.006, H+.010, .018), box(.011, H+.014, .015)])
    s = UR_Z+H
    b.block('steel', -.034, .034, -HD-.0025, -HD+.006, s-.080, s-.048, .0015)
    b.block('black', -.015, .015, -HD-.0040, -HD+.003, s-.071, s-.057, .0010)
    if not b.low:
        b.lathe('chrome', (0, -.155, UR_Z+.186), Z, [(.024, 0), (.024, .005), (.021, .008)])
        for q in range(6):
            t = q*math.tau/6
            b.disc('dark', (.012*math.cos(t), -.155+.012*math.sin(t), UR_Z+.1935), Z, .0032, .0012, .0003, 10)


def pan(b, y=PAN_Y, z=0):
    """原点标高 z 为完成面,瓷体嵌在地面以下,四边高出 4 mm。"""
    k = b.n(6, 3)
    L, w = PAN_L, PAN_W
    ring = lambda l, d, r, cy=0: rr(0, y+cy, d, l, r, k)
    b.loft('ceramic', [
        (ring(L, w, .018), z-.080), (ring(L, w, .018), z-.002), (ring(L-.004, w-.004, .017), z+.002), (ring(L-.014, w-.014, .015), z+.004),
        (ring(.500, .235, .070), z+.0035), (ring(.488, .223, .066), z+.001), (ring(.476, .211, .062), z-.008),
        (ring(.458, .190, .056), z-.045), (ring(.430, .160, .050), z-.066), (ring(.180, .090, .040, -.10), z-.072)])
    # 踏脚防滑条和下水口。
    if not b.low:
        for s in (-1, 1):
            for q in range(7):
                yy = y-.09+q*.030
                b.block('ceramic', *sorted((s*.142, s*.212)), yy-.005, yy+.005, z+.002, z+.0062, .0012)
    b.disc('dark', (0, y-.145, z-.0725), Z, .038, .0030, .0005)
    b.lathe('ceramic', (0, y+.226, z-.034), -Y, [(.024, -.004), (.024, .010), (.018, .012)])


def valve(b, z=0):
    """脚踏冲水阀:墙上进水,踏板朝外,出水管沿墙下到便池后端。"""
    x = .0
    b.disc('chrome', (x, 0, z+.215), -Y, .034, .008)
    b.pipe('chrome', [(x, -.004, z+.215), (x, -.058, z+.215), (x, -.058, z+.130)], [.026], .0125)
    b.lathe('chrome', (x, -.058, z+.062), Z, [(.016, 0), (.024, .004), (.026, .020), (.026, .058), (.022, .070), (.015, .076)])
    b.lathe('chrome', (x, -.078, z+.098), -Y, [(.017, 0), (.017, .016), (.013, .020), (.0075, .022), (.0075, .050)])
    b.block('chrome', x-.024, x+.024, -.196, -.118, z+.086, z+.096, .003)
    b.block('black', x-.021, x+.021, -.192, -.128, z+.0955, z+.0995, .0012)
    b.pipe('chrome', [(x, -.058, z+.066), (x, -.058, z+.002)], None, .0125)
    b.disc('chrome', (x, -.058, z), Z, .026, .006)


def egg(cy, w, f, r, n):
    """坐便器轮廓:后半椭圆短、前半椭圆长。"""
    out = []
    for q in range(n):
        a = math.tau*q/n
        s = math.sin(a)
        out.append(Vector((w*math.cos(a), cy+(r if s > 0 else f)*s)))
    return out


def toilet(b):
    n = b.n(48, 20)
    cy = -.42
    b.loft('ceramic', [
        (egg(cy, .125, .200, .240, n), 0), (egg(cy, .122, .195, .238, n), .030), (egg(cy, .118, .180, .235, n), .140),
        (egg(cy, .145, .215, .235, n), .260), (egg(cy, .180, .268, .235, n), .360), (egg(cy, .185, .278, .235, n), .392),
        (egg(cy, .180, .273, .230, n), .400), (egg(cy, .138, .215, .165, n), .400), (egg(cy, .130, .205, .155, n), .385),
        (egg(cy, .105, .160, .125, n), .300), (egg(cy, .055, .080, .070, n), .215)])
    b.disc('dark', (0, cy, .2145), Z, .040, .003, .0005)
    # 坐圈是环形,盖板掀起靠在水箱上。
    out = lambda e: egg(cy, .186-e, .281-e, .226-e, n)
    inn = lambda e: egg(cy, .120+e, .195+e, .140+e, n)
    R = [(out(.004), .402), (out(0), .408), (out(0), .418), (out(.006), .424), (inn(.006), .424), (inn(0), .418), (inn(0), .408), (inn(.004), .402)]
    rings = [[Vector((p.x, p.y, z)) for p in q] for q, z in R]
    vs = [v for q in rings for v in q]
    m = len(rings)
    b.part('white', vs, [(i*n+j, i*n+(j+1) % n, ((i+1) % m)*n+(j+1) % n, ((i+1) % m)*n+j) for i in range(m) for j in range(n)])
    tilt = Matrix.Translation((0, -.203, .430)) @ Matrix.Rotation(math.radians(-96), 4, 'X') @ Matrix.Translation((0, .203, -.430))
    lid = [[tilt @ Vector((p.x, p.y, z)) for p in q] for q, z in ((out(.004), .426), (out(0), .430), (out(0), .438), (out(.010), .444))]
    b.rings('white', lid)
    for s in (-1, 1):
        b.tube('white', [(s*.055, -.200, .4235), (s*.105, -.200, .4235)], Z, .011, .011, soft=.002)
    # 水箱与底座后部相连。
    k = b.n(5, 2)
    b.loft('ceramic', [(rr(0, -.100, .30, .190, .03, k), .300), (rr(0, -.092, .37, .176, .03, k), .400), (rr(0, -.090, .385, .172, .03, k), .770)])
    b.loft('ceramic', [(rr(0, -.090, .395, .178, .03, k), .770), (rr(0, -.090, .395, .178, .03, k), .794), (rr(0, -.090, .380, .163, .025, k), .802)])
    b.disc('chrome', (0, -.090, .801), Z, .022, .006)


def mop_sink(b):
    k = b.n(6, 3)
    c = -.255
    s = lambda d, r: rr(0, c, d, d, r, k)
    b.loft('ceramic', [(s(.420, .03), 0), (s(.420, .03), .050), (s(.490, .035), .110), (s(.500, .035), .430), (s(.496, .034), .438),
                       (s(.446, .030), .438), (s(.440, .030), .430), (s(.425, .040), .160), (s(.380, .060), .125), (s(.120, .055), .115)])
    b.disc('chrome', (0, c, .114), Z, .034, .004)
    b.disc('chrome', (0, 0, .800), -Y, .026, .006)
    b.pipe('chrome', [(0, -.003, .800), (0, -.200, .800), (0, -.200, .725)], [.022], .0100)
    b.lathe('chrome', (0, -.070, .800), Z, [(.014, -.014), (.016, 0), (.014, .022), (.008, .026), (.008, .046)])
    b.tube('chrome', [(-.030, -.070, .846), (.030, -.070, .846)], Z, .0055, .0055, soft=.002)
    b.lathe('chrome', (0, -.200, .728), -Z, [(.0125, 0), (.0125, .018), (.0105, .020)])


def drain(b):
    b.loft('steel', [(rr(0, 0, .100, .100, .004, 2), -.012), (rr(0, 0, .100, .100, .004, 2), .0015), (rr(0, 0, .096, .096, .003, 2), .0030)])
    if b.low:
        b.disc('dark', (0, 0, .0028), Z, .034, .0006, .0001)
        return
    b.disc('dark', (0, 0, .0026), Z, .036, .0008, .0001)
    b.lathe('steel', (0, 0, .0028), Z, [(.011, 0), (.011, .0020), (.010, .0024)])
    for i in range(12):                    # 十二根辐条搭在内外圈之间
        a = i*math.tau/12
        d, e = Vector((math.cos(a), math.sin(a), 0)), Vector((-math.sin(a), math.cos(a), 0))
        P = [d*r+e*s*.0028 for r, s in ((.009, -1), (.038, -1), (.038, 1), (.009, 1))]
        b.loft('steel', [([p.to_2d() for p in P], .0028), ([p.to_2d() for p in P], .0050)])


def on_rect(a, w, d):
    c, s = math.cos(a), math.sin(a)
    t = min(w/2/abs(c) if abs(c) > 1e-9 else 9, d/2/abs(s) if abs(s) > 1e-9 else 9)
    return Vector((c*t, s*t))


def faucet(b, x, y, z):
    b.lathe('chrome', (x, y, z), Z, [(.026, 0), (.026, .005), (.020, .010), (.0185, .080), (.0205, .098), (.017, .106)])
    P = [Vector(p) for p in ((x, y-.008, z+.070), (x, y-.050, z+.088), (x, y-.100, z+.088), (x, y-.128, z+.072))]
    b.tube('chrome', C.fillet(P, [.04, .025], b.n(6, 2)), X, .0135, .0095, soft=.002)
    b.tube('chrome', [(x, y+.006, z+.106), (x, y-.078, z+.128)], X, .0090, .0045, soft=.002)


def counter(b, n=1, shape='圆', cell=CELL, width=None):
    """石材台面、台下盆、龙头、存水弯、三角支架。n 为盆数,width 为总宽。"""
    width = width or n*cell
    y = -TOP_D/2-.012
    N = b.n(64, 24)
    if shape == '圆':
        hole = lambda e: [Vector((c.x*(.205-e), c.y*(.160-e))) for c in (Vector((math.cos(a), math.sin(a))) for a in A)]
    else:
        def hole(e):
            q, w, d, r = 5, .215-e, .150-e, .045
            return [Vector((math.copysign(w*abs(math.cos(a))**(2/q), math.cos(a)), math.copysign(d*abs(math.sin(a))**(2/q), math.sin(a)))) for a in A]
    # 角度里含台面单元的四个角,相邻单元在边上的点重合。
    base = [math.tau*i/N for i in range(N)]
    corner = [math.atan2(sy*TOP_D, sx*cell) % math.tau for sx in (1, -1) for sy in (1, -1)]
    A = sorted({round(a, 9) for a in base+corner})
    m = len(A)
    z1, z0 = TOP_H, TOP_H-.020
    xs = [(i-(n-1)/2)*cell for i in range(n)]
    verts, faces, at = [], [], {}
    def v(x, yy, z):
        q = (round(x, 6), round(yy, 6), round(z, 6))
        if q not in at:
            at[q] = len(verts)
            verts.append(q)
        return at[q]
    ex = (width-n*cell)/2
    for i, x in enumerate(xs):
        R = []
        for a in A:
            p = on_rect(a, cell, TOP_D)
            px, py = x+p.x, -TOP_D/2+p.y
            if i == 0 and abs(p.x+cell/2) < 1e-7:
                px -= ex
            if i == n-1 and abs(p.x-cell/2) < 1e-7:
                px += ex
            R.append((px, py))
        H1, H0 = [(x+p.x, y+p.y) for p in hole(0)], [(x+p.x, y+p.y) for p in hole(0)]
        for j in range(m):
            q = (j+1) % m
            faces.append((v(*R[j], z1), v(*R[q], z1), v(*H1[q], z1), v(*H1[j], z1)))
            faces.append((v(*R[j], z0), v(*H0[j], z0), v(*H0[q], z0), v(*R[q], z0)))
            faces.append((v(*H1[j], z1), v(*H1[q], z1), v(*H0[q], z0), v(*H0[j], z0)))
            inner = lambda s: abs(R[j][0]-(x+s*cell/2)) < 1e-6 and abs(R[q][0]-(x+s*cell/2)) < 1e-6
            if not ((i > 0 and inner(-1)) or (i < n-1 and inner(1))):
                faces.append((v(*R[j], z1), v(*R[j], z0), v(*R[q], z0), v(*R[q], z1)))
    b.part('stone', verts, faces)
    w = width/2
    b.block('stone', -w, w, -TOP_D, -TOP_D+.020, TOP_H-.100, z0+.0002, .0015)
    b.block('stone', -w, w, -.018, -.0002, TOP_H-.0002, TOP_H+.100, .0015)
    for x in xs:
        prof = [(-.018, 0), (0, 0), (.004, .012), (.014, .055), (.045, .105), (.095, .128)]
        off = lambda e, z: [Vector((x+p.x, y+p.y, z)) for p in hole(e)]
        inside = [off(-.018, z0-.0002)]+[off(e, z0-h-.0002) for e, h in prof[1:]]
        outside = [off(e-.010 if e > .1 else e-.009, z0-h-.010) for e, h in prof[::-1][:-1]]+[off(-.018, z0-.010)]
        R = inside+outside
        # 内外壁首尾相接,盆底各封一面。
        q = len(inside)
        f = [(i*m+j, i*m+(j+1) % m, ((i+1) % len(R))*m+(j+1) % m, ((i+1) % len(R))*m+j) for i in range(len(R)) if i != q-1 for j in range(m)]
        f += [tuple((q-1)*m+j for j in range(m)), tuple(q*m+j for j in range(m))[::-1]]
        b.part('ceramic', [p for r in R for p in r], f)
        zb = z0-.1282
        b.lathe('chrome', (x, y, zb-.001), Z, [(.024, 0), (.024, .003), (.018, .0045)])
        if not b.low:
            b.disc('dark', (x, y, zb+.003), Z, .013, .0012, .0002)
        b.pipe('pipe', [(x, y, zb-.006), (x, y, .46), (x, y+.075, .46), (x, y+.075, .53), (x, -.002, .53)], [.032, .032, .025], .016)
        b.disc('pipe', (x, 0, .53), -Y, .034, .006)
        faucet(b, x, -.066, TOP_H)
    k = max(2, n+1)
    for i in range(k):                     # 角钢支架,顶在台面和墙之间
        x = -w+.10+(2*w-.20)*i/(k-1)
        b.block('steel', x-.015, x+.015, -TOP_D+.03, -.0005, z0-.004, z0+.0006, .0004)
        b.block('steel', x-.015, x+.015, -.0045, -.0005, z0-.36, z0-.0035, .0004)
        b.tube('steel', [(x, -.002, z0-.33), (x, -TOP_D+.10, z0-.002)], X, .009, .004, b.n(8, 4))


# ── 隔间 ─────────────────────────────────────────────

def panel(b, x0, x1, y0, y1, z0=Z0, z1=Z1):
    """板芯和四周封边合在一起,两面为板色。"""
    b.block('panel', x0, x1, y0, y1, z0, z1, .0015)


def foot(b, x, y):
    b.lathe('alu', (x, y, 0), Z, [(.028, 0), (.028, .006), (.024, .012), (.0165, .070), (.0150, .078)])


def clip(b, x, s, z):
    """隔板与墙之间的角码。"""
    b.block('alu', x+s*PT/2 if s > 0 else x-PT/2-.003, x+PT/2+.003 if s > 0 else x-PT/2, -.045, -.0005, z-.02, z+.02, .0005)
    b.block('alu', x+PT/2+.0008 if s > 0 else x-PT/2-.032, x+PT/2+.032 if s > 0 else x-PT/2-.0008, -.0035, -.0003, z-.0193, z+.0193, .0005)


def side_panel(b, x):
    panel(b, x-PT/2, x+PT/2, -D-PT/2, -.004)
    for z in (.35, 1.05, 1.75):
        for s in (-1, 1):
            clip(b, x, s, z)


def stall(b):
    side_panel(b, 0)
    for x in PX:
        foot(b, x, -D)
        b.tube('alu', [(x, -D, .070), (x, -D, Z1+.004)], X, .0130, .0130)
    panel(b, PX[1]+.0125, W-PT/2, -D-PT/2, -D+PT/2)
    b.block('alu', -PT/2, W-PT/2, -D-.0225, -D+.0225, Z1, Z1+.038, .003)
    # 固定半边合页管,与立柱相连。
    for z0, z1 in ((.20, .55), (.95, 1.25), (1.60, 1.90)):
        b.tube('alu', [(HX, HY, z0), (HX, HY, z1)], X, .0075, .0075)
        b.block('alu', PX[0]+.006, HX, HY-.002, HY+.0060, z0+.004, z1-.004, .0004)
    # 门碰:扣板伸到门板背后 14 mm,门只能外开。
    b.block('alu', PX[1]-.0125, PX[1]+.008, -D+.006, -D+.0190, LOCK_Z-.045, LOCK_Z+.045, .0005)
    b.block('alu', DOOR[1]-.014, PX[1], -D+.0150, -D+.0184, LOCK_Z-.0443, LOCK_Z+.0443, .0005)


def door(b):
    """原点在门轴,关闭时朝 +X。"""
    o = Vector((HX, HY, 0))
    y0, y1 = -D-PT/2-o.y, -D+PT/2-o.y
    x0, x1 = DOOR[0]-o.x, DOOR[1]-o.x
    panel(b, x0, x1, y0, y1, Z0, Z1-.006)      # 门顶与横杆留 6 mm
    b.block('alu', x0+.0005, x0+.030, y0-.0016, y0+.0004, Z0+.03, Z1-.03, .0005)
    for z0, z1 in ((.56, .94), (1.26, 1.59)):
        b.tube('alu', [(0, 0, z0), (0, 0, z1)], X, .0075, .0075)
        b.block('alu', 0, x0+.006, y0-.0016, y0+.0004, z0+.004, z1-.004, .0004)
    if not b.low:
        for q in range(8):
            C.screw(b, (x0+.022, y0-.0012, .24+q*.21), -Y, .0035)
    lx = LOCK_X-o.x
    # 外侧:圆形指示牌和翻片。
    b.disc('white', (lx, y0+.0005, LOCK_Z), -Y, .026, .009)
    b.block('white', lx-.020, lx+.020, y0-.016, y0-.004, LOCK_Z-.044, LOCK_Z-.020, .003)
    b.block('mark', lx-.012, lx+.012, y0-.0092, y0-.0080, LOCK_Z+.006, LOCK_Z+.016, .0003)
    # 内侧:圆座、拨杆、闩舌、挂钩。
    b.disc('white', (lx, y1-.0005, LOCK_Z), Y, .028, .011)
    b.tube('white', [(lx, y1+.016, LOCK_Z+.008), (lx+.012, y1+.020, LOCK_Z-.075)], Y, .0075, .0090, soft=.003)
    b.block('alu', lx+.014, x1+.001, y1-.0002, y1+.0040, LOCK_Z-.010, LOCK_Z+.010, .0008)
    hx = (x0+x1)/2
    b.disc('steel', (hx, y1-.0005, 1.62), Y, .018, .005)
    b.pipe('steel', [(hx, y1+.003, 1.625), (hx, y1+.045, 1.605), (hx, y1+.050, 1.645)], [.010], .0045)


def end_panel(b):
    """收尾板:紧贴最后一间固定板的端头,立柱在板的内侧。"""
    side_panel(b, 0)
    x, y = -PX[0], -D+PT/2+.0130
    foot(b, x, y)
    b.tube('alu', [(x, y, .070), (x, y, Z1)], X, .0130, .0130)
    b.block('alu', -PT/2-.0002, PT/2, -D-.0225, -D+.0225, Z1, Z1+.038, .003)


def platform(b, width=W, pans=1):
    """两级地台,留出蹲便器的洞口。"""
    cell = width/pans
    ys = [0, PAN_Y+PAN_L/2, PAN_Y-PAN_L/2, STEP_MID]
    z = STEP[1]
    verts, faces, at = [], [], {}
    def v(*p):
        q = tuple(round(c, 6) for c in p)
        if q not in at:
            at[q] = len(verts)
            verts.append(q)
        return at[q]
    def quad(*p):
        faces.append([v(*q) for q in p])
    xs = [0]
    holes = []
    for i in range(pans):
        c = (i+.5)*cell
        xs += [c-PAN_W/2, c+PAN_W/2]
        holes.append((c-PAN_W/2, c+PAN_W/2))
    xs.append(width)
    dz = z-.082
    for a, c in zip(xs, xs[1:]):
        for y0, y1 in zip(ys, ys[1:]):
            h = (a, c) in holes and y0 == ys[1]
            if h:
                quad((a, y0, dz), (c, y0, dz), (c, y1, dz), (a, y1, dz))
                quad((a, y0, z), (c, y0, z), (c, y0, dz), (a, y0, dz))
                quad((a, y1, z), (c, y1, z), (c, y1, dz), (a, y1, dz))
                quad((a, y0, z), (a, y1, z), (a, y1, dz), (a, y0, dz))
                quad((c, y0, z), (c, y1, z), (c, y1, dz), (c, y0, dz))
            else:
                quad((a, y0, z), (c, y0, z), (c, y1, z), (a, y1, z))
        quad((a, STEP_MID, z), (c, STEP_MID, z), (c, STEP_MID, STEP[0]), (a, STEP_MID, STEP[0]))
        quad((a, STEP_MID, STEP[0]), (c, STEP_MID, STEP[0]), (c, STEP_FRONT, STEP[0]), (a, STEP_FRONT, STEP[0]))
        quad((a, STEP_FRONT, STEP[0]), (c, STEP_FRONT, STEP[0]), (c, STEP_FRONT, 0), (a, STEP_FRONT, 0))
        quad((a, 0, z), (c, 0, z), (c, 0, 0), (a, 0, 0))
    for x in (0, width):
        faces.append([v(x, y, z) for y in ys]+[v(x, STEP_MID, STEP[0]), v(x, STEP_FRONT, STEP[0]), v(x, STEP_FRONT, 0), v(x, 0, 0)])
    bx = sorted(xs)
    faces.append([v(x, 0, 0) for x in bx]+[v(x, STEP_FRONT, 0) for x in bx[::-1]])
    b.part('floor', verts, faces)


# ── 配件 ─────────────────────────────────────────────

def screen(b):
    """小便器隔板,挂墙,梯形。原点在墙根,板底离地 0.45。切角按用户在渲染图上画的红线反算。"""
    corner = [(0, -.008, .45), (0, -SCREEN_D, .45), (0, -SCREEN_D, SCREEN_CUT[1]), (0, -SCREEN_CUT[0], 1.25), (0, -.008, 1.25)]
    P = C.fillet(corner, [.040, .080, .080], b.n(8, 3))      # 下前角、斜边下端、斜边上端
    n, N = len(P), []
    for i in range(n):
        t = (P[(i+1) % n]-P[i]).normalized()+(P[i]-P[i-1]).normalized()
        N.append(Vector((0, t.z, -t.y)).normalized())
    r, k = .003, b.n(3, 1)                 # 板边小圆边
    if sum((p-Vector((0, -.2, .85))).dot(q) for p, q in zip(P, N)) < 0:
        N = [-q for q in N]
    side = [(r*(1-math.sin(a)), r*(1-math.cos(a))) for a in (q*math.pi/2/k for q in range(k+1))]
    b.rings('screen', [[p-q*e+X*(h-PT/2) for p, q in zip(P, N)] for e, h in side]
            + [[p-q*e+X*(PT/2-h) for p, q in zip(P, N)] for e, h in side[::-1]])
    for z in (.60, 1.10):
        for s in (-1, 1):
            clip(b, 0, s, z)


def mirror(b, w=1.50):
    b.block('alu', -w/2, w/2, -.012, -.0003, 1.00, 1.90, .001)
    b.block('mirror', -w/2+.002, w/2-.002, -.0165, -.0118, 1.002, 1.898, .0008)


def paper(b):
    """大卷纸盒,原点在墙根,中心离地 0.85。"""
    b.lathe('steel', (0, -.0003, .85), -Y, [(.132, 0), (.132, .100), (.128, .110), (.120, .114)], b.n(48, 20))
    b.block('dark', -.050, .050, -.080, -.045, .7170, .7215, .0004)
    b.block('white', -.045, .045, -.0634, -.0626, .640, .7200, .0002)
    b.disc('chrome', (0, -.113, .945), -Y, .009, .003)


def soap(b):
    b.loft('steel', [(rr(0, -.050, .110, .098, .012, b.n(4, 2)), 1.050), (rr(0, -.050, .110, .098, .012, b.n(4, 2)), 1.236), (rr(0, -.050, .102, .090, .010, b.n(4, 2)), 1.240)])
    b.block('black', -.012, .012, -.0998, -.0985, 1.120, 1.180, .0004)
    b.block('chrome', -.020, .020, -.122, -.096, 1.070, 1.084, .003)
    b.lathe('black', (0, -.075, 1.052), -Z, [(.008, 0), (.007, .022)])


def bin_(b):
    n = b.n(48, 20)
    b.lathe('steel', (0, 0, 0), Z, [(.118, .001), (.120, .004), (.120, .560), (.122, .564), (.122, .600), (.118, .606), (.092, .608),
                                   (.090, .604), (.088, .520)], n)
    b.disc('black', (0, 0, .5195), Z, .0875, .002, .0004, n)
    b.lathe('black', (0, 0, -.0), Z, [(.1215, 0), (.1215, .018), (.1195, .020)], n)


def grab_l(b):
    """L 形扶手:横杆离地 0.70,竖杆到 1.40。"""
    r = .0175
    b.pipe('steel', [(-.70, -.085, .70), (0, -.085, .70), (0, -.085, 1.40)], [.06], r)
    for x, z in ((-.66, .70), (-.08, .70), (0, 1.36)):
        b.tube('steel', [(x, -.001, z), (x, -.085, z)], X, .011, .011)
        b.disc('steel', (x, 0, z), -Y, .038, .008)
    for p, q in (((-.703, -.085, .70), (-.698, -.085, .70)), ((0, -.085, 1.398), (0, -.085, 1.403))):
        b.tube('steel', [p, q], Y, r, r)


def grab_u(b):
    """洗手盆或坐便器旁的上翻扶手,放下状态。"""
    r = .0160
    b.pipe('steel', [(0, -.012, .80), (0, -.700, .80), (0, -.700, .64), (0, -.012, .64)], [.07, .07], r)
    b.block('steel', -.050, .050, -.014, -.0003, .56, .88, .003)
    if not b.low:
        for z in (.59, .85):
            for x in (-.034, .034):
                C.screw(b, (x, -.013, z), -Y, .005)


def sign(b, kind):
    """0.20 m 方牌,中心离地 1.60。"""
    c = 1.60
    out = C.rounded(-.10, .10, c-.10, c+.10, .006, b.n(4, 2))
    b.plate('sign', out, -.0060, -.0003)
    y0, y1 = -.0072, -.0055
    if kind in '男女':
        b.disc('mark', (0, y1, c+.058), -Y, .0145, .0017, .0002)
        if kind == '男':
            H = [(-.030, .037), (.030, .037), (.034, .033), (.034, -.018), (.024, -.018), (.024, .022), (.019, .022), (.019, -.076),
                 (.0035, -.076), (.0035, -.020), (-.0035, -.020), (-.0035, -.076), (-.019, -.076), (-.019, .022), (-.024, .022), (-.024, -.018),
                 (-.034, -.018), (-.034, .033)]
        else:
            H = [(-.022, .037), (.022, .037), (.027, .033), (.043, -.014), (.034, -.017), (.021, .018), (.018, .018), (.034, -.034), (.017, -.034),
                 (.017, -.076), (.004, -.076), (.004, -.034), (-.004, -.034), (-.004, -.076), (-.017, -.076), (-.017, -.034), (-.034, -.034),
                 (-.018, .018), (-.021, .018), (-.034, -.017), (-.043, -.014), (-.027, .033)]
        b.plate('mark', [(x, c+z) for x, z in H], y0, y1)
        return
    b.disc('mark', (-.012, y1, c+.066), -Y, .0115, .0017, .0002)
    def stroke(P, w):
        """等宽折线,转角处取角平分线。"""
        P = [Vector(p) for p in P]
        L, R = [], []
        for i, p in enumerate(P):
            t = [(P[j+1]-P[j]).normalized() for j in (i-1, i) if 0 <= j < len(P)-1]
            n = sum((Vector((-q.y, q.x)) for q in t), Vector((0, 0))).normalized()
            s = w/2/n.dot(Vector((-t[0].y, t[0].x)))
            L.append(p+n*s)
            R.append(p-n*s)
        b.plate('mark', [(p.x, c+p.y) for p in L+R[::-1]], y0, y1)
    # 一笔:身体、大腿、小腿;一笔:手臂;一笔:轮子。
    stroke([(-.012, .050), (-.007, -.006), (.030, -.006), (.046, -.052), (.060, -.047)], .012)
    stroke([(-.0025, .023), (.026, .023)], .009)
    m = b.n(28, 14)
    stroke([(-.010+.044*math.cos(a), -.032+.044*math.sin(a)) for a in (math.radians(112+218*i/m) for i in range(m+1))], .010)


ITEMS = [  # 名称、英文、构造、依据、说明
    ('小便器', 'Urinal', urinal, '小便器', '原点在墙根地面。感应冲水。'),
    ('蹲便器', 'SquatPan', lambda b: pan(b), '蹲便器', '原点在后墙根、地面完成面。瓷体嵌在完成面以下 80 mm,配地台使用(放在 0.24 m 高处);不用地台时地面要留 0.68 × 0.48 m 的洞。'),
    ('脚踏冲水阀', 'FootValve', valve, '脚踏阀', '原点在后墙根。与蹲便器同一中线。'),
    ('坐便器', 'Toilet', toilet, '坐便器', '无障碍间用,盖板掀起。'),
    ('拖把池', 'MopSink', mop_sink, '拖把池', '带墙上龙头。'),
    ('地漏', 'FloorDrain', drain, '地漏', '原点在地面完成面中心。'),
    *[(f'洗手台_{s}盆{n}', f'Counter{e}{n}', (lambda n, s: lambda b: counter(b, n, s))(n, s), '洗手台',
       f'{n} 个{s}盆,台面高 0.80 m。黑色石材;文件里另存一种浅色石材,可换到同一材质槽。形态键“每侧加宽”一格 0.10 m。') for s, e in (('圆', 'Round'), ('方', 'Square')) for n in (1, 2, 3)],
    ('隔间单元', 'Stall', stall, '隔间', '原点在后墙根、左侧隔板中线。向 +X 每 0.90 m 连排。形态键调宽深,一格 0.10 m。门是子物体,绕 Z 转负角为外开。'),
    ('隔间收尾板', 'StallEnd', end_panel, '隔间', '放在最后一间的右侧隔板中线上;右侧靠墙时不用。形态键调深。'),
    ('地台', 'Platform', platform, '地台', '一间宽,带蹲便器洞口。隔间放在 0.13 m 高处,蹲便器和冲水阀放在 0.24 m 高处。形态键调宽深。'),
    ('小便器挡板', 'UrinalScreen', screen, '挡板', '装在相邻两个小便器正中,原点在墙根。2025-07 的照片里没有。'),
    ('镜子', 'Mirror', mirror, '镜子', '宽 1.50 m。形态键“每侧加宽”一格 0.10 m。'),
    ('大卷纸盒', 'PaperBox', paper, '配件', '中心离地 0.85 m。'),
    ('皂液器', 'SoapDispenser', soap, '配件', '离地 1.05 至 1.24 m。'),
    ('垃圾桶', 'Bin', bin_, '配件', '原点在底面中心。'),
    ('无障碍扶手_L形', 'GrabBarL', grab_l, '扶手', '横杆离地 0.70 m,竖杆到 1.40 m。'),
    ('无障碍扶手_上翻', 'GrabBarFold', grab_u, '扶手', '放下状态,上杆离地 0.80 m。'),
    *[(f'标识牌_{k}', f'Sign{e}', (lambda k: lambda b: sign(b, k))(k), '标识', '0.20 m 方牌,中心离地 1.60 m。')
      for k, e in (('男', 'Men'), ('女', 'Women'), ('无障碍', 'Accessible'))],
]
KEYS = {  # 形态键:名称、下限、上限、顶点位移
    '隔间单元': [('宽 +0.10 m', -1, 4, lambda p: X*.1*(p.x > PX[1]+.03)), ('深 +0.10 m', -2, 5, lambda p: -Y*.1*(p.y < -.6))],
    '隔间收尾板': [('深 +0.10 m', -2, 5, lambda p: -Y*.1*(p.y < -.6))],
    '地台': [('宽 +0.10 m', -1, 4, lambda p: X*.1*(0 if p.x < .01 else .5 if p.x < W-.01 else 1)), ('深 +0.10 m', -2, 5, lambda p: -Y*.1*(p.y < PAN_Y-PAN_L/2-.01))],
    '镜子': [('每侧加宽 +0.10 m', -3, 10, lambda p: X*.1*math.copysign(1, p.x))],
}


def add_keys(o, kind):
    todo = KEYS.get(kind)
    if kind.startswith('洗手台'):
        w = o.dimensions.x/2 or max(v.co.x for v in o.data.vertices)
        todo = [('每侧加宽 +0.10 m', 0, 5, lambda p: X*.1*(math.copysign(1, p.x) if abs(p.x) > w-.005 else 0))]
    if not todo:
        return
    o.shape_key_add(name='标准', from_mix=False)
    for name, lo, hi, fn in todo:
        k = o.shape_key_add(name=name, from_mix=False)
        for v, q in zip(o.data.vertices, k.data):
            q.co = v.co+fn(v.co)
        k.slider_min, k.slider_max = lo, hi
        k.value = 0


def collection(name, parent=None):
    c = bpy.data.collections.new(name)
    (parent or bpy.context.scene.collection).children.link(c)
    return c


def place_door(leaf, body):
    """门跟着隔间走;隔间加深时,用驱动让门一起前移。"""
    leaf.parent = body
    leaf.location = HX, HY, 0
    d = leaf.driver_add('location', 1).driver
    d.type = 'SCRIPTED'
    v = d.variables.new()
    v.name = 'k'
    v.targets[0].id_type = 'KEY'
    v.targets[0].id = body.data.shape_keys
    v.targets[0].data_path = 'key_blocks["深 +0.10 m"].value'
    d.expression = f'{HY:.4f}-0.1*k'
    leaf.lock_location = True, True, True
    leaf.lock_rotation = True, True, False


def fresh():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.unit_settings.system = 'METRIC'
    return materials()


def asset(mats, item, lod):
    """一件资产放在一个集合里,原点就是世界原点。"""
    name, _, fn, note, text = item
    c = collection(f'厕所_{name}_LOD{lod}')
    b = Build(low=bool(lod))
    fn(b)
    o = b.object(f'SM_厕所_{name}_LOD{lod}', mats, c, note)
    o['说明'] = text
    parts = [o]
    add_keys(o, name)
    if name == '隔间单元':
        b = Build(low=bool(lod))
        door(b)
        parts.append(b.object(f'SM_厕所_隔间门_LOD{lod}', mats, c, note))
        place_door(parts[1], o)
    return c, parts


def tris(parts):
    n = 0
    for o in parts:
        o.data.calc_loop_triangles()
        n += len(o.data.loop_triangles)
    return n


# ── 示范间 ────────────────────────────────────────────

ROOM = (5.18, 4.14)                        # 主间净宽、净深,按平面量
FRONT = (5.31, 7.63, .44, 3.35)            # 前室
GAP = (1.12, 2.56)                         # 两间之间的通道
EXIT = (1.25, 2.30)                        # 外门
CEIL = 2.70
STALL_X = ROOM[0]-5*W


def walls(b):
    t = .10
    def box(x0, x1, y0, y1, z0=0, z1=CEIL, key='wall'):
        V = [(x, y, z) for x in (x0, x1) for y in (y0, y1) for z in (z0, z1)]
        b.part(key, V, [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)])
    a, d = ROOM
    f0, f1, g0, g1 = FRONT
    box(-t, 0, -t, d+t)
    box(0, a, d, d+t)
    box(0, a, -t, 0)
    box(a, f0, -t, GAP[0])
    box(a, f0, GAP[1], d+t)
    box(a, f0, *GAP, 2.10)
    box(f0, f1+t, g1, g1+t)
    box(f0, f1+t, g0-t, g0)
    box(f1, f1+t, g0, EXIT[0])
    box(f1, f1+t, EXIT[1], g1)
    box(f1, f1+t, *EXIT, 2.10)


def floor(b):
    """两间和门洞下面连成一整块的地面。"""
    verts, faces, at = [], [], {}
    def v(x, y, z):
        q = round(x, 5), round(y, 5), z
        if q not in at:
            at[q] = len(verts)
            verts.append(q)
        return at[q]
    a, d = ROOM
    xs = sorted({0, a, FRONT[0], FRONT[1]+.1})
    ys = sorted({0, FRONT[2], GAP[0], EXIT[0], EXIT[1], GAP[1], FRONT[3], d})
    zb = -.12
    solid = {}
    for i, (p, q) in enumerate(zip(xs, xs[1:])):
        for j, (r, s) in enumerate(zip(ys, ys[1:])):
            cx, cy = (p+q)/2, (r+s)/2
            ok = cx < a or (cx < FRONT[0] and GAP[0] < cy < GAP[1]) or (FRONT[0] < cx < FRONT[1] and FRONT[2] < cy < FRONT[3]) \
                or (cx > FRONT[1] and EXIT[0] < cy < EXIT[1])
            solid[i, j] = ok
    for (i, j), ok in solid.items():
        if not ok:
            continue
        p, q, r, s = xs[i], xs[i+1], ys[j], ys[j+1]
        faces.append((v(p, r, 0), v(q, r, 0), v(q, s, 0), v(p, s, 0)))
        faces.append((v(p, r, zb), v(p, s, zb), v(q, s, zb), v(q, r, zb)))
        for di, dj, e in ((-1, 0, ((p, s), (p, r))), (1, 0, ((q, r), (q, s))), (0, -1, ((p, r), (q, r))), (0, 1, ((q, s), (p, s)))):
            if not solid.get((i+di, j+dj)):
                m, n = e
                faces.append((v(*m, 0), v(*m, zb), v(*n, zb), v(*n, 0)))
    b.part('floor', verts, faces)


def ceiling(b):
    a, d = ROOM
    b.block('paint', 0, a, 0, d, CEIL, CEIL+.02, .001)
    b.block('paint', FRONT[0], FRONT[1], FRONT[2], FRONT[3], CEIL, CEIL+.02, .001)


def demo(mats, made):
    root = collection('厕所 | 示范间')
    room, fit = (collection(n, root) for n in ('示范间_房间', '示范间_洁具'))
    for name, fn in (('墙面', walls), ('地面', floor), ('吊顶', ceiling)):
        b = Build()
        fn(b)
        b.object('示范间_'+name, mats, room, '示范')
    count = {}
    def put(name, x, y, z=0, r=0, col=fit, src=None):
        """共享网格的副本。r 为绕 Z 的角度。"""
        body = src or made[name, 0][0]
        count[name] = i = count.get(name, 0)+1
        o = bpy.data.objects.new(f'示范间_{name}_{i:02d}', body.data)
        for k in ('依据', '可信度', '未核实'):
            o[k] = body[k]
        o.location, o.rotation_euler.z = (x, y, z), math.radians(r)
        col.objects.link(o)
        return o
    def cubicle(x, y, swing):
        """地台落地,隔间立在第一级上,蹲便器嵌在第二级里。"""
        z, zp = STEP
        put('地台', x, y)
        s = put('隔间单元', x, y, z)
        leaf = put('隔间门', HX, HY, src=made['隔间单元', 0][1])
        leaf.parent = s
        leaf.rotation_euler.z = -math.radians(swing)
        c = x+W/2
        put('蹲便器', c, y, zp)
        put('脚踏冲水阀', c, y, zp)
        # 纸盒挂在左侧隔板朝里的一面。
        put('大卷纸盒', x+PT/2, y-.62, zp-.10, 90)
    a, d = ROOM
    for i, swing in enumerate((0, 0, 172, 0, 62)):
        cubicle(STALL_X+i*W, d, swing)
    south, west = (1.44, 2.23, 3.02, 3.82, 4.62), (d-2.37, d-3.16)
    for x in south:
        put('小便器', x, 0, r=180)
    for y in west:
        put('小便器', 0, y, r=90)
    # 相邻两个小便器正中各一块隔板(用户 2026-12-30 要求装上)。
    for p, q in zip(south, south[1:]):
        put('小便器挡板', (p+q)/2, 0, r=180)
    put('小便器挡板', 0, sum(west)/2, r=90)
    put('地漏', 3.43, .16)
    put('地漏', .25, d-.35)
    f0, f1, g0, g1 = FRONT
    b = Build()
    counter(b, 2, '方', 1.0, f1-f0)
    big = b.object('示范间_洗手台_方盆2_通长', mats, fit, '洗手台')
    big.location = (f0+f1)/2, g1, 0
    twin = bpy.data.objects.new('示范间_洗手台_方盆2_通长_南', big.data)
    twin.location, twin.rotation_euler.z = ((f0+f1)/2, g0, 0), math.pi
    fit.objects.link(twin)
    for k in ('依据', '可信度', '未核实'):
        twin[k] = big[k]
    b = Build()
    mirror(b, f1-f0-.10)
    glass = b.object('示范间_镜子_通长', mats, fit, '镜子')
    glass.location = (f0+f1)/2, g1, 0
    two = bpy.data.objects.new('示范间_镜子_通长_南', glass.data)
    two.location, two.rotation_euler.z = ((f0+f1)/2, g0, 0), math.pi
    fit.objects.link(two)
    for k in ('依据', '可信度', '未核实'):
        two[k] = glass[k]
    put('皂液器', f1, g1-.28, r=-90)
    put('皂液器', f1, g0+.28, r=-90)
    put('垃圾桶', f0+.18, GAP[1]+.14)
    put('标识牌_男', f1+.10, EXIT[1]+.30, r=90)
    return root


def layer(name, node=None):
    node = node or bpy.context.view_layer.layer_collection
    if node.collection.name == name:
        return node
    return next((h for c in node.children if (h := layer(name, c))), None)


def purge():
    while bpy.data.orphans_purge(do_recursive=True):
        pass


def save_item(item):
    """单件文件:LOD0、LOD1 两个集合,贴图内嵌,预览图写进资产标记。"""
    mats = fresh()
    made = {lod: asset(mats, item, lod) for lod in (0, 1)}
    mats['stone_light'].use_fake_user = item[0].startswith('洗手台')
    purge()
    bpy.context.view_layer.update()
    name, en, _, _, text = item
    print(f'{en} {name}: {tris(made[0][1])} / {tris(made[1][1])} 三角面,尺寸 '
          + ' × '.join(f'{v*1000:.0f}' for v in made[0][1][0].dimensions)+' mm')
    png = portrait(name, en, *made[0])
    if DRAFT:
        return
    for lod, (c, parts) in made.items():
        c.asset_mark()
        c.asset_data.description = ('近景。' if not lod else '远景。')+text+parts[0]['可信度']
        c.asset_data.catalog_id = CATALOG
        for t in ('厕所', '中华中学'):
            c.asset_data.tags.new(t)
        with bpy.context.temp_override(id=c):
            bpy.ops.ed.lib_id_load_custom_preview(filepath=str(png))
    layer(made[1][0].name).hide_viewport = True
    made[1][0].hide_render = True
    purge()
    bpy.ops.wm.save_as_mainfile(filepath=str(ASSETS/f'{en}.blend'), compress=True)
    layer(made[1][0].name).hide_viewport = False
    for lod, (c, parts) in made.items():
        for q in bpy.context.scene.objects:
            q.select_set(q in parts)
        bpy.ops.export_scene.gltf(filepath=str(GLB/f'{en}_LOD{lod}.glb'), use_selection=True, export_extras=True,
                                  export_morph=False, export_animations=False)


# ── 出图 ─────────────────────────────────────────────

def cycles(sc, samples):
    sc.render.engine = 'CYCLES'
    sc.cycles.samples = 32 if DRAFT else samples
    sc.cycles.use_denoising = True
    try:
        pr = bpy.context.preferences.addons['cycles'].preferences
        for kind in ('OPTIX', 'CUDA'):
            pr.compute_device_type = kind
            pr.get_devices()
            if any(d.type == kind for d in pr.devices):
                for d in pr.devices:
                    d.use = d.type == kind
                sc.cycles.device = 'GPU'
                break
    except (KeyError, TypeError) as e:
        print('GPU 不可用,改用 CPU', e)
    sc.view_settings.view_transform = 'AgX'
    sc.view_settings.look = 'AgX - Medium High Contrast'
    w = bpy.data.worlds.new('棚')
    sc.world = w
    w.use_nodes = True
    bg = next(n for n in w.node_tree.nodes if n.type == 'BACKGROUND')
    bg.inputs[0].default_value = .93, .96, 1, 1
    return bg


def aim(o, p, t):
    o.location = p
    o.rotation_euler = (Vector(t)-Vector(p)).to_track_quat('-Z', 'Y').to_euler()


def lamp(col, p, t, size, power, glossy=False):
    l = bpy.data.lights.new('灯', 'AREA')
    l.size, l.energy = size, power
    o = bpy.data.objects.new('灯', l)
    aim(o, p, t)
    o.visible_glossy, o.visible_camera = glossy, False
    col.objects.link(o)
    return o


def shoot(sc, cam, name, p, t, lens, size, exposure=0):
    aim(cam, p, t)
    cam.data.lens = lens
    sc.view_settings.exposure = exposure
    f = .5 if DRAFT else 1
    sc.render.resolution_x, sc.render.resolution_y = int(size[0]*f), int(size[1]*f)
    path = OUT/(('draft_' if DRAFT else '')+name)
    path.parent.mkdir(parents=True, exist_ok=True)
    jpg = path.suffix == '.jpg'
    sc.render.image_settings.file_format = 'JPEG' if jpg else 'PNG'
    sc.render.image_settings.quality = 92
    sc.render.filepath = str(path)
    bpy.ops.render.render(write_still=True, scene=sc.name)
    return path


def portrait(name, en, col, parts):
    """在临时场景里给单件拍照,拍完删掉,不留在成品里。"""
    sc = bpy.data.scenes.new('棚')
    cycles(sc, 128).inputs[1].default_value = .75
    sc.collection.children.link(col)
    P = [o.matrix_world @ v.co for o in parts for v in o.data.vertices]
    lo, hi = (Vector([f(p[i] for p in P) for i in range(3)]) for f in (min, max))
    c, r = (lo+hi)/2, (hi-lo).length/2
    if len(parts) > 1:
        parts[1].rotation_euler.z = -math.radians(20)
        bpy.context.view_layer.update()
        c.y -= .15
        r += .15
    z, y = min(0, lo.z), .5 if name in ('垃圾桶', '地漏') else .001
    m = bpy.data.materials.new('棚底')
    m.use_nodes = True
    bs = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    bs.inputs['Base Color'].default_value = (*srgb(142, 146, 150), 1)
    bs.inputs['Roughness'].default_value = .65
    me = bpy.data.meshes.new('棚')
    me.from_pydata([(-30, y-30, z), (30, y-30, z), (30, y, z), (-30, y, z), (-30, y, 12), (30, y, 12)], [], [(0, 1, 2, 3), (3, 2, 5, 4)])
    me.materials.append(m)
    g = bpy.data.objects.new('棚', me)
    cam = bpy.data.objects.new('机位', bpy.data.cameras.new('机位'))
    cam.data.clip_start = .02
    for o in (g, cam):
        sc.collection.objects.link(o)
    sc.camera = cam
    k = max(r, .25)
    lamp(sc.collection, c+Vector((-2.6, -3.2, 3.2))*k, c, 2.2*k, 130*k*k, True)
    lamp(sc.collection, c+Vector((3.4, -2.2, 1.6))*k, c, 2.0*k, 50*k*k, True)
    view = Vector((.55, -1, .95 if name in ('蹲便器', '地漏', '地台') else .42)).normalized()
    path = shoot(sc, cam, f'items/{en}.jpg', c+view*(r/math.sin(math.atan(18/55))*1.02), c, 55, (800, 800), .1)
    if len(parts) > 1:
        parts[1].rotation_euler.z = 0
    bpy.data.scenes.remove(sc)
    for o in [q for q in bpy.data.objects if q not in parts and not q.users_collection]:
        bpy.data.objects.remove(o)
    for w in list(bpy.data.worlds):
        bpy.data.worlds.remove(w)
    bpy.context.view_layer.update()
    return path


def studio(root):
    sc = bpy.context.scene
    bg = cycles(sc, 200)
    rig = collection('出图')
    cam = bpy.data.objects.new('机位', bpy.data.cameras.new('机位'))
    cam.data.clip_start = .02
    rig.objects.link(cam)
    sc.camera = cam
    a, d = ROOM
    ceil = bpy.data.objects['示范间_吊顶']
    ceil.hide_render = True
    bg.inputs[1].default_value = .6
    L = [lamp(rig, (3.8, 2, 6.5), (3.8, 2, 0), 6, 420)]
    shoot(sc, cam, 'Room_Top.jpg', (3.8, -.6, 12.2), (3.8, 1.85, 0), 44, (1600, 1000), .1)
    for o in L:
        o.hide_render = True
    ceil.hide_render = False
    for x, y, p in ((1.4, 1.2, 34), (3.6, 1.2, 34), (1.4, 2.7, 26), (3.6, 2.7, 26), (6.5, 1.9, 40)):
        lamp(rig, (x, y, CEIL-.03), (x, y, 0), .55, p)
    bg.inputs[1].default_value = .12
    # 机位尽量接近照片。
    shoot(sc, cam, 'Match_Urinal.jpg', (3.9, 1.72, 1.62), (1.28, .10, .62), 21, (1400, 1050), .2)
    shoot(sc, cam, 'Match_Stall.jpg', (3.62, 1.20, 1.60), (2.95, 2.90, .82), 24, (1050, 1400), .2)
    shoot(sc, cam, 'Room_Stalls.jpg', (.45, .55, 1.62), (3.3, 3.2, .95), 20, (1600, 1000), .2)
    shoot(sc, cam, 'Room_Wash.jpg', (5.45, 1.30, 1.55), (7.0, 3.1, .95), 20, (1400, 1000), .2)
    shoot(sc, cam, 'Pan.jpg', (STALL_X+4*W+.42, d-1.62, 1.62), (STALL_X+4*W+.45, d-.50, .16), 24, (1050, 1200), 1.0)
    shoot(sc, cam, 'Platform.jpg', (.30, 1.55, 1.05), (2.6, 3.15, .42), 24, (1500, 1000), .2)


def make_demo():
    mats = fresh()
    made, src = {}, []
    for item in ITEMS:
        c, parts = asset(mats, item, 0)
        made[item[0], 0] = parts
        src.append((c, parts))
    root = demo(mats, made)
    # 只留示范间里用到的网格。
    for c, parts in src:
        for o in parts:
            bpy.data.objects.remove(o)
        bpy.data.collections.remove(c)
    purge()
    bpy.context.view_layer.update()
    if not DRAFT:
        bpy.ops.wm.save_as_mainfile(filepath=str(DEMO), compress=True)
    studio(root)


if __name__ == '__main__':
    for p in (ASSETS, GLB, OUT/'items'):
        p.mkdir(parents=True, exist_ok=True)
    if not DRAFT:
        (HOME/'blender_assets.cats.txt').write_text(f'VERSION 1\n\n{CATALOG}:厕所:厕所\n', encoding='utf-8')
    if ONLY != ['demo']:
        for item in [i for i in ITEMS if not PICK or i[1] in PICK][SHARE[0]::SHARE[1]]:
            save_item(item)
    if ONLY != ['items']:
        make_demo()
