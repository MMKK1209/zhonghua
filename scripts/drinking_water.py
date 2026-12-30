"""中华中学通用饮水机资产。Blender 5.3 后台生成,先运行 scripts/drinking_water_art.py 画贴图。

blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P scripts/drinking_water.py
参数:-- draft 只出低采样草图,不写模型;-- saveonly 只写模型,沿用已有预览图;-- shots 只出图。
再写机位名只渲染那几张,如 -- shots Front Tray,可以分几个进程并行。
单位米。原点在墙根地面、机身中线,墙面为 y=0,朝 -Y 伸出。
外形按 A.O. 史密斯 BZR800-T6H 参数页:宽 503、深 495、高 1660,取水高 397,开档 183。
"""
import math
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector
from mathutils.geometry import delaunay_2d_cdt

sys.path.insert(0, str(Path(__file__).resolve().parent))
import classroom_set as C
import restroom_set as S
from restroom_set import X, Y, Z, rr

ROOT = Path(__file__).resolve().parents[1]
HOME = ROOT/'models/drinking_water'
ASSETS, GLB, TEX = HOME/'assets', HOME/'glb', HOME/'textures'
OUT = ROOT/'previews/Drinking_Water'
DRAFT, SAVEONLY, SHOOT = ('draft' in sys.argv), ('saveonly' in sys.argv), ('shots' in sys.argv)
SHOTS = {k for k in sys.argv[sys.argv.index('--')+1:] if k[:1].isupper()} if '--' in sys.argv else set()
CATALOG = '2b7c91d4-53ae-4f0b-9c1e-7a64d0e8b315'
EN = 'WaterDispenser'

# 参数页给出的尺寸。
W, D, H, REACH = .503, .495, 1.660, .397
# 按参数页正面、侧面剪影换算,误差约 ±5 mm。深度从机背量起。
GAP = .050                                 # 机背离墙,留给水管
HW = .248                                  # 上箱和机身半宽
Z_BODY, Z_APRON, Z_STEP, Z_RIM = .072, .838, .858, .883
Z_PLATE = .875                             # 接水盘面
Z_HEAD = 1.305
D_WALL, D_DOOR, D_COVER, D_HEAD = .302, .451, .414, .444
Z_TIP = Z_PLATE+REACH
TAP_X, TAP_D = .123, .400
SCREEN = (.205, 1.324, 1.383)
LABEL = (.065, 1.052, 1.130)
CASTER = (.190, (.070, .410))
IN, DRAIN = (-.130, .480), (.130, .300)    # 机背接口的 x、z
FX = -.390                                 # 前置滤芯中线

yy = lambda d: -GAP-d

PAGE = 'A.O. 史密斯 BZR800-T6H 参数页(references/饮水机 ys01 至 ys07)'
SRC = {
    '主机': ('用户 2026-12-30 说明:A.O. 史密斯,黑色机身,出水口和接水处为不锈钢,并确认为这一机型;'+PAGE,
             '参数页直接给出:宽 503、深 495、高 1660、取水高 397、开档 183 mm。换算:其余尺寸,按正、侧面剪影,误差约 ±5 mm。'
             '推定:脚轮细部、扣手内部、机背接口、防烫标识的位置和样式。按约定不做品牌字和二维码。'),
    '配件': ('天津商业大学、中山大学同类设备照片(references/饮水机 ys08、ys09),不是本校',
             '推定:有没有、样式、位置和走向都没有本校依据。可以隐藏。'),
}
srgb = C.srgb
PALETTE = {
    'black': ('机身 · 黑色喷涂(可换色)', srgb(20, 20, 22), .34, 0), 'gloss': ('面板 · 亮黑', srgb(9, 10, 12), .09, 0),
    'chrome': ('龙头 · 镀铬', srgb(208, 210, 212), .10, 1.), 'steel': ('拉丝不锈钢', srgb(196, 197, 196), .30, 1.),
    'dark': ('孔洞黑', srgb(8, 8, 9), .9, 0), 'rubber': ('脚轮 · 黑塑料', srgb(26, 26, 28), .55, 0),
    'white': ('白塑料', srgb(232, 232, 230), .35, 0), 'bowl': ('滤瓶 · 浅灰蓝', srgb(196, 208, 214), .16, 0),
    'hose': ('排水管 · 灰', srgb(92, 95, 98), .55, 0), 'braid': ('编织软管', srgb(168, 171, 174), .38, .8),
}


