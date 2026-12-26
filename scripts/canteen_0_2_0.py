"""食堂体育馆单体 0.2.0：从 0.1.0 增量，做一、二层餐厅室内、四部楼梯、一层西门，按正面照重做走道南端的红色楼梯。

blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P scripts/canteen_0_2_0.py [-- 输出.blend]

室内数据在 canteen_rooms_0_2_0.py，外观数据仍在 canteen_plan.py。用户 2026-12-26 定的范围：
餐厅、打饭窗口、楼梯做细；教师餐厅只做墙、地面、吊顶和门；厨房、库房、卫生间、机房只做隔墙和关着的门；
两处餐具回收现实没有，不做；不做灯笼、餐盘、调料、食物和盆栽；训练馆和风雨操场室内以后做。
"""
from math import cos, pi, sin
from pathlib import Path
import sys

import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
import canteen_0_1_0 as K
import canteen_plan as C
import canteen_rooms_0_2_0 as R
import stream_v6_9_2 as V
from admin_0_1_0 import Face, along, flat, guard, rects
from canteen_0_1_0 import BRICK, CONCRETE, DARK, GRANITE, PALE, PLASTER, STEEL, STONE, W, brick, glaze, layer
from stream_v6 import TURN
from stream_v6_9_2 import Build, cuts
from stream_v6_9_3 import chain, shifted, sweep

ROOT = Path(__file__).resolve().parents[1]
BASE, OUT = ROOT/'models/blender/Canteen_0_1_0.blend', ROOT/'models/blender/Canteen_0_2_0.blend'
TEACHING, STREAM = ROOT/'models/blender/Teaching_0_2_4.blend', ROOT/'models/blender/STREAM_V6_9_4.blend'
VERSION, TAG, REVIEW = '0.2.0', '食堂体育馆 0.2.0', '食堂 0.2.0 复核'
K.TAG = TAG
F1, F2, F3 = R.F1, R.F2, R.F3
YSI = -125.90                                                 # 南墙内皮

G = 'references/食堂体育馆/'
PLAN = K.PLAN
HALLS = f'餐厅照片 {G}ct01–ct07（2026-09、2026-10）、rs01–rs04（2026-10-30）'
SERVES = f'打饭窗口照片 {G}ct02、ct05（2026-09、2026-10）、rs04（2026-10-30）'
STAIRS = f'楼梯正面照 {G}hl01、hl02（2026-05-09）、bh01（2026-01-29）'
USER = '用户 2026-12-26'

# ---------------------------------------------------------------- 材质
WOODTILE, WALLTILE, SLAT, VOID = 'SG_瓷砖_餐厅木纹地砖', 'SG_瓷砖_餐厅灰墙砖', 'SG_涂料_格栅浅灰', 'SG_涂料_吊顶内黑'
FRAME, COUNTER, TOP, PLY = 'SG_涂料_窗口深棕', 'SG_石材_窗口台面灰', 'SG_专项_餐桌面白', 'SG_木饰面_餐桌椅浅木'
CHAIR_R, CHAIR_G, LEG = 'SG_专项_餐椅红', 'SG_专项_餐椅深灰绿', 'SG_金属_餐桌椅架黑'
SCREEN, SCREEN_R, DOOR, KITCHEN = 'SG_专项_屏幕黑', 'SG_专项_菜单屏红', 'SG_涂料_室内门米灰', 'SG_瓷砖_后厨灰地砖'
MESH0, MESH, REDP = 'JX_金属_藕红穿孔板', 'SG_金属_楼梯深红冲孔网', 'SG_涂料_楼梯深红'
LAMP, WHITEP = 'ST_专项_线灯扩散面', K.UNIT


def materials():
    for src_file, names in ((TEACHING, [MESH0]), (STREAM, [LAMP])):
        with bpy.data.libraries.load(str(src_file), link=False) as (src, dst):
            assert all(n in src.materials for n in names), names
            dst.materials = list(names)

    def new(name, colour, rough, note, todo='颜色由照片目测，没有引擎贴图', metal=0.):
        m = bpy.data.materials.new(name)
        m.use_nodes = True
        p = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
        p.inputs['Base Color'].default_value, p.inputs['Roughness'].default_value, p.inputs['Metallic'].default_value = (*colour, 1), rough, metal
        m.diffuse_color, m.roughness = (*colour, 1), rough
        m['依据'], m['未核实'] = note, todo
        return m, p

    def tiles(m, p, w, h, gap, a, b, mortar, offset=.5, deep=.3):
        nt = m.node_tree
        uv, s, q, bump = (nt.nodes.new('ShaderNode'+k) for k in ('UVMap', 'Mapping', 'TexBrick', 'Bump'))
        uv.uv_map = V.UV
        s.inputs['Scale'].default_value = (V.PITCH,)*3            # 贴图坐标换成米
        for k, v in (('Color1', (*a, 1)), ('Color2', (*b, 1)), ('Mortar', (*mortar, 1)), ('Scale', 1.), ('Mortar Size', gap/2), ('Mortar Smooth', .1), ('Brick Width', w), ('Row Height', h)):
            q.inputs[k].default_value = v
        q.offset = offset
        bump.inputs['Strength'].default_value, bump.inputs['Distance'].default_value, bump.invert = deep, .002, True
        link = nt.links.new
        link(uv.outputs[0], s.inputs[0])
        link(s.outputs[0], q.inputs[0])
        link(q.outputs[0], p.inputs['Base Color'])
        link(q.outputs[1], bump.inputs['Height'])
        link(bump.outputs[0], p.inputs['Normal'])
    tiles(*new(WOODTILE, (.235, .135, .082), .32, HALLS, '条宽、缝和颜色由照片估计，没有引擎贴图'), .80, .134, .002, (.29, .17, .105), (.175, .098, .058), (.10, .058, .036), .37, .15)
    tiles(*new(WALLTILE, (.29, .30, .325), .38, HALLS, '砖 0.45 × 0.15 m 由照片估计，没有引擎贴图'), .45, .15, .005, (.30, .31, .335), (.265, .275, .30), (.56, .56, .56))
    tiles(*new(KITCHEN, (.36, .36, .35), .5, SERVES, '后厨地面没有照片，推定'), .30, .30, .004, (.38, .38, .37), (.34, .34, .33), (.22, .22, .21), 0.)
    new(SLAT, (.76, .75, .745), .5, HALLS)
    new(VOID, (.012, .012, .014), .9, HALLS)
    new(FRAME, (.052, .030, .023), .45, SERVES)
    new(COUNTER, (.36, .355, .335), .35, SERVES)
    new(TOP, (.76, .775, .79), .30, HALLS)
    new(PLY, (.60, .345, .115), .45, HALLS)
    new(CHAIR_R, (.235, .010, .017), .42, HALLS)
    new(CHAIR_G, (.040, .050, .050), .45, HALLS)
    new(LEG, (.016, .017, .018), .5, HALLS)
    new(SCREEN, (.008, .009, .011), .18, SERVES, '画面不做')
    new(SCREEN_R, (.42, .018, .014), .35, SERVES, '菜单内容不做，只留红色底块')
    new(REDP, (.30, .085, .080), .5, STAIRS, '照片里比门套偏砖红，颜色目测')
    m = bpy.data.materials[MESH0]                             # 换个颜色，孔型不变
    m.name = MESH
    p = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    p.inputs['Base Color'].default_value = m.diffuse_color = (.30, .085, .080, 1)
    m['依据'], m['未核实'] = STAIRS, '孔型沿用 STREAM 露台穿孔板，颜色目测'
    new(DOOR, (.36, .315, .285), .5, f'{G}rs01（2026-10-30）')


