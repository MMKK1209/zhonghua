"""食堂体育馆单体 0.3.0：从 0.2.1 增量，做羽毛球馆、门厅、风雨操场、三层其余房间和四层乒乓球室，两部楼梯接到四层。

blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P scripts/canteen_0_3_0.py [-- 输出.blend]

数据和依据在 canteen_halls_0_3_0.py，用户 2026-12-28 批准的布局见 references/食堂体育馆/标注_食堂_图21_最终布局.jpg。
外观不变。原有对象只重做 WANT 里的几个：开门洞、楼梯洞、天窗洞，加一根柱子。其余都是新增，做法分在四个文件里：
  canteen_gym_0_3_0.py    羽毛球馆和门厅
  canteen_arena_0_3_0.py  风雨操场
  canteen_upper_0_3_0.py  三层其余房间、四层、楼梯
"""
from math import cos, pi, sin
from pathlib import Path
import sys

import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
import canteen_0_1_0 as K
import canteen_0_2_0 as K2
import canteen_halls_0_3_0 as H
import canteen_plan as C
import stream_v6_9_2 as V
from admin_0_1_0 import Face
from canteen_0_1_0 import DARK, PLASTER, STEEL, layer
from stream_v6 import TURN
from stream_v6_9_2 import Build

ROOT = Path(__file__).resolve().parents[1]
BASE, OUT = ROOT/'models/blender/Canteen_0_2_1.blend', ROOT/'models/blender/Canteen_0_3_0.blend'
VERSION, TAG, REVIEW = '0.3.0', '食堂体育馆 0.3.0', '食堂 0.3.0 复核'
G = K.G
SAID = '用户 2026-12-28（图 21）'
SUMMER = f'“火热夏天” {G}cg01、cg02、cg04–cg06（2026-05-09）'
CLUBS = f'“运动社团大合集”“新学期” {G}cg07–cg13、cg16（2026-09）'
LESSON = f'“带你玩转球类运动” {G}cg14、cg15（2025-04-11）'
ARCH = f'谷德 {G}st01–st03（约 2022 年，装修前）'
PLAN = K2.PLAN

# ---------------------------------------------------------------- 改的旧对象
WANT = {'SG_结构_食堂_楼板': '四层开楼梯洞，补北条楼板', 'SG_结构_食堂_柱': '三层以上按新布局：东边一排包进壁柱，四层西条中间没有柱子', 'SG_屋面_大厅_锯齿屋面与梁': '大厅西墙拆出来单做，好开门洞',
        'SG_外立面_训练馆_北墙': '开通门厅和电间的门洞', 'SG_屋面_训练馆_屋面与天窗': '天窗下的屋面开洞', 'SG_外立面_门厅连接体': '天窗下的屋面开洞', 'SG_结构_训练馆_柱': '按 2026-05 照片补 3-F 轴一根',
        'SG_楼梯_西北': '接到四层（用户说明）', 'SG_楼梯_西南': '接到四层（用户说明）', 'SG_3F_楼梯间墙': '并入三层新布局', 'SG_3F_楼梯间门': '并入三层新布局，改成开着'}

# ---------------------------------------------------------------- 材质
WOODP, WOODF, GREY, GREENM, GREENF = 'SG_木饰面_场馆竖纹墙板', 'SG_木饰面_场馆木地板', 'SG_涂料_墙裙灰', 'SG_地胶_羽毛球绿', 'SG_地胶_乒乓球绿'
SPRAY, TRACKB, LINEW, LINEB, LINEK = 'SG_涂料_场馆喷涂浅灰', 'SG_地胶_跑道蓝', 'SG_涂料_场地线白', 'SG_涂料_场地线蓝', 'SG_涂料_场地线黑'
NAVY, YELLOW, TEAL, TERRAZZO = 'SG_涂料_门厅深蓝', 'SG_涂料_门厅黄', 'SG_涂料_门厅绿', 'SG_石材_门厅水磨石'
SEATB, HOOP, ORANGE, NET, TABLE, LEGR = 'SG_专项_看台座椅蓝', 'SG_涂料_篮球架绿', 'SG_涂料_网柱橙', 'SG_专项_球网', 'SG_专项_乒乓球台面', 'SG_涂料_乒乓球台红'
BANNER, TANB, PIPE, BLUEW, ORANGEW, PADN = 'SG_专项_挡板蓝', 'SG_涂料_箱梁浅棕', 'SG_涂料_消防管红', 'SG_涂料_走道蓝', 'SG_涂料_走道橙', 'SG_专项_排球柱护套深蓝'
WHITEP, LAMP, SCREEN, SLAT, VOID, DOOR, TILE = K.UNIT, K2.LAMP, K2.SCREEN, K2.SLAT, K2.VOID, K2.DOOR, K2.KITCHEN
MESHES, COUNT = {}, {}
ORIG = K.make


