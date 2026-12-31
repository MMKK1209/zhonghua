"""教学楼单体 0.3.0：从 0.2.9 增量，三部电梯拆成活动构件，十处电梯厅的墙按实景重做。

blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P scripts/teaching_0_3_0.py [-- 输出.blend]

用户 2026-12-31 看图 23 同意的计划。尺寸和依据在 teaching_lift_0_3_0.py。
墙：删掉边梁线上的绿墙灰砖，改成退后 15 cm 的整面浅色墙，加横屏和呼梯盒。二层有实景，其余四层照做。
活动：轿厢对象上有“楼层”（1 到 5，可以是小数）和“开度”（0 到 1）两个属性，用驱动器带动轿厢、轿厢门和该层厅门；不在平层时厅门不开。
轿厢左右和背面三面玻璃，轿厢门和门所在的一面是不锈钢，用户 2026-12-31 说明。UE5 里不用驱动器，按对象名和原点自己动：门扇沿自身 Y 平移 0.53 m，轿厢沿 Z。
"""
import json
from pathlib import Path
import sys

import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
import teaching_0_2_7 as A
import teaching_lift_0_3_0 as L
from stream_v6_9_2 import cuts
from teaching_plan_0_1_1 import CAP_TOP, GLASS_TOP

W, F, ROOT, B, Build = A.W, A.F, A.ROOT, A.B, A.Build
BASE, OUT = ROOT/'models/blender/Teaching_0_2_9.blend', ROOT/'models/blender/Teaching_0_3_0.blend'
PREV = ROOT/'previews/Teaching_0_3_0'
VERSION, REVIEW = '0.3.0', '教学楼 0.3.0 复核'
TAG = '教学楼 '+VERSION
VIDEO = 'B 站《中华中学！一日VLOG》BV1g9YX6XEvm（2026-09-12）二层长廊，references/教学楼 jx39–jx43'
SAID = '用户 2026-12-31 看图 23 同意'
FLOORS = B.FLOORS
WHITE, DARK, STEEL, GREY, STONE, LIFT_DARK, BLUE, OFF, GLOW = B.WHITE, B.DARK, B.STEEL, B.GREY, B.STONE, B.LIFT_DARK, B.BLUE, 'JX_玻璃_熄屏黑', B.LED
BAND, FLOOR, PIT = 'ST_水磨石_烟灰水磨石', 'JX_水磨石_教室浅灰', 'JX_水泥_拆墙补地'
MIRROR, CLEAR, LIT = 'JX_金属_电梯反光不锈钢', 'JX_玻璃_轿厢透明', 'JX_专项_呼梯蓝光'
GROUP = '电梯'
A.REVIEW, A.TAG, A.SAID = REVIEW, TAG, SAID
TOP = {'南院': GLASS_TOP, '北院': F[5]+.72}
ZB = L.GROUND+.35


def materials():
    def new(name, colour, rough, metal, note, unknown):
        m = bpy.data.materials.new(name)
        assert m.name == name
        m.use_nodes = True
        p = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED').inputs
        p['Base Color'].default_value, p['Roughness'].default_value, p['Metallic'].default_value = (*colour, 1), rough, metal
        m.diffuse_color, m.roughness, m.metallic = (*colour, 1), rough, metal
        m['依据'], m['未核实'] = note, unknown
        return m, p
    new(MIRROR, (.60, .60, .60), .30, 1., '用户 2026-12-31 说明：视频里的深褐色是不锈钢反光', '反光程度目测')
    m, p = new(CLEAR, (.93, .97, .96), .03, 0., '用户 2026-12-31 说明轿厢左右和背面是玻璃', '颜色和厚度没有照片，按无色透明做')
    p['Transmission Weight'].default_value, p['Alpha'].default_value, p['IOR'].default_value = 1., .14, 1.45      # UE5 导出按透射认玻璃；实时预览里纯折射会变成白板，再加透明度
    m.surface_render_method = 'BLENDED'
    m.diffuse_color = (.85, .95, .95, .25)
    m, p = new(LIT, (.05, .16, .9), .4, 0., VIDEO, '颜色目测')
    p['Emission Color'].default_value, p['Emission Strength'].default_value = (.08, .25, 1, 1), 3.