def make(P, name, col, origin, sure, unknown, source, why='新建'):
    o = K.make(P, name, col, origin, sure, unknown, source)
    o[REVIEW] = why
    return o


def drop(*names):
    for n in names:
        o = bpy.data.objects[n]
        me = o.data
        bpy.data.objects.remove(o)
        bpy.data.meshes.remove(me)


# ---------------------------------------------------------------- 工具
def spans(level, y0, y1, margin=0.):
    """餐厅范围里 y0 至 y1 这一条能放东西的 x 区间，让开柱子。"""
    add, cut = R.hall(level)
    cut = cut+wells(level)
    cols = [(x-u-margin, x+u+margin, y-v-margin, y+v+margin) for x, y, u, v in columns(level)]
    xs = []
    inside = lambda a: [(q[0], q[1]) for q in a if q[2] <= y0+1e-6 and q[3] >= y1-1e-6]
    touch = lambda a: [(q[0], q[1]) for q in a if q[2] < y1-1e-6 and q[3] > y0+1e-6]
    marks = sorted({v for q in inside(add)+touch(cut+cols) for v in q})
    for a, b in zip(marks, marks[1:]):
        m = (a+b)/2
        if any(u < m < v for u, v in inside(add)) and not any(u < m < v for u, v in touch(cut+cols)):
            if xs and abs(xs[-1][1]-a) < 1e-9:
                xs[-1][1] = b
            else:
                xs.append([a, b])
    return xs


def wells(level):
    """二层西门的门斗。"""
    return [(20.8, 21.80, C.DOOR2[0], C.DOOR2[1])] if level == '2F' else []


def columns(level):
    """食堂的方柱，与 0.1.0 的 frame 相同：(x, y, 半宽 u, 半宽 v)。"""
    out = []
    for i in '123467':
        for j in 'XWVUTSRQP':
            if j == 'P' and i == '4' or j == 'X' and i == '7' and level == '2F':
                continue
            u, v = (.50, .42) if i in '138' and j not in 'XP' else (.30, .30)
            out.append((C.X[i]+(.22 if i == '1' else 0), C.Y[j] if j != 'P' else C.Y['N'], u, v))
    return out+[(73.55, C.Y[j], .50, .42) for j in 'WVUTSR']


def in_hall(level, x, y):
    add, cut = R.hall(level)
    hit = lambda L: any(a < x < b and c < y < d for a, b, c, d in L)
    return hit(add) and not hit(cut)


def door(P, axis, c0, c1, a, b, z, leaves, mat=DOOR, h=2.10):
    """关着的平开门，两面一样。c0、c1 是墙的两面。"""
    put = (lambda m, u, v, p, q, lo, hi: P.box(m, u, v, p, q, lo, hi)) if axis == 'x' else (lambda m, u, v, p, q, lo, hi: P.box(m, p, q, u, v, lo, hi))
    f, e = .06, .015
    put(mat, a, a+f, c0-e, c1+e, z, z+h+f)
    put(mat, b-f, b, c0-e, c1+e, z, z+h+f)
    put(mat, a+f, b-f, c0-e, c1+e, z+h, z+h+f)
    c, w = (c0+c1)/2, (b-a-2*f)/leaves
    for i in range(leaves):
        u, v = a+f+w*i+.003, a+f+w*(i+1)-.003
        put(mat, u, v, c-.022, c+.022, z+.008, z+h-.004)
        q = v-.07 if (i == 0) else u+.07
        for s in (-1, 1):
            lo, hi = sorted((c+s*.0225, c+s*.060))
            put(STEEL, q-.012, q+.012, lo, hi, z+1.00, z+1.024)
            lo, hi = sorted((c+s*.0605, c+s*.075))
            t = -1 if i == 0 else 1
            put(STEEL, min(q, q+t*.12), max(q, q+t*.12), lo, hi, z+1.00, z+1.024)


def bars(P, mat, a, b, r, sides=4):
    P.tube(mat, [a, b], r, sides)


# ---------------------------------------------------------------- 楼板
def slabs(log):
    drop('SG_结构_食堂_楼板', 'SG_外立面_北面_门廊地面与外楼梯')
    P = Build()
    a, b, n, s = C.XW+W, C.XE-W, C.YN-W, C.YS2+W
    x7 = C.X['7']
    P.box(CONCRETE, a, b, s, n, -.15, F1-.02)
    P.box(CONCRETE, x7+W, b, C.YS+W, s, -.15, F1-.02)
    base = [(a, b, s, -67.62), (a, 46.7, -67.62, n), (x7+W, b, C.YS+W, s)]
    for q in rects(base, [(64.02, b, -67.62, -60), *R.WELLS['2F']]):
        P.box(CONCRETE, *q, F2-.55, F2-.02)
    P.box(CONCRETE, 64.32, b, -67.62, -64.3, F2-.55, F2-.02)
    up = [(C.XU+W, b, C.YS+W, C.YB-.05), (19.9, b, C.YB-.05, C.Y3-.21)]
    for q in rects(up, [(64.1, b, -64.0, -60), (19.0, 19.9, C.YR, C.YB), *R.WELLS['3F']]):
        P.box(CONCRETE, *q, F3-.55, F3-.02)
    P.box(CONCRETE, 64.32, 68.25, -63.98, -62.54, F3-.55, F3-.02)      # 东北楼梯三层的门内
    P.box(CONCRETE, C.XU+W, C.XM, C.YS+W, C.YR-W, C.F4-.60, C.F4-.02)
    P.box(CONCRETE, 19.9, C.XM, C.YR-W, C.YN-.31, C.F4-.60, C.F4-.02)
    make(P, 'SG_结构_食堂_楼板', 'SG_结构', (47, -94, 6), '二层 4.500 有图；一层 ±0.000 = 25.75；楼梯洞口按二层平面', '三层 9.00、四层 13.20（相对 ±0.000）由外窗高度推定；一层照二层', PLAN, '开了楼梯洞口，面层改由室内做')

    P = Build()
    zt = F2-.015
    P.box(CONCRETE, 47.0, 68.25, -67.6, -60.92, 4.08, F2-.045)
    P.box(CONCRETE, 68.25, 74.1, -61.18, -60.92, 4.08, F2-.045)
    n = P.tiles(GRANITE, [(47.0, -67.6), (64.0, -67.6), (64.0, -60.95), (47.0, -60.95)], (47.0, -60.95), (1, 0), 1.2, .6, F2-.045, zt, .004)
    n += P.tiles(GRANITE, [(64.0, -63.98), (68.24, -63.98), (68.24, -60.95), (64.0, -60.95)], (47.0, -60.95), (1, 0), 1.2, .6, F2-.045, zt, .004)
    P.box(GRANITE, 68.25, 73.88, -61.17, -60.93, F2-.045, zt)
    for i in range(4):                                        # 四级，0.1625
        P.box(STONE, 47.05, 63.95, -60.95, -59.47-.33*i, 3.98 if i == 0 else 4.0+.1625*i, 4.0+.1625*(i+1)-(.015 if i == 3 else 0))
    make(P, 'SG_外立面_北面_门廊地面', 'SG_外立面', (58, -63, 4), '门廊 4.485、台阶位置按二层平面', '铺地尺寸沿用食堂前走道', PLAN, '外楼梯改由 SG_楼梯_东北 做，门廊往东接到楼梯')
    log['门廊铺地'] = n