def materials():
    def new(name, colour, rough, note, todo='颜色由照片目测，没有引擎贴图', metal=0., alpha=1.):
        m = bpy.data.materials.new(name)
        m.use_nodes = True
        p = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
        p.inputs['Base Color'].default_value, p.inputs['Roughness'].default_value, p.inputs['Metallic'].default_value = (*colour, 1), rough, metal
        m.diffuse_color, m.roughness = (*colour, alpha), rough
        m['依据'], m['未核实'] = note, todo
        return m, p

    def tiles(m, p, w, h, gap, a, b, mortar, offset=.5, deep=.3):
        nt = m.node_tree
        uv, s, q, bump = (nt.nodes.new('ShaderNode'+k) for k in ('UVMap', 'Mapping', 'TexBrick', 'Bump'))
        uv.uv_map = V.UV
        s.inputs['Scale'].default_value = (V.PITCH,)*3
        for k, v in (('Color1', (*a, 1)), ('Color2', (*b, 1)), ('Mortar', (*mortar, 1)), ('Scale', 1.), ('Mortar Size', gap/2), ('Mortar Smooth', .1), ('Brick Width', w), ('Row Height', h)):
            q.inputs[k].default_value = v
        q.offset = offset
        bump.inputs['Strength'].default_value, bump.inputs['Distance'].default_value, bump.invert = deep, .003, True
        link = nt.links.new
        link(uv.outputs[0], s.inputs[0])
        link(s.outputs[0], q.inputs[0])
        link(q.outputs[0], p.inputs['Base Color'])
        link(q.outputs[1], bump.inputs['Height'])
        link(bump.outputs[0], p.inputs['Normal'])
    tiles(*new(WOODP, (.62, .43, .25), .5, f'{LESSON}；{SUMMER}', '竖条中距 0.10 m、颜色由照片估计，没有引擎贴图'), .10, 40., .012, (.63, .44, .26), (.60, .41, .235), (.33, .20, .10), 0., .6)
    tiles(*new(WOODF, (.56, .37, .20), .22, f'{LESSON}；{SUMMER}', '条宽 0.085 m、铺向东西由照片估计，没有引擎贴图'), 1.2, .085, .0012, (.60, .40, .22), (.51, .33, .175), (.30, .18, .09), .37, .08)
    tiles(*new(TERRAZZO, (.52, .51, .49), .3, ARCH, '水磨石颗粒没有做'), 2.4, 1.2, .004, (.52, .51, .49), (.50, .49, .47), (.25, .25, .24), 0., .1)
    for name, c, r, note in ((GREY, (.40, .41, .42), .55, CLUBS), (SPRAY, (.50, .50, .49), .95, LESSON), (GREENM, (.012, .31, .215), .5, SUMMER), (GREENF, (.012, .30, .165), .4, CLUBS), (TRACKB, (.020, .115, .36), .75, SAID),
                             (LINEW, (.80, .80, .79), .6, SUMMER), (LINEB, (.020, .115, .33), .5, LESSON), (LINEK, (.02, .02, .022), .5, SUMMER), (NAVY, (.012, .048, .085), .5, ARCH), (YELLOW, (.50, .39, .075), .5, ARCH), (TEAL, (.03, .20, .11), .55, ARCH),
                             (SEATB, (.012, .055, .33), .45, SUMMER), (HOOP, (.010, .27, .135), .4, SUMMER), (ORANGE, (.72, .27, .015), .45, SUMMER), (TABLE, (.055, .045, .30), .35, SUMMER), (LEGR, (.50, .012, .010), .35, SUMMER), (BANNER, (.012, .045, .33), .7, SUMMER),
                             (TANB, (.62, .47, .32), .6, LESSON), (PIPE, (.36, .012, .012), .4, SUMMER), (BLUEW, (.03, .16, .38), .55, LESSON), (ORANGEW, (.48, .13, .035), .5, LESSON), (PADN, (.012, .022, .09), .6, LESSON)):
        new(name, c, r, note, '没有照片，颜色为推定' if name == TRACKB else '颜色由照片目测，没有引擎贴图')
    m, p = new(NET, (.75, .76, .75), .7, SUMMER, '网眼用透明度表示，导入引擎前要换成贴图', alpha=.45)
    p.inputs['Alpha'].default_value = .38
    for k, v in (('surface_render_method', 'BLENDED'), ('blend_method', 'BLEND')):
        if hasattr(m, k):
            try:
                setattr(m, k, v)
            except TypeError:
                pass


