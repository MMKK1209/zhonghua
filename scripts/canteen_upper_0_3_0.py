"""食堂 0.3.0 · 楼板和柱的改动、两部楼梯、三层其余房间、四层乒乓球室和过厅。由 canteen_0_3_0.py 调用。"""
from math import pi

import canteen_0_1_0 as K
import canteen_0_2_0 as K2
import canteen_0_3_0 as N
import canteen_halls_0_3_0 as H
import canteen_plan as C
import canteen_rooms_0_2_0 as R
from admin_0_1_0 import Face, rects
from canteen_0_1_0 import CONCRETE, DARK, PALE, PLASTER, STEEL, W
from canteen_0_2_0 import door
from canteen_halls_0_3_0 import CEIL3, CEIL4, CEIL4L, F3, F4, HYN, HYS, WELL1, WELL2
from canteen_0_3_0 import (BANNER, BLUEW, GREENF, GREY, LAMP, LEGR, LINEW, NET, ORANGEW, SCREEN, SLAT, TABLE, TILE, TRACKB, VOID, WHITEP, ceiling_lamps, disc, exit_sign, hole, make, odoor, room, skin, wall)
from stream_v6_9_2 import Build, cuts

F1, F2 = C.F1, C.F2
XM = C.XM
SPLIT = H.SPLIT_X


# ---------------------------------------------------------------- 结构
def structure(log):
    from canteen_0_2_1 import GLASS_Y
    P = Build()                                               # 楼板：一至三层与 0.2.1 相同
    a, b, n, s = C.XW+W, C.XE-W, C.YN-W, C.YS2+W
    x7 = C.X['7']
    for q in rects([(a, b, s, n)], [(46.70, 74.20, GLASS_Y-.13, n)]):
        P.box(CONCRETE, *q, -.15, F1-.02)
    P.box(CONCRETE, 64.32, b, GLASS_Y-.13, -64.30, -.15, F1-.02)
    P.box(CONCRETE, x7+W, b, C.YS+W, s, -.15, F1-.02)
    base = [(a, b, s, -67.62), (a, 46.7, -67.62, n), (x7+W, b, C.YS+W, s)]
    for q in rects(base, [(64.02, b, -67.62, -60), *R.WELLS['2F']]):
        P.box(CONCRETE, *q, F2-.55, F2-.02)
    P.box(CONCRETE, 64.32, b, -67.62, -64.3, F2-.55, F2-.02)
    up = [(C.XU+W, b, C.YS+W, C.YB-.05), (19.9, b, C.YB-.05, C.Y3-.21)]
    for q in rects(up, [(64.1, b, -64.0, -60), (19.0, 19.9, C.YR, C.YB), *R.WELLS['3F']]):
        P.box(CONCRETE, *q, F3-.55, F3-.02)
    P.box(CONCRETE, 64.32, 68.25, -63.98, -62.54, F3-.55, F3-.02)
    for q in rects([(C.XU+W, XM, C.YS+W, C.YR-W), (19.9, XM, C.YR-W, C.YN-.31)], [WELL1, WELL2]):       # 四层西条
        P.box(CONCRETE, *q, F4-.60, F4-.02)
    P.box(CONCRETE, XM+.301, b, -67.999, -61.26, F4-.60, F4-.02)               # 四层北条
    P.box(CONCRETE, XM+.301, 72.0, -61.2599, -60.72, 12.79, F4-.02)
    make(P, 'SG_结构_食堂_楼板', 'SG_结构', (47, -94, 6), '二层 4.500 有图；一层 ±0.000 = 25.75；楼梯洞口按二层平面；四层北条由大厅北墙的高窗和外立面的窗推出',
         '三层 9.00、四层 13.20（相对 ±0.000）由外窗高度推定；一层照二层', f'{N.PLAN}；{N.ARCH}；{N.SAID}')

    P = Build()
    k = 0
    big = {'1', '3', '8'}
    for i in '123467':
        for j in 'XWVUTSRQP':
            if j == 'P' and i in '4':
                continue
            u, v = (.50, .42) if i in big and j not in 'XP' else (.30, .30)
            x = C.X[i]+(.22 if i == '1' else 0)
            y = C.Y[j] if j != 'P' else C.Y['N']
            for z0, z1 in ((F1, F2-.55), (F2-.02, F3-.55)):
                if not (j == 'X' and i == '7' and z0 > 1):
                    P.box(PLASTER, x-u, x+u, y-v, y+v, z0, z1)
                    k += 1
    for j in 'WVUTSR':
        for z0, z1 in ((F1, F2-.55), (F2-.02, F3-.55)):
            P.box(PLASTER, 73.05, 74.05, C.Y[j]-.42, C.Y[j]+.42, z0, z1)
            k += 1
    for j in 'WVUTSRQ':
        for x, z0, z1 in ((19.70, F3-.02, F4-.60), (29.40, F3-.02, F4-.60), (19.70, F4-.02, 19.95)):
            P.box(PLASTER, x-.30, x+.30, C.Y[j]-.30, C.Y[j]+.30, z0, z1)
            k += 1
    P.box(PLASTER, 37.46, 38.06, -62.70, -62.10, F4-.02, 19.94)                # 四层过厅的柱子
    for x in (C.X['6'], C.X['7']):
        P.box(PALE, x-.45, x+.45, -61.4, -60.5, 3.97, 7.90)
    make(P, 'SG_结构_食堂_柱', 'SG_结构', (47, -94, 6), '一、二层柱位按二层平面；四层乒乓球室只有靠西墙一排柱子、过厅有一根柱子，见 2026-05、2026-09 照片', '三层柱位为推定；一层照二层', f'{N.PLAN}；{N.SUMMER}；{N.CLUBS}')
    log['食堂柱'] = k+3

    def pick(P, name, *a):                                    # 只取屋面这一个，去掉里面的大厅西墙
        if name != 'SG_屋面_大厅_锯齿屋面与梁':
            P.bm.free()
            return None
        P.bm.verts.ensure_lookup_table()
        seed = [v for v in P.bm.verts if abs(v.co.z-(F3-.6)) < 1e-4 and min(abs(v.co.x-XM), abs(v.co.x-XM-W)) < 1e-4]
        part, todo = set(seed), list(seed)
        while todo:
            for e in todo.pop().link_edges:
                for v in e.verts:
                    if v not in part:
                        part.add(v)
                        todo.append(v)
        assert len(part) == 8, len(part)
        for v in part:
            P.bm.verts.remove(v)
        return make(P, name, *a)
    K.make = pick
    K.roofs({})
    K.make = N.ORIG