# ---------------------------------------------------------------- 隔墙和门
def partitions(log):
    doors = 0
    for lv in ('1F', '2F'):
        P, T, D = Build(), Build(), Build()
        z, top = R.FLOOR[lv], R.SOFFIT[lv]
        for axis, (c0, c1), s0, s1, ds, side in R.walls(lv):
            F = Face(P, axis, c1, 1)
            holes = [(a, b, z-.02, z+2.16) for a, b, _ in ds]
            layer(F, PLASTER, s0, s1, z-.02, top, holes, -(c1-c0), 0)
            for a, b, k in ds:
                door(D, axis, c0, c1, a, b, z, k)
                doors += 1
            if side:
                E = Face(T, axis, c1 if side == 'hi' else c0, 1 if side == 'hi' else -1)
                u, v = s0, s1
                if axis == 'y':                               # 盖住与它相交的墙端
                    u, v = {-64.90: (-65.112, s1), -115.60: (-115.812, -110.988), -125.90: (s0, -118.188), -118.40: (-118.188, -116.388), -68.20: (-68.412, s1)}.get(s0, (s0, s1))
                layer(E, WALLTILE, u, v, z, z+R.TILE_H, holes, 0, .012)
        outer(T, lv)
        for x, y, u, v in columns(lv):
            if any(in_hall(lv, x+p, y+q) for p, q in ((u+.05, 0), (-u-.05, 0), (0, v+.05), (0, -v-.05))):
                T.box(WALLTILE, x-u-.014, x+u+.014, y-v-.014, y+v+.014, z-.005, z+R.TILE_H+.002)
        make(P, f'SG_{lv}_隔墙', 'SG_室内', (47, -100, z+1), '位置按二层平面，误差约 0.1 m', '一层照二层（用户说明）；门垛的凹凸简化成直墙；厨房、卫生间里面没有做' if lv == '1F' else '门垛的凹凸简化成直墙；厨房、卫生间里面没有做', f'{PLAN}；{USER}')
        make(T, f'SG_{lv}_餐厅_墙柱灰砖', 'SG_室内', (40, -95, z+1), '柱子和墙下半截贴灰砖、上面刷白，照片清楚', '墙裙高 1.80 m、砖的尺寸由照片估计', HALLS)
        make(D, f'SG_{lv}_室内门', 'SG_室内', (47, -100, z+1), '门的位置和扇数按二层平面' + ('；新风机房朝餐厅的门按 2026-10-30 照片' if lv == '1F' else ''), '门高 2.10 m、样式为推定；都是关着的', f'{PLAN}；{G}rs01')
    log['室内门'] = doors


def outer(T, lv):
    """外墙内皮朝餐厅的几段墙裙。"""
    z = R.FLOOR[lv]
    F = Face(T, 'y', R.X0, -1)
    if lv == '1F':
        holes = [(a, b, z+.30, z+4) for a, b in R.WEST1_WIN]+[(*q, z-.1, z+4) for q in (R.DOOR_N1, R.DOOR_S1)]
    else:
        holes = [(a, b, z-.1, z+4) for a, b in C.WEST2]+[(C.DOOR2[0]-.002, C.DOOR2[1]+.002, z-.1, z+4)]
    F.out = 1
    for a, b in ((-118.188, -115.812), (-110.988, -65.112)):
        layer(F, WALLTILE, a, b, z, z+R.TILE_H, holes, 0, .012)
    F = Face(T, 'x', R.YN, -1)
    layer(F, WALLTILE, 29.694, 46.69, z, z+R.TILE_H, [(u, v, z+(.75 if lv == '1F' else .60), z+4) for u, v in C.VOIDS_N], 0, .012)
    F = Face(T, 'y', R.X1, -1)
    layer(F, WALLTILE, -82.188, -68.412, z, z+R.TILE_H, [], 0, .012)
    if lv == '1F':
        layer(Face(T, 'x', -61.22, -1), WALLTILE, 46.72, 64.0, z, z+R.TILE_H, [], 0, .012)


# ---------------------------------------------------------------- 地面和吊顶
def floors(log):
    count = 0
    for lv in ('1F', '2F'):
        z, c = R.FLOOR[lv], R.CEIL[lv]
        add, cut = R.hall(lv)
        P = Build()
        for q in rects(add, cut+wells(lv)):
            P.box(WOODTILE, *q, z-.0195, z)
        if lv == '2F':
            P.box(GRANITE, 20.8, 21.80, C.DOOR2[0]+.30, C.DOOR2[1]-.30, z-.0195, z-.002)
        make(P, f'SG_{lv}_餐厅_地面', 'SG_室内', (38, -95, z), '深浅相间的木纹地砖，照片清楚', '条宽 0.13 m、缝和颜色为估计；铺贴方向推定', HALLS)
        P = Build()
        well = R.WELLS[lv] if lv == '2F' else []
        rest = [R.SERVE, *R.BACK]+([(20.8, 29.48, -64.90, R.YN), (20.8, 29.48, R.YS, -121.75), (64.78, 74.1, -127.90, -123.70)] if lv == '1F' else [(27.00, 29.48, -64.90, R.YN), (26.75, 29.48, R.YS, -121.75), (64.78, 67.70, -127.90, -123.70)])
        for q in rests(rest, well):
            P.box(KITCHEN, *q, z-.0195, z-.001)
        for q in R.TEACHER:
            P.box(WOODTILE, *q, z-.0195, z)
        make(P, f'SG_{lv}_其余房间_地面', 'SG_室内', (55, -100, z), '范围按二层平面', '没有照片，灰地砖为推定；教师餐厅照餐厅', PLAN)

        # 格栅：东西向，间距 0.24 m，上面是黑色空腔
        P, B = Build(), Build()
        n = 0
        j0, j1 = int(R.YS/.24), int(-60.9/.24)
        for j in range(j0, j1):
            y = j*.24
            for u, v in spans(lv, y-.05, y+.05, .02):
                if v-u > .3:
                    P.box(SLAT, u+.004, v-.004, y-.05, y+.05, c, c+.10)
                    n += 1
        for q in rects(add, cut+wells(lv)):
            B.box(VOID, *q, c+.36, c+.38)
        if lv == '2F':                                        # 外墙顶到三层楼板之间的封板
            B.box(DARK, 20.801, 46.70, -60.82, -60.802, 7.88, F3-.56)
            B.box(DARK, 20.802, 20.82, YSI, -60.822, 7.925, F3-.56)
            B.box(PLASTER, 20.822, 64.57, -126.08, -125.9005, 7.90, F3-.56)
            B.box(DARK, 46.702, 64.02, -67.848, -67.83, 7.88, F3-.56)
            B.box(DARK, 46.702, 46.72, -67.83, -60.802, 7.88, F3-.56)
        B.box(WHITEP, R.SERVE[0]+.02, *R.SERVE[1:], c, c+.02)
        for q in [*R.BACK, *R.TEACHER]:
            B.box(WHITEP, *q, c, c+.02)
        make(P, f'SG_{lv}_餐厅_格栅吊顶', 'SG_室内', (38, -95, c), '浅灰条形格栅、东西向，上面涂黑，照片清楚', f'格栅宽 0.10 m、中距 0.24 m 由照片估计；净高 {c-R.FLOOR[lv]:.2f} m 由窗顶推得', HALLS)
        make(B, f'SG_{lv}_吊顶_空腔与平顶', 'SG_室内', (45, -95, c), '餐厅格栅上面涂黑', '供应间、教师餐厅和后厨做成白色平顶，没有照片', HALLS)
        count += n
        lights(lv, c, log)
    log['格栅'] = count


