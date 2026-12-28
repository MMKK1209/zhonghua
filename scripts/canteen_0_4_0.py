"""食堂体育馆单体 0.4.0：从 0.3.0 增量。羽毛球馆按用户标注改布置，补完整栋其余房间。

blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P scripts/canteen_0_4_0.py [-- 输出.blend]

数据在 canteen_halls_0_4_0.py。用户 2026-12-28 批准：
羽毛球馆按图24（11 片球场、篮球场右移、看台收起）；厨房、卫生间、更衣室做出房间、设备留空；教师餐厅放桌椅；机房放简单设备；馆下三间保留门面、内部留空。
"""
from math import cos, pi, sin
from pathlib import Path
import sys

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent))
import canteen_0_1_0 as K
import canteen_0_2_0 as K2
import canteen_0_2_1 as Q
import canteen_0_3_0 as N
sys.modules['canteen_0_3_0'] = N
import canteen_gym_0_3_0 as B3
import canteen_halls_0_3_0 as H
import canteen_halls_0_4_0 as D
import canteen_plan as C
import canteen_rooms_0_2_0 as R
import stream_v6_9_2 as V
from admin_0_1_0 import Face
from canteen_0_1_0 import CONCRETE, DARK, GLASS, PALE, PLASTER, RED, STEEL
from canteen_0_3_0 import BANNER, GREENM, GREY, LAMP, LINEK, LINEW, ORANGE, SCREEN, SEATB, TILE, WHITEP, ceiling_lamps, hole, odoor, round_, skin, wall
from canteen_halls_0_3_0 import F3, F4, FC, ZT
from stream_v6_9_2 import Build, cuts

ROOT = Path(__file__).resolve().parents[1]
BASE, OUT = ROOT/'models/blender/Canteen_0_3_0.blend', ROOT/'models/blender/Canteen_0_4_0.blend'
VERSION, TAG, REVIEW = '0.4.0', '食堂体育馆 0.4.0', '食堂 0.4.0 复核'
SAID = '用户 2026-12-28（图 24）'
EMPTY = '用户 2026-12-28：做出房间，设备留空'
SOUTHP = f'{K.G}cg10（2026-09）'
WHITET, ROUND = 'SG_瓷砖_厨卫白墙砖', 'SG_木饰面_圆桌面'

WANT = {'SG_2F_羽毛球馆_绿色地胶': '按图24 加球场', 'SG_2F_羽毛球馆_羽毛球场线': '六片改十一片', 'SG_2F_羽毛球馆_篮球场线': '往右移，宽度改成 15 m',
        'SG_1F_室内门': '改成开着，能进房间', 'SG_2F_室内门': '改成开着，能进房间', 'SG_3F_房间门': '机房的门改成开着', 'SG_4F_门': '空调机房的门改成开着',
        'SG_2F_门厅_端墙后楼梯': '更衣室的门拆出来单做', 'SG_外立面_训练馆_西墙与窗': '下半截给馆下房间开洞', 'SG_走道_训练馆下深红百叶与门': '门面不变，后面的封板开门洞，白门改成开着'}
MOVED = ('SG_2F_羽毛球馆_羽毛球网_', 'SG_2F_羽毛球馆_篮球架_', 'SG_2F_羽毛球馆_看台_')