def stairs(log):
    """H1、H2 接到四层，做法不变。"""
    for q in (R.H1, R.H2):
        q['tops'] = (F1, F2, F3, F4)

    def pick(P, name, *a, **k):
        if name.startswith('SG_3F_'):                         # 三层的墙和门在 floor3 里做
            P.bm.free()
            return None
        return make(P, name, *a, **k)
    K2.make = pick
    K2.stairs(log)


# ---------------------------------------------------------------- 三层
def floor3(log):
    z, top = F3, F4-.60
    lo = z-.019
    S, D = Build(), Build()                                   # 楼梯间
    d1, d2 = hole(-64.00, -62.25, z), hole(-124.55, -122.80, z)
    wall(S, 'x', -65.10, -64.90, 20.0, 29.68, lo, top)
    wall(S, 'y', *SPLIT, -64.90, -60.93, lo, top, [d1])
    wall(S, 'y', 20.60, 20.80, -64.90, -60.93, lo, top)
    wall(S, 'x', -121.75, -121.55, 20.6, 29.68, lo, top)
    wall(S, 'x', -126.10, -125.90, 20.6, 29.68, lo, top)
    wall(S, 'y', *SPLIT, -125.90, -121.75, lo, top, [d2])
    wall(S, 'y', 20.60, 20.80, -125.90, -121.75, lo, top)
    S.box(TILE, 27.00, 29.48, -64.90, -61.10, z-.0195, z)
    S.box(TILE, 26.75, 29.48, -125.90, -121.75, z-.0195, z)
    S.box(TILE, 64.32, 68.25, -63.98, -62.56, z-.0195, z)
    make(S, 'SG_3F_楼梯间墙', 'SG_室内', (25, -94, 10), '西北、西南两部楼梯到四层是用户说明，平面位置照二层', '三层没有平面，墙为推定', N.SAID)
    odoor(D, 'y', *SPLIT, -64.00, -62.25, z, 2, 1)
    odoor(D, 'y', *SPLIT, -124.55, -122.80, z, 2, 1)
    make(D, 'SG_3F_楼梯间门', 'SG_室内', (29.6, -94, 10), '位置照二层', '三层没有平面，门为推定；开着', N.SAID)

    P, D = Build(), Build()                                   # 隔墙
    gym, o1, o2 = (-80.90, -79.10), (-99.70, -98.60), (-112.60, -111.50)
    wall(P, 'y', *SPLIT, HYS-.249, -65.101, lo, top, [hole(*q, z) for q in (gym, o1, o2)])
    ends = (32.75, 34.55)
    wall(P, 'x', HYN, -68.0, 29.681, XM-.001, lo, top, [hole(*ends, z)])
    wall(P, 'x', HYS-.25, HYS, 29.681, XM-.001, lo, top, [hole(*ends, z)])
    wall(P, 'x', HYS-.25, HYS, 19.001, 29.479, lo, top)
    for y in (-92.80, -105.70):
        wall(P, 'x', y, y+.20, 19.001, 29.479, lo, top)
    c0, c1 = H.HALLWAY
    rooms = [(x0+.5, x0+1.55, x0, x1, n) for n, x0, x1 in H.S_ROOMS]
    wall(P, 'x', c0-.12, c0, 32.20, XM-.001, lo, top, [hole(*rooms[0][:2], z)])
    wall(P, 'x', c0-.12, c0, XM+.301, 74.099, lo, top, [hole(*r[:2], z) for r in rooms[1:]])
    wall(P, 'y', 32.08, 32.199, -127.899, c0, lo, top)
    for x0, x1 in ((46.40, 46.52), (54.90, 55.02), (63.90, 64.02)):
        wall(P, 'y', x0, x1, -127.899, c0-.121, lo, top)
    P.box(PLASTER, 19.001, 19.899, -68.225, -68.2005, lo, top)                # 盖住缩口处露进来的外墙端头
    east = (-63.80, -62.80)
    wall(P, 'y', 64.05, 64.25, -67.999, -62.52, lo, top, [hole(*east, z)])
    store = (65.60, 66.60)
    wall(P, 'x', -64.12, -64.0, 64.251, 74.099, lo, top, [hole(*store, z)])      # 东北角小间和楼梯洞之间
    room(P, 'SG_3F_隔墙', (40, -100, 10.5), '跑道和风雨操场之间是整面墙，健身房、办公室在跑道旁边，都是用户说明；南走道由 2025-04 照片里门后看到的走道推出', '三层没有平面，除大厅四周外各间的大小和门的位置为推定（用户 2026-12-28 看图21 同意）', N.SAID)
    odoor(D, 'y', *SPLIT, *gym, z, 2, -1)
    odoor(D, 'y', *SPLIT, *o1, z, 1, -1)
    odoor(D, 'y', *SPLIT, *o2, z, 1, -1)
    odoor(D, 'x', HYN, -68.0, *ends, z, 2, 1)
    odoor(D, 'x', HYS-.25, HYS, *ends, z, 2, -1)
    door(D, 'y', 64.05, 64.25, *east, z, 1)                   # 外面是露天的东北楼梯，关着
    door(D, 'x', -64.12, -64.0, *store, z, 1)
    for a, b, _, _, n in rooms:
        if n == '机房':
            door(D, 'x', c0-.12, c0, a, b, z, 1)
        else:
            odoor(D, 'x', c0-.12, c0, a, b, z, 1, -1)
    room(D, 'SG_3F_房间门', (40, -100, 10), '跑道的门开在南北两头，是用户说明', '其余门的位置和样式为推定；机房的门关着', N.SAID)

    P = Build()                                               # 地面
    x0, x1, y0, y1 = H.TRACK
    P.box(TRACKB, 29.681, XM-.001, y0+.001, y1-.001, z-.0195, z)
    xs = (29.681+XM)/2-H.LANES*H.LANE_W/2
    for i in range(H.LANES+1):
        P.box(LINEW, xs+H.LANE_W*i-.025, xs+H.LANE_W*i+.025, y0+.9, y1-.9, z+.0005, z+.003)
    for y in (y0+3.0, y1-3.0):                                # 起点线、终点线
        for i in range(H.LANES):
            P.box(LINEW, xs+H.LANE_W*i+.026, xs+H.LANE_W*(i+1)-.026, y-.025, y+.025, z+.0005, z+.003)
    room(P, 'SG_3F_室内跑道', (33.6, -93, z), '风雨操场旁边是蓝色室内跑道，是用户说明；设计说明里也写馆内有跑道', '没有照片：六道、道宽 1.22 m、南北向直道长约 50 m、颜色深浅都是推定（用户 2026-12-28 看图21 同意）', f'{N.SAID}；谷德项目页')
    P = Build()
    tile = rects([(29.681, 64.049, -67.999, -61.112), (19.001, 74.099, c0, HYS-.251), (29.681, 32.079, -127.899, c0), (19.001, 29.479, -118.40, -65.101), (64.251, 74.099, -67.999, -64.1205)],
                 [(XM, XM+.3, HYS-.2505, -68.0), (19.0, 29.48, -92.80, -92.60), (19.0, 29.48, -105.70, -105.50), (19.0, 19.9, C.YR, -65.0)])
    for q in tile+[(a, b, *H.S_ROOM_Y) for _, a, b in H.S_ROOMS]:
        P.box(TILE, *q, z-.0195, z)
    for a, b in (ends,):
        P.box(TILE, a, b, HYN, -68.0, z-.0195, z)
        P.box(TILE, a, b, HYS-.25, HYS, z-.0195, z)
    room(P, 'SG_3F_其余房间_地面', (47, -100, z), '范围同隔墙', '没有照片，灰地砖为推定', N.SAID)

    P, L = Build(), Build()                                   # 吊顶和灯
    ceil = [(29.681, XM-.001, HYS+.001, HYN-.001), (29.681, 64.049, -67.999, -61.112), (19.001, 74.099, c0+.001, HYS-.251), (29.681, 32.079, -127.899, c0), (19.901, 29.479, -92.599, -65.101), (19.001, 19.90, -92.599, C.YR-.31),
            (19.001, 29.479, -105.499, -92.801), (19.001, 29.479, -118.399, -105.701), *[(a+.001, b-.001, *H.S_ROOM_Y) for _, a, b in H.S_ROOMS], (64.251, 74.099, -67.999, -64.121)]
    for q in ceil:
        P.box(WHITEP, *q, CEIL3, CEIL3+.02)
    ceiling_lamps(L, [(33.64, y) for y in cuts(-116.4, -70.4, 3.3)], CEIL3, 1.2, .30)
    ceiling_lamps(L, [(x, -64.6) for x in cuts(31.5, 62.0, 3.4)]+[(x, -119.9) for x in cuts(21.5, 72.0, 3.6)]+[(30.9, -123.0), (30.9, -126.2)], CEIL3, .6, .6)
    ceiling_lamps(L, [(x, y) for x in (22.4, 26.4) for y in (*cuts(-90.6, -69.4, 3.5), -95.4, -98.7, -102.9, -108.4, -112.0, -115.7)], CEIL3, 1.2, .30)
    ceiling_lamps(L, [((a+b)/2+s, -124.6) for _, a, b in H.S_ROOMS for s in (-1.6, 1.6)], CEIL3, 1.2, .30)
    room(P, 'SG_3F_吊顶', (47, -100, CEIL3), '范围同隔墙', '没有照片，白色平顶、净高 3.05 m 为推定', N.SAID)
    room(L, 'SG_3F_灯', (47, -100, CEIL3), '范围同隔墙', '没有照片，灯为推定', N.SAID)

    P = Build()                                               # 南走道的蓝墙和橙墙裙
    ds = [hole(a, b, z) for a, b in (*H.S_DOORS, ends)]
    dn = [hole(*r[:2], z) for r in rooms]
    for y, s, hs, runs in ((HYS-.25, -1, ds, ((29.70, XM-.002), (XM+.302, 74.09))), (c0, 1, dn, ((32.21, XM-.002), (XM+.302, 74.09)))):
        for a, b in runs:
            skin(P, ORANGEW, 'x', y, s, a, b, z+.0005, z+1.20, hs, t=.012, d=.001)
            skin(P, BLUEW, 'x', y, s, a, b, z+1.2005, CEIL3-.001, hs, t=.012, d=.001)
    room(P, 'SG_3F_南走道_墙面', (55, -120, 10.5), '从大屏两侧的门看进去是蓝色墙、下半截橙色，2025-04 照片', '橙色高 1.2 m 为估读', N.LESSON)


