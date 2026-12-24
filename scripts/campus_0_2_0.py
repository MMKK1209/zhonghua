"""全校 0.2.0：放入行政楼单体 0.1.0，建 STREAM 前广场和食堂前的楼梯、走道。STREAM 仍为 V6.9.3。

blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P scripts/campus_0_2_0.py [-- 输出.blend]

地面分区仍取自 campus_0_1_0.py，不另存一份：读入它的源码，在解三角网之前按 change() 增删分区，再执行。
食堂体育馆二层平面（references/微信图片_…85_16.jpg，2360 px）换算：x = 11.85+(px-690)*.05657，y = -54.44-(py-398.5)*.05657。
广场小品由「西校区局部半鸟瞰」反算相机求得，南北向统一加 1.0 m，使草坪与平台、大台阶同轴（y = -31），误差约 1 m。
"""
from pathlib import Path
import csv
import sys

import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
import admin_0_1_0 as A
import stream_v6_9_3 as S
from admin_0_1_0 import (BACK, BRICK, CLEAR, CONCRETE, CURB, DARK, DK, GRANITE, KERB, PLASTER, SEAM, SLOT, SOIL, STEEL, STONE, TURF, WALL, WHITE, Build, along, chain,
                         column, cuts, flat, glass_guard, guard, handrail, rects, shifted, sweep)

ROOT = Path(__file__).resolve().parents[1]
ADMIN = ROOT/'models/blender/Admin_0_1_0.blend'
OUT = ROOT/'models/blender/Zhonghua_Yuhua_0_2_0.blend'
PREV = ROOT/'previews/Campus_0_2_0'
VERSION = '0.2.0'
REF = A.REF
CPLAN = f'食堂体育馆二层平面 {REF}174531_85_16.jpg'
NIGHT = f'食堂体育馆半鸟瞰 {REF}174539_92_16.jpg'
STEP_P = f'STREAM学习中心夜景 {REF}174533_87_16.jpg'
PAVE_P = f'广场夜景 {REF}174534_88_16.jpg'
LAWN_P = '小红书 https://www.xiaohongshu.com/explore/6a4a509f00000000200384c1（2026-07）、https://www.xiaohongshu.com/explore/6816ce87000000000900d786（2025-05）'
SNOW_P = '小红书 https://www.xiaohongshu.com/explore/6a4a509f00000000200384c1 雪后广场'
WOOD = 'ST_木饰面_座板灰褐长纹'
REDWOOD = 'XZ_木饰面_坐凳红褐'

PZ, TOP = 4.0, 9.0                                            # 广场 29.60、走道 34.60
AXIS = -31.0
LAWN = (26.50, 65.00, -36.00, -26.00)
HEDGES = [(26.30, 66.50, -26.00, -24.30), (26.30, 66.50, -37.70, -36.00)]
BEDS = [(26.50, 38.00, -16.50, -14.70), (47.00, 58.00, -16.50, -14.70), (34.20, 49.70, -20.70, -18.90), (54.00, 65.50, -20.70, -18.90), (26.00, 40.00, -44.10, -41.80), (44.80, 66.00, -44.10, -41.80)]
FRONT = -53.35                                                # 广场南缘，下面是食堂底层
BACK_Y = -60.90
VOIDS = ((20.55, 46.90), (64.05, 74.10))                      # 食堂前两处挑空
DECK_X = (11.30, 20.55)                                       # 西侧 29.60 平台，下面可穿行
S.WX0, S.WX1                                                  # 楼梯净宽沿用西侧大楼梯
CTOP = -53.35                                                 # 楼梯顶级踢面
MIRROR = CTOP+S.TOP_W
CAN = chain([(MIRROR-m, S.WEST(m)) for m in S.WEST.marks])
CFOOT = MIRROR-S.END_W
CS, CN, CE = -62.20, -53.10, 77.83                            # 走道南缘、北缘、东端
MEET = 17.20                                                  # 走道南侧接食堂外墙处
SIDE = chain([(.20, 0), (2.90, 1.333), (5.20, 1.333), (8.20, 2.814), (10.00, 2.814), (12.40, 4.0)])     # 侧台阶踏步边线
BIG = chain([(9.50, 5.45), (12.50, 4.0)])