def materials():
    def new(name, colour, rough, note, todo):
        m = bpy.data.materials.new(name)
        m.use_nodes = True
        p = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
        p.inputs['Base Color'].default_value, p.inputs['Roughness'].default_value = (*colour, 1), rough
        m.diffuse_color, m.roughness = (*colour, 1), rough
        m['依据'], m['未核实'] = note, todo
        return m, p
    m, p = new(WHITET, (.70, .71, .70), .25, EMPTY, '没有照片，砖 0.30 × 0.60 m 为推定，没有引擎贴图')
    nt = m.node_tree
    uv, s, q, bump = (nt.nodes.new('ShaderNode'+k) for k in ('UVMap', 'Mapping', 'TexBrick', 'Bump'))
    uv.uv_map = V.UV
    s.inputs['Scale'].default_value = (V.PITCH,)*3
    for k, v in (('Color1', (.72, .73, .72, 1)), ('Color2', (.68, .69, .68, 1)), ('Mortar', (.42, .42, .41, 1)), ('Scale', 1.), ('Mortar Size', .0015), ('Mortar Smooth', .1), ('Brick Width', .30), ('Row Height', .60)):
        q.inputs[k].default_value = v
    q.offset = 0.
    bump.inputs['Strength'].default_value, bump.inputs['Distance'].default_value, bump.invert = .2, .002, True
    for a, b in ((uv.outputs[0], s.inputs[0]), (s.outputs[0], q.inputs[0]), (q.outputs[0], p.inputs['Base Color']), (q.outputs[1], bump.inputs['Height']), (bump.outputs[0], p.inputs['Normal'])):
        nt.links.new(a, b)
    new(ROUND, (.33, .19, .10), .4, '没有照片', '颜色为推定，没有引擎贴图')


def parts(bm):
    """网格里的连通块。"""
    left, out = set(bm.verts), []
    while left:
        todo, got = [left.pop()], []
        while todo:
            v = todo.pop()
            got.append(v)
            for e in v.link_edges:
                for w in e.verts:
                    if w in left:
                        left.discard(w)
                        todo.append(w)
        out.append(got)
    return out


# ---------------------------------------------------------------- 羽毛球馆的布置
def court_lines(L, x, y, axis, t, w=.04):
    """标准双打场，中心 (x, y)，长边沿 axis。"""
    put = (lambda s0, s1, l0, l1: L.box(LINEW, x+s0, x+s1, y+l0, y+l1, t, t+.002)) if axis == 'y' else (lambda s0, s1, l0, l1: L.box(LINEW, x+l0, x+l1, y+s0, y+s1, t, t+.002))
    a, b = D.CW/2, D.CL/2
    for s in (-1, 1):
        put(-a, a, *sorted((s*b, s*(b-w))))                   # 端线
        put(*sorted((s*a, s*(a-w))), -b+w, b-w)               # 双打边线
        put(*sorted((s*(a-.46), s*(a-.46-w))), -b+w, b-w)     # 单打边线
        for h in (s*(1.98+w/2), s*(b-.76)):                   # 前发球线、双打后发球线
            for u, v in ((-a+w, -a+.46), (-a+.46+w, a-.46-w), (a-.46, a-w)):
                put(u, v, h-w/2, h+w/2)
        put(-w/2, w/2, *sorted((s*(1.98+w), s*(b-.76-w/2))))  # 中线
        put(-w/2, w/2, *sorted((s*(b-.76+w/2), s*(b-w))))


def stand(length):
    """收起来的看台：五层叠在一起，靠墙一边 y = 0，正面朝 +y。"""
    P = Build()
    n, h = 5, .30
    for i in range(n):
        top, y1 = h*(n-i), D.STAND_DEPTH-.035*(n-1-i)
        P.box(WHITEP, -length/2, length/2, .001, y1, top-.045, top)
        P.box(SCREEN, -length/2+.02, length/2-.02, .02, y1-.03, .001 if i == n-1 else top-h+.0005, top-.0455)
        P.box(SEATB, -length/2+.06, length/2-.06, y1-.0295, y1-.012, top-.215, top-.075)       # 折叠的椅背露出一条
    m = max(2, round(length/2.5))
    for i in range(m+1):                                      # 立缝
        x = -length/2+.03+(length-.06)*i/m
        P.box(SCREEN, x-.012, x+.012, D.STAND_DEPTH-.0295, D.STAND_DEPTH-.004, .02, h-.0455)
    return P