def mesh(name, build):
    m = W.mesh_of(name, build)
    m.name = 'ME_电梯_'+name
    assert m.name == 'ME_电梯_'+name
    return m


# ---------------------------------------------------------------- 井架
def frame(yard):
    """静止的部分：石砌底座、底坑、玻璃后的框、导轨、井顶。坐标是楼的局部坐标。"""
    Y = L.YARDS[yard]
    (y0, y1), x0, xb, x1, zt = Y['y'], Y['x0'], L.WB, L.CX-.02, TOP[yard]
    south = yard == '南院'

    def build(P):
        g = L.GROUND
        P.box(STONE, x0-.05, x0+.12, y0-.05, y1+.05, g-.05, ZB)
        for a, b in ((y0-.05, y0+.12), (y1-.12, y1+.05)):
            P.box(STONE, x0+.12, xb, a, b, g-.05, ZB)
        P.box(PIT, x0+.12, xb, y0+.12, y1-.12, g+.005, g+.035)
        P.box(PIT, xb, L.WF, y0, y1, g+.005, F[0]-.04)        # 厅门下面的坑壁和地坎下的垫块
        P.box(PIT, L.WF, L.CX-.0305, y0, y1, g+.005, F[0]-.02)
        h, d = .03, .07 if south else 0.                      # 南院的框收在玻璃后面，北院照旧外露
        u0, v0, v1 = x0+d, y0+d, y1-d
        lv = [ZB]+[F[k]-.05 for k in range(1, 5 if south else 6)]+[zt]
        zs = sorted(lv+[(a+b)/2 for a, b in zip(lv, lv[1:]) if b-a > 2])
        for x, y in [(u0, y) for y in cuts(v0, v1, 1.55)]+[(x, y) for x in cuts(u0, x1, 1.4)[1:-1] for y in (v0, v1)]:
            P.box(LIFT_DARK, x-h, x+h, y-h, y+h, ZB, zt)
        cs = list(Y['lifts'].values())
        rx = L.CAR_X+L.RAIL_X
        edge = [v0+.02]+([(y0+y1)/2-.02, (y0+y1)/2+.02] if len(cs) == 2 else [])+[v1-.02]
        for z in zs[1:-1]:
            P.box(LIFT_DARK, u0-.02, u0+.02, v0+.01, v1-.01, z-.025, z+.025)
            for y in (v0, v1):
                P.box(LIFT_DARK, u0+.01, xb-.0005, y-.02, y+.02, z-.025, z+.025)
            if len(cs) == 2:
                P.box(LIFT_DARK, u0+.02, xb-.0005, (y0+y1)/2-.02, (y0+y1)/2+.02, z-.025, z+.025)
            for i, c in enumerate(cs):                        # 导轨支架
                P.box(LIFT_DARK, rx-.03, rx+.03, edge[2*i], c-L.RAIL_Y-.05, z-.02, z+.02)
                P.box(LIFT_DARK, rx-.03, rx+.03, c+L.RAIL_Y+.05, edge[2*i+1], z-.02, z+.02)
        for c in cs:
            for s in (-1, 1):
                a, b, e = (c+s*(L.RAIL_Y+q) for q in (0, .042, .05))
                P.box(STEEL, rx-.008, rx+.008, *sorted((a, b)), g+.035, zt)
                P.box(STEEL, rx-.045, rx+.045, *sorted((b, e)), g+.035, zt)
            for k in range(5):                                # 厅门门头导轨、地坎
                P.box(LIFT_DARK, L.LAND_SILL, xb, c-L.TRACK, c+L.TRACK, F[k]+2.125, F[k]+2.24)
                P.box(STEEL, L.LAND_SILL, L.WF, c-L.CLEAR-L.LINE, c+L.CLEAR+L.LINE, F[k]-.0395, F[k]+.0025)
                P.box(LIFT_DARK, L.LAND_SILL, xb, c-L.TRACK, c-L.CLEAR-L.LINE, F[k]-.0395, F[k]+.0025)
                P.box(LIFT_DARK, L.LAND_SILL, xb, c+L.CLEAR+L.LINE, c+L.TRACK, F[k]-.0395, F[k]+.0025)
        if not south:
            P.box(DARK, x0-.05, x1, y0-.05, y1+.05, zt, zt+.12)
            return
        q = .006                                              # 玻璃分缝和机房盖，照 0.1.1
        for y in cuts(y0+.02, y1-.02, 1.55)[1:-1]:
            P.box(GREY, x0-.009, x0-.005, y-q, y+q, ZB, zt)
        for z in zs[1:-1]:
            P.box(GREY, x0-.0085, x0-.0051, y0+.02, y1-.02, z-q, z+q)
            for y, s in ((y0, -1), (y1, 1)):
                P.box(GREY, x0+.02, xb-.0005, *sorted((y+s*.005, y+s*.009)), z-q, z+q)
        m = CAP_TOP-.20
        P.box(WHITE, x0-.07, x1, y0-.07, y1+.07, zt, m)
        P.box(WHITE, x0-.13, x1, y0-.13, y1+.13, m+.0001, m+.11)
        P.box(WHITE, x0-.20, x1, y0-.20, y1+.20, m+.1101, CAP_TOP)
        for i in range(14):
            z = zt+.10+(m-.14-zt-.10)*i/13
            P.box(GREY, x0-.095, x0-.0701, 38.31, 39.47, z, z+.035)
    return build