def rests(add, cut):
    return rects(add, cut) if cut else rects(add)


def lights(lv, c, log):
    """条形灯放在两根格栅之间；每个柱跨一个四向风口；电视吊在柱边。"""
    P, A = Build(), Build()
    vents = []
    for x in (25.2, 33.45, 42.0, 51.0, 60.0, 69.15):
        for y in [(p+q)/2 for p, q in zip([C.Y[k] for k in 'YXWVUTSRQ'], [C.Y[k] for k in 'XWVUTSRQP'])]:
            y = round((y-.12)/.24)*.24+.12
            if all(in_hall(lv, x+p, y+q) for p in (-.7, 0, .7) for q in (-.7, 0, .7)) and not (lv == '2F' and x < 22.6):
                vents.append((x, y))
    for x, y in vents:
        A.box(WHITEP, x-.475, x+.475, y-.475, y+.475, c-.035, c-.002)
        A.box(SCREEN, x-.25, x+.25, y-.25, y+.25, c-.037, c-.0352)
        for p, q, r, s in ((-.40, .40, .33, .37), (-.40, .40, -.37, -.33), (.33, .37, -.30, .30), (-.37, -.33, -.30, .30)):
            A.box(SCREEN, x+p, x+q, y+r, y+s, c-.037, c-.0352)
    n = 0
    for k, x in enumerate([22.9+3.0*i for i in range(18)]):
        for j in range(int(R.YS/2.4)-1, int(-60.0/2.4)+1):
            y = round((j*2.4-.12+(1.2 if k % 2 else 0))/.24)*.24+.12
            if not all(in_hall(lv, x+p, y+q) for p in (-.65, 0, .65) for q in (-.1, .1)) or lv == '2F' and x-.65 < 21.9 and C.DOOR2[0] < y < C.DOOR2[1]:
                continue
            if any(abs(x-u) < 1.15 and abs(y-v) < .60 for u, v in vents) or any(abs(x-u) < .7+p and abs(y-v) < .1+q for u, v, p, q in columns(lv)):
                continue
            P.box(WHITEP, x-.61, x+.61, y-.065, y+.065, c-.004, c+.06)
            P.box(LAMP, x-.60, x+.60, y-.055, y+.055, c-.0095, c-.0045)
            n += 1
    for y in cuts(R.SERVE[2]+1, R.SERVE[3]-1, 2.4):           # 供应间和教师餐厅的灯
        P.box(LAMP, 48.9, 50.1, y-.15, y+.15, c-.012, c-.001)
    for a, b, p, q in R.TEACHER:
        for x in cuts(a+1.5, b-1.5, 3.0):
            for y in (p+2.0, q-2.0):
                P.box(LAMP, x-.6, x+.6, y-.15, y+.15, c-.012, c-.001)
    make(P, f'SG_{lv}_条形灯', 'SG_室内', (38, -95, c), '条形灯与格栅同向，照片清楚', '灯长 1.2 m、间距 3.0 × 2.4 m 错开排列为推定；供应间和教师餐厅的灯为推定', HALLS)
    make(A, f'SG_{lv}_餐厅_四向风口', 'SG_室内', (38, -95, c), '白色四向风口，照片里看得到几个', '每个柱跨放一个，数量和位置为推定', HALLS)
    T = Build()
    k = 0
    z = R.FLOOR[lv]
    for x, y, s in ((C.X['3'], C.Y['W'], 1), (C.X['2'], C.Y['V'], -1), (C.X['3'], C.Y['U'], 1), (C.X['2'], C.Y['T'], -1), (C.X['3'], C.Y['S'], 1), (C.X['6'], C.Y['W'], 1), (C.X['4'], C.Y['X'], -1)):
        w = .42 if x == C.X['3'] else .30
        q = y+s*(w+.12)
        lo, hi = sorted((q, q+s*.05))
        T.box(SCREEN, x-.62, x+.62, lo, hi, z+2.22, z+2.92)
        T.box(LEG, x-.02, x+.02, lo+.015, hi-.015, z+2.92, c+.35)
        k += 1
    make(T, f'SG_{lv}_餐厅_电视', 'SG_室内', (38, -90, z+2.5), '柱边吊着电视，照片里看得到四台', '台数和位置为推定，画面不做', HALLS)
    log[f'{lv} 灯'], log[f'{lv} 风口'] = n, len(vents)


