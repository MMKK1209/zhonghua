"""食堂体育馆单体 0.2.1：从 0.2.0 增量，按用户 2026-12-27 的说明重做一层朝 STREAM 的北入口。

blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P scripts/canteen_0_2_1.py [-- 输出.blend]

二层门廊正下方由室内餐厅改成室外平台：外墙退到二层主入口下面，北边三级台阶下到走道，东边通到东北楼梯。
一层北墙 3 至 4 轴改成落地玻璃，二层三扇北窗按 2022 年外观照片放宽。布局见 references/食堂体育馆/标注_食堂_图15_一层北入口布局更正.jpg。
只重做 WANT 里的对象，做法沿用 canteen_0_1_0.py 和 canteen_0_2_0.py；走道、入口广场的楼板和低梁在全校文件里（campus_0_8_4.py）。
"""
from pathlib import Path
import sys

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent))
import canteen_0_1_0 as K
import canteen_0_2_0 as K2
import canteen_plan as C
import canteen_rooms_0_2_0 as R
from admin_0_1_0 import Face
from canteen_0_1_0 import BRICK, CONCRETE, DARK, GRANITE, PALE, PLASTER, STONE, W, brick, glaze, layer
from canteen_0_2_0 import WALLTILE
from stream_v6_9_2 import Build

ROOT = Path(__file__).resolve().parents[1]
BASE, OUT = ROOT/'models/blender/Canteen_0_2_0.blend', ROOT/'models/blender/Canteen_0_2_1.blend'
VERSION, TAG, REVIEW = '0.2.1', '食堂体育馆 0.2.1', '食堂 0.2.1 复核'
F1, F2 = C.F1, C.F2
G = K.G
SAID = '用户 2026-12-27（图 15）'
HALL = f'餐厅全景 {G}ct04（2026-10）'

# ---------------------------------------------------------------- 数据
UP_N = [(21.60, 27.20), (29.85, 37.10), (39.10, 46.20)]       # 二层北窗：CExt 反算的宽度和间距，整体往西收 0.7 m 让开方柱
UP_Z = (5.10, 7.80)
DOWN_N = [(*UP_N[0], .90, 3.50), (*UP_N[1], .90, 3.50), (37.90, 46.10, .165, 3.50)]       # 一层北窗，最后一扇落地
PLAT = .135                                                   # 平台面，比室内低 15 mm
WALK = -.25                                                   # 入口广场下面的走道面，全校文件里做
STEP = dict(foot=-61.35, n=3, tread=.35)                      # 第一级的立面、级数、踏面
EDGE = STEP['foot']-STEP['tread']*(STEP['n']-1)               # 平台北边
RISE = (PLAT-WALK)/STEP['n']
PX = (47.0, 64.32)                                            # 平台东西两边
GLASS_Y, HEAD = -67.80, 3.50
WANT = {'SG_结构_食堂_楼板', 'SG_外立面_北面_二层墙与主入口', 'SG_1F_隔墙', 'SG_1F_餐厅_墙柱灰砖', 'SG_2F_餐厅_墙柱灰砖', 'SG_1F_餐厅_地面', 'SG_1F_餐厅_格栅吊顶', 'SG_1F_吊顶_空腔与平顶', 'SG_1F_条形灯', 'SG_1F_餐厅_四向风口'}
NEW = {'SG_外立面_北面_一层门前平台与台阶', 'SG_外立面_北面_一层入口', 'SG_外立面_北面_一层门前平台灯'}
LAMPS = [(x, y) for x in (49.0, 52.2, 55.5, 58.8, 62.0) for y in (-63.4, -66.3)]      # 平台吸顶灯
SOFFIT = 4.02
WHY = {'SG_结构_食堂_楼板': '一层楼板让开门廊下的室外平台', 'SG_1F_隔墙': '门廊东侧的墙改由外墙做', 'SG_1F_餐厅_墙柱灰砖': '门廊下不再是餐厅；一层北窗位置改了', 'SG_2F_餐厅_墙柱灰砖': '二层北窗放宽，墙裙留洞跟着改'}