# ---------------------------------------------------------------- 通用工具
T0 = TURN.to_4x4()@Matrix.Translation(Vector((-70, 50, 0)))


def make(P, name, col, origin, sure, unknown, source, why=None):
    """旧脚本的函数一次做很多对象，不在计划里的旧名字直接丢掉。"""
    if name in WANT:
        K2.drop(name)
    elif name in bpy.data.objects:
        P.bm.free()
        return None
    o = ORIG(P, name, col, origin, sure, unknown, source)
    o[REVIEW] = WANT.get(name) or why or '新建'
    return o


def room(P, name, origin, sure, unknown, source):
    return make(P, name, 'SG_室内', origin, sure, unknown, source)


def asset(name, P):
    """共用网格：原点在构件自己的坐标原点。"""
    import bmesh
    from stream_v6_8_9 import project
    from stream_v6_8_1 import unfold
    bm = P.bm
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.normal_update()
    assert all(e.is_manifold for e in bm.edges), name
    m = bpy.data.meshes.new('ME_'+name)
    bm.to_mesh(m)
    bm.free()
    for q in P.names:
        m.materials.append(bpy.data.materials[q])
    project(m)
    m.calc_loop_triangles()
    unfold(m)
    MESHES[name] = m
    return m


def place(mesh, name, x, y, z, turn=0., sure='', unknown='', source='', col=None):
    """放一个共用网格。turn 是绕竖轴的角度（弧度）。"""
    o = bpy.data.objects.new(name, mesh)
    o.matrix_world = T0@Matrix.Translation(Vector((x, y, z)))@Matrix.Rotation(turn, 4, 'Z')
    (col or K.COLL['SG_室内']).objects.link(o)
    o['依据'], o['可信度'], o['未核实'], o['版本'], o[REVIEW] = source, sure, unknown, TAG, '新建'
    return o


def group(name):
    c = bpy.data.collections.new(name)
    K.COLL['SG_室内'].children.link(c)
    return c


def wall(P, axis, c0, c1, s0, s1, z0, z1, holes=(), mat=PLASTER):
    layer(Face(P, axis, c1, 1), mat, s0, s1, z0, z1, [h[:4] for h in holes], -(c1-c0), 0)


def skin(P, mat, axis, plane, out, s0, s1, z0, z1, holes=(), t=.03, d=0.):
    """贴在墙面上的饰面板。out：朝房间的方向。"""
    layer(Face(P, axis, plane, out), mat, s0, s1, z0, z1, [h[:4] for h in holes], d, d+t)


def disc(P, mat, c, n, r, d0, d1, k=20):
    """竖面上的圆片。c：中心，n：水平法线，d0、d1：沿法线的起止。"""
    n = Vector((*n[:2], 0)).normalized()
    u = Vector((-n.y, n.x, 0))
    ring = lambda d: [tuple(Vector(c)+n*d+u*(r*cos(2*pi*i/k))+Vector((0, 0, r*sin(2*pi*i/k)))) for i in range(k)]
    P.solid(mat, ring(d0), ring(d1))


def nozzle(P, c, n, pitch=.41, k=3):
    """一组球形喷口：白圈、内圈灰、黑芯。"""
    n = Vector((*n[:2], 0)).normalized()
    u = Vector((-n.y, n.x, 0))
    for i in range(k):
        q = Vector(c)+u*pitch*(i-(k-1)/2)
        disc(P, WHITEP, q, n, .175, .001, .035)
        disc(P, GREY, q, n, .125, .0355, .050)
        disc(P, SCREEN, q, n, .055, .0505, .062, 12)
    COUNT['喷口'] = COUNT.get('喷口', 0)+k