def gym(log):
    old = [o for o in bpy.data.objects if o.name.startswith(MOVED)]
    me = {o.data for o in old}
    for o in old:
        bpy.data.objects.remove(o)
    for m in me:
        assert m.users == 0, m.name
        bpy.data.meshes.remove(m)
    P, L, K_ = Build(), Build(), Build()
    for a, b, c, d in D.MATS:
        P.box(GREENM, a, b, c, d, ZT+.0005, ZT+.006)
    for _, x, y, axis, _ in D.COURTS:
        court_lines(L, x, y, axis, ZT+.0065)
    N.basketball(K_, LINEK, *D.BASKET, ZT+.0005, 'y')
    N.room(P, 'SG_2F_羽毛球馆_绿色地胶', (43, -149, ZT), '地胶范围按图24；拼缝露出木地板，2026-05、2026-09 照片清楚', '7、8 号一条的西边线没有照片，按列距推定', f'{SAID}；{N.SUMMER}；{SOUTHP}')
    N.room(L, 'SG_2F_羽毛球馆_羽毛球场线', (43, -149, ZT), '十一片，都是标准双打场 13.40 × 6.10 m；1 至 3 号和 9 至 11 号由照片反算，7、8 号是用户说明', '4 至 6 号的南北位置、7 和 8 号的东西位置为推定', f'{SAID}；{N.SUMMER}；{SOUTHP}')
    N.room(K_, 'SG_2F_羽毛球馆_篮球场线', (63.6, -149.4, ZT), '在馆东边，南北向；用户 2026-12-28 要求往右移', '宽 15 m；南边有柱子，长只能做 25.3 m，位置为推定', f'{SAID}；{N.SUMMER}')
    P = Build()
    B3.hoop(P)
    m = N.asset('场馆_篮球架', P)
    cx = (D.BASKET[0]+D.BASKET[1])/2
    for n, y, a in (('南', D.BASKET[2], 0.), ('北', D.BASKET[3], pi)):
        N.place(m, f'SG_2F_羽毛球馆_篮球架_{n}', cx, y, ZT, a, '绿色移动篮球架，照片清楚；位置跟着球场', '尺寸按标准篮球架', f'{SAID}；{N.SUMMER}')
    ms = {}
    for key, mat in (('橙', ORANGE), ('蓝', SEATB)):
        P = Build()
        B3.net(mat)(P)
        ms[key] = N.asset(f'场馆_羽毛球网_{key}', P)
    col = bpy.data.collections['SG_2F_羽毛球馆_球网']
    for n, x, y, axis, key in D.COURTS:
        N.place(ms[key], f'SG_2F_羽毛球馆_羽毛球网_{int(n):02}', x, y, ZT+.006, 0. if axis == 'y' else pi/2, f'{n} 号场，编号见图24', '4 至 8 号的网柱颜色为推定', f'{SAID}；{N.SUMMER}；{SOUTHP}', col)
    col = bpy.data.collections['SG_2F_羽毛球馆_看台']
    for i, (side, a, b) in enumerate(H.STANDS, 1):
        m = N.asset(f'场馆_收起的看台_{i}', stand(b-a))
        x, t = (B3.XL+H.REACH+.08, -pi/2) if side == 'W' else (B3.XR-H.REACH-.08, pi/2)
        N.place(m, f'SG_2F_羽毛球馆_看台_{i}', x, (a+b)/2, ZT, t, '四段伸缩看台全部收起，是用户说明；范围同 0.3.0', '收起后进深 0.92 m、正面样式为推定', SAID, col)
    log['羽毛球场'] = len(D.COURTS)


# ---------------------------------------------------------------- 一、二层的房间
def depth(axis, p, a, b, s):
    """门的一侧有多深的房间。"""
    q = (a+b)/2
    for _, (x0, x1, y0, y1), _ in D.ROOMS+[('教师餐厅', r, '平') for r in R.TEACHER]:
        u, v, lo, hi = (x0, x1, y0, y1) if axis == 'x' else (y0, y1, x0, x1)
        if u-.1 < q < v+.1 and lo-.3 < p+s*.6 < hi+.3:
            return hi-lo
    return 0.