def make(P, name, col, origin, sure, unknown, source, why=None):
    """0.2.0 的函数一次做很多对象，这里只留要重做的几个。"""
    if name not in WANT | NEW:
        P.bm.free()
        return None
    if name in WANT:
        K2.drop(name)
    o = K.make(P, name, col, origin, sure, unknown, source)
    o[REVIEW] = WHY.get(name, '门廊下由餐厅改成室外平台' if name in WANT else '新建')
    return o


def outer(T, lv):
    """外墙内皮的墙裙，只有北面和 0.2.0 不同。"""
    z = R.FLOOR[lv]
    F = Face(T, 'y', R.X0, -1)
    if lv == '1F':
        holes = [(a, b, z+.30, z+4) for a, b in R.WEST1_WIN]+[(*q, z-.1, z+4) for q in (R.DOOR_N1, R.DOOR_S1)]
    else:
        holes = [(a, b, z-.1, z+4) for a, b in C.WEST2]+[(C.DOOR2[0]-.002, C.DOOR2[1]+.002, z-.1, z+4)]
    F.out = 1
    for a, b in ((-118.188, -115.812), (-110.988, -65.112)):
        layer(F, WALLTILE, a, b, z, z+R.TILE_H, holes, 0, .012)
    north = [(a, b, c if c > z+.1 else z-.1, z+4) for a, b, c, _ in DOWN_N] if lv == '1F' else [(*v, UP_Z[0], z+4) for v in UP_N]
    layer(Face(T, 'x', R.YN, -1), WALLTILE, 29.694, 46.69, z, z+R.TILE_H, north, 0, .012)
    layer(Face(T, 'y', R.X1, -1), WALLTILE, -82.188, -68.412, z, z+R.TILE_H, [], 0, .012)


def patch():
    old = R.hall

    def hall(level):
        add, cut = old(level)
        return [q for q in add if q != (46.7, 64.02, -67.85, -61.22)], cut
    assert (46.7, 64.02, -67.85, -61.22) in old('1F')[0]
    R.hall = hall
    R.ONLY = {'1F': R.ONLY['2F'], '2F': R.ONLY['2F']}
    K.TAG = K2.TAG = TAG
    K2.make, K2.outer, K2.numbers = make, outer, None


def slab(log):
    """楼板：与 0.2.0 相同，只是一层让开平台。"""
    from admin_0_1_0 import rects
    P = Build()
    a, b, n, s = C.XW+W, C.XE-W, C.YN-W, C.YS2+W
    x7 = C.X['7']
    for q in rects([(a, b, s, n)], [(46.70, 74.20, GLASS_Y-.13, n)]):
        P.box(CONCRETE, *q, -.15, F1-.02)
    P.box(CONCRETE, 64.32, b, GLASS_Y-.13, -64.30, -.15, F1-.02)      # 东北卫生间
    P.box(CONCRETE, x7+W, b, C.YS+W, s, -.15, F1-.02)
    base = [(a, b, s, -67.62), (a, 46.7, -67.62, n), (x7+W, b, C.YS+W, s)]
    for q in rects(base, [(64.02, b, -67.62, -60), *R.WELLS['2F']]):
        P.box(CONCRETE, *q, F2-.55, F2-.02)
    P.box(CONCRETE, 64.32, b, -67.62, -64.3, F2-.55, F2-.02)
    up = [(C.XU+W, b, C.YS+W, C.YB-.05), (19.9, b, C.YB-.05, C.Y3-.21)]
    for q in rects(up, [(64.1, b, -64.0, -60), (19.0, 19.9, C.YR, C.YB), *R.WELLS['3F']]):
        P.box(CONCRETE, *q, C.F3-.55, C.F3-.02)
    P.box(CONCRETE, 64.32, 68.25, -63.98, -62.54, C.F3-.55, C.F3-.02)
    P.box(CONCRETE, C.XU+W, C.XM, C.YS+W, C.YR-W, C.F4-.60, C.F4-.02)
    P.box(CONCRETE, 19.9, C.XM, C.YR-W, C.YN-.31, C.F4-.60, C.F4-.02)
    make(P, 'SG_结构_食堂_楼板', 'SG_结构', (47, -94, 6), '二层 4.500 有图；一层 ±0.000 = 25.75；楼梯洞口按二层平面', '三层 9.00、四层 13.20（相对 ±0.000）由外窗高度推定；一层照二层', K2.PLAN)