def principled(m):
    return next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')


def materials():
    mats = {}
    for k, (name, color, rough, metal) in PALETTE.items():
        m = bpy.data.materials.new('饮水机 | '+name)
        m.use_nodes = True
        m.diffuse_color = (*color, 1)
        bs = principled(m)
        bs.inputs['Base Color'].default_value = m.diffuse_color
        bs.inputs['Roughness'].default_value = rough
        bs.inputs['Metallic'].default_value = metal
        mats[k] = m
    # 拉丝:横向细纹,左右、上下都能接上。一张 0.5 m。
    rng = np.random.default_rng(11)
    n = 512
    g = rng.normal(0, 1, (n, n))
    g = np.fft.ifft(np.fft.fft(g, axis=1)*np.exp(-(np.fft.fftfreq(n)*n/7)**2), axis=1).real
    g /= g.std()
    px = np.ones((n, n, 4), np.float32)
    for i, v in enumerate((196, 197, 196)):
        px[..., i] = np.clip(v+g*3, 0, 255)/255
    im = bpy.data.images.new('饮水机_拉丝', n, n, alpha=False)
    im.pixels.foreach_set(px.ravel())
    im.update()
    im.pack()
    nt = mats['steel'].node_tree
    t = nt.nodes.new('ShaderNodeTexImage')
    t.image, t.location = im, (-400, 250)
    nt.links.new(t.outputs[0], principled(mats['steel']).inputs['Base Color'])
    for k, name, rough, glow in (('screen', '触摸屏', .07, 1.6), ('label', '防烫标识', .45, 0)):
        m = bpy.data.materials.new('饮水机 | '+name)
        m.use_nodes = True
        nt, bs = m.node_tree, principled(m)
        im = bpy.data.images.load(str(TEX/f'{k}.png'))
        im.name = '饮水机_'+k
        im.pack()
        t = nt.nodes.new('ShaderNodeTexImage')
        t.image, t.extension, t.location = im, 'EXTEND', (-400, 250)
        nt.links.new(t.outputs[0], bs.inputs['Base Color'])
        if glow:
            nt.links.new(t.outputs[0], bs.inputs['Emission Color'])
            bs.inputs['Emission Strength'].default_value = glow
        bs.inputs['Roughness'].default_value = rough
        mats[k] = m
    return mats