def rooms(log):
    n = 0
    for lv in ('1F', '2F'):
        z, c = R.FLOOR[lv], R.CEIL[lv]
        G = Build()
        for axis, (c0, c1), _, _, ds, side in R.walls(lv):
            for a, b, k in ds:
                s = {'hi': -1, 'lo': 1}.get(side) or (1 if depth(axis, c1, a, b, 1) >= depth(axis, c0, a, b, -1) else -1)
                odoor(G, axis, c0, c1, a, b, z, k, s)
                n += 1
        N.room(G, f'SG_{lv}_室内门', (47, -100, z+1), '门的位置和扇数按二层平面'+('；新风机房朝餐厅的门按 2026-10-30 照片' if lv == '1F' else ''), '门高 2.10 m、样式和开启方向为推定；都开着，方便进出', f'{N.PLAN}；{K.G}rs01')
        T, L = Build(), Build()
        win = [w[:4] for w in C.E_WIN] if lv == '2F' else [(-109.9, -106.7, .6, 1.95), (-106.05, -105.1, .0, 2.1), (-113.5, -112.4, .6, 1.95)]
        for name, (x0, x1, y0, y1), kind in D.ROOMS:
            if kind in D.TILED:
                for axis, p, s, u, v in (('x', y0, 1, x0, x1), ('x', y1, -1, x0, x1), ('y', x0, 1, y0, y1), ('y', x1, -1, y0, y1)):
                    hs = [hole(a, b, z) for ax, (c0, c1), _, _, ds, _ in R.walls(lv) if ax == axis and min(abs(c0-p), abs(c1-p)) < .02 for a, b, _ in ds]
                    if axis == 'y' and p > 74:
                        hs += win
                    e = .0092 if axis == 'x' else .001                # 转角处让开相邻一面的厚度
                    skin(T, WHITET, axis, p, s, u+e, v-e, z+.0005, c-.001, hs, t=.008, d=.0005)
            nx, ny = max(1, round((x1-x0)/3.4)), max(1, round((y1-y0)/3.4))
            ceiling_lamps(L, [(x0+(x1-x0)*(i+.5)/nx, y0+(y1-y0)*(j+.5)/ny) for i in range(nx) for j in range(ny)], c, 1.2 if x1-x0 > 2.4 else .6, .30)
        ceiling_lamps(L, [(60.0, -117.3), (68.9, -116.4), (72.6, -117.0), (72.6, -121.0)], c, .6, .6)
        N.room(T, f'SG_{lv}_厨卫_白墙砖', (58, -100, z+1), '范围按二层平面', '没有照片，墙砖贴到顶为推定', f'{N.PLAN}；{EMPTY}')
        N.room(L, f'SG_{lv}_其余房间_灯', (58, -100, c), '范围按二层平面', '没有照片，灯为推定', f'{N.PLAN}；{EMPTY}')
    log['一二层的门'] = n


def dining():
    """教师餐厅的圆桌，八把椅子。原点在桌子中心的地面。"""
    P = Build()
    round_(P, ROUND, 0, 0, .75, .72, .75, 32)
    round_(P, SCREEN, 0, 0, .06, .0305, .7195, 12)
    round_(P, SCREEN, 0, 0, .32, .001, .03, 20)
    for i in range(8):
        a = 2*pi*i/8+pi/8
        u, v = (cos(a), sin(a)), (-sin(a), cos(a))
        at = lambda d, t, h: (u[0]*d+v[0]*t, u[1]*d+v[1]*t, h)
        slab = lambda mat, d0, d1, w, z0, z1: P.solid(mat, [at(d0, -w, z0), at(d1, -w, z0), at(d1, w, z0), at(d0, w, z0)], [at(d0, -w, z1), at(d1, -w, z1), at(d1, w, z1), at(d0, w, z1)])
        slab(ROUND, .80, 1.20, .20, .435, .455)
        P.solid(ROUND, [at(1.17, -.19, .50), at(1.19, -.19, .50), at(1.19, .19, .50), at(1.17, .19, .50)], [at(1.24, -.19, .88), at(1.26, -.19, .88), at(1.26, .19, .88), at(1.24, .19, .88)])
        for d in (.83, 1.17):
            for t in (-.17, .17):
                slab_ = [at(d-.012, t-.012, .001), at(d+.012, t-.012, .001), at(d+.012, t+.012, .001), at(d-.012, t+.012, .001)]
                P.solid(SCREEN, slab_, [(x, y, .4345) for x, y, _ in slab_])
        for t in (-.15, .15):
            P.tube(SCREEN, [at(1.175, t, .4555), at(1.182, t, .53)], .009, 6)
    return P