# ---------------------------------------------------------------- 地面
def change(ns):
    """在 campus_0_1_0 的分区表上增删。后写的盖住先写的。"""
    Z, zone, rect, stairs = ns['ZONES'], ns['zone'], ns['rect'], ns['stairs']
    gone = [z for z in Z if z['group'] in ('预留_行政楼', '预留_报告厅', '西区_报告厅东缘平台')]
    assert len(gone) == 3, [z['name'] for z in gone]
    for z in gone:
        Z.remove(z)

    def after(name, *a, **k):
        zone(*a, **k)
        z = Z.pop()
        Z.insert(next(i for i, q in enumerate(Z) if q['name'] == name)+1, z)
    base = '行政楼一层平面 25.600；'+ns['SITE']
    after('西区_25_60地面', '西区_行政楼南场地', [(-41.5, -57.6), (-19.9, -60), (-19.9, -50), (-41.5, -50)], 25.60, basis=base, sure='标高有图，边线推定')
    after('西区_行政楼南场地', '西区_平台下地面', [(-30.4, -57.5), (9.3, -57.5), (9.3, -1.6), (-30.4, -1.6)], 25.60, '石板', basis=base+f'；{A.UNDER}')
    P = [(-.64, 1.99), (-.64, -5.59), (9.34, -5.59), (9.34, -8.11), (12.4, -8.11), (12.4, -17.9), (12.2, -17.9), (12.2, -44.2), (12.4, -44.2), (12.4, FRONT), (78, FRONT), (78, 1.99)]
    after('西区_STREAM台地与南广场', '西区_STREAM前广场', P, 29.60, '石板', basis=f'STREAM 一层平面 29.600；{PAVE_P}；{STEP_P}', sure='标高有图，石板尺寸推定')
    zone('西区_大台阶顶基座', rect(8.05, -44.2, 9.5, -17.9), 31.00, '台阶', False, basis='STREAM 一层平面 31.050、南立面 31.050', sure='上面铺石板到 31.05')
    T = ns['STAIRS']                                          # 两段台阶的上口由别的对象接上，单看地面网格走不到顶
    next(s for s in T if s['name'] == '西区_报告厅东台阶')['z1'] = 31.00
    T.remove(next(s for s in T if s['name'] == '西区_食堂西北台阶_3跑'))
    kw = dict(basis='行政楼一层平面 -0.740', sure='位置和标高有图，级数按 0.118 m 推算')
    zone('西区_报告厅下沉门前', rect(-12.25, -38.1, -9.5, -33.75), 25.01, '台阶', False, **kw)
    stairs('西区_报告厅下沉门_北踏步', 'y', -33.75, 1, 5, .3, 25.01, 25.60, -12.25, -9.5, **kw)
    stairs('西区_报告厅下沉门_南踏步', 'y', -38.10, -1, 5, .3, 25.01, 25.60, -12.25, -9.5, **kw)
    zone('西区_食堂前底层', rect(DECK_X[0], BACK_Y, VOIDS[1][1], FRONT), 25.60, '石板', False, basis=f'{CPLAN}（上空）；行政楼一层平面 25.600', sure='两处挑空的范围有图，底面标高按平台下 25.60', todo='底层地面做法')
    zone('西区_食堂主入口前', rect(VOIDS[0][1], BACK_Y, VOIDS[1][0], FRONT), 29.60, '石板', False, basis=f'{CPLAN} 3.850', sure='范围和标高有图', todo='图上是楼板，下面为室内，未建，做成实体')
    zone('西区_广场草坪', rect(LAWN[0]+.15, LAWN[2]+.15, LAWN[1]-.15, LAWN[3]-.15), 29.60, '草坪', False, basis=f'{A.AIR}；{LAWN_P}', sure='范围按原水池，由航拍反算，误差约 1 m；与铺装齐平按照片')
    for i, (x0, x1, y0, y1) in enumerate(HEDGES+BEDS):
        zone(f'西区_广场种植池_{i+1}', rect(x0+.12, y0+.12, x1-.12, y1-.12), 29.56, '种植土', False, group='西区_广场种植池', basis=f'{A.AIR}；{NIGHT}', sure='位置由航拍反算，误差约 1 m', todo='树、绿篱按用户规则未建，只留土面')


def ground():
    f = ROOT/'scripts/campus_0_1_0.py'
    t = f.read_text(encoding='utf-8')
    for a, b in (('# ---------------------------------------------------------------- 三角网', 'CHANGE(globals())\n'),
                 ("'基座': ('AAA79F', .85)}", "'基座': ('AAA79F', .85), '石板': ('A3A5A7', .82), '草坪': ('6F8A3C', .95), '种植土': ('4A3B2C', .97)}")):
        assert t.count(a) == 1, a
        t = t.replace(a, b)
    ns = dict(__name__='campus_0_2_0_ground', __file__=str(f), CHANGE=change)
    exec(compile(t, str(f), 'exec'), ns)
    ns.update(SRC=ROOT/'models/blender/STREAM_V6_9_3.blend', PREV=PREV, VERSION=VERSION)
    return ns