class Build(S.Build):
    def object(self, name, mats, col, note, text):
        for f in self.bm.faces:
            k = self.keys[f.material_index]
            for l in f.loops:
                u, p = l[self.uv].uv, l.vert.co
                if k == 'screen':
                    l[self.uv].uv = (p.x+SCREEN[0])/(2*SCREEN[0]), (p.z-SCREEN[1])/(SCREEN[2]-SCREEN[1])
                elif k == 'label':
                    l[self.uv].uv = (p.x+LABEL[0])/(2*LABEL[0]), (p.z-LABEL[1])/(LABEL[2]-LABEL[1])
                elif k == 'steel':
                    l[self.uv].uv = u.x*2, u.y*2
        me = bpy.data.meshes.new('ME_'+name[3:])
        self.bm.to_mesh(me)
        self.bm.free()
        for k in self.keys:
            me.materials.append(mats[k])
        me.set_sharp_from_angle(angle=math.radians(38))
        for f in me.polygons:              # 上一步会清掉平直标记,所以放在它后面
            if f.area > .012:
                f.use_smooth = False       # 大平面不参与平滑,免得圆角把明暗带进来
        o = bpy.data.objects.new(name, me)
        col.objects.link(o)
        o['依据'], o['可信度'] = SRC[note]
        o['未核实'] = '本校机器的具体型号、实测尺寸、摆放位置和水管接法;没有本校照片。'
        o['说明'] = text
        return o

    def across(self, key, prof, x0, x1):
        """y-z 面里的轮廓(深度, 高),沿 x 拉伸。"""
        self.rings(key, [[Vector((x, yy(d), z)) for d, z in prof] for x in (x0, x1)])

    def holed(self, key, outline, holes, z0, z1):
        """带孔的水平板,孔是真的。"""
        loops = [[Vector((p.x, p.y)) for p in q] for q in (outline, *holes)]
        flat = [p for q in loops for p in q]
        n = len(flat)
        edges, home, i = [], [], 0
        for h, q in enumerate(loops):
            edges += [(i+j, i+(j+1) % len(q)) for j in range(len(q))]
            home += [h]*len(q)
            i += len(q)
        _, _, faces, orig, _, _ = delaunay_2d_cdt(flat, edges, [], 0, 1e-7)
        assert len(orig) == n and all(len(q) == 1 for q in orig)
        def solid(t):
            """三点同属一个孔、重心又在孔里的三角形去掉。"""
            if len({home[i] for i in t}) > 1 or home[t[0]] == 0:
                return True
            c, L, odd = sum((flat[i] for i in t), Vector((0, 0)))/3, loops[home[t[0]]], False
            for a, e in zip(L, L[1:]+L[:1]):
                if (a.y > c.y) != (e.y > c.y) and c.x < a.x+(c.y-a.y)*(e.x-a.x)/(e.y-a.y):
                    odd = not odd
            return not odd
        tri = [t for t in (tuple(orig[i][0] for i in f) for f in faces) if solid(t)]
        F = [tuple(t) for t in tri]+[tuple(i+n for i in t) for t in tri]
        i = 0
        for q in loops:
            m = len(q)
            F += [(i+j, i+(j+1) % m, i+(j+1) % m+n, i+j+n) for j in range(m)]
            i += m
        self.part(key, [Vector((p.x, p.y, z)) for z in (z0, z1) for p in flat], F)


# ── 主机 ─────────────────────────────────────────────

def front(w, d0, d1, r, k):
    """后面直角、前面圆角的水平轮廓。"""
    e = .001
    return C.rounded(-w, w, yy(d1), yy(d0), (e, e, r, r), k)


def groove(off, m):
    """门上 V 形压痕的一条偏移线,从右上到左上。off 向外为正。"""
    top, low, zb = .112, .040, .142
    P = [Vector((top, Z_APRON)), Vector((low, zb)), Vector((-low, zb)), Vector((-top, Z_APRON))]
    n = Vector((P[0].y-P[1].y, -(P[0].x-P[1].x))).normalized()
    # 底边和斜边各自外移,再求交。
    s = (P[0].x-P[1].x)/(P[0].y-P[1].y)
    b = zb-off
    x_at = lambda z: low+s*(z-zb)+off/n.x
    Q = [(x_at(Z_APRON), Z_APRON), (x_at(b), b), (-x_at(b), b), (-x_at(Z_APRON), Z_APRON)]
    r = .024+off
    return [Vector((p.x, p.z)) for p in C.fillet([Vector((a, 0, c)) for a, c in Q], [r, r], m)]


def door(b):
    r, k = .018, b.n(5, 2)
    out = front(W/2, D_DOOR+.0015, D, r, k)
    z0, z1 = Z_BODY, Z_APRON-.0015
    if b.low:
        b.slab('black', out, z0, z1, .002, 1)
        return
    # 正面平的一段换成带压痕的面,压痕深 3 mm。
    n = len(out)
    y = yy(D)
    i0 = max(range(n), key=lambda i: (-round(out[i].y, 6), -out[i].x))     # 前沿左端
    out = out[i0+1:]+out[:i0+1]            # 从前沿右端起,到前沿左端止
    lines = [groove(o, 5) for o in (.013, .0045, -.0045, -.013)]
    depth = (0, .003, .003, 0)
    V = [Vector((p.x, p.y, z)) for z in (z0, z1) for p in out]
    at = []
    for L, h in zip(lines, depth):
        at.append(range(len(V), len(V)+len(L)))
        V += [Vector((p.x, y+h, min(p.y, z1))) for p in L]
    m = len(lines[0])
    F = [(i, i+1, i+1+n, i+n) for i in range(n-1)]
    F += [tuple(at[a][i+q] if s == 0 else at[a+1][i+q] for s, q in ((0, 0), (0, 1), (1, 1), (1, 0))) for a in range(3) for i in range(m-1)]
    F.append(tuple(range(n)))              # 底
    F.append(tuple(range(n, 2*n))+tuple(a[-1] for a in at)+tuple(a[0] for a in at[::-1]))   # 顶,含压痕断面
    h, o = m//2, at[0]                                                      # 压痕外侧分成右、下、左三块,免得一个大凹面
    F += [(0, n, *o[:h]), (0, o[h-1], o[h], n-1), (n-1, *o[h:], 2*n-1)]
    F.append(tuple(at[3]))                                                  # 压痕内侧
    b.part('black', V, F)