def plant(log):
    """教师餐厅的桌椅、各层机房的设备。"""
    m = N.asset('教师餐厅_圆桌椅', dining())
    k = 0
    for lv in ('1F', '2F'):
        col = N.group(f'SG_{lv}_教师餐厅_桌椅')
        for i, (x, y) in enumerate(D.TABLES, 1):
            N.place(m, f'SG_{lv}_教师餐厅_圆桌_{i}', x, y, R.FLOOR[lv]+.0005, 0., '用户 2026-12-28 同意按教师餐厅放圆桌椅', '没有照片，桌椅样式、数量和位置都是推定', f'{N.PLAN}；{SAID}', col)
            k += 1
    log['圆桌'] = k
    top = {'1F': R.CEIL['1F'], '2F': R.CEIL['2F'], '3F': H.CEIL3, '4F': H.CEIL4L}
    base = {'1F': C.F1, '2F': C.F2, '3F': F3, '4F': F4}
    for lv in ('1F', '2F', '3F', '4F'):
        P = Build()
        z, c = base[lv], top[lv]
        for l, kind, x, y, r in D.PLANT:
            if l != lv:
                continue
            f = [lambda u, v: (x+u, y+v), lambda u, v: (x-v, y+u), lambda u, v: (x-u, y-v), lambda u, v: (x+v, y-u)][r]

            def box(mat, u0, u1, v0, v1, z0, z1):
                a, b = f(u0, v0), f(u1, v1)
                P.box(mat, min(a[0], b[0]), max(a[0], b[0]), min(a[1], b[1]), max(a[1], b[1]), z0, z1)
            if kind == '风机箱':
                box(DARK, -1.15, 1.15, -.58, .58, z+.001, z+.12)
                box(WHITEP, -1.10, 1.10, -.55, .55, z+.1205, z+1.60)
                for u in (-.36, .36):
                    box(GREY, u-.008, u+.008, -.556, .556, z+.13, z+1.59)
                for u in (-.75, 0, .75):
                    box(SCREEN, u-.05, u+.05, -.575, -.5505, z+.80, z+.83)
                box(STEEL, .45, 1.0, -.28, .28, z+1.6005, c-.0005)
                box(STEEL, -1.0, -.45, -.28, .28, z+1.6005, c-.0005)
            elif kind == '风机':
                box(DARK, -.75, .75, -.45, .45, z+.001, z+.10)
                for u in (-.55, .45):
                    box(GREY, u, u+.10, -.30, .30, z+.1005, z+.522)
                ring = lambda u, rr: [(*f(u, rr*cos(2*pi*i/20)), z+.92+rr*sin(2*pi*i/20)) for i in range(20)]
                P.solid(WHITEP, ring(-.70, .50), ring(.70, .50))
                P.solid(GREY, ring(-.76, .54), ring(-.7005, .54))
                P.solid(GREY, ring(.7005, .54), ring(.76, .54))
                box(STEEL, -.25, .25, -.25, .25, z+1.38, c-.0005)
            else:
                box(DARK, -.40, .40, -.30, .30, z+.001, z+.08)
                box(GREY, -.395, .395, -.295, .295, z+.0805, z+2.10)
                for s in (-1, 1):
                    box(WHITEP, *sorted((s*.01, s*.385)), .2955, .305, z+.12, z+2.06)
                box(SCREEN, -.03, .03, .3055, .325, z+1.05, z+1.20)
        if lv == '4F':                                        # 空调机房在 0.3.0 里没有吊顶和灯
            P.box(WHITEP, 19.901, 29.478, -68.099, -65.101, c, c+.02)
            P.box(PLASTER, 19.901, 19.915, -68.099, -65.101, z+.0005, c-.0005)     # 盖住西墙南端露进来的灰砖
            ceiling_lamps(P, [(21.6, -66.0), (26.8, -66.6)], c, 1.2, .30)
        N.room(P, f'SG_{lv}_机房设备', (45, -100, z+1), '机房的位置一、二层按二层平面，三、四层见 0.3.0', '没有照片，风机箱、风机、风管和配电柜都是示意，数量和位置为推定', f'{N.PLAN}；{SAID}')