# ---------------------------------------------------------------- 材质
def slabs():
    """广场石板：1.2 × 0.4 m 通缝，按局部坐标的程序纹理；接缝写进颜色和凹凸。"""
    m = bpy.data.materials['场地_石板']
    nt = m.node_tree
    p = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
    uv, scale, brick, bump = (nt.nodes.new('ShaderNode'+k) for k in ('UVMap', 'Mapping', 'TexBrick', 'Bump'))
    uv.uv_map = A.V.UV
    scale.inputs['Scale'].default_value = (A.V.PITCH,)*3
    scale.inputs['Rotation'].default_value = (0, 0, 1.5707963)
    for k, v in (('Color1', (.30, .31, .32, 1)), ('Color2', (.36, .36, .36, 1)), ('Mortar', (.10, .10, .10, 1)), ('Scale', 1), ('Mortar Size', .006), ('Mortar Smooth', .1), ('Brick Width', 1.2), ('Row Height', .4)):
        brick.inputs[k].default_value = v
    brick.offset = 0
    bump.inputs['Strength'].default_value, bump.inputs['Distance'].default_value = .3, .004
    bump.invert = True
    l = nt.links.new
    l(uv.outputs[0], scale.inputs[0])
    l(scale.outputs[0], brick.inputs[0])
    l(brick.outputs['Color'], p.inputs['Base Color'])
    l(next(o for o in brick.outputs if o.type == 'VALUE'), bump.inputs['Height'])
    l(bump.outputs[0], p.inputs['Normal'])
    m['依据'], m['未核实'] = f'{PAVE_P}；{STEP_P}', '石板约 1.2 × 0.4 m 为目测，长边南北向按照片'


def lawn():
    m = bpy.data.materials['场地_草坪']
    nt = m.node_tree
    p = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
    uv, noise, ramp = nt.nodes.new('ShaderNodeUVMap'), nt.nodes.new('ShaderNodeTexNoise'), nt.nodes.new('ShaderNodeValToRGB')
    uv.uv_map = A.V.UV
    noise.inputs['Scale'].default_value, noise.inputs['Detail'].default_value = 70, 9
    e = ramp.color_ramp.elements
    e[0].position, e[1].position, e[0].color, e[1].color = .34, .68, (.055, .115, .018, 1), (.17, .27, .055, 1)
    nt.links.new(uv.outputs[0], noise.inputs['Vector'])
    nt.links.new(next(o for o in noise.outputs if o.type == 'VALUE'), ramp.inputs[0])
    nt.links.new(ramp.outputs[0], p.inputs['Base Color'])
    m['依据'], m['未核实'] = LAWN_P, '颜色目测；只做平面，不做草叶'


def planar(o):
    """地面网格补米制 UV，局部坐标直接投影。"""
    me = o.data
    u = me.uv_layers.new(name=A.V.UV)
    for f in me.polygons:
        k = max(range(3), key=lambda i: abs(f.normal[i]))
        a, b = ((1, 2), (0, 2), (0, 1))[k]
        for i in f.loop_indices:
            c = me.vertices[me.loops[i].vertex_index].co
            u.data[i].uv = c[a]/A.V.PITCH, c[b]/A.V.PITCH