def slots(low):
    """接水盘的条形孔:龙头正下方两圈弧形孔,其余为横条。"""
    k = 1 if low else 3
    y0, y1 = yy(D-.017), yy(D_WALL+.016)
    cy = yy(TAP_D)
    out = []
    def bar(xa, xb, y, h=.0025):
        if xb-xa > .014:
            out.append(C.rounded(xa, xb, y-h, y+h, h*.98, k))
    rows = 10
    R = .054
    for i in range(rows):
        y = y0+(y1-y0)*(i+.5)/rows
        s = math.sqrt(max(R*R-(y-cy)**2, 0))
        edge = .222 if y > y0+.02 else .212
        if s:
            s = max(s, .004)               # 相邻两孔之间至少留 8 mm 的筋
            for xa, xb in ((-edge, -TAP_X-s), (-TAP_X+s, -.004), (.004, TAP_X-s), (TAP_X+s, edge)):
                bar(xa, xb, y)
        else:
            for a, c in ((-edge, -.115), (-.107, -.004), (.004, .107), (.115, edge)):
                bar(a, c, y)
    for x in (-TAP_X, TAP_X):
        for r0, r1, turn in ((.021, .026, 0), (.037, .042, math.pi/2)):
            for q in (0, 1):
                m = 5 if low else 14
                A = [turn+q*math.pi+math.radians(12+156*j/m) for j in range(m+1)]
                out.append([Vector((x+r1*math.cos(a), cy+r1*math.sin(a))) for a in A]+[Vector((x+r0*math.cos(a), cy+r0*math.sin(a))) for a in A[::-1]])
    return out


def tray(b):
    k = b.n(6, 2)
    r, e = .030, .0012
    ring = lambda q, z: [Vector((p.x, p.y, z)) for p in front(W/2-q, D_WALL+.002+min(q, .003), D-q, r-min(q, .02), k)]
    lip = .0035
    b.rings('steel', [ring(0, Z_STEP), ring(0, Z_RIM-e), ring(e, Z_RIM), ring(lip-e*.6, Z_RIM), ring(lip, Z_RIM-e), ring(lip, Z_STEP+.003)])
    # 前裙。圆角与盘一致,藏在盘底下。
    b.loft('steel', [(front(W/2, D_DOOR+.0015, D, r, k), Z_APRON), (front(W/2, D_DOOR+.0015, D, r, k), Z_STEP+.0002)])
    edge = [Vector((p.x, p.y)) for p in ring(lip-.0006, 0)]
    edge = [p for p, q in zip(edge, edge[-1:]+edge[:-1]) if (p-q).length > .0008]       # 后角的小圆角不需要这么多点
    if b.low:
        b.loft('steel', [(edge, Z_PLATE-.003), (edge, Z_PLATE)])
        for q in slots(True):
            if len(q) == 8 and q[0].x-q[4].x > .03:                        # 远景只留长条,画成深色
                xs, ys = [p.x for p in q], [p.y for p in q]
                b.part('dark', [Vector((x, y, z)) for z in (Z_PLATE-.0005, Z_PLATE+.0003) for x, y in ((min(xs), min(ys)), (max(xs), min(ys)), (max(xs), max(ys)), (min(xs), max(ys)))],
                       [(0, 1, 2, 3), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)])
        return
    b.holed('steel', edge, slots(False), Z_PLATE-.0015, Z_PLATE)
    b.loft('dark', [(edge, Z_STEP+.0025), (edge, Z_STEP+.0045)])