# ---------------------------------------------------------------- 三、四层机房的门，门厅后面的更衣室
def doors(log):
    z = F3
    from canteen_halls_0_3_0 import HYN, HYS, SPLIT_X as S
    G = Build()
    ends, c = (32.75, 34.55), H.HALLWAY[0]
    for a, b, k in ((-80.90, -79.10, 2), (-99.70, -98.60, 1), (-112.60, -111.50, 1)):
        odoor(G, 'y', *S, a, b, z, k, -1)
    odoor(G, 'x', HYN, -68.0, *ends, z, 2, 1)
    odoor(G, 'x', HYS-.25, HYS, *ends, z, 2, -1)
    K2.door(G, 'y', 64.05, 64.25, -63.80, -62.80, z, 1)
    K2.door(G, 'x', -64.12, -64.0, 65.60, 66.60, z, 1)
    for n, x0, _ in H.S_ROOMS:
        odoor(G, 'x', c-.12, c, x0+.5, x0+1.55, z, 1, -1)
    N.room(G, 'SG_3F_房间门', (40, -100, 10), '跑道的门开在南北两头，是用户说明', '其余门的位置和样式为推定；通露天楼梯的门关着', N.SAID)
    G, z = Build(), F4
    y0, y1, rx, ry = H.HYS, H.PP[3], H.RECESS[0], H.RECESS[2]
    odoor(G, 'y', *S, -64.00, -62.25, z, 2, 1)
    odoor(G, 'y', *S, -124.55, -122.80, z, 2, 1)
    odoor(G, 'x', -68.30, y1, 27.15, 28.95, z, 2, 1)
    for q in ((25.70, 26.70), (28.20, 29.20)):
        K2.door(G, 'x', y0-.25, y0, *q, z, 1)
    g0, g1 = 31.10, 32.60
    for i in range(7):
        G.box(WHITEP, g0+.02+.05*i, g0+.042+.05*i, ry-.115, ry-.085, z+.02, z+2.35)
    G.box(WHITEP, g0+.001, g1-.001, ry-.13, ry-.07, z+2.351, z+2.395)
    N.room(G, 'SG_4F_门', (30, -94, 14.4), '空调机房双扇门、南端两扇单门、折叠铁门见 2026-05、2026-09 照片', '楼梯间的门为推定；空调机房的门画成开着，南端两扇关着', f'{N.SUMMER}；{N.CLUBS}')

    keep = K2.door                                            # 端墙后楼梯：门拆出来
    K2.door = lambda *a, **k: None
    B3.lobby({})
    K2.door = keep
    up = ZT+3.0
    G = Build()
    for z in (ZT, up):
        odoor(G, 'y', 55.187, 55.40, -127.35, -126.40, z, 1, 1)
    N.room(G, 'SG_2F_门厅_更衣室门', (55.3, -127, 5), '两层更衣室的门按二层平面', '样式为推定；开着', N.PLAN)
    x0, x1, ya, yb = 55.401, 64.199, -132.879, -126.201       # 下层男更衣、上层女更衣
    P, T, L = Build(), Build(), Build()
    P.box(CONCRETE, x0, x1, ya, yb, up-.22, up-.021)
    P.box(TILE, x0, x1, ya, yb, ZT-.0395, ZT)
    P.box(TILE, x0, x1, ya, yb, up-.0205, up)
    for z, c in ((ZT, up-.24), (up, H.HIGH)):
        P.box(WHITEP, x0, x1, ya, yb, c, c+.0195)
        hs = [(-127.35, -126.40, z-.05, z+2.16)]
        skin(T, WHITET, 'y', x0, 1, ya, yb, z+.0005, c-.001, hs, t=.008, d=.0005)
        skin(T, WHITET, 'y', x1, -1, ya, yb, z+.0005, c-.001, t=.008, d=.0005)
        skin(T, WHITET, 'x', ya, 1, x0+.0092, x1-.0092, z+.0005, c-.001, t=.008, d=.0005)
        skin(T, WHITET, 'x', yb, -1, x0+.0092, x1-.0092, z+.0005, c-.001, t=.008, d=.0005)
        ceiling_lamps(L, [(x, y) for x in (57.6, 62.0) for y in (-128.0, -131.1)], c, 1.2, .30)
    N.room(P, 'SG_2F_更衣室_楼板地面与吊顶', (60, -129.5, 5), '两层更衣室，下层男、上层女（6.000），按二层平面', '没有照片，做法为推定；隔间和洁具留空', f'{N.PLAN}；{EMPTY}')
    N.room(T, 'SG_2F_更衣室_白墙砖', (60, -129.5, 5), '范围按二层平面', '没有照片，为推定', f'{N.PLAN}；{EMPTY}')
    N.room(L, 'SG_2F_更衣室_灯', (60, -129.5, 5), '范围按二层平面', '没有照片，为推定', f'{N.PLAN}；{EMPTY}')