# ---------------------------------------------------------------- 四层
def rainbow(P):
    """彩虹腿乒乓球台，长边沿 x。"""
    a, b = 1.37, .7625
    P.box(SCREEN, -a, a, -b, b, .695, .7445)
    P.box(TABLE, -a+.001, a-.001, -b+.001, b-.001, .7450, .760)
    t = .7603
    for q in ((-a+.002, a-.002, -b+.002, -b+.022), (-a+.002, a-.002, b-.022, b-.002), (-a+.002, -a+.022, -b+.0225, b-.0225), (a-.022, a-.002, -b+.0225, b-.0225), (-a+.0225, a-.0225, -.0015, .0015)):
        P.box(LINEW, *q, t, t+.0008)
    n = 12
    f = lambda s: (1.10*s, .66*(1-abs(s)**2.3), .30+.22*abs(s)**3)               # 中间高、两脚落地，脚处变宽
    pts = [f(-1+2*i/n) for i in range(n+1)]
    for p, q in zip(pts, pts[1:]):
        low = [(p[0], -p[2], p[1]), (q[0], -q[2], q[1]), (q[0], q[2], q[1]), (p[0], p[2], p[1])]
        P.solid(LEGR, [(x, y, z+.002) for x, y, z in low], [(x, y, z+.034) for x, y, z in low])
    P.box(SCREEN, -.62, .62, -.28, .28, .655, .6945)
    P.box(NET, -.004, .004, -.90, .90, .775, .905)
    P.box(LINEW, -.006, .006, -.90, .90, .9055, .915)
    for s in (-1, 1):
        P.box(SCREEN, -.015, .015, min(s*.901, s*.925), max(s*.901, s*.925), .70, .918)
        P.box(SCREEN, -.025, .025, min(s*.7630, s*.9005), max(s*.7630, s*.9005), .705, .740)