def body(b):
    m = b.n(6, 2)
    r = .034
    # 侧面 C 形:下柜、后背、上箱连成一体。
    arc = [(D_WALL+r-r*math.sin(a), Z_HEAD-r+r*math.cos(a)) for a in (math.pi/2*(1-i/m) for i in range(m+1))]
    low, e = Z_STEP-.0005, .002
    prof = [(e, Z_BODY), (D_DOOR, Z_BODY), (D_DOOR, low), (D_WALL, low), *arc, (D_COVER, Z_HEAD), (D_COVER, H), (e, H), (0, H-e), (0, Z_BODY+e)]
    b.across('black', prof, -HW, HW)
    # 不锈钢背板,从盘面往上,顶部弯到上箱底下。
    t = .0015
    a = [(D_WALL+r-(r-t)*math.sin(q), Z_HEAD-r+(r-t)*math.cos(q)) for q in (math.pi/2*(1-i/m) for i in range(m+1))]
    end = D_COVER+.012                     # 不超出前罩的圆角
    b.across('steel', [(D_WALL-.0005, Z_STEP+.004), (D_WALL+t, Z_STEP+.004), *a, (end, Z_HEAD-t), (end, Z_HEAD+.0004), *[(d-.0004, z+.0004) for d, z in arc[::-1]]], -HW+.002, HW-.002)
    # 上箱前罩,竖棱圆角;与箱体之间留 1.5 mm 缝,缝里是垫条。
    b.block('dark', -HW+.004, HW-.004, yy(D_COVER+.0025), yy(D_COVER-.0025), Z_HEAD+.004, H-.004, .0005)
    b.slab('black', front(HW, D_COVER+.0015, D_HEAD, .016, b.n(5, 2)), Z_HEAD, H, .0025, b.n(2, 1))
    b.block('dark', -HW+.004, HW-.004, yy(D_DOOR+.0025), yy(D_DOOR-.0025), Z_BODY+.004, Z_APRON-.004, .0005)
    # 触摸屏:亮黑面板上一层显示。
    w, z0, z1 = SCREEN
    y = yy(D_HEAD)
    b.plate('gloss', C.rounded(-w-.003, w+.003, z0-.003, z1+.003, .007, b.n(4, 1)), y+.0005, y-.0010)
    b.plate('screen', C.rounded(-w, w, z0, z1, .005, b.n(4, 1)), y-.0008, y-.0020)
    w, z0, z1 = LABEL
    y = yy(D_WALL+t)
    b.plate('label', C.rounded(-w, w, z0, z1, .005, b.n(3, 1)), y+.0003, y-.0010)       # 高出 1 mm,免得远看闪烁
    # 两个龙头。
    top = Z_HEAD-t+.0004
    q = top-Z_TIP
    for x in (-TAP_X, TAP_X):
        b.lathe('chrome', (x, yy(TAP_D), top), -Z, [(.0235, 0), (.0235, .0095), (.0225, .0110), (.0165, .0125), (.0135, q-.0008), (.0127, q), (.0108, q), (.0104, q-.0070)], b.n(28, 10))
    # 两侧扣手:凸边框,里面深色。
    for s in (-1, 1):
        y0, y1, z0, z1 = yy(.217), yy(.111), .777, .818
        def ring(i, x):
            return [Vector((s*x, p.x, p.y)) for p in C.rounded(y0+i, y1-i, z0+i, z1-i, max(.006-i, .002), b.n(3, 1))]
        b.rings('rubber', [ring(0, HW-.0005), ring(0, HW+.0015), ring(.0008, HW+.0022), ring(.0035, HW+.0022), ring(.0045, HW+.0003)])
        b.rings('dark', [ring(.0040, HW+.0001), ring(.0040, HW+.0014)])
    # 机背接口。
    for (x, z), r in ((IN, .013), (DRAIN, .021)):
        b.lathe('steel' if r < .02 else 'rubber', (x, yy(-.0005+.001), z), Y, [(r+.006, 0), (r+.006, .004), (r, .005), (r, .017), (r-.001, .018)], b.n(16, 8))