def round_(P, mat, x, y, r, z0, z1, k=20):
    P.prism(mat, [(x+r*cos(2*pi*i/k), y+r*sin(2*pi*i/k)) for i in range(k)], z0, z1)


def odoor(P, axis, c0, c1, a, b, z, leaves, side, h=2.10, mat=DOOR, opened=None):
    """开着的平开门：门框加开 90 度的门扇。side：往哪边开。opened：哪几扇开着，默认全开。"""
    put = (lambda m, u, v, p, q, lo, hi: P.box(m, u, v, p, q, lo, hi)) if axis == 'x' else (lambda m, u, v, p, q, lo, hi: P.box(m, p, q, u, v, lo, hi))
    f, e = .06, .015
    put(mat, a, a+f, c0-e, c1+e, z, z+h+f)
    put(mat, b-f, b, c0-e, c1+e, z, z+h+f)
    put(mat, a+f, b-f, c0-e, c1+e, z+h, z+h+f)
    w = (b-a-2*f)/leaves
    face = c1+e if side > 0 else c0-e
    for i in range(leaves):
        lo, hi = a+f+w*i+.003, a+f+w*(i+1)-.003
        if opened is not None and i not in opened:            # 关着的扇
            c = (c0+c1)/2
            put(mat, lo, hi, c-.022, c+.022, z+.008, z+h-.004)
            q = hi-.07 if i % 2 == 0 else lo+.07
            for s in (-1, 1):
                p, r = sorted((c+s*.0225, c+s*.075))
                put(STEEL, q-.012, q+.012, p, r, z+.95, z+1.10)
            continue
        hinge = lo if i % 2 == 0 or leaves == 1 else hi
        u, v = (hinge, hinge+.044) if hinge == lo else (hinge-.044, hinge)
        p, r = sorted((face+side*.002, face+side*(.002+w-.006)))
        put(mat, u, v, p, r, z+.008, z+h-.004)
        g0, g1 = sorted((face+side*(w-.10), face+side*(w-.076)))
        for s, k in ((u, -1), (v, 1)):
            x0, x1 = sorted((s+k*.0005, s+k*.05))
            put(STEEL, x0, x1, g0, g1, z+.95, z+1.10)
    COUNT['开着的门'] = COUNT.get('开着的门', 0)+1


def hole(a, b, z, h=2.16):
    return (a, b, z-.05, z+h)


def line(P, mat, x0, x1, y0, y1, z, t=.003):
    P.box(mat, min(x0, x1), max(x0, x1), min(y0, y1), max(y0, y1), z, z+t)


def frame_lines(P, mat, x0, x1, y0, y1, z, w=.05):
    """矩形边线，线宽在里面。"""
    line(P, mat, x0, x1, y0, y0+w, z)
    line(P, mat, x0, x1, y1-w, y1, z)
    line(P, mat, x0, x0+w, y0+w, y1-w, z)
    line(P, mat, x1-w, x1, y0+w, y1-w, z)


def arc(P, mat, cx, cy, r, a0, a1, z, w=.05, step=.10, t=.003):
    n = max(6, round(abs(a1-a0)/step))
    for i in range(n):
        u, v = a0+(a1-a0)*i/n, a0+(a1-a0)*(i+1)/n
        P.prism(mat, [(cx+(r-w)*cos(u), cy+(r-w)*sin(u)), (cx+r*cos(u), cy+r*sin(u)), (cx+r*cos(v), cy+r*sin(v)), (cx+(r-w)*cos(v), cy+(r-w)*sin(v))], z, z+t)