# ---------------------------------------------------------------- 食堂前
def canteen(log):
    P, Q = Build(), Build()
    foot = DK-.20
    hi = flat(TOP)
    # 西侧：楼梯西花槽接走道西缘
    S.wall(P, 'y', S.OUT_W, 1, CS, -44.0, CAN, low=foot)
    S.wall(P, 'y', S.OUT_E, -1, CN-WALL, -44.0, CAN, low=foot)
    S.wall(P, 'x', CS, 1, S.OUT_W+WALL, MEET, hi)
    S.wall(P, 'x', CN, -1, S.OUT_E, CE, hi)
    for x0, x1, a, b, lo in ((S.WX0-KERB, S.WX0, S.OUT_W+WALL, S.WX0-KERB, CS+1-KERB), (S.WX1, S.WX1+KERB, S.WX1+KERB, S.OUT_E-WALL, CN-1)):
        sweep(Q, STONE, 'y', x0, x1, lo, -44.0, shifted(CAN, -.18), shifted(CAN, CURB))
        sweep(Q, SOIL, 'y', a, b, (CS+WALL if x0 < 0 else CN-WALL), -44.0-KERB, shifted(CAN, -.18), shifted(CAN, S.EARTH))
        sweep(Q, STONE, 'y', a, b, -44.0-KERB, -44.0, shifted(CAN, -.18), shifted(CAN, CURB))
    Q.box(STONE, S.WX0, MEET, CS+1-KERB, CS+1, TOP-.06, TOP+CURB)
    Q.box(SOIL, S.WX0-KERB, MEET-KERB, CS+WALL, CS+1-KERB, TOP-.05, TOP+S.EARTH)
    Q.box(STONE, MEET-KERB, MEET, CS+WALL, CS+1-KERB, TOP-.05, TOP+CURB)
    Q.box(STONE, S.WX1+KERB, CE, CN-1, CN-1+KERB, TOP-.06, TOP+CURB)
    Q.box(SOIL, S.WX1+KERB, CE-.10, CN-1+KERB, CN-WALL, TOP-.05, TOP+S.EARTH)
    Q.box(PLASTER, CE-.10, CE-.003, CN-1+KERB, CN-WALL, TOP-.05, TOP+CURB)
    src = f'{CPLAN}；{A.PLAN}（柱和虚线轮廓）；{A.AIR}；{A.CANTEEN_P}'
    make(P, '场地_食堂前走道_白色挡板', '场地_食堂前走道', (36, -57, TOP), '平面轮廓有图，外观按实景', '挡板高度沿用 STREAM 南平台，板缝为推定。东端接天桥、南侧接食堂处敞开', src)
    make(Q, '场地_食堂前走道_花槽内沿与土面', '场地_食堂前走道', (36, -57, TOP), '位置按平面和航拍', '绿篱按用户规则未建', src)

    P = Build()                                               # 楼板和铺地
    for x0, x1, y0, y1 in ((S.OUT_W+WALL, MEET, CS+WALL, CTOP), (MEET, CE, BACK_Y, CTOP), (S.OUT_E-WALL, CE, CTOP, CN-WALL)):
        P.box(WHITE, x0, x1, y0, y1, TOP-.54, TOP-.045)
        P.box(SEAM, x0, x1, y0, y1, TOP-.045, TOP-.030)
    n = 0
    for x0, x1, y0, y1 in ((S.WX0, S.WX1, CN-1, CTOP), (S.WX0, MEET, CS+1, CN-1), (MEET, CE, BACK_Y, CN-1)):
        n += P.tiles(GRANITE, [(x0, y0), (x1, y0), (x1, y1), (x0, y1)], (0, CTOP), (1, 0), 1.2, .6, TOP-.030, TOP, .004)
    make(P, '场地_食堂前走道_楼板与铺地', '场地_食堂前走道', (36, -57, TOP), '标高 34.60 按总平面，轮廓有图', '铺地尺寸沿用 STREAM 南平台；食堂二层门前的高差未知', src)

    P = Build()                                               # 楼梯，与 STREAM 西侧大楼梯对称
    x0, x1 = S.OUT_W+WALL, S.OUT_E-WALL
    sweep(P, BACK, 'y', x0, x1, CTOP, CFOOT, shifted(CAN, -.45, foot), shifted(CAN, -.17))
    marks = cuts(S.WX0, S.WX1, 1.03)
    walk = [(MIRROR-y, z) for y, z in S.walk()]               # (上缘 y, 标高)，自上而下
    edge = [w[0] for w in walk[1:]]
    top = [(CTOP, TOP)]
    levels = []
    y = CTOP
    for j in range(10):
        levels.append((y, y+S.TREAD_W, TOP-(j+1)*S.RISE_W[0]))
        y += S.TREAD_W
    land = S.RUN_W[0]-S.RUN_W[1]
    levels += [(y, y+land/2, S.LAND_W), (y+land/2, y+land, S.LAND_W)]
    y += land
    for j in range(11):
        levels.append((y, y+S.TREAD_W, S.LAND_W-(j+1)*S.RISE_W[1]))
        y += S.TREAD_W
    assert abs(y-CFOOT) < .002, (y, CFOOT)
    for a, b, z in levels:
        for i, (u, v) in enumerate(zip(marks, marks[1:])):
            P.box(STONE, u+(.0015 if i else 0), v-(.0015 if i < len(marks)-2 else 0), a+.0005, b-.0005, z-.20, z)
    P.box(STONE, S.WX0, S.WX1, CTOP, CTOP+.012, TOP-.20, TOP)
    tops = lambda s: next((z for a, b, z in levels if a <= s < b), TOP if s < CTOP else DK)
    for a, b in ((CTOP-.10, CTOP+3.0+.25), (CTOP+3.0+land-.10, CFOOT+.02)):
        handrail(P, 'y', (S.WX0+S.WX1)/2, a, b, CAN, tops)
    make(P, '场地_食堂前走道_上行楼梯', '场地_食堂前走道', (-1.1, -49, 7), '宽度、柱位有图，起止位置由航拍反算，与 STREAM 西侧大楼梯对称', '级数 12+11 沿用对称的西侧大楼梯，图上没有', src)
    log['食堂楼梯'] = dict(级数=23, 顶=CTOP, 脚=round(CFOOT, 2))

    P = Build()
    k, c = 0, KERB/2
    line = along(CAN, 1)
    k += guard(P, [(S.WX0-c, -44.0-c), (S.WX0-c, CS+1-c), (MEET-c, CS+1-c)], line)
    k += guard(P, [(S.WX1+c, -44.0-c), (S.WX1+c, CN-1+c), (CE-.03, CN-1+c)], line)
    make(P, '场地_食堂前走道_不锈钢栏杆', '场地_食堂前走道', (36, -57, TOP+1), '走向按航拍和实景', '立杆间距和固定为推定', src)

    P = Build()                                               # 柱、梁
    xs = [-3.54, .55, 6.54, 11.85, 20.98, 29.39, 37.50, 46.50, 55.49, 64.48, 73.79]
    z1 = TOP-.54
    for x in xs:
        for y in (-54.44, -60.94):
            block = VOIDS[0][1] < x < VOIDS[1][0]
            column(P, x, y, PZ if block or DECK_X[0] < x < DECK_X[1] and y > BACK_Y else 0, z1-.55+.02)
            if DECK_X[0] < x < DECK_X[1] and y > BACK_Y:
                column(P, x, y, 0, PZ-.55)
    column(P, 15.07, -60.94, 0, z1-.55+.02)
    make(P, '场地_食堂前走道_柱', '场地_食堂前走道', (36, -57, 4), '柱位按食堂和行政楼平面，两图在此相接', '断面 0.60 m 按平面；南排柱属于食堂外墙，食堂建成后复核', f'{src}；{A.UNDER}')
    P = Build()
    w, z0 = .15, z1-.55
    for y in (-54.44, -60.94+.20):
        P.box(PLASTER, S.OUT_W+WALL+.02, CE-.05, y-w, y+w, z0, z1+.01)
    for i, (a, b) in enumerate(zip(xs, xs[1:])):
        for x in [a]+([(a+b)/2] if b-a > 6 else []):
            P.box(PLASTER, x-w, x+w, -60.74+w, -54.44-w, z0+.001, z1+.01)
    P.box(PLASTER, xs[-1]-w, xs[-1]+w, -60.74+w, -54.44-w, z0+.001, z1+.01)
    make(P, '场地_食堂前走道_梁', '场地_食堂前走道', (36, -57, 8.2), '梁格按「场地的高差」', '梁高、间距为推定', A.UNDER)

    P = Build()                                               # 西侧 29.60 平台，下面可穿行
    a, b = DECK_X
    P.box(WHITE, a+.06, b, BACK_Y+.06, FRONT, PZ-.55, PZ-.045)
    P.box(SEAM, a+.06, b, BACK_Y+.06, FRONT, PZ-.045, PZ-.03)
    P.tiles(GRANITE, [(a+.06, BACK_Y+.06), (b, BACK_Y+.06), (b, FRONT), (a+.06, FRONT)], (a, FRONT), (0, 1), 1.2, .4, PZ-.03, PZ, .004)
    for u, v in zip(cuts(BACK_Y, FRONT, 1.25), cuts(BACK_Y, FRONT, 1.25)[1:]):
        P.box(WHITE, a, a+.06, u+.004, v-.004, PZ-1.0, PZ)
    for u, v in zip(cuts(a+.06, b, 1.3), cuts(a+.06, b, 1.3)[1:]):
        P.box(WHITE, u+.004, v-.004, BACK_Y, BACK_Y+.06, PZ-1.0 if u > 14.6 else PZ-.55, PZ)
    make(P, '场地_食堂前_西侧平台', '场地_食堂前走道', (16, -57, PZ), '范围、标高和下面可穿行按食堂二层平面与实景', '板厚和挡板高度按实景估读', f'{CPLAN} 3.850；{A.UNDER}')
    P = Build()
    d = flat(PZ)
    f = along(d, 0)
    k += guard(P, [(a+.12, FRONT-.02), (a+.12, BACK_Y+.15)], f, dz=0, top=1.20)
    k += guard(P, [(14.72, BACK_Y+.12), (b-.05, BACK_Y+.12)], f, dz=0, top=1.20)
    make(P, '场地_食堂前_西侧平台栏杆', '场地_食堂前走道', (16, -57, PZ+.6), '位置按实景', '立杆间距为推定', A.UNDER)
    P = Build()
    e = .10
    for u, v in VOIDS:
        glass_guard(P, (u+e, FRONT+e), (v-e, FRONT+e), PZ)
    y = BACK_Y+.05
    for x in (VOIDS[0][0]-e, VOIDS[0][1]+e, VOIDS[1][0]-e, VOIDS[1][1]+e):
        glass_guard(P, (x, y), (x, FRONT+e), PZ)
    make(P, '场地_食堂前_挑空玻璃栏板', '场地_食堂前走道', (46, -54, PZ+.5), '挑空范围有图，玻璃栏板按实景', '分格和高度 1.10 m 为推定', f'{CPLAN}（上空）；{SNOW_P}；{A.CANTEEN_P}')
    log['立杆'] = k