def wall(log):
    P = Build()
    F = Face(P, 'x', C.YN, 1)
    up = [(*v, *UP_Z) for v in UP_N]
    x = UP_N[0][0]-.20
    brick(F, C.XW, x, -.3, 7.90)
    layer(F, PLASTER, x, 47.0-W, -.3, 7.90, up+DOWN_N, -W, 0)
    for u, v, c, d in up+DOWN_N:
        glaze(F, u, v, c, d, round((v-u)/1.8 if c > 5 or c < .5 else (v-u)/1.4), [d-.75 if c > .5 else 2.62], set_=.12)
    E = Face(P, 'y', 47.0, 1)
    E.box(PLASTER, C.YN-W, C.YN, -W, 0, -.3, 7.90)
    glaze(E, -67.5, C.YN-W, F2, 7.90, 5, [7.15], set_=.05)
    E.box(DARK, -67.8, -67.5, -.20, 0, F2, 7.90)
    D = Face(P, 'x', GLASS_Y, 1)
    d0, d1 = C.DOORS_N
    glaze(D, 47.0, d0, F2, 7.90, 1, [7.15], set_=.05)
    glaze(D, d0, d1, F2, 7.90, 8, [7.15], set_=.05, doors=range(8), head=7.15)
    glaze(D, d1, 64.02, F2, 7.90, 7, [7.15], set_=.05)
    B = Face(P, 'y', 64.02, -1)
    B.box(PALE, -68.1, -64.0, -W, 0, -.3, 7.92)               # 门廊东侧的墙，一、二层连着
    B = Face(P, 'x', -64.0, 1)
    B.box(PALE, 64.02+W, C.XE-W, -W, 0, -.3, 7.92)
    make(P, 'SG_外立面_北面_二层墙与主入口', 'SG_外立面', (46, -62, 5), '门廊、四樘门和侧墙按二层平面；二层三扇窗的宽度、间距和上下沿由外观照片反算，一层 3 至 4 轴落地玻璃见 2026-10 餐厅照片',
         '照片反算整体偏东约 0.7 m，已按方柱位置收回；西边一扇下部被栏杆挡住；一层西边两扇窗照二层推定；分格为推定', f'{K2.PLAN}；{K.EXT}；{HALL}').__setitem__(REVIEW, '拆掉门廊下的挡土墙，二层窗放宽，一层 3 至 4 轴改落地玻璃')


def entrance(log):
    """一层入口：玻璃线与二层对齐。"""
    P = Build()
    z0, d0, d1 = .165, *C.DOORS_N
    D = Face(P, 'x', GLASS_Y, 1)
    glaze(D, 47.0, d0, z0, HEAD, 1, [2.62], set_=.05)
    glaze(D, d0, d1, z0, HEAD, 8, [2.62], set_=.05, doors=range(8), head=2.62)
    glaze(D, d1, 64.02, z0, HEAD, 7, [2.62], set_=.05)
    D.box(STONE, 47.0, 64.02, -.20, 0, -.05, z0)               # 门槛石
    D.box(DARK, 47.0, 64.02, -.16, -.02, HEAD, F2-.55)         # 门上封板
    E = Face(P, 'y', 47.0, 1)                                 # 西侧，隔着玻璃是餐厅
    e = C.YN-W
    glaze(E, -67.5, e, z0, HEAD, 5, [2.62], set_=.05)
    E.box(DARK, -67.8, -67.5, -.20, 0, z0, HEAD)
    E.box(DARK, GLASS_Y-.20, -67.8, -.20, 0, -.05, HEAD)
    E.box(STONE, -67.8, e, -W, 0, -.3, z0)
    E.box(DARK, GLASS_Y-.16, e, -W, 0, HEAD, F2-.021)
    # 门廊下的柱子和东边的短墙
    for x in (C.X['6'], C.X['7']):
        P.box(PALE, x-.30, x+.30, -61.24, -60.64, -.3, 3.97)
    P.box(PALE, 64.02, 64.199, STEP['foot'], -60.92, -.3, 3.97)
    P.box(PLASTER, 47.001, 64.019, GLASS_Y+.001, -60.95, SOFFIT, 4.0795)      # 平台吊顶
    make(P, 'SG_外立面_北面_一层入口', 'SG_外立面', (55, -66, 1.8), '在二层主入口正下方、门前是室外，是用户说明；外墙退到 y = -67.8 与 2026-10 餐厅照片的柱网反算相符',
         '四樘双开玻璃门和两边落地玻璃照二层推定；西侧玻璃、门槛石、平台吊顶、柱子粗细为推定', f'{SAID}；{HALL}；{K2.PLAN}')