def barrier(P):
    """蓝色布挡板，长 1.40 m，正面朝 ±y。"""
    P.box(BANNER, -.70, .70, -.006, .006, .06, .76)
    for x in (-.69, 0, .69):
        P.box(SCREEN, x-.008, x+.008, .0065, .0205, .03, .75)
    for x in (-.55, .55):
        P.box(SCREEN, x-.012, x+.012, -.16, .16, .0005, .0295)
        P.box(SCREEN, x-.010, x+.010, .0065, .024, .030, .0595)
    for s in (-1, 1):                                         # 校徽只做白色圆环
        disc(P, LINEW, (-.38, s*(.0065 if s < 0 else .0065), .43), (0, s), .13, 0, .0012, 24)
        disc(P, BANNER, (-.38, s*.0065, .43), (0, s), .095, .0014, .0024, 24)


def floor4(log):
    z, lo, top = F4, F4-.019, 19.94
    x0, x1, y0, y1 = H.PP
    P, D = Build(), Build()
    dn, ds = hole(-64.00, -62.25, z), hole(-124.55, -122.80, z)
    plant = (27.15, 28.95)
    wall(P, 'x', -65.10, -64.90, 20.0, 29.479, lo, top)       # 西北：楼梯间、空调机房
    wall(P, 'y', *SPLIT, -68.299, -60.93, lo, top, [dn])
    wall(P, 'y', 20.60, 20.80, -64.90, -60.93, lo, top)
    wall(P, 'x', -68.30, y1, 19.001, 29.479, lo, top, [hole(*plant, z)])
    small = [(25.70, 26.70), (28.20, 29.20)]                  # 南端：两间小房间、凹进去的一块、楼梯间
    rx0, rx1, ry0, ry1 = H.RECESS
    gate = (31.10, 32.60)
    wall(P, 'x', y0-.25, y0, 19.001, rx0, lo, top, [hole(*q, z) for q in small])
    wall(P, 'y', rx0-.20, rx0, ry0-.20, y0-.251, lo, top)
    wall(P, 'x', ry0-.20, ry0, rx0, XM-.001, lo, top, [(*gate, lo-1, z+2.40)])
    wall(P, 'x', -121.75, -121.55, 19.001, rx0-.201, lo, top)
    wall(P, 'y', *SPLIT, -125.90, -121.751, lo, top, [ds])
    wall(P, 'x', -126.10, -125.90, 20.6, 29.68, lo, top)
    wall(P, 'y', 20.60, 20.80, -125.90, -121.751, lo, top)
    wins = [(a, b, *H.PP_WIN_Z) for a, b in H.PP_WIN]         # 西墙内衬：矮窗以外都是白墙（用户说明）
    wall(P, 'y', 19.002, x0, y0, -68.301, lo, CEIL4+.40, wins)
    room(P, 'SG_4F_隔墙', (30, -94, 15), '乒乓球室在四层是用户说明；空调机房、南端两扇门和凹进去的一块见 2026-05、2026-09 照片；西侧矮窗与外立面藕红窗框上排的窗对齐', '南端各间的大小为推定', f'{N.SAID}；{N.CLUBS}；{N.SUMMER}')
    odoor(D, 'y', *SPLIT, -64.00, -62.25, z, 2, 1)
    odoor(D, 'y', *SPLIT, -124.55, -122.80, z, 2, 1)
    door(D, 'x', -68.30, y1, *plant, z, 2)
    for q in small:
        door(D, 'x', y0-.25, y0, *q, z, 1)
    for i in range(7):                                        # 收拢的折叠铁门
        x = gate[0]+.02+.05*i
        D.box(WHITEP, x, x+.022, ry0-.115, ry0-.085, z+.02, z+2.35)
    D.box(WHITEP, gate[0]+.001, gate[1]-.001, ry0-.13, ry0-.07, z+2.351, z+2.395)
    room(D, 'SG_4F_门', (30, -94, 14.4), '空调机房双扇门、南端两扇单门、折叠铁门见 2026-05、2026-09 照片', '楼梯间的门为推定；铁门画成收拢', f'{N.SUMMER}；{N.CLUBS}')

    P = Build()                                               # 灰墙裙、蓝墙、窗框和栏杆、风管
    h = z+H.DADO
    g = GREY
    skin(P, g, 'y', XM, -1, y0+.013, -68.02, z+.0005, h, t=.012, d=.0005)
    skin(P, g, 'y', XM, -1, ry0+.013, y0-.001, z+.0005, h, t=.012, d=.0005)
    skin(P, g, 'y', x0, 1, y0+.013, -68.313, z+.0005, h, wins, t=.012, d=.0005)
    skin(P, g, 'x', y0, 1, x0+.013, rx0-.001, z+.0005, h, [hole(*q, z) for q in small], t=.012, d=.0005)
    skin(P, g, 'x', ry0, 1, rx0+.013, XM-.013, z+.0005, h, [(*gate, z-1, z+2.4)], t=.012, d=.0005)
    skin(P, g, 'y', rx0, 1, ry0+.013, y0+.012, z+.0005, h, t=.012, d=.0005)
    skin(P, g, 'x', -68.30, -1, x0+.013, 29.68, z+.0005, h, [hole(*plant, z)], t=.012, d=.0005)
    skin(P, g, 'y', SPLIT[1], 1, -68.312, -60.95, z+.0005, h, [dn], t=.012, d=.0005)
    skin(P, BLUEW, 'y', SPLIT[1], 1, -68.312, -60.95, h+.0005, CEIL4L-.001, [dn], t=.008, d=.0005)
    for j in 'WVUTSRQ':
        y = C.Y[j]
        for q in ((20.0005, 20.012, y-.30, y+.30), (x0+.013, 20.0, y-.312, y-.3005), (x0+.013, 20.0, y+.3005, y+.312)):
            if q[2] > y0+.014:
                P.box(g, *q, z+.0005, h)
    F = Face(P, 'y', x0, 1)
    for a, b, c, d in wins:
        for q in ((a, a+.04, c, d), (b-.04, b, c, d), (a+.04, b-.04, c, c+.04), (a+.04, b-.04, d-.04, d)):
            F.box(DARK, q[0], q[1], -.05, .016, q[2], q[3])
        P.tube(STEEL, [(x0+.07, a+.02, d-.10), (x0+.07, b-.02, d-.10)], .018, 8)
        for y in cuts(a+.03, b-.03, .13):
            P.box(STEEL, x0+.062, x0+.078, y-.006, y+.006, c-.05, d-.115)
        for y in (a+.10, b-.10):
            P.box(STEEL, x0+.0125, x0+.0615, y-.012, y+.012, c-.045, c-.02)
        P.box(STEEL, x0+.058, x0+.082, a+.02, b-.02, c-.075, c-.0505)
    for y in cuts(-112.0, -74.0, 7.6):                        # 东墙上的风管弯头
        P.solid(WHITEP, [(XM-.001, y-.45, CEIL4-.62), (XM-.001, y+.45, CEIL4-.62), (XM-.001, y+.45, CEIL4-.002), (XM-.001, y-.45, CEIL4-.002)],
                [(XM-.55, y-.45, CEIL4-.30), (XM-.55, y+.45, CEIL4-.30), (XM-.55, y+.45, CEIL4-.002), (XM-.55, y-.45, CEIL4-.002)])
    for y in (-78.0, -96.0, -110.0):
        exit_sign(P, 'y', XM-.013, -1, y, z+.40)
    room(P, 'SG_4F_墙裙与窗', (30, -94, 14.5), '灰色墙裙高 1.50 m、白墙、矮窗前的不锈钢栏杆、东墙上的风管，照片清楚；过厅转角的墙是蓝色', '风管的间距为估读', f'{N.CLUBS}；{N.SUMMER}；{N.SAID}')

    P = Build()                                               # 地面
    for q in ((x0+.001, XM-.001, y0+.001, -68.301), (rx0+.001, XM-.001, ry0+.001, y0+.0005)):
        P.box(GREENF, *q, z-.0195, z)
    T = Build()
    for q in rects([(29.681, 74.099, -67.999, -60.73), (29.681, XM-.001, -68.3005, -67.999)], [(37.461, 38.059, -62.699, -62.101)]):
        T.box(TILE, *q, z-.0195, z)
    for q in ((27.0, 29.479, -64.90, -61.10), (26.75, 29.479, -125.90, -121.751), (29.681, XM-.001, -127.899, ry0-.201), (gate[0], gate[1], ry0-.20, ry0), (19.901, 29.479, -68.099, -65.101)):
        T.box(TILE, *q, z-.0195, z)
    room(P, 'SG_4F_乒乓球室_绿色地胶', (28, -94, z), '绿色地胶，照片清楚', '没有做接缝', N.CLUBS)
    room(T, 'SG_4F_其余地面', (45, -80, z), '范围同隔墙', '过厅地面照片里被挡住，灰地砖为推定', N.SAID)

    P, B, L = Build(), Build(), Build()                       # 吊顶
    n, step = 0, .20
    for j in range(int(ry0/step)-1, int(-68.3/step)+1):
        y = j*step
        if not ry0+.05 < y < -68.35:
            continue
        a = rx0+.02 if y < y0+.05 else x0+.02
        if y < y0+.05 and y > y0-.05:
            continue
        if any(abs(y-C.Y[k]) < .345 for k in 'WVUTSRQ') and y > y0:
            a = 20.03
        P.box(SLAT, a, XM-.003, y-.035, y+.035, CEIL4, CEIL4+.10)
        n += 1
    log['四层格栅'] = n
    B.box(VOID, x0+.001, XM-.002, y0+.001, -68.301, CEIL4+.42, CEIL4+.44)
    B.box(VOID, rx0+.001, XM-.002, ry0+.001, y0, CEIL4+.42, CEIL4+.44)
    B.box(WHITEP, 29.689, XM, -68.3005, -60.99, CEIL4L, CEIL4L+.02)
    B.box(WHITEP, XM+.0005, 74.099, -67.999, -60.99, CEIL4L, CEIL4L+.02)
    B.box(WHITEP, 29.689, XM-.002, -68.335, -68.301, CEIL4-.01, CEIL4+.43)       # 两种吊顶之间的收边
    B.box(DARK, 36.955, 37.465, -60.725, -60.503, F4+.0005, 19.90)               # 玻璃和藕红框之间的侧缝
    B.box(DARK, 73.135, 73.565, -60.725, -60.503, F4+.0005, 19.90)
    B.box(DARK, 19.55, 73.55, -60.985, -60.96, CEIL4L+.0205, 19.92)              # 玻璃后面挡住吊顶空腔
    for a, b, c, d in ((20.81, 29.47, -64.89, -60.99), (20.81, 29.47, -125.89, -121.76), (29.69, XM-.002, -127.89, ry0-.202)):
        B.box(WHITEP, a, b, c, d, CEIL4L, CEIL4L+.02)
    k = 0
    for x in H.LAMPS4:
        for y in cuts(-116.7, -70.3, 2.6):
            y = round((y-.1)/step)*step+.1
            L.box(WHITEP, x-.61, x+.61, y-.06, y+.06, CEIL4-.004, CEIL4+.06)
            L.box(LAMP, x-.60, x+.60, y-.052, y+.052, CEIL4-.010, CEIL4-.0045)
            k += 1
    log['四层条形灯'] = k
    ceiling_lamps(L, [(x, y) for x in (31.6, 35.0, *cuts(41.0, 71.0, 4.3)) for y in (-66.2, -63.2)]+[(28.2, -63.0), (28.2, -123.7), (33.5, -124.4)], CEIL4L, .6, .6)
    room(P, 'SG_4F_乒乓球室_格栅吊顶', (28, -94, CEIL4), '浅灰条形格栅、东西向，照片清楚；净高 3.90 m 由照片反算', '条宽 0.07 m、中距 0.20 m 为估计', N.CLUBS)
    room(B, 'SG_4F_平顶与空腔', (45, -80, CEIL4L), '过厅是白色平顶，照片清楚', '净高 4.0 m 为估读', N.SUMMER)
    room(L, 'SG_4F_灯', (40, -90, CEIL4), '三排条形灯，过厅是方灯，照片清楚；三排的位置由照片反算', '灯的纵向间距 2.6 m 由照片反算，误差约 0.3 m', f'{N.CLUBS}；{N.SUMMER}')

    Q = Build()                                               # 球台和挡板
    rainbow(Q)
    m = N.asset('场馆_乒乓球台', Q)
    col = N.group('SG_4F_乒乓球室_球台')
    i = 0
    for x in H.TABLE_X:
        for j in range(H.TABLE_N):
            i += 1
            N.place(m, f'SG_4F_乒乓球室_球台_{i:02}', x, H.TABLE_Y[0]+H.TABLE_Y[1]*j, z, 0., '两列、长边东西向、红色彩虹腿，照片清楚；两列的东西位置由照片反算', '数量按用户 2026-12-28 同意的 22 张，间距按房间长度排匀；照片里排得更密，每列约 14 张', f'{N.CLUBS}；{N.SUMMER}；{N.SAID}', col)
    Q = Build()
    barrier(Q)
    m = N.asset('场馆_蓝色挡板', Q)
    col = N.group('SG_4F_乒乓球室_挡板')
    ys = [y for y in cuts(-116.2, -71.0, 1.43) if not -96.2 < y < -92.5]
    for i, y in enumerate(ys, 1):
        N.place(m, f'SG_4F_乒乓球室_挡板_{i:02}', H.BARRIER_X, y, z, pi/2, '两列球台之间一排蓝色挡板，照片清楚', '中间留的缺口为推定；上面的校名没有做', N.CLUBS, col)
    log['球台'], log['挡板'] = H.TABLE_N*2, len(ys)