# ---------------------------------------------------------------- 广场
def ring(P, mat, r, w, z0, z1):
    x0, x1, y0, y1 = r
    for a, b, c, d in ((x0, x1, y0, y0+w), (x0, x1, y1-w, y1), (x0, x0+w, y0+w, y1-w), (x1-w, x1, y0+w, y1-w)):
        P.box(mat, a, b, c, d, z0, z1)


def plaza(log):
    P = Build()
    ring(P, STONE, LAWN, .15, PZ-.10, PZ+.012)
    for r in HEDGES+BEDS:
        ring(P, STONE, r, .12, PZ-.10, PZ+.008)
    make(P, '场地_广场_草坪与种植池收边', '场地_广场小品', (46, AXIS, PZ), '位置由航拍反算，误差约 1 m；草坪边的浅色石边按照片', '收边宽度为推定', f'{A.AIR}；{LAWN_P}')

    P = Build()                                               # 坐凳：石、木相间
    n = 0
    for i, (x0, x1, y0, y1) in enumerate(BEDS):
        for y, first in ((y0+.12, x0+1.2), (y1-.12, x0+2.6)):
            s = 1 if y < (y0+y1)/2 else -1
            a, b = sorted((y-s*.10, y+s*.40))
            x = first
            while x+4.6 < x1-.5:
                for L, wood in ((1.4, False), (1.8, True), (1.4, False)):
                    if wood:
                        P.box(STONE, x+.004, x+L-.004, a+.03, b-.03, PZ-.05, PZ+.36)
                        for q in range(4):
                            v = a+(b-a)*q/4
                            P.box(REDWOOD, x+.004, x+L-.004, v+.004, v+(b-a)/4-.004, PZ+.36, PZ+.45)
                        for u, v in ((a, a+.03), (b-.03, b)):
                            P.box(REDWOOD, x+.004, x+L-.004, u, v, PZ+.03, PZ+.352)
                    else:
                        P.box(STONE, x, x+L, a, b, PZ-.05, PZ+.45)
                    x += L
                    n += 1
                x += 4.6
    make(P, '场地_广场_坐凳', '场地_广场小品', (46, AXIS, PZ+.2), '石木相间、沿树池两侧布置按照片', '每段长度、位置和数量为推定', f'{NIGHT}；{PAVE_P}；{SNOW_P}')
    log['坐凳段'] = n

    P = Build()                                               # 灯柱
    posts = [(x, y) for x in (27.2, 39.6, 52.0, 64.6) for y in (HEDGES[0][3]-.45, HEDGES[1][2]+.45)]
    posts += [(b[0]+.7, (b[2]+b[3])/2) for b in BEDS]+[(b[1]-.7, (b[2]+b[3])/2) for b in BEDS]
    for x, y in posts:
        P.box(DARK, x-.10, x+.10, y-.10, y+.10, PZ-.09, PZ+4.0)
        P.box(SEAM, x-.16, x+.16, y-.16, y+.16, PZ-.10, PZ+.02)
    make(P, '场地_广场_灯柱', '场地_广场小品', (46, AXIS, PZ+2), '方形深色灯柱立在种植池里，按照片', '高 4.0 m、数量和间距为推定，发光部位不明', f'{PAVE_P}；{NIGHT}；{SNOW_P}')
    log['灯柱'] = len(posts)

    P = Build()                                               # 大台阶上的木坐凳
    for g in ((-24.4, 1), (-37.6, -1)):
        for i in range(4):
            c = g[0]+g[1]*(1.5-i*1.25)
            x1 = 12.2-.6*i-.02
            x0 = x1-.56
            z = PZ+.145*(2*i)
            y0, y1 = c-3.0, c+3.0
            P.box(STONE, x0, x1-.03, y0+.02, y1-.02, z-.02, z+.36)
            for q in range(4):
                u = x0+.56*q/4
                P.box(REDWOOD, u+.004, u+.14-.004, y0, y1, z+.36, z+.44)
            for q in range(2):
                P.box(REDWOOD, x1-.03, x1, y0, y1, z+.08+q*.14, z+.08+q*.14+.13)
    make(P, '场地_广场_大台阶木坐凳', '场地_广场小品', (11, AXIS, PZ+.8), '南北两组、每组四条错开，按照片', '每条长 6 m、位置误差约 1 m', f'{STEP_P}；{A.AIR}')

    P = Build()                                               # 大台阶扶手和两端栏杆
    level = lambda s: DK if s < 9.5 else max(PZ, DK-.145*int((s-9.5)/.3+1))
    for y in (AXIS+3.2, AXIS-3.2):
        handrail(P, 'x', y, 9.45, 12.45, BIG, level)
    k = 0
    f = along(BIG, 0)
    for y in (-18.04, -44.06):
        k += guard(P, [(9.50, y), (12.50, y), (14.0, y)], f, dz=.02, top=1.20)
    make(P, '场地_广场_大台阶扶手与栏杆', '场地_广场小品', (11, AXIS, PZ+1.2), '两端斜栏杆和中间扶手按照片', '中间扶手的道数和位置为推定', f'{STEP_P}；{A.AIR}')

    P = Build()                                               # 侧台阶两边的斜花槽
    R = Build()
    f = along(SIDE, 0)
    for y0, y1, wall, step in ((-9.10, -8.13, 1, -1), (-17.90, -16.95, -1, 1), (-44.99, -44.02, 1, -1), (-54.10, -53.13, -1, 1)):
        x0, x1 = .75, (11.25 if y0 < -53 else 14.0)
        a, b = (y1-.15, y1) if wall > 0 else (y0, y0+.15)
        c, d = (y0, y0+KERB) if wall > 0 else (y1-KERB, y1)
        low = shifted(SIDE, -.32, -.03)
        for u, v in ((a, b), (c, d)):
            sweep(P, STONE, 'x', u, v, x0, x1, low, shifted(SIDE, CURB))
        m = sorted((b if wall < 0 else a, c if wall > 0 else c))
        m = (d, a) if wall > 0 else (b, c)
        sweep(P, SOIL, 'x', *m, x0+KERB, x1-KERB, low, shifted(SIDE, S.EARTH))
        for u, v in ((x0, x0+KERB), (x1-KERB, x1)):
            sweep(P, STONE, 'x', *m, u, v, low, shifted(SIDE, CURB))
        q = (c+d)/2
        k += guard(R, [(x0+.03, q), (x1-.03, q)], f)
    make(P, '场地_侧台阶_斜花槽', '场地_广场小品', (7, AXIS, 2), '位置按 STREAM 和行政楼一层平面，外观按 stream_57', '内沿高度沿用 STREAM 南平台；绿篱未建', f'STREAM 一层平面；{A.PLAN}；references/stream_57.jpg')
    for y in (-13.0, -49.05):
        for a, b in ((.38, 3.0), (5.38, 8.3), (10.18, 12.5)):
            t = lambda s: next((z for e0, e1, z in SIDE_STEPS if e0 <= s < e1), 0. if s < .5 else PZ)
            handrail(R, 'x', y, a, b, SIDE, t)
    make(R, '场地_侧台阶_栏杆与扶手', '场地_广场小品', (7, AXIS, 3), '外观按 stream_57', '立杆间距和扶手高度为推定', 'references/stream_57.jpg')
    log['立杆'] += k