# ---------------------------------------------------------------- 羽毛球馆下面
def under(log):
    X0, X1, z, top = D.UX0, D.UX1, D.UZ, D.UTOP
    white, glass = C.WHITE_DOOR, C.GLASS_DOOR
    clad = K.clad

    def cut(F, s0, s1, bands, strips, holes=(), *a, **k):     # 训练馆西墙下半截穿过房间，开洞
        if getattr(F, 'axis', '') == 'y' and abs(F.plane-C.XW) < 1e-6:
            holes = list(holes)+[(y0-.01, y1+.01, -.4, top+.03) for _, y0, y1 in D.UNDER]
        return clad(F, s0, s1, bands, strips, holes, *a, **k)

    def pick(P, name, *a):
        if name == 'SG_走道_训练馆下深红百叶与门':            # 门面留着，拆掉后面的封板、深色底和白门，重做成带门洞的
            n = 0
            for q in parts(P.bm):
                lo, hi = [[f(v.co[i] for v in q) for i in range(3)] for f in (min, max)]
                back = hi[1]-lo[1] > 35 and lo[0] > 16.6
                leaf = abs(lo[1]-white[0]) < .01 and abs(hi[1]-white[1]) < .01
                if back or leaf:
                    for v in q:
                        P.bm.verts.remove(v)
                    n += 1
            assert n == 3, n
            F = Face(P, 'y', 16.60, -1)
            h, e = C.DS-1.0, C.D_S+.25
            hs = [(*white, -.2, 2.06), (glass[0]+.02, glass[1]-.02, -.2, h-.02)]
            K.layer(F, PLASTER, e, -142.30, -.1, h+.45, hs, -.22, -.06)
            K.layer(F, DARK, e, -142.30, .03, h, hs, -.06, -.04)
            for u, v in ((white[0], white[0]+.04), (white[1]-.04, white[1])):
                F.box(PALE, u, v, -.235, -.02, .03, 2.0595)
            F.box(PALE, white[0]+.04, white[1]-.04, -.235, -.02, 2.02, 2.0595)
            F.box(PALE, white[1]-.085, white[1]-.045, -.95, -.24, .04, 2.015)      # 白门往里开着
            F.box(STEEL, white[1]-.12, white[1]-.0855, -.90, -.86, .95, 1.10)
        return N.make(P, name, *a)
    K.clad, K.make = cut, pick
    K.gym({})
    K.walkway({})
    K.clad, K.make = clad, N.ORIG

    P, G, L = Build(), Build(), Build()
    ys, yn = D.UNDER[-1][1], D.UNDER[0][2]
    P.box(TILE, X0+.001, X1-.001, ys+.001, yn-.001, .005, z)
    P.box(WHITEP, X0+.001, X1-.001, ys+.001, yn-.001, top, top+.02)
    lo, hi = .004, 2.655
    wall(P, 'y', X1, X1+.20, ys-.20, yn+.20, lo, hi)
    wall(P, 'x', ys-.20, ys, X0, X1-.001, lo, 2.555)
    wall(P, 'x', yn, yn+.20, 19.081, X1-.001, lo, 2.555)
    inner = (23.40, 24.50)
    for (_, y0, _), (_, _, y1) in zip(D.UNDER, D.UNDER[1:]):  # 隔墙，从北往南
        wall(P, 'x', y1, y0, X0, X1-.001, lo, 2.555, [hole(*inner, z)])
        odoor(G, 'x', y1, y0, *inner, z, 1, -1)
    for y in (C.Y['J'], C.Y['H'], C.Y['G'], C.Y['F'], C.Y['D']):
        P.box(PLASTER, 20.75, 21.65, y-.40, y+.40, lo+.002, hi)
    for n, y0, y1 in D.UNDER:
        k = max(2, round((y1-y0)/3.6))
        ceiling_lamps(L, [(x, y0+(y1-y0)*(i+.5)/k) for x in (18.9, 25.2) for i in range(k)], top, 1.2, .30)
    N.room(P, 'SG_1F_馆下_房间', (23, -162, 1.2), '羽毛球馆下面有工程部、清洁部办公室和器材室，保留门面、内部留空，是用户说明', '没有平面和照片：三间从北往南的先后、进深 12.4 m、隔墙位置、净高 2.39 m 都是推定', SAID)
    N.room(G, 'SG_1F_馆下_内门', (24, -162, 1.2), '三间之间的门', '没有照片，为推定；开着', SAID)
    N.room(L, 'SG_1F_馆下_灯', (23, -162, top), '同房间', '没有照片，为推定', SAID)