def panes(yard):
    Y = L.YARDS[yard]
    (y0, y1), x0, zt = Y['y'], Y['x0'], TOP[yard]

    def build(P):
        P.box(BLUE, x0-.006, x0+.006, y0+.02, y1-.02, ZB-.010, zt+.010)
        for y in (y0, y1):
            P.box(BLUE, x0+.02, L.WB-.0005, y-.006, y+.006, ZB-.010, zt+.010)
    return build


def hall(yard, k):
    """一层的电梯厅墙，原点在墙面线、井道中线、楼面。"""
    Y = L.YARDS[yard]
    y0, y1 = Y['y']
    ym, cs = (y0+y1)/2, list(Y['lifts'].values())
    H = (F[k+1] if k < 4 else TOP[yard])-F[k]-(.04 if k < 4 else 0)

    def build(P):
        box = lambda m, xa, xb, ya, yb, za, zb: P.box(m, xa, xb, ya-ym, yb-ym, za, zb)
        t, half = L.WB-L.WF, L.CLEAR+L.LINE
        at = y0
        for c in cs:
            box(GREY, t, 0, at, c-half, -.04, H)
            box(GREY, t, 0, c-half, c+half, L.HEAD+L.LINE, H)
            for s in (-1, 1):                                 # 内衬
                box(MIRROR, t, 0, *sorted((c+s*L.CLEAR, c+s*half)), .003, L.HEAD)
            box(MIRROR, t, 0, c-half, c+half, L.HEAD, L.HEAD+L.LINE)
            for s in (-1, 1):                                 # 门套
                box(MIRROR, 0, .015, *sorted((c+s*L.CLEAR, c+s*(L.CLEAR+Y['side']))), .0025, L.HEAD)
            box(MIRROR, 0, .015, c-L.CLEAR-Y['side'], c+L.CLEAR+Y['side'], L.HEAD, L.HEAD+Y['top'])
            at = c+half
        box(GREY, t, 0, at, y1, -.04, H)
        inner = (L.CX+.02 if k == 0 else L.CX+.2495)-L.WF
        box(BAND, .0002, inner, y0, y1, -.0195, .002)           # 墙前补地
        beam = F[k+1]-F[k]-1.25                               # 边梁内侧白板的底
        box(WHITE, .0002, L.CX+.1795-L.WF, y0, y1, beam, beam+.02)              # 吊顶补到墙边
        for a in (y0, y1-.04) if k else ():                   # 墙退后，两端到栏板之间的缝用矮板封上；一层没有栏板
            box(WHITE, .0002, L.CX+.0378-L.WF, a, a+.04, .0021, 1.205)
        if k:                                                 # 墙和边梁之间的缝，从楼下看不到，从井道外看得到
            box(GREY, .0002, .095, y0, y1, -.65, -.0196)
    return build


# ---------------------------------------------------------------- 小件
SEG = {'1': 'bc', '2': 'abged', '3': 'abgcd', '4': 'fgbc', '5': 'afgcd'}