def side_steps():
    out = []
    for p0, n, z0, z1, end in ((.5, 9, 0, 1.333, 5.5), (5.5, 10, 1.333, 2.814, 10.3), (10.3, 8, 2.814, 4.0, 12.4)):
        for i in range(1, n):
            out.append((p0+.3*(i-1), p0+.3*i, z0+(z1-z0)*i/n))
        out.append((p0+.3*(n-1), end, z1))
    return out


SIDE_STEPS = side_steps()


def make(P, name, col, origin, sure, unknown, source):
    P.bm.normal_update()
    o = P.make(name, bpy.data.collections[col], origin, sure, unknown, source)
    assert o.name == name, (o.name, name)
    for k in list(o.keys()):
        if '复核' in k:
            del o[k]
    o['全校版本'] = VERSION
    o.data.name = 'ME_'+name
    return o


# ---------------------------------------------------------------- 文件
def bring():
    """放入行政楼单体，同名材质并回已有的一份。"""
    have = {m.name for m in bpy.data.materials}
    with bpy.data.libraries.load(str(ADMIN), link=False) as (src, dst):
        dst.collections = ['行政楼']
    top = dst.collections[0]
    bpy.context.scene.collection.children.link(top)
    n = 0
    for o in top.all_objects:
        for s in o.material_slots:
            base = s.material.name.rsplit('.', 1)
            if len(base) == 2 and base[1].isdigit() and base[0] in have:
                s.material = bpy.data.materials[base[0]]
                n += 1
    used = {s.material for o in bpy.data.objects for s in o.material_slots}
    for q in list(bpy.data.materials):
        base = q.name.rsplit('.', 1)
        if len(base) == 2 and base[1].isdigit() and base[0] in have and q not in used:
            bpy.data.materials.remove(q)
    return len(top.all_objects), n