def basketball(P, mat, x0, x1, y0, y1, z, axis, w=.05):
    """一块篮球场的线。axis：长边方向。"""
    from math import asin
    if axis == 'x':
        put, L0, L1, S0, S1 = (lambda a, b, c, d: line(P, mat, a, b, c, d, z)), x0, x1, y0, y1
        at = lambda l, s: (l, s)
        ang = 0.
    else:
        put, L0, L1, S0, S1 = (lambda a, b, c, d: line(P, mat, c, d, a, b, z)), y0, y1, x0, x1
        at = lambda l, s: (s, l)
        ang = pi/2
    frame_lines(P, mat, x0, x1, y0, y1, z, w)
    m, c = (L0+L1)/2, (S0+S1)/2
    put(m-w/2, m+w/2, S0+w, S1-w)
    e = .03                                                   # 弧线离直线一点，免得叠面
    for a in (0, pi):                                         # 中圈被中线分成两半
        q = asin((w/2+.002)/1.8)
        arc(P, mat, *at(m, c), 1.8, a-pi/2+q+ang, a+pi/2-q+ang, z, w)
    for base, d in ((L0, 1), (L1, -1)):
        def span(u, v, p, q):
            put(*sorted((base+d*u, base+d*v)), p, q)
        for s in (-1, 1):                                     # 限制区
            p, q = sorted((c+s*2.45, c+s*(2.45-w)))
            span(w, 5.8, p, q)
            p, q = sorted((c+s*6.6, c+s*(6.6-w)))
            span(w, 2.99, p, q)
        span(5.8-w, 5.8, c-2.45+w, c+2.45-w)
        k = ang+(0 if d > 0 else pi)
        arc(P, mat, *at(base+d*5.803, c), 1.8, k-pi/2+.005, k+pi/2-.005, z, w)
        t = asin(6.6/6.75)
        arc(P, mat, *at(base+d*1.575, c), 6.75, k-t, k+t, z, w)


def ceiling_lamps(P, spots, z, w=1.2, d=.14, axis='x'):
    for x, y in spots:
        a, b = (w/2, d/2) if axis == 'x' else (d/2, w/2)
        P.box(WHITEP, x-a-.01, x+a+.01, y-b-.01, y+b+.01, z-.012, z-.0005)
        P.box(LAMP, x-a, x+a, y-b, y+b, z-.018, z-.0125)


def exit_sign(P, axis, plane, out, s, z):
    F = Face(P, axis, plane, out)
    F.box(HOOP, s-.17, s+.17, .001, .022, z, z+.15)
    F.box(LINEW, s-.05, s+.05, .0225, .025, z+.03, z+.12)


def main():
    import canteen_arena_0_3_0 as A
    import canteen_gym_0_3_0 as B
    import canteen_upper_0_3_0 as U
    args = sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
    out = Path(args[0]).resolve() if args else OUT
    bpy.ops.wm.open_mainfile(filepath=str(BASE))
    before = {o.name for o in bpy.data.objects}
    for n in ('SG_外立面', 'SG_屋面', 'SG_结构', 'SG_走道', 'SG_附件', 'SG_室内'):
        K.COLL[n] = bpy.data.collections[n]
    K.TAG = K2.TAG = TAG
    materials()
    log = {}
    for f in (U.structure, U.stairs, U.floor3, U.floor4, A.shell, A.floor, A.fittings, B.shell, B.hall, B.floor, B.fittings, B.lobby):
        f(log)
        print('…', f.__module__, f.__name__, flush=True)
    s = bpy.context.scene
    s.name = f'食堂体育馆 {VERSION}'
    s['版本'] = f'{VERSION} | 外观、屋面、西侧走道；一、二层餐厅室内和四部楼梯；羽毛球馆、门厅、风雨操场、三层和四层室内'
    s['未建'] = '厨房、卫生间、机房和教师餐厅的内部陈设，羽毛球馆下面的房间，植物，管线'
    done = {o.name for o in bpy.data.objects if REVIEW in o.keys()}
    assert not set(WANT)-done, set(WANT)-done
    assert not before-{o.name for o in bpy.data.objects}, before-{o.name for o in bpy.data.objects}
    dup = [m.name for m in bpy.data.materials if m.name[-4:-3] == '.' and m.name[-3:].isdigit()]
    assert not dup, dup
    log.update(COUNT)
    log['新增对象'] = len(done)-len(WANT)
    print('LOG', log, flush=True)
    bpy.data.orphans_purge(do_recursive=True)
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(out), compress=True)
    print('SAVED', out, flush=True)


if __name__ == '__main__':
    sys.modules['canteen_0_3_0'] = sys.modules['__main__']
    main()