def caster(b, x, d, brake):
    """万向脚轮:底板、转盘、叉架和双轮,总高到机底。"""
    y = yy(d)
    r, cy = .0250, y+.016                  # 轮心比立轴靠后
    if b.low:
        b.lathe('rubber', (x-.0155, cy, r), X, [(r, 0), (r, .031)], 8)
        b.block('rubber', x-.0045, x+.0045, y-.016, cy+.020, .030, Z_BODY+.0003, .001)
        return
    b.block('steel', x-.022, x+.022, y-.022, y+.022, Z_BODY-.0025, Z_BODY+.0003, .0008)
    b.lathe('rubber', (x, y, Z_BODY-.002), -Z, [(.0165, 0), (.0165, .007), (.0140, .012)], b.n(16, 8))
    # 罩壳:侧面轮廓沿 x 拉伸。
    m = b.n(8, 4)
    top = Z_BODY-.0125
    hood = [(y-.0140, top), (y-.0160, .036)]+[(cy+.0285*math.cos(a), r+.0285*math.sin(a)) for a in (math.radians(165-150*i/m) for i in range(m+1))]+[(cy+.012, .0285), (y-.010, .0285)]
    lo = max(q[1] for q in hood[1:])
    hood[0] = (y-.0140, max(top, lo))
    b.rings('rubber', [[Vector((v, p, z)) for p, z in hood] for v in (x-.0045, x+.0045)])
    b.lathe('rubber', (x, y, top+.002), -Z, [(.0135, 0), (.0135, .012), (.0100, .020)], b.n(12, 6))
    for s in (-1, 1):
        b.lathe('rubber', (x+s*.0040, cy, r), X*s, [(r-.002, 0), (r, .0015), (r, .0115), (r-.0025, .0140), (.0100, .0140), (.0090, .0125)], b.n(24, 10))
    if brake:
        b.block('rubber', x-.0110, x+.0110, y-.034, y-.012, .0400, .0445, .0015)


def machine(b):
    body(b)
    door(b)
    tray(b)
    for d in CASTER[1]:
        for s in (-1, 1):
            caster(b, s*CASTER[0], d, d > .2)


# ── 配件 ─────────────────────────────────────────────

F_TOP, F_Y = .880, -.085


def filter_(b):
    """墙上的前置滤芯:挂板、瓶头、瓶身。"""
    n = b.n(28, 12)
    b.block('white', FX-.045, FX+.045, -.0050, -.0002, F_TOP-.060, F_TOP+.030, .0015)
    b.block('white', FX-.032, FX+.032, F_Y, -.0040, F_TOP-.010, F_TOP+.004, .0015)
    b.lathe('white', (FX, F_Y, F_TOP), -Z, [(.044, -.006), (.050, 0), (.050, .036), (.0545, .040), (.0545, .060), (.051, .064)], n)
    b.lathe('bowl', (FX, F_Y, F_TOP-.062), -Z, [(.047, 0), (.0445, .185), (.040, .200), (.026, .207)], n)
    if not b.low:
        for i in range(16):                # 锁紧环的防滑筋
            a = math.tau*i/16
            c, s = math.cos(a), math.sin(a)
            b.lathe('white', (FX+.0540*c, F_Y+.0540*s, F_TOP-.043), -Z, [(.0028, 0), (.0028, .014)], 6)
    for s in (-1, 1):
        b.lathe('chrome', (FX+s*.047, F_Y, F_TOP-.019), X*s, [(.0135, 0), (.0135, .012), (.0100, .013), (.0100, .020)], b.n(12, 6))


def inlet(b):
    """角阀到滤芯是编织软管,滤芯到机背是白色细管。"""
    vx, vz = FX-.130, .560
    n = b.n(16, 8)
    b.lathe('chrome', (vx, -.0002, vz), -Y, [(.026, 0), (.026, .004), (.012, .008), (.012, .050), (.010, .052)], n)
    b.lathe('chrome', (vx, -.040, vz-.014), Z, [(.0125, 0), (.0125, .030), (.0100, .032), (.0100, .046)], n)
    b.lathe('chrome', (vx, -.050, vz), -Y, [(.007, 0), (.007, .012), (.019, .014), (.019, .024), (.017, .026)], n)
    fz = F_TOP-.019
    b.pipe('braid', [(vx, -.040, vz+.028), (vx, -.040, fz-.030), (vx+.025, F_Y, fz), (FX-.062, F_Y, fz)], [.050, .022], .0075, b.n(12, 6))
    x, z = IN
    b.pipe('white', [(FX+.062, F_Y, fz), (FX+.100, F_Y, fz), (FX+.100, -.022, z), (x, -.022, z), (x, yy(-.014), z)], [.030, .040, .0045], .0048, b.n(10, 6))