def pending():
    with open(ROOT/'previews/Campus_0_1_1/pending.csv', encoding='utf-8-sig', newline='') as f:
        rows = list(csv.reader(f))
    keep = [r for r in rows if r[0] != 'G15']
    keep += [
        ['G16', '广场红色雕塑', '56', '-31', '用户 2026-12-24 决定暂不做', '草坪上留空', '用户通知后做；近照见现代快报 2025-07 报道'],
        ['G17', '广场树和绿篱', '26 至 66', '-44 至 -15', '六个树池、两条绿篱带的植物按规则未建', '只留土面', '用户决定植被做法'],
        ['G18', '广场小品位置', '46', '-31', '草坪、树池、坐凳、灯柱由一张航拍反算，误差约 1 m；坐凳段数和灯柱数为推定', '按中轴对称布置', '现场尺寸或正上方航拍'],
        ['G19', '食堂前走道的南侧和东端', '17 至 78', '-61', '食堂和过街天桥未建，两边敞开，下面有落差', '不加临时护栏', '建食堂、天桥时接上'],
        ['G20', '食堂前底层', '20 至 74', '-57', '挑空下面的地面、食堂底层外墙、主入口下面的房间都没有近照', '地面 25.60，主入口前做成实体', '底层照片'],
        ['G21', '食堂西北台阶位置', '13', '-67', '食堂平面配准后，台阶应在 x 12.4 至 15.4，现有地面为 11.3 至 14.6', '本版未改', '建食堂时一并移 1.1 m'],
        ['G22', '平台北端接教学楼', '-21', '5.3', '教学楼未建，平台北端敞开，离地 5.45 m', '不加临时护栏', '建教学楼时接上'],
        ['G23', '食堂前红色隔离柱和盆栽', '', '', '照片中可见，位置量不准', '未建', '现场照片'],
        ['G24', '广场石板和草坪没有引擎贴图', '', '', '程序纹理，导入 CS2 前要烘焙', '带米制 UV', '无需资料']]
    with open(PREV/'pending.csv', 'w', encoding='utf-8-sig', newline='') as f:
        csv.writer(f).writerows(keep)