def digit(box, ch, h, w, t):
    """七段数字，box(u0, u1, v0, v1)，u 向右 v 向上，中心在原点。各段互不重叠。"""
    m = h/2
    for s in SEG[ch]:
        if s in 'agd':
            v = {'a': h-t, 'g': m-t/2, 'd': 0}[s]
            box(-w/2+t, w/2-t, v-m, v+t-m)
        else:
            u = w/2-t if s in 'bc' else -w/2
            box(u, u+t, *((0+1e-5, m) if s in 'bf' else (-m, 0-1e-5)))


def screen(w, h):
    def build(P):
        P.box(DARK, 0, .010, -.15, .15, -.10, .10)
        P.box(DARK, .010, .045, -w/2, w/2, -h/2, h/2)
        P.box(OFF, .045, .047, -w/2+.014, w/2-.014, -h/2+.014, h/2-.014)
    return build


def call(plate):
    """呼梯盒，背靠 x=0 的墙，朝 +x。面对它时右手是 +y。"""
    def build(P):
        P.box(OFF, 0, .016, -.042, .042, -.15, .15)
        P.box(LIT, .016, .0168, -.024, .024, .070, .118)
        for z, s in ((0., 1), (-.075, -1)):
            P.box(MIRROR, .016, .0195, -.018, .018, z-.018, z+.018)
            tri = [(-.009, -.006*s), (.009, -.006*s), (0, .008*s)]
            P.solid(DARK, [(.0195, u, z+v) for u, v in tri], [(.0201, u, z+v) for u, v in tri])
        P.box(OFF, 0, .022, .060, .115, -.17, -.09)           # 旁边的小盒，照片看不出是什么
        if plate:
            P.box(GREY, 0, .012, -.065, .065, .190, .320)
    return build


def button(kind):
    """轿厢按钮，背靠 x=0，朝 -x。面对它时右手是 -y。"""
    def build(P):
        P.box(MIRROR, -.010, 0, -.018, .018, -.018, .018)
        bar = lambda u0, u1, v0, v1: P.box(DARK, -.0106, -.010, -u1, -u0, v0, v1)
        tri = lambda pts: P.solid(DARK, [(-.0106, -u, v) for u, v in pts], [(-.010, -u, v) for u, v in pts])
        if kind in SEG:
            digit(bar, kind, .018, .010, .0022)
        elif kind == '开门':
            bar(-.0008, .0008, -.008, .008)
            tri([(-.003, -.006), (-.003, .006), (-.011, 0)])
            tri([(.003, -.006), (.003, .006), (.011, 0)])
        elif kind == '关门':
            bar(-.0008, .0008, -.008, .008)
            tri([(-.011, -.006), (-.011, .006), (-.003, 0)])
            tri([(.011, -.006), (.011, .006), (.003, 0)])
        else:                                                 # 报警铃
            tri([(-.009, -.004), (.009, -.004), (.005, .001), (.004, .008), (-.004, .008), (-.005, .001)])
            bar(-.0025, .0025, -.0085, -.0055)
    return build


BUTTONS = {'1': (.04, 1.08), '2': (-.04, 1.08), '3': (.04, 1.17), '4': (-.04, 1.17), '5': (.04, 1.26), '开门': (.04, .97), '关门': (-.04, .97), '报警': (0, .89)}
COP = .6825


def landing_leaf(P):
    w = L.LEAF/2
    P.box(MIRROR, -.015, .015, -w, w, .006, 2.118)


def car_leaf(P):
    w = L.LEAF/2
    P.box(MIRROR, -.015, .015, -w, w, .006, 2.118)