# ---------------------------------------------------------------- 打饭窗口
def serving(log):
    total = 0
    for lv in ('1F', '2F'):
        z, c = R.FLOOR[lv], R.CEIL[lv]
        P, Q, E = Build(), Build(), Build()
        nums, k = [], 0
        x = R.SERVE_X
        for b, a, n in ((q[1], q[0], q[2]) for q in R.SERVE_BAYS):    # 从北往南排号
            P.box(COUNTER, x-.40, x+.26, a, b, z, z+.86)
            P.box(COUNTER, x-.55, x+.28, a, b, z+.8602, z+.92)
            m = [b-(b-a)*i/n for i in range(n+1)]
            for q in m[1:-1]:
                P.box(K.SEAM, x-.4015, x-.40, q-.003, q+.003, z+.02, z+.85)
            e = .10
            for i, q in enumerate(m):                         # 竖梃
                u, v = (q-e, q) if i == 0 else (q, q+e) if i == n else (q-e/2, q+e/2)
                P.box(FRAME, x, x+.10, u, v, z+.9202, z+2.10)
            for i in range(n):
                hi, lo = m[i]-(e if i == 0 else e/2), m[i+1]+(e if i == n-1 else e/2)
                for h, w in ((.9202, .05), (1.50, .05), (2.05, .05)):
                    P.box(FRAME, x+.005, x+.095, lo, hi, z+h, z+h+w)
                P.box(K.GLASS, x+.044, x+.056, lo-.004, hi+.004, z+1.546, z+2.054)
                P.box(K.GLASS, x+.070, x+.080, lo-.004, (lo+hi)/2, z+.966, z+1.504)       # 下面的推拉扇，开一半
                k += 1
                cy = lo+.24
                ring = lambda r: [(cy+r*cos(2*pi*t/20), z+1.86+r*sin(2*pi*t/20)) for t in range(20)]
                disc(E, K.SIGN, x+.036, x+.0435, ring(.085))
                nums.append((str(k), x+.0350, cy, z+1.86))
                y = hi-.20                                    # 点餐机
                E.box(WHITEP, x-.075, x-.030, y-.19, y+.19, z+1.60, z+1.93)
                E.box(SCREEN, x-.078, x-.0752, y-.175, y+.175, z+1.68, z+1.915)
                E.box(LEG, x-.030, x-.0002, y-.05, y+.05, z+1.70, z+1.80)
            Q.box(FRAME, x-.02, x+.10, a, b, z+2.1002, z+2.68)
            for i, (u, v) in enumerate(zip(m, m[1:])):        # 菜单屏：图和红底块相间
                Q.box(SCREEN if i % 2 else SCREEN_R, x-.028, x-.0205, v+.05, u-.05, z+2.16, z+2.62)
            Q.box(FRAME, x+.04, x+.10, a, b, z+2.6802, z+2.98)
            for y in cuts(a+.02, b-.02, .13):
                Q.box(FRAME, x-.01, x+.0395, y-.015, y+.015, z+2.682, z+2.978)
            Q.box(K.BEIGE, x-.10, x+.10, a, b, z+2.9802, c+.02)
            Q.box(PLASTER, x+.1002, x+.26, a, b, z+2.10, c+.02)
            for y in ((a*2+b)/3, (a+b*2)/3):                  # 窗口前吊的电视
                E.box(SCREEN, x-.36, x-.31, y-.55, y+.55, z+2.40, z+3.02)
                E.box(LEG, x-.345, x-.325, y-.02, y+.02, z+3.02, c+.35)
        make(P, f'SG_{lv}_打饭窗口_台面与窗框', 'SG_室内', (46, -100, z+1), '石材台面、深棕窗框、上面玻璃下面开口，照片清楚；位置按二层平面', '窗宽约 1.1 m、每个柱跨六个为推定；两层做成一样', f'{SERVES}；{PLAN}')
        make(Q, f'SG_{lv}_打饭窗口_菜单屏与格片', 'SG_室内', (46, -100, z+2.6), '菜单屏在窗口上方，屏上面是一排竖格片，照片清楚', '屏的分段为推定，菜单内容不做', SERVES)
        make(E, f'SG_{lv}_打饭窗口_点餐机号牌与电视', 'SG_室内', (46, -100, z+1.8), '每个窗口一块红底号牌、一台点餐机，前面吊电视，照片清楚', '电视台数为推定，画面不做', SERVES)
        numbers(f'SG_{lv}_打饭窗口_号码', nums)
        P = Build()                                           # 窗内的工作台
        for a, b in R.BENCHES:
            P.box(STEEL, 46.92, 47.60, a, b, z+.76, z+.80)
            P.box(STEEL, 46.95, 47.57, a+.03, b-.03, z+.20, z+.225)
            for u in (46.95, 47.53):
                for v in (a+.03, b-.07):
                    P.box(STEEL, u, u+.04, v, v+.04, z, z+.76)
                    if v == a+.03:
                        continue
            for t in cuts(a+.05, b-.05, .43)[:-1]:            # 台上的保温盆口
                P.box(SCREEN, 47.02, 47.50, t+.02, t+.39, z+.8002, z+.803)
        make(P, f'SG_{lv}_供应间_工作台', 'SG_室内', (47.3, -100, z+.5), '九组的位置按二层平面', '样式为推定；食物和餐具不做', f'{PLAN}；{SERVES}')
        total += k
    log['窗口'] = total


def disc(P, mat, x0, x1, ring):
    P.solid(mat, [(x0, u, v) for u, v in ring], [(x1, u, v) for u, v in ring])


def numbers(name, items):
    """朝西的号码：平面的字转成网格，贴在号牌前面。"""
    font = next(f for f in ('C:/Windows/Fonts/arialbd.ttf', 'C:/Windows/Fonts/msyhbd.ttc') if Path(f).exists())
    font = bpy.data.fonts.load(font, check_existing=True)
    B = Build()
    B.names.append(WHITEP)
    for text, x, y, z in items:
        t = bpy.data.curves.new('号码', 'FONT')
        t.body, t.font, t.size, t.align_x, t.align_y, t.resolution_u = text, font, .115, 'CENTER', 'CENTER', 2
        q = bpy.data.objects.new('号码', t)
        bpy.context.scene.collection.objects.link(q)
        bpy.context.view_layer.update()
        me = bpy.data.meshes.new_from_object(q.evaluated_get(bpy.context.evaluated_depsgraph_get()))
        bpy.data.objects.remove(q)
        bpy.data.curves.remove(t)
        vs = [B.bm.verts.new((x, y-v.co.x, z+v.co.y)) for v in me.vertices]
        for f in me.polygons:
            try:
                B.bm.faces.new([vs[i] for i in f.vertices])
            except ValueError:
                pass
        bpy.data.meshes.remove(me)
    B.bm.normal_update()
    for f in B.bm.faces:
        if f.normal.x > 0:
            f.normal_flip()
    m = bpy.data.meshes.new('ME_'+name[3:])
    B.bm.to_mesh(m)
    B.bm.free()
    m.materials.append(bpy.data.materials[WHITEP])
    o = bpy.data.objects.new(name, m)
    o.matrix_world = TURN.to_4x4()@Matrix.Translation(Vector((-70, 50, 0)))
    K.COLL['SG_室内'].objects.link(o)
    o['依据'], o['可信度'], o['未核实'], o['版本'], o[REVIEW] = SERVES, '红底白字按照片', '编号从北往南排为推定；单面平片', TAG, '新建'
    bpy.data.fonts.remove(font)


# ---------------------------------------------------------------- 桌椅
def strip(P, mat, outer_, inner, at, t):
    """两条曲线之间的弯板，封闭实体。at(u, v, d)：板面坐标换成空间坐标，d 为厚度方向。"""
    if mat not in P.names:
        P.names.append(mat)
    slot = P.names.index(mat)
    rows = [[P.bm.verts.new(at(*q, d)) for q in line] for line, d in ((outer_, 0), (inner, 0), (inner, t), (outer_, t))]
    n = len(outer_)
    fs = []
    for i in range(n-1):
        for a, b in zip(rows, rows[1:]+rows[:1]):
            fs.append(P.bm.faces.new((a[i], a[i+1], b[i+1], b[i])))
    fs += [P.bm.faces.new([r[0] for r in rows]), P.bm.faces.new([r[-1] for r in rows])]
    for f in fs:
        f.material_index = slot