def platform(log):
    P = Build()
    x0, x1 = PX
    y1 = -64.0
    t = .045
    P.box(CONCRETE, x0, 64.02, GLASS_Y, EDGE-.3, -.3, PLAT-t)       # 平台
    P.box(CONCRETE, 64.02, x1, y1, EDGE-.3, -.3, PLAT-t)
    n = P.tiles(GRANITE, [(x0, GLASS_Y), (64.02, GLASS_Y), (64.02, EDGE-.35), (x0, EDGE-.35)], (x0, EDGE-.35), (1, 0), 1.2, .6, PLAT-t, PLAT, .004)
    n += P.tiles(GRANITE, [(64.02, y1), (x1-.002, y1), (x1-.002, EDGE-.35), (64.02, EDGE-.35)], (x0, EDGE-.35), (1, 0), 1.2, .6, PLAT-t, PLAT, .004)
    P.box(STONE, x0, x1-.002, EDGE-.348, EDGE, -.3, PLAT)     # 台阶：每级一整条
    k = STEP['tread']
    for i in range(STEP['n']-1):
        P.box(STONE, x0+.001*(i+1), x1-.002-.001*(i+1), EDGE+.0005+k*(STEP['n']-2-i), EDGE+k*(STEP['n']-1-i), -.3, WALK+RISE*(i+1))
    make(P, 'SG_外立面_北面_一层门前平台与台阶', 'SG_外立面', (55, -64, 0), '3 号是室外平台、从走道上几级台阶到这里，是用户说明',
         f'三级、级高 {RISE:.3f} m、沿整条边做为推定；总高 {PLAT-WALK:.3f} m 由照片反算，误差约 0.1 m；铺地照食堂前走道', f'{SAID}；{K.NW}')
    log['平台铺地'], log['级高'] = n, round(RISE, 4)


def lamps(log):
    """平台顶上的吸顶圆灯，样子与楼梯间的相同。用户 2026-12-27 看草图后要求补。"""
    from math import cos, pi, sin
    P = Build()
    ring = lambda x, y, r: [(x+r*cos(2*pi*i/24), y+r*sin(2*pi*i/24)) for i in range(24)]
    for x, y in LAMPS:
        P.prism(K2.WHITEP, ring(x, y, .20), SOFFIT-.03, SOFFIT-.0005)
        P.prism(K2.LAMP, ring(x, y, .17), SOFFIT-.06, SOFFIT-.0305)
    make(P, 'SG_外立面_北面_一层门前平台灯', 'SG_外立面', (55.5, -65, SOFFIT), '平台要装灯是用户说明', '没有照片；样式照东北楼梯的吸顶灯，数量和间距约 3.2 m 为推定', '用户 2026-12-27（看草图后要求补）')
    log['平台灯'] = len(LAMPS)


def main():
    args = sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
    out = Path(args[0]).resolve() if args else OUT
    bpy.ops.wm.open_mainfile(filepath=str(BASE))
    for n in ('SG_外立面', 'SG_屋面', 'SG_结构', 'SG_走道', 'SG_附件', 'SG_室内'):
        K.COLL[n] = bpy.data.collections[n]
    patch()
    log = {}
    for f in (slab, wall, entrance, platform, lamps, K2.partitions, K2.floors):
        f(log)
        print('…', f.__name__, flush=True)
    s = bpy.context.scene
    s.name = f'食堂体育馆 {VERSION}'
    s['版本'] = f'{VERSION} | 外观、屋面、西侧走道；一、二层餐厅室内和四部楼梯；一层北入口'
    missing = (WANT | NEW)-{o.name for o in bpy.data.objects if REVIEW in o.keys()}
    assert not missing, missing
    dup = [m.name for m in bpy.data.materials if m.name[-4:-3] == '.' and m.name[-3:].isdigit()]
    assert not dup, dup
    print('LOG', log, flush=True)
    bpy.data.orphans_purge(do_recursive=True)
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(out), compress=True)
    print('SAVED', out, flush=True)


if __name__ == '__main__':
    main()