def car(P):
    """轿厢，原点在地坎外沿、门中线、轿厢地面。人从 +x 一侧进。"""
    d, w, h, p = L.CAR_D, L.CAR_W, L.CAR_H, .04
    P.box(DARK, -d, 0, -w, w, -.100, -.030)
    P.box(FLOOR, -d, -.05, -w, w, -.030, 0)
    P.box(STEEL, -.05, 0, -w, w, -.030, .002)
    for s in (-1, 1):
        y = lambda a, b: sorted((s*a, s*b))
        P.box(MIRROR, -d, -d+p, *y(w-p, w), 0, h)
        P.box(MIRROR, -.10, -.05, *y(w-p, w), 0, h)
        P.box(MIRROR, -d+p, -.10, *y(w-p, w), 0, .10)
        P.box(MIRROR, -d+p, -.10, *y(w-p, w), h-p, h)
        P.box(MIRROR, -.10, -.05, *y(L.CLEAR, w-p), 0, h)     # 门这一面不是玻璃，北侧装按钮
        for z in ((-.090, -.040), (h+.01, h+.09)):            # 导靴
            P.box(DARK, L.RAIL_X-.05, L.RAIL_X+.05, *y(w, w+.05), *z)
    P.box(MIRROR, -d, -d+p, -w+p, w-p, 0, .10)
    P.box(MIRROR, -d, -d+p, -w+p, w-p, h-p, h)
    P.box(MIRROR, -.10, -.05, -L.CLEAR, L.CLEAR, L.HEAD, h)
    P.box(LIFT_DARK, -.05, -.006, -L.TRACK, L.TRACK, 2.125, 2.240)
    P.box(MIRROR, -d, -.05, -w, w, h, h+.10)
    P.box(WHITE, -d+p, -.10, -w+p, w-p, h-.02, h)
    for y in (-.45, .45):
        P.box(GLOW, -d+.30, -.35, y-.06, y+.06, h-.027, h-.02)
    r = .85                                                   # 三面扶手
    P.tube(MIRROR, [(-.20, -r, .90), (-d+.10, -r, .90), (-d+.10, r, .90), (-.20, r, .90)], .019, 12)
    for x in (-.35, -.95, -1.55):
        for s in (-1, 1):
            P.tube(MIRROR, [(x, s*(r+.012), .90), (x, s*.9255, .90)], .008, 8)
    for y in (-.5, 0, .5):
        P.tube(MIRROR, [(-d+.088, y, .90), (-d+.0245, y, .90)], .008, 8)
    P.box(STEEL, -.106, -.10, COP-.09, COP+.09, .84, 1.62)    # 操作面板
    P.box(OFF, -.110, -.106, COP-.060, COP+.060, 1.44, 1.56)
    digit(lambda u0, u1, v0, v1: P.box(GLOW, -.1108, -.110, COP-u1, COP-u0, 1.50+v0, 1.50+v1), '1', .070, .040, .008)


def car_glass(P):
    d, w, h, p = L.CAR_D, L.CAR_W, L.CAR_H, .04
    P.box(CLEAR, -d+.015, -d+.025, -w+p, w-p, .10, h-p)
    for s in (-1, 1):
        P.box(CLEAR, -d+p, -.10, *sorted((s*(w-.025), s*(w-.015))), .10, h-p)


# ---------------------------------------------------------------- 组装
RISE = f'{F[0]:.4f}+min(max(n-1,0),1)*{F[1]-F[0]:.4f}+min(max(n-2,0),3)*{F[2]-F[1]:.4f}'


def drive(o, axis, expr, car_, **props):
    d = o.driver_add('location', axis).driver
    d.type = 'SCRIPTED'
    for v, prop in props.items():
        q = d.variables.new()
        q.name, q.type = v, 'SINGLE_PROP'
        q.targets[0].id, q.targets[0].data_path = car_, f'["{prop}"]'
    d.expression = expr