def drain(b):
    """波纹排水管,从机背落到地面接口。"""
    x, z = DRAIN
    px = .345
    y = -.034
    P = C.fillet([Vector(p) for p in ((x, yy(-.0145), z), (x, y+.004, z), (px, y, z-.115), (px, y, .020))], [.0045, .060], b.n(10, 4))
    # 等弧长取点,波峰波谷交替。
    L = [0]
    for a, c in zip(P, P[1:]):
        L.append(L[-1]+(c-a).length)
    m = 88
    def at(s):
        i = max(k for k in range(len(L)-1) if L[k] <= s+1e-9)
        return P[i].lerp(P[i+1], (s-L[i])/(L[i+1]-L[i]))
    Q = [at(L[-1]*i/m) for i in range(m+1)]
    if b.low:
        Q, m = P, len(P)-1                 # 远景不做波纹,直接用路径点,免得漏掉机背处的小弯
    T = [(Q[min(i+1, m)]-Q[max(i-1, 0)]).normalized() for i in range(m+1)]
    u = T[0].orthogonal().normalized()
    n, rings = b.n(12, 8), []
    for i, (p, t) in enumerate(zip(Q, T)):
        u = (u-t*u.dot(t)).normalized()
        w = t.cross(u)
        r = .0155 if b.low else (.0160, .0135)[i % 2]
        rings.append([p+(u*math.cos(a)+w*math.sin(a))*r for a in (math.tau*k/n for k in range(n))])
    b.rings('hose', rings)
    b.lathe('white', (px, y, 0), Z, [(.031, .0002), (.031, .004), (.024, .008), (.024, .028), (.022, .030)], b.n(20, 10))


PARTS = [('饮水机', machine, '主机', '原点在墙根地面、机身中线;机背离墙 50 mm,留给水管。'),
         ('饮水机_前置滤芯', filter_, '配件', '挂墙。不需要时和进水软管一起隐藏。'),
         ('饮水机_进水软管', inlet, '配件', '含墙上角阀。不需要时和前置滤芯一起隐藏。'),
         ('饮水机_排水管', drain, '配件', '含地面接口。可以单独隐藏。')]


def asset(mats, lod):
    c = S.collection(f'饮水机_LOD{lod}')
    made = []
    for name, fn, note, text in PARTS:
        b = Build(low=bool(lod))
        fn(b)
        o = b.object(f'SM_{name}_LOD{lod}', mats, c, note, text)
        if made:
            o.parent = made[0]
        made.append(o)
    return c, made


# ── 出图 ─────────────────────────────────────────────

VIEWS = {  # 机位、目标、焦距、尺寸、曝光、只看主机、远景
    'Hero': ((-1.75, -3.55, 1.45), (-.09, -.26, .82), 60, (1200, 1500), .15, False, 0),
    'Match': ((-1.15, -3.10, .98), (0, -.29, .835), 58, (1000, 1300), .15, True, 0),
    'Front': ((0, -6.0, .83), (0, -.3, .83), 110, (900, 1500), .15, True, 0),
    'Side': ((-6.0, -.297, .83), (0, -.297, .83), 110, (900, 1500), .15, True, 0),
    'Panel': ((-.30, -1.45, 1.42), (0, -.47, 1.33), 58, (1400, 900), .1, True, 0),
    'Tray': ((-.34, -1.22, 1.36), (0, -.42, .90), 50, (1400, 1000), .1, True, 0),
    'Pipes': ((1.35, -1.45, 1.10), (.02, -.12, .50), 40, (1200, 1200), .3, False, 0),
    'Caster': ((-.75, -1.05, .30), (-.17, -.44, .08), 60, (1200, 900), .4, True, 0),
    'LOD1': ((-1.75, -3.55, 1.45), (-.09, -.26, .82), 60, (1200, 1500), .15, False, 1),
}