def main():
    args = sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
    out = Path(args[0]).resolve() if args else OUT
    bpy.ops.wm.open_mainfile(filepath=str(BASE))
    for n in ('SG_外立面', 'SG_屋面', 'SG_结构', 'SG_走道', 'SG_附件', 'SG_室内'):
        K.COLL[n] = bpy.data.collections[n]
    before = {o.name for o in bpy.data.objects}
    for o in bpy.data.objects:                                # 上一版的复核属性留着，改名字分开
        assert REVIEW not in o.keys()
    Q.patch()                                                 # 餐厅范围同 0.2.1
    K.TAG = K2.TAG = N.TAG = TAG
    N.WANT, N.REVIEW = WANT, REVIEW
    materials()
    log = {}
    for f in (gym, rooms, plant, doors, under):
        f(log)
        print('…', f.__name__, flush=True)
    s = bpy.context.scene
    s.name = f'食堂体育馆 {VERSION}'
    s['版本'] = f'{VERSION} | 外观、屋面、西侧走道；整栋室内：餐厅、厨卫、场馆、三层、四层、馆下房间'
    s['未建'] = '厨房设备、卫生间洁具、更衣柜，健身房和办公室的陈设，植物，管线'
    done = {o.name for o in bpy.data.objects if REVIEW in o.keys()}
    assert not set(WANT)-done, set(WANT)-done
    gone = before-{o.name for o in bpy.data.objects}
    assert all(n.startswith(MOVED) for n in gone), gone
    dup = [m.name for m in bpy.data.materials if m.name[-4:-3] == '.' and m.name[-3:].isdigit()]
    assert not dup, dup
    log.update({k: v for k, v in N.COUNT.items() if k == '开着的门'})
    log['改和新增'] = len(done)
    print('LOG', log, flush=True)
    bpy.data.orphans_purge(do_recursive=True)
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(out), compress=True)
    print('SAVED', out, flush=True)


if __name__ == '__main__':
    main()