def main():
    args = sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
    out = Path(args[0]).resolve() if args else OUT
    assert args or not out.exists(), f'不覆盖已有文件 {out}'
    bpy.ops.wm.open_mainfile(filepath=str(BASE))
    assert all(abs(F[k+1]-F[k]-3.90) < 1e-6 for k in range(1, 4))
    before = {o.name for o in bpy.data.objects}
    for q in bpy.data.collections['教学楼'].children:
        B.COLL[q.name[3:]] = q
    coll, made, log = B.COLL[GROUP], [], {}
    materials()

    for k in range(5):                                        # 拆掉边梁线上的墙
        for part, n in (('墙体与柱', 8), ('外廊墙砖与涂料', 34)):       # 34：两面 26 块，端头 8 块
            b = A.Boxes(f'JX_{FLOORS[k]}_长廊_{part}')
            hit = b.pick(lambda x, y, z: x[0] > -21.60 and x[1] < -21.40 and any(Y['y'][0]-.016 < y[0] and y[1] < Y['y'][1]+.016 for Y in L.YARDS.values()))
            assert len(hit) == n, (k, part, len(hit))
            b.drop(hit)
            log[f'{FLOORS[k]} {part}'] = b.save('拆掉两处电梯口的墙，改成退后的整面浅色墙', '电梯厅二层以外没有照片')
    for yard in L.YARDS:
        old = bpy.data.objects[f'JX_{yard}电梯_井架与轿厢']
        me = old.data
        bpy.data.objects.remove(old, do_unlink=True)
        bpy.data.meshes.remove(me)

    def put(name, me, at, sure, unknown, note, parent=None, source=None):
        o = bpy.data.objects.new(name, me)
        assert o.name == name, name
        coll.objects.link(o)
        if parent:
            o.parent, o.location = parent, at
        else:
            o.matrix_world = W.WORLD@Matrix.Translation(Vector(at))
        o['依据'], o['可信度'], o['未核实'], o['版本'], o['说明'], o[REVIEW] = source or f'{VIDEO}；{SAID}', sure, unknown, TAG, note, '新增，电梯'
        made.append(name)
        return o

    leaf, cleaf, body, glass = mesh('厅门扇', landing_leaf), mesh('轿厢门扇', car_leaf), mesh('轿厢', car), mesh('轿厢玻璃', car_glass)
    keys = {n: mesh('按钮_'+n, button(n)) for n in BUTTONS}
    for yard, Y in L.YARDS.items():
        ym = sum(Y['y'])/2
        g = bpy.data.objects[f'JX_{yard}电梯_蓝玻璃']            # 两侧玻璃止于墙背
        M = W.WORLD.inverted()@g.matrix_world
        me, was = mesh(f'{yard}_蓝玻璃', panes(yard)), g.data
        me.transform(M.inverted())
        g.data = me
        bpy.data.meshes.remove(was)
        g['版本'], g[REVIEW] = TAG, '两侧玻璃止于电梯厅墙背，其余尺寸不变'
        base = mesh(f'{yard}_井架', frame(yard))
        base.transform(Matrix.Translation((-L.CX, -ym, 0)))      # 原点放在边梁线、井道中线、标高 0
        top = put(f'JX_{yard}电梯_井架', base, (L.CX, ym, 0), '井道位置、外凸和井顶沿用 0.1.1、0.1.0；2026-09 视频重算后仍相符，误差约 0.2 m', '导轨、支架、底坑、门头导轨为推定；没有做对重、钢索和曳引机；底坑只有 0.1 m 深，实际更深', '静止部分，厅门和轿厢的父对象')
        ref = lambda x, y, z: (x-L.CX, y-ym, z)
        walls = {}
        for k in range(5):
            h = 0 if k == 0 else 4 if k == 4 else 1
            walls.setdefault(h, None)
            walls[h] = walls[h] or mesh(f'{yard}_厅墙_'+{0: '一层', 1: '二至四层', 4: '五层'}[h], hall(yard, k))
            seen = '二层有实景：整面浅色，没有墙裙，门套和门为不锈钢' if k == 1 else '本层没有照片，照二层做，用户 2026-12-31 同意'
            t = f'JX_{FLOORS[k]}_{yard}电梯厅_'
            put(t+'墙面', walls[h], (L.WF, ym, F[k]), seen, '墙面颜色目测；'+('' if k == 0 else '墙端到栏板之间的矮封板为推定；')+'墙面退后 15 cm 由反算和合影交会，误差约 0.1 m；门套宽度误差约 0.05 m', '墙、门套、墙前补地和吊顶收边')
            y, z, w, hh = Y['screen']
            m = bpy.data.meshes.get(f'ME_电梯_{yard}_横屏') or mesh(f'{yard}_横屏', screen(w, hh))
            put(t+'横屏', m, (L.WF, y, F[k]+z), seen+'；位置和大小由视频量得', '品牌和内容看不清，按熄屏做，用户 2026-12-31 同意', '横屏')
            for n, y in enumerate(Y['calls'], 1):
                m = bpy.data.meshes.get(f'ME_电梯_{yard}_呼梯盒') or mesh(f'{yard}_呼梯盒', call(Y['plate']))
                put(t+(f'呼梯盒_{n}'), m, (L.WF, y, F[k]+L.CALL_Z), seen+'；位置由视频量得', '按键和显示的样式看不清，为推定；顶层和底层也用同一款', '呼梯盒')
        for name, c in Y['lifts'].items():
            q = put(f'JX_{name}_轿厢', body, ref(L.CAR_X, c, F[0]), '左右和背面玻璃、门和门这一面不是玻璃，为用户 2026-12-31 说明；一到五层都停', '没有照片：门这一面按不锈钢做；尺寸、扶手、操作面板、顶灯和地面按常规做；显示的数字固定为 1', '改“楼层”和“开度”两个属性预览升降和开门', top, f'用户 2026-12-31 说明；{SAID}')
            q['楼层'], q['开度'] = 1., 0.
            q.id_properties_ui('楼层').update(min=1., max=5., description='1 到 5，小数表示在两层之间')
            q.id_properties_ui('开度').update(min=0., max=1., description='0 关闭，1 全开；厅门只在平层时跟着开')
            q['标高'] = [round(v, 4) for v in F[:5]]
            drive(q, 2, RISE, q, n='楼层')
            say = '没有照片，按常规做'
            put(f'JX_{name}_轿厢玻璃', glass, (0, 0, 0), '三面玻璃为用户说明', say, '轿厢左右和背面的玻璃', q, f'用户 2026-12-31 说明；{SAID}')
            for s, side in ((-1, '南'), (1, '北')):
                o = put(f'JX_{name}_轿厢门_{side}', cleaf, (L.CAR_LEAF, s*(L.LEAF/2+.001), 0), '轿厢门不是玻璃，为用户说明', '没有照片，按不锈钢做', f'沿自身 Y 平移 {s*L.SLIDE:+.2f} m 打开', q, f'用户 2026-12-31 说明；{SAID}')
                drive(o, 1, f'{s*(L.LEAF/2+.001):.4f}+{s*L.SLIDE:.4f}*d', q, d='开度')
                for k in range(5):
                    y = c-ym+s*L.LEAF/2
                    o = put(f'JX_{FLOORS[k]}_{name}_厅门_{side}', leaf, ref(L.LAND_X, c+s*L.LEAF/2, F[k]), '不锈钢反光为用户说明；门宽约 1.05 m、高约 2.1 m 由视频量得' if k == 1 else '本层没有照片，照二层做，用户 2026-12-31 同意', '按双扇中分做，视频里看不到门缝', f'沿自身 Y 平移 {s*L.SLIDE:+.2f} m 打开', top)
                    drive(o, 1, f'{y:.4f}+{s*L.SLIDE:.4f}*d*(abs(n-{k+1})<0.001)', q, d='开度', n='楼层')
            for n, (dy, z) in BUTTONS.items():
                put(f'JX_{name}_按钮_{n}', keys[n], (-.106, COP+dy, z), '有这几个键是用户同意的常规做法', say, '轿厢按钮', q, SAID)
    bpy.context.view_layer.update()
    now = {o.name for o in bpy.data.objects}
    gone = before-now
    assert gone == {'JX_南院电梯_井架与轿厢', 'JX_北院电梯_井架与轿厢'} and now-before == set(made) and len(made) == len(set(made)), gone
    log.update(新增=len(made), 移除=sorted(gone), 换网格=['JX_南院电梯_蓝玻璃', 'JX_北院电梯_蓝玻璃'], 新材质=[MIRROR, CLEAR, LIT])
    s = bpy.context.scene
    s.name = f'教学楼 {VERSION}'
    assert s['版本'].startswith('0.2.8 |'), s['版本']         # 0.2.9 只换了屏幕材质，没有改场景里的版本号
    s['版本'] = s['版本'].replace('0.2.8 |', VERSION+' |')+'；教室屏幕熄屏；三部电梯拆成活动构件，电梯厅墙面按实景'
    print('LOG', json.dumps(log, ensure_ascii=False), flush=True)
    if out == OUT:
        PREV.mkdir(parents=True, exist_ok=True)
        (PREV/'changes.json').write_text(json.dumps(log, ensure_ascii=False, indent=1)+'\n', encoding='utf-8')
    bpy.data.orphans_purge(do_recursive=True)
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(out), compress=True)
    print('SAVED', out, out.stat().st_size, flush=True)


if __name__ == '__main__':
    main()