def main():
    args = sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
    out = Path(args[0]) if args else OUT
    PREV.mkdir(parents=True, exist_ok=True)
    ns = ground()
    keep, sys.argv = sys.argv, [sys.argv[0], '--', str(out)]
    ns['main']()
    sys.argv = keep
    s = bpy.context.scene
    old = bpy.data.objects['场地_西区_STREAM西梯下平台']          # 由单体里的平台代替
    bpy.data.objects.remove(old, do_unlink=True)
    log = dict(单体对象=bring())
    m = bpy.data.materials[WOOD].copy()
    m.name = REDWOOD
    for k in list(m.keys()):
        del m[k]
    p = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    for l in list(p.inputs['Base Color'].links):
        m.node_tree.links.remove(l)
    p.inputs['Base Color'].default_value = m.diffuse_color = (.13, .032, .022, 1)
    m['依据'], m['未核实'] = STEP_P, '颜色目测'
    top = bpy.data.collections['场地']
    for n in ('场地_广场小品', '场地_食堂前走道'):
        top.children.link(bpy.data.collections.new(n))
    canteen(log)
    plaza(log)
    for o in bpy.data.objects:
        if o.type == 'MESH' and o.name.startswith('场地_西区') and not o.data.uv_layers and any(q.name in ('场地_石板', '场地_草坪', '场地_种植土') for q in o.data.materials if q):
            planar(o)
    slabs()
    lawn()
    s.name = f'南京市中华中学 · 雨花校区 {VERSION}'
    s['全校版本'], s['STREAM版本'], s['行政楼版本'] = VERSION, 'V6.9.3', A.VERSION
    s['范围'] = '地面、各楼预留位置、STREAM V6.9.3、行政楼 0.1.0（含 31.05 平台和报告厅外壳）、STREAM 前广场、食堂前楼梯和走道。其他楼、西大门、天桥、树未建。'
    print('LOG', log, flush=True)
    bpy.data.orphans_purge(do_local_ids=True, do_linked_ids=True, do_recursive=True)
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(out), compress=True)
    pending()
    print('SAVED', out, flush=True)


if __name__ == '__main__':
    main()