def dining_set(name, seat, chair):
    """一组四座：桌长 1.20 m，两边各两把椅子连在一根横梁上。原点在桌子中心的地面。"""
    P = Build()
    a, b = .60, .30
    P.box(PLY, -a, a, -b, b, .728, .746)
    P.box(TOP, -a+.001, a-.001, -b+.001, b-.001, .7461, .752)
    for s in (-1, 1):
        P.box(LEG, -.56, .56, min(s*.47, s*.52), max(s*.47, s*.52), .375, .415)                    # 椅子的横梁
        for x in (-.26, .26):
            bars(P, LEG, (x, s*.50, .40), (x, s*.79, .028), .024)                                  # 斜腿
            P.box(LEG, x-.03, x+.03, min(s*.74, s*.86), max(s*.74, s*.86), 0, .022)
            bars(P, LEG, (x, s*.50, .405), (x, s*.76, .440), .020)                                 # 座板托
            y0, y1 = sorted((s*.44, s*.84))
            c = .05
            ring = [(x-.20+c, y0), (x+.20-c, y0), (x+.20, y0+c), (x+.20, y1-c), (x+.20-c, y1), (x-.20+c, y1), (x-.20, y1-c), (x-.20, y0+c)]
            P.prism(PLY, ring, .4545, .470)
            n = 12
            out = [(-.205, .02), (-.205, .20)]+[(-.205*cos(pi*i/n), .30+.115*sin(pi*i/n)**.6) for i in range(n+1)]+[(.205, .20), (.205, .02)]
            ins = [(-.155, .02), (-.150, .10)]+[(-.135*cos(pi*i/n), .14+.105*sin(pi*i/n)**.7) for i in range(n+1)]+[(.150, .10), (.155, .02)]
            at = lambda u, v, d, x=x, s=s: (x+u, s*(.835+.13*v-.05*(u/.2)**2*min(1, v/.2)+d), .44+v)
            strip(P, chair, out, ins, at, .012)
    for x in (-.30, .30):                                     # 桌子的交叉支撑
        for s in (-1, 1):
            q = x+s*.03
            bars(P, LEG, (q, s*.50, .395), (q, -s*.16, .722), .022)
    from stream_v6_8_9 import project
    from stream_v6_8_1 import unfold
    import bmesh
    bm = P.bm
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.normal_update()
    assert all(e.is_manifold for e in bm.edges)
    m = bpy.data.meshes.new(name)
    bm.to_mesh(m)
    bm.free()
    for q in P.names:
        m.materials.append(bpy.data.materials[q])
    project(m)
    m.calc_loop_triangles()
    unfold(m)
    return m


def furniture(log):
    me = {True: dining_set('ME_餐桌椅_红', PLY, CHAIR_R), False: dining_set('ME_餐桌椅_灰', PLY, CHAIR_G)}
    for m in me.values():
        m.calc_loop_triangles()
    log['每组桌椅三角面'] = len(me[True].loop_triangles)
    for lv in ('1F', '2F'):
        c = bpy.data.collections.new(f'SG_{lv}_桌椅')
        K.COLL['SG_室内'].children.link(c)
        T = R.tables(lv)
        assert len(T) == 237, len(T)
        for i, (x, y, red) in enumerate(T, 1):
            o = bpy.data.objects.new(f'SG_{lv}_餐厅_桌椅_{i:03}', me[red])
            o.matrix_world = TURN.to_4x4()@Matrix.Translation(Vector((-70, 50, 0))+Vector((x, y, R.FLOOR[lv]+.0005)))
            c.objects.link(o)
            o['依据'], o['可信度'] = f'{PLAN}；{HALLS}', '位置按二层平面，每组四座，共 237 组 948 座，与图上的人数相符；样式按照片'
            o['未核实'] = '一层照二层；灰椅排在哪几排为推定；尺寸由照片估计' if lv == '1F' else '二层只有一张照片，拍到的都是灰椅，按全灰做'
            o['版本'], o[REVIEW] = TAG, '新建'
        log[f'{lv} 桌椅'] = len(T)


# ---------------------------------------------------------------- 楼梯
def flights(P, q, z0, z1, outside=False):
    """一层的双跑：每跑 14 步加平台。踏步、梯板、栏杆、扶手。"""
    x, d, t, n = q['x'], q['d'], q['tread'], 15
    r = (z1-z0)/(2*n)
    turn = x+d*t*(n-1)
    line = lambda up, zz: chain(sorted([(x, zz+r) if up else (x, zz+r*(n-1)), (turn, zz+r*(n-1)) if up else (turn, zz)]))
    mid = z0+r*n
    for k, (y0, y1) in enumerate((q['first'], q['second'])):
        for i in range(n-1):
            p = x+d*t*i if k == 0 else turn-d*t*i
            u, v = sorted((p, p+(d if k == 0 else -d)*t))
            top = (z0 if k == 0 else mid)+r*(i+1)
            P.box(STONE, u+.0005, v-.0005, y0, y1, top-.05, top)
            P.box(CONCRETE, u+.0005, v-.0005, y0+.002, y1-.002, top-.19, top-.0502)
        # 梯板：下沿与踏步前沿的连线平行
        f = chain(sorted([(x, z0), (turn, mid-r)])) if k == 0 else chain(sorted([(turn, mid), (x, z1-r)]))
        low = z0+.001 if k == 0 else -9
        sweep(P, PLASTER, 'x', y0+.001, y1-.001, min(x, turn)+.003, max(x, turn)-.003, shifted(f, -.22, low), shifted(f, -.02, low+.002))
        # 栏杆在梯井一侧；室外楼梯外侧也有
        g = chain(sorted([(x, z0+r), (turn, mid)])) if k == 0 else chain(sorted([(turn, mid+r), (x, z1)]))
        inner = y1-.05 if (q['first'][1] < q['second'][0]) == (k == 0) else y0+.05
        lines = [inner]
        if outside and k == 1:
            lines.append(y1-.05)
        for yy in lines:
            a, b = (x+d*.10, turn-d*.06) if k == 0 else (turn-d*.06, x+d*.10)
            guard(P, [(a, yy), (b, yy)], along(g, 0), dz=-.06, top=1.0)
        wall = y0+.06 if inner > (y0+y1)/2 else y1-.06
        if not (outside and k == 1):
            P.tube(STEEL, [(x+d*.10, wall, g(x+d*.10)+.88), (turn-d*.06, wall, g(turn-d*.06)+.88)], .02, 8)
    ys = sorted((*q['first'], *q['second']))
    u, v = sorted((turn, q['end']))
    P.box(CONCRETE, u, v, ys[0], ys[-1], mid-.20, mid-.0502)
    P.box(STONE, u, v, ys[0], ys[-1], mid-.05, mid)
    gap = sorted((q['first'], q['second']))
    c0, c1 = gap[0][1], gap[1][0]
    guard(P, [(turn+d*.05, c0-.05), (turn+d*.05, c1+.05)], along(flat(mid), 1), dz=0, top=1.0)
    if outside:
        guard(P, [(turn+d*.05, ys[-1]-.05), (q['end']-d*.05, ys[-1]-.05)], along(flat(mid), 0), dz=0, top=1.10)
    return r