def shots(made):
    """临时场景里拍照,拍完删掉。返回资产预览图。"""
    S.OUT = OUT
    sc = bpy.data.scenes.new('棚')
    S.cycles(sc, 160).inputs[1].default_value = .55
    m = bpy.data.materials.new('棚底')
    m.use_nodes = True
    principled(m).inputs['Base Color'].default_value = (*srgb(176, 179, 182), 1)
    principled(m).inputs['Roughness'].default_value = .6
    me = bpy.data.meshes.new('棚')
    me.from_pydata([(-30, -30, 0), (30, -30, 0), (30, 0, 0), (-30, 0, 0), (-30, 0, 12), (30, 0, 12)], [], [(0, 1, 2, 3), (3, 2, 5, 4)])
    me.materials.append(m)
    cam = bpy.data.objects.new('机位', bpy.data.cameras.new('机位'))
    cam.data.clip_start = .02
    for o in (bpy.data.objects.new('棚', me), cam):
        sc.collection.objects.link(o)
    sc.camera = cam
    t = Vector((0, -.3, .9))
    S.lamp(sc.collection, (-2.4, -3.0, 3.0), t, 1.8, 130, True)
    S.lamp(sc.collection, (2.9, -2.2, 1.7), t, 1.6, 60, True)
    S.lamp(sc.collection, (-3.0, -.9, 1.3), t, 1.4, 30, True)
    for lod in made:
        sc.collection.children.link(made[lod][0])
    for name, (p, q, lens, size, ev, solo, lod) in VIEWS.items():
        if SHOTS and name not in SHOTS:
            continue
        for k, (_, parts) in made.items():
            for i, o in enumerate(parts):
                o.hide_render = k != lod or (solo and i > 0)
        S.shoot(sc, cam, name+'.jpg', p, q, lens, size, ev)
    for _, parts in made.values():
        for o in parts:
            o.hide_render = False
    bpy.data.scenes.remove(sc)
    keep = {o for _, parts in made.values() for o in parts}
    for o in [o for o in bpy.data.objects if o not in keep]:
        bpy.data.objects.remove(o)
    for w in list(bpy.data.worlds):
        bpy.data.worlds.remove(w)
    S.purge()
    bpy.context.view_layer.update()


def main():
    for p in (ASSETS, GLB, OUT):
        p.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.unit_settings.system = 'METRIC'
    mats = materials()
    made = {lod: asset(mats, lod) for lod in (0, 1)}
    S.purge()
    bpy.context.view_layer.update()
    for lod, (_, parts) in made.items():
        print(f'LOD{lod}:'+','.join(f'{o.name} {S.tris([o])} 面' for o in parts), '主机尺寸', [round(v*1000, 1) for v in parts[0].dimensions])
    if not SAVEONLY:
        shots(made)
    if DRAFT or SHOOT:
        return
    (HOME/'blender_assets.cats.txt').write_text(f'VERSION 1\n\n{CATALOG}:饮水机:饮水机\n', encoding='utf-8')
    for lod, (c, parts) in made.items():
        c.asset_mark()
        c.asset_data.description = ('近景。' if not lod else '远景。')+PARTS[0][3]+'滤芯、软管和排水管可以隐藏。'
        c.asset_data.catalog_id = CATALOG
        for t in ('饮水机', '中华中学'):
            c.asset_data.tags.new(t)
        with bpy.context.temp_override(id=c):
            bpy.ops.ed.lib_id_load_custom_preview(filepath=str(OUT/('Hero.jpg' if not lod else 'LOD1.jpg')))
    S.layer(made[1][0].name).hide_viewport = True
    made[1][0].hide_render = True
    S.purge()
    bpy.ops.wm.save_as_mainfile(filepath=str(ASSETS/f'{EN}.blend'), compress=True)
    S.layer(made[1][0].name).hide_viewport = False
    for lod, (_, parts) in made.items():
        for q in bpy.context.scene.objects:
            q.select_set(q in parts)
        bpy.ops.export_scene.gltf(filepath=str(GLB/f'{EN}_LOD{lod}.glb'), use_selection=True, export_extras=True, export_animations=False)


if __name__ == '__main__':
    main()