def stairs(log):
    for key, name, where, outside in (('H1', '西北', (24, -63, 5), False), ('H2', '西南', (24, -124, 5), False), ('H3', '东北', (71, -62.5, 5), True), ('H4', '后勤', (71, -126, 2.5), False)):
        q = getattr(R, key)
        P = Build()
        z = q['tops']
        rs = [flights(P, q, a, b, outside) for a, b in zip(z, z[1:])]
        x, d = q['x'], q['d']
        top = z[-1]
        if key in ('H1', 'H2'):                               # 顶层朝下的一跑上方要护栏
            y0, y1 = q['first']
            guard(P, [(x-d*.05, y0+.05), (x-d*.05, y1+.02)], along(flat(top), 1), dz=0, top=1.10)
        if key == 'H4':
            y0, y1 = q['first']
            guard(P, [(x-d*.05, y0+.05), (x-d*.05, y1-.05)], along(flat(top), 1), dz=0, top=1.10)
        if key == 'H3':
            P.box(GRANITE, 68.051, 68.249, -62.48, -61.20, 8.60, C.DECK+.005)
            P.box(CONCRETE, 64.32, 74.08, -63.98, -60.93, -.14, F1)
            guard(P, [(64.95, -61.05), (73.10, -61.05)], along(flat(F2-.015), 0), dz=0, top=1.10)
            guard(P, [(68.20, -63.90), (68.20, -62.60)], along(flat(F3), 1), dz=0, top=1.10)
        sure = {'H1': '位置、起步方向和踏步范围按二层平面；从一层到三层是用户说明', 'H2': '位置、起步方向和踏步范围按二层平面；从一层到三层是用户说明',
                'H3': '位置按二层平面；从一层到三层是用户说明；三层接 34.60 走道', 'H4': '位置和起步方向按二层平面'}[key]
        make(P, f'SG_楼梯_{name}', 'SG_室内', where, sure, '踏步、栏杆的样式没有照片，为推定'+('；到不到三层用户也不确定，只做到二层' if key == 'H4' else '；三层标高为推定'), f'{PLAN}；{USER}')
        log[f'楼梯 {name}'] = [round(r, 4) for r in rs]
    # 楼梯间的吸顶灯；一层西南楼梯间南面补墙（外面是走道下的敞开处）
    P = Build()
    P.box(PLASTER, 20.5, 29.55, -126.10, -125.90, -.15, C.DS-.601)
    ring = lambda x, y, r: [(x+r*cos(2*pi*i/24), y+r*sin(2*pi*i/24)) for i in range(24)]
    spots = [(28.2, y, z) for y in (-63.0, -123.7) for z in (F2-.55, F3-.55, C.F4-.60)]+[(66.3, -125.8, z) for z in (F2-.55, F3-.55)]+[(66.4, -63.2, z) for z in (4.08, F3-.55)]
    for x, y, z in spots:
        P.prism(WHITEP, ring(x, y, .20), z-.03, z-.0005)
        P.prism(LAMP, ring(x, y, .17), z-.06, z-.0305)
    make(P, 'SG_楼梯_灯和补墙', 'SG_室内', (28, -94, 4), '一层西南楼梯间南面按二层平面有墙', '灯的样式和位置为推定', PLAN)
    # 三层的两个楼梯间：墙和关着的门
    P, D = Build(), Build()
    z, top = F3, C.F4-.60
    for axis, (c0, c1), s0, s1, ds in (('x', (-65.10, -64.90), 20.0, 29.68, []), ('y', (29.48, 29.68), -64.90, -60.93, [(-64.00, -62.25, 2)]), ('y', (20.60, 20.80), -64.90, -60.93, []),
                                       ('x', (-121.75, -121.55), 20.6, 29.68, []), ('x', (-126.10, -125.90), 20.6, 29.68, []), ('y', (29.48, 29.68), -125.90, -121.75, [(-124.55, -122.80, 2)]), ('y', (20.60, 20.80), -125.90, -121.75, [])):
        layer(Face(P, axis, c1, 1), PLASTER, s0, s1, z-.02, top, [(a, b, z-.02, z+2.16) for a, b, _ in ds], -(c1-c0), 0)
        for a, b, k in ds:
            door(D, axis, c0, c1, a, b, z, k)
    P.box(KITCHEN, 27.00, 29.48, -64.90, -61.10, z-.0195, z)
    P.box(KITCHEN, 26.75, 29.48, -125.90, -121.75, z-.0195, z)
    P.box(KITCHEN, 64.32, 68.25, -63.98, -62.56, z-.0195, z)
    make(P, 'SG_3F_楼梯间墙', 'SG_室内', (25, -94, 10), '楼梯到三层是用户说明，平面位置照二层', '三层没有平面，墙和门为推定，门外没有做', USER)
    make(D, 'SG_3F_楼梯间门', 'SG_室内', (29.6, -94, 10), '位置照二层', '三层没有平面，为推定；关着', USER)


# ---------------------------------------------------------------- 一层西门
def west_door(log):
    drop('SG_外立面_西面_一层窗墙', 'SG_走道_坐凳与柱廊地面')
    y0, y1 = C.YS2, C.YN
    P = Build()
    F = Face(P, 'y', C.XW, -1)
    win = [(a, b, .45, 3.45) for a, b in R.WEST1_WIN]
    gates = [(*q, -.02, 3.45) for q in (R.DOOR_S1, R.DOOR_N1)]
    brick(F, y0+W, y1-W, -.3, 3.9, win+gates)
    for a, b, c, d in win:
        glaze(F, a, b, c, d, round((b-a)/1.4), [2.62], set_=.14)
    a, b, c, d = gates[0]
    glaze(F, a, b, .165, d, hs=[2.62], set_=.14, vs=list(R.DOOR_S1_BARS), doors=(1, 2), head=2.62)
    F.box(STONE, a, b, -W, 0, -.05, .15)
    a, b, c, d = gates[1]
    glaze(F, a, b, .165, d, 6, [2.62], set_=.14, doors=(1, 2, 3, 4), head=2.62)
    F.box(STONE, a, b, -W, 0, -.05, .15)
    make(P, 'SG_外立面_西面_一层窗墙', 'SG_外立面', (C.XW, -94, 2), '南门由 2026-05 照片里三根廊柱定位，与二层平面的西门和 R 轴方柱相合；北段砖墙由西北角照片量得；北边第二跨落地玻璃、没有坐凳见 2022 年照片，是门为用户说明', '一层没有平面，窗按柱距排，误差约 0.5 m；北门开几扇照二层西门，为推定', f'{K.COURT}；{K.NIGHT}；{K.NW}；{USER}', '北边第二跨由窗改成门；南门按照片重新定位，往北移约 2 m')
    P = Build()
    x0, x1, h = C.PIER
    WOOD = K.WOOD
    runs = C.BENCH[1:]+[(-140.9, -134.3), (-148.9, -142.6), (-156.7, -150.6), (-164.5, -161.5), (-172.3, -166.2), (-180.6, -174.0)]
    for u, v in runs:
        P.box(PLASTER, x0+.05, x1-.08, u+.24, v-.24, -.04, .36)
        P.box(WOOD, x0+.02, x1-.05, u+.24, v-.24, .36, .43)
    P.box(STONE, x0+.03, C.XW+.02, C.YS2-.1, -73.2, -.05, .025)
    P.box(STONE, x0+.03, 18.95, -141.1, C.YS2-.1, -.05, .025)
    make(P, 'SG_走道_坐凳与柱廊地面', 'SG_走道', (16, -110, .2), '柱间的石座木面坐凳按照片，两处进门的一跨断开', '北段坐凳的长度按柱距推定', f'{K.COURT}；{K.NIGHT}；{K.NW}；{USER}', '北门前的坐凳去掉')


# ---------------------------------------------------------------- 走道南端的红色楼梯
def red_stair(log):
    drop('SG_走道_南端楼梯')
    q = R.RED
    x0, x1 = q['x']
    y0, r, t, n = q['y0'], q['rise'], q['tread'], q['upper']
    land, low = q['land'], q['lower']
    zl = C.DS-r*n                                             # 平台
    ys = y0-t*(n-1)                                           # 上段最后一步的前沿，平台从这里开始
    end = R.RED_END
    P, M = Build(), Build()
    P.box(STONE, x0, x1, y0, C.D_S-.005, C.DS-.06, C.DS)
    for i in range(1, n):
        P.box(STONE, x0, x1, y0-t*i+.0005, y0-t*(i-1)-.0005, C.DS-r*i-.06, C.DS-r*i)
    P.box(STONE, x0, x1, land, ys-.0005, zl-.06, zl)
    for j in range(1, low):
        P.box(STONE, x0, x1, land-t*j+.0005, land-t*(j-1)-.0005, zl-r*j-.06, zl-r*j)
    nose = chain([(y0, C.DS), (y0-t*n, zl), (land, zl), (land-t*low, zl-r*low)])
    f = lambda dz, lowz=None: shifted(nose, dz, lowz)
    sweep(P, REDP, 'y', x0+.001, x1-.001, end, C.D_S-.005, f(-.36, -.02), f(-.245, -.012))         # 梯段底板
    joints = [C.D_S-.02, y0, y0-1.25, y0-2.50, y0-3.75, y0-t*n, y0-t*n-(y0-t*n-land)/2, land, end-.12]
    solid = shifted(nose, .13)
    for a, b in ((x0-.055, x0-.003), (x1+.003, x1+.055)):
        c = (a+b)/2
        top = y0-t*n                                          # 梯段斜板：上段悬着，平台以下到地
        sweep(P, REDP, 'y', a+.012, b-.012, top, C.D_S-.026, f(-.37), solid)
        sweep(P, REDP, 'y', a+.012, b-.012, end-.112, top, -.05, solid)
        sweep(P, REDP, 'y', a, b, end-.126, C.D_S-.015, f(1.20), f(1.24))      # 压顶
        sweep(M, MESH, 'y', c-.002, c+.002, end-.10, C.D_S-.04, f(.128), f(1.202))
        sweep(M, MESH, 'y', c-.002, c+.002, top+.02, C.D_S-.26, .03, f(-.368))         # 梯段下面的围挡
        for y in joints:
            h = .022
            u, v = (y-2*h, y) if y == joints[0] else (y, y+2*h) if y == joints[-1] else (y-h, y+h)
            P.box(REDP, a+.003, b-.003, u, v, solid((u+v)/2)+.02 if y > top+.01 else -.045, min(nose(u), nose(v))+1.21)
            if y > top+.01 and y < C.D_S-.1:
                P.box(REDP, a+.003, b-.003, u, v, -.045, nose(u)-.365)
        yd = y0-2.15                                          # 围挡上的小门
        P.box(REDP, a+.003, b-.003, yd-.018, yd+.018, -.045, nose(yd)-.365)
        P.box(REDP, a+.004, b-.004, top+.022, C.D_S-.26, -.04, .03)
        s = -1 if a < x0 else 1
        lo, hi = sorted((c+s*.028, c+s*.05))
        P.box(STEEL, lo, hi, yd+.05, yd+.07, .95, 1.10)
        w = x0+.075 if a < x0 else x1-.075                    # 不锈钢扶手和支架
        pts = [(w, y, nose(y)+1.02) for y in (C.D_S-.10, y0, y0-t*n, land, end-.20)]
        P.tube(STEEL, pts, .025, 10)
        for y in joints[1:-1]:
            u, v = sorted((w, c-s*.022))
            P.box(STEEL, u, v, y-.010, y+.010, nose(y)+.985, nose(y)+1.003)
    make(P, 'SG_走道_南端楼梯', 'SG_走道', (17.1, -187, 1.6), '样式、分格、平台和级差由 2026-05-09 正面照反算；上段 14 级、下段 4 级，落到高 0.30 m 的石台上', '照片反算的尺寸比图上标高大约 9%，已按标高差收回，水平误差约 0.4 m；净宽 1.64 m 沿用航拍', STAIRS, '按正面照重做')
    make(M, 'SG_走道_南端楼梯_冲孔网', 'SG_走道', (17.1, -187, 1.6), '栏板和梯段下面的围挡都是深红色冲孔网', '孔径和孔距沿用 STREAM 的穿孔板', STAIRS)
    log['红色楼梯'] = dict(级高=round(r, 4), 平台=round(zl, 3), 末端y=round(end, 2), 落脚=round(zl-r*low, 3))


def main():
    args = sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
    out = Path(args[0]).resolve() if args else OUT
    bpy.ops.wm.open_mainfile(filepath=str(BASE))
    materials()
    for n in ('SG_外立面', 'SG_屋面', 'SG_结构', 'SG_走道', 'SG_附件'):
        K.COLL[n] = bpy.data.collections[n]
    c = K.COLL['SG_室内'] = bpy.data.collections.new('SG_室内')
    bpy.data.collections['食堂体育馆'].children.link(c)
    log = {}
    for f in (slabs, partitions, floors, serving, furniture, stairs, west_door, red_stair):
        f(log)
        print('…', f.__name__, flush=True)
    s = bpy.context.scene
    s.name = f'食堂体育馆 {VERSION}'
    s['版本'] = f'{VERSION} | 外观、屋面、西侧走道；一、二层餐厅室内和四部楼梯'
    s['未建'] = '厨房、卫生间、机房和教师餐厅的内部陈设，训练馆和风雨操场室内，植物，管线'
    dup = [m.name for m in bpy.data.materials if m.name[-4:-3] == '.' and m.name[-3:].isdigit()]
    assert not dup, dup
    print('LOG', log, flush=True)
    print('COUNT', sum(o.type == 'MESH' for o in bpy.data.objects), '对象', sum(len(m.polygons) for m in bpy.data.meshes), '面', flush=True)
    bpy.data.orphans_purge(do_recursive=True)
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(out), compress=True)
    print('SAVED', out, flush=True)


if __name__ == '__main__':
    main()
