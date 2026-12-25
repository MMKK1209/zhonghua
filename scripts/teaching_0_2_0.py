"""教学楼单体 0.2.0：从 0.1.2 增量，做南楼二层高三(4)班一间教室的内饰，作样板。

blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P scripts/teaching_0_2_0.py [-- 输出.blend]

用户 2026-12-25 同意的计划：墙裙、水磨石面层、白色格栅和灯具、木讲台、银灰框白板（合上）、讲桌、标语、国旗、电子钟、音箱、摄像头、挂屏、话筒、
束起的窗帘、48 座桌椅、推拉窗、班牌写字。灰布、贴纸、宣传栏、后墙柜子不做。门窗洞口不变，其他房间不变。
尺寸在 teaching_room_0_2_0.py。讲桌、白板、桌椅、灯、空调、音箱、国旗、标语、挂屏的网格取自 STREAM_V6_9_4.blend，内嵌。
"""
import json
from math import atan2, cos, pi, sin
from pathlib import Path
import sys

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
import teaching_0_1_2 as Z                                    # 先导入，平面数据换成 0.1.2 的
import teaching_room_0_2_0 as R
from stream_v6 import TURN
from stream_v6_9_2 import Build, cuts
from teaching_0_1_0 import DARK, F, GLASS, JX, MAUVE, PLASTER, SKIN, TILE, TILE_H, WHITE

N, B, D, T = Z.N, Z.B, Z.D, Z.B.T
ROOT = Path(__file__).resolve().parents[1]
BASE, OUT = ROOT/'models/blender/Teaching_0_1_2.blend', ROOT/'models/blender/Teaching_0_2_0.blend'
STREAM = ROOT/'models/blender/STREAM_V6_9_4.blend'
PREV = ROOT/'previews/Teaching_0_2_0'
VERSION, REVIEW = '0.2.0', '教学楼 0.2.0 复核'
TAG = '教学楼 '+VERSION
N.REVIEW, B.TAG, Z.TAG = REVIEW, TAG, TAG
Z0 = F[R.K]
PRE = f'JX_{B.FLOORS[R.K]}_{R.KEY}_'
WINDOWS = f'JX_{B.FLOORS[R.K]}_{R.BLOCK}_窗与百叶'
SIGN = f'JX_{B.FLOORS[R.K]}_{R.FRONT}_班牌'

NEWS = '荔枝新闻视频截图 references/IMG_7454.PNG、IMG_7455.PNG，用户 2026-12-25 确认是教学楼，拍摄日期不明'
OPENING = '启用报道 http://lzimg.vojs.cn/images/20228301661855601806_160.jpg（2022-08）'
USER = '用户 2026-12-25 同意'
SAME = '照片是另一间同型教室，按同样做法'

# ---------------------------------------------------------------- 材质
WALLTILE, TERRAZZO, JOINT, WOOD, CLOTH, OFF, GOLD, SAGE, DIGIT = ('JX_瓷砖_教室深灰墙砖', 'JX_水磨石_教室浅灰', 'JX_涂料_水磨石分格缝', 'JX_木饰面_讲台木纹', 'JX_织物_窗帘深灰绿', 'JX_玻璃_熄屏黑',
                                                                  'JX_涂料_班牌金棕字', 'JX_涂料_班牌灰绿字', 'JX_专项_电子钟红字')
NEWMATS = (WALLTILE, TERRAZZO, JOINT, WOOD, CLOTH, OFF, GOLD, SAGE, DIGIT)
SILVER, CHAMPAGNE, WHITEALU, CARRIER, SHELL, ROD, BLACKP = ('ST_金属_教室_拉丝铝', 'ST_金属_教室_香槟氧化铝', 'ST_涂料_白色喷涂铝', 'ST_专项_密封条', 'ST_专项_白色阻燃塑料', 'ST_金属_亚光不锈钢', 'ST_专项_课桌椅_脚垫_黑塑料')
SHARED = {'黑板灯': 'ME_黑板灯', '长条灯': 'ME_长条平板吊灯', '空调': 'ME_四向嵌顶空调面板', '音箱': 'ME_教室_壁挂音箱', '挂屏': 'ME_教室_副屏', '国旗': 'ME_教室_国旗', '标语': 'ME_教室_读书明理做人成才',
          '书写板': 'ME_白板_横移书写板_LOD0', '交互屏': 'ME_白板_希沃交互屏_LOD0', '固定板': 'ME_白板_固定板与轨道_LOD0', '键鼠': 'ME_讲台_键鼠与控制区_LOD0', '斜玻璃': 'ME_讲台_斜玻璃与内嵌屏_LOD0', '柜体': 'ME_讲台_围板与柜体_LOD0',
          '课椅': 'ME_中华中学课椅_LOD1', '课桌': 'ME_中华中学课桌_LOD1'}
ME = {}


def fetch():
    """从 STREAM 取网格，同名材质用文件里已有的。"""
    have = {m.name for m in bpy.data.materials}
    with bpy.data.libraries.load(str(STREAM), link=False) as (src, dst):
        assert set(SHARED.values()) <= set(src.meshes), set(SHARED.values())-set(src.meshes)
        dst.meshes = list(SHARED.values())
        dst.materials = [n for n in (SILVER, CARRIER, SHELL, ROD, WHITEALU, 'ST_木饰面_教室_浅木围板') if n not in have]
    for key, m in zip(SHARED, dst.meshes):
        assert m.name == SHARED[key], m.name
        ME[key] = m
    for m in [m for m in bpy.data.materials if m.name[-4:-3] == '.' and m.name[-3:].isdigit()]:
        m.user_remap(bpy.data.materials[m.name[:-4]])
        bpy.data.materials.remove(m)


def reskin():
    """白板换银灰框，挂屏熄屏，都另存一份网格。"""
    for key, old, new in (('书写板', CHAMPAGNE, SILVER), ('固定板', CHAMPAGNE, SILVER), ('挂屏', 'ST_专项_教室_屏显_可换图', OFF)):
        m = ME[key].copy()
        m.name = SHARED[key].replace('ME_', 'ME_教学楼_', 1)
        slots = [i for i, q in enumerate(m.materials) if q.name == old]
        assert slots, key
        for i in slots:
            m.materials[i] = bpy.data.materials[new]
        ME[key] = m
    ME['国旗'] = mesh_of('国旗_重做', flag)                     # 原网格的五角星有零面积三角面，尺寸不变，重画一份


def materials():
    bsdf = lambda m: next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')

    def plain(name, colour, rough, note, unknown='颜色由照片目测，没有引擎贴图'):
        m = bpy.data.materials.new(name)
        assert m.name == name
        m.use_nodes = True
        p = bsdf(m)
        p.inputs['Base Color'].default_value, p.inputs['Roughness'].default_value = (*colour, 1), rough
        m.diffuse_color, m.roughness = (*colour, 1), rough
        m['依据'], m['未核实'] = note, unknown
        return m, p
    plain(JOINT, (.10, .10, .10), .7, NEWS)
    plain(CLOTH, (.072, .092, .095), .95, NEWS)
    plain(OFF, (.006, .006, .007), .12, NEWS)
    plain(GOLD, (.36, .185, .050), .5, JX(1))
    plain(SAGE, (.215, .30, .225), .5, JX(1))
    m, p = plain(DIGIT, (.25, .008, .004), .4, f'{NEWS}；{JX(7)}')
    p.inputs['Emission Color'].default_value, p.inputs['Emission Strength'].default_value = (1, .03, .01, 1), 1.2

    # 墙砖：照外廊墙砖的节点，换砖格
    m = bpy.data.materials[TILE].copy()
    m.name = WALLTILE
    q = next(n for n in m.node_tree.nodes if n.type == 'TEX_BRICK')
    for k, v in (('Brick Width', R.TILE[0]), ('Row Height', R.TILE[1]), ('Mortar Size', .0015), ('Color1', (.178, .173, .180, 1)), ('Color2', (.160, .156, .163, 1)), ('Mortar', (.34, .335, .34, 1))):
        q.inputs[k].default_value = v
    m.diffuse_color = (.17, .165, .172, 1)
    m['依据'], m['未核实'] = NEWS, '砖格由照片量得约 0.31 × 0.10 m，颜色目测，没有引擎贴图'

    # 水磨石：浅灰底，深色和白色石子
    m, p = plain(TERRAZZO, (.46, .455, .435), .32, NEWS, '石子大小和颜色目测，程序纹理，没有引擎贴图')
    nt = m.node_tree
    new, link = nt.nodes.new, nt.links.new
    uv, scale = new('ShaderNodeUVMap'), new('ShaderNodeMapping')
    uv.uv_map = Z.B.V.UV
    scale.inputs['Scale'].default_value = (Z.B.V.PITCH,)*3
    link(uv.outputs[0], scale.inputs[0])
    colour = (.46, .455, .435, 1)
    last = None
    for size, share, tone in ((95., .16, (.10, .095, .09, 1)), (70., .10, (.70, .69, .66, 1)), (190., .16, (.24, .23, .22, 1))):      # 每米格数、有石子的格、颜色
        v = new('ShaderNodeTexVoronoi')
        v.inputs['Scale'].default_value = size
        link(scale.outputs[0], v.inputs['Vector'])
        rgb = new('ShaderNodeSeparateColor')
        link(v.outputs['Color'], rgb.inputs[0])
        pick, near, both, mix = new('ShaderNodeMath'), new('ShaderNodeMath'), new('ShaderNodeMath'), new('ShaderNodeMixRGB')
        pick.operation, near.operation, both.operation = 'LESS_THAN', 'LESS_THAN', 'MULTIPLY'
        pick.inputs[1].default_value, near.inputs[1].default_value = share, .42
        link(rgb.outputs[0], pick.inputs[0])
        link(v.outputs['Distance'], near.inputs[0])
        link(pick.outputs[0], both.inputs[0])
        link(near.outputs[0], both.inputs[1])
        link(both.outputs[0], mix.inputs[0])
        mix.inputs[1].default_value, mix.inputs[2].default_value = colour, tone
        if last:
            link(last.outputs[0], mix.inputs[1])
        last = mix
    link(last.outputs[0], p.inputs['Base Color'])

    m = bpy.data.materials['ST_木饰面_教室_浅木围板'].copy()
    m.name = WOOD
    nt, p = m.node_tree, bsdf(m)
    was = p.inputs['Base Color'].links[0].from_socket
    mix = nt.nodes.new('ShaderNodeMixRGB')
    mix.blend_type = 'MULTIPLY'
    mix.inputs[0].default_value, mix.inputs[2].default_value = 1., (.60, .55, .56, 1)
    nt.links.new(was, mix.inputs[1])
    nt.links.new(mix.outputs[0], p.inputs['Base Color'])
    m['依据'], m['未核实'] = NEWS, '用讲桌木纹加深，颜色目测，没有引擎贴图'


# ---------------------------------------------------------------- 放置
WORLD = TURN.to_4x4()@Matrix.Translation(Vector((-70, 50, 0)))
EAST = -pi/2                                                  # 局部 +y 朝东（讲台一侧），+x 朝南
rows = []


def note(o, sure, unknown, source, why='新增'):
    o['依据'], o['可信度'], o['未核实'], o['版本'], o[REVIEW] = source, sure, unknown, TAG, why


def put(name, mesh, at, turn=EAST, scale=1., sure='', unknown='', source=NEWS, parent=None, tilt=0.):
    o = bpy.data.objects.new(PRE+name, mesh)
    B.COLL['室内'].objects.link(o)
    assert o.name == PRE+name, o.name
    if parent:
        o.parent = parent
    else:
        o.matrix_world = WORLD@Matrix.Translation(Vector((at[0], at[1], Z0+at[2])))@Matrix.Rotation(turn, 4, 'Z')@Matrix.Rotation(tilt, 4, 'X')@Matrix.Scale(scale, 4)
    note(o, sure or '样式按照片', unknown or '尺寸由照片量得，误差约 0.05 m；'+SAME, source)
    return o


def mesh_of(key, build):
    """自建的共用网格，局部坐标。"""
    P = Build()
    build(P)
    o = N._make(P, 'TMP_'+key, '室内', (0, 0, 0), '-', '-', '-')
    m = o.data
    m.name = 'ME_教室_'+key
    bpy.data.objects.remove(o, do_unlink=True)
    return m


def solid(P, name, sure, unknown, source=NEWS, at=None):
    """整体的构件，坐标直接用楼的局部坐标。z 的原点放在楼面，墙砖从地面起排。"""
    N.WHY['now'] = '新增'
    return B.make(P, PRE+name, '室内', (*(at or (-76., 13.5)), Z0), sure, unknown, source)


# ---------------------------------------------------------------- 房间的平面格网
class Room(B.Grid):
    """只取样板间附近。own：1 墙柱和找平层，4 门窗洞。free 是房间内部。"""

    def __init__(self):
        x0, x1, y0, y1 = R.BOUND
        hit = lambda r: r[1] > x0 and r[0] < x1 and r[3] > y0 and r[2] < y1
        cut = lambda r: (max(r[0], x0), min(r[1], x1), max(r[2], y0), min(r[3], y1))
        walls = [cut(r) for b, r in T.WALLS if hit(r)]
        cols = [cut(q) for c in T.COLS.values() for x, y, u, v in c for q in [(x-u, x+u, y-v, y+v)] if hit(q)]
        at = lambda v, i: min((r[i] for _, r in T.WALLS), key=lambda q: abs(q-v))
        e, w, c, d = at(R.WALL_E, 0), at(R.WALL_W, 1), at(R.Y_CLOSET, 2), at(R.Y_RECESS, 3)
        assert max(abs(e-R.WALL_E), abs(w-R.WALL_W), abs(c-R.Y_CLOSET), abs(d-R.Y_RECESS)) < .002
        self.fill = [(R.COL_E, e, d, c), (w, R.COL_W, 9.525, 17.0823)]                              # 隔墙找平到柱面
        self.holes = []                                       # 洞口矩形，下沿、上沿、房间在哪一侧
        self.windows = {}
        pier = []
        for b, kind, axis, r, p in T.OPEN:
            if b != R.BLOCK or not hit(r) or kind == 'louver' or p.get('free'):
                continue
            lo, hi = B.sill(kind, R.K)
            if kind == 'window':
                side = 'N' if p['side'] > 0 else 'S'
                q = R.PIER_N if side == 'N' else ((r[0]+r[1])/2-p['pier']/2, (r[0]+r[1])/2+p['pier']/2)
                self.windows[side] = r, q, lo, hi
                pier.append((*q, r[2], r[3]))
                self.holes += [((r[0], q[0], r[2], r[3]), lo, hi), ((q[1], r[1], r[2], r[3]), lo, hi)]
            else:
                self.holes.append((r, lo, hi))
        self.walls, self.cols, self.pier = walls, cols, pier
        body = walls+cols+self.fill+pier
        self.open = [h[0] for h in self.holes]
        ring = [cut(self.grow(r, SKIN)) for r in body+self.open]
        self.xs = np.unique(np.round([v for r in body+self.open+ring for v in r[:2]]+[x0, x1], 4))
        self.ys = np.unique(np.round([v for r in body+self.open+ring for v in r[2:]]+[y0, y1], 4))
        self.cx, self.cy = (self.xs[1:]+self.xs[:-1])/2, (self.ys[1:]+self.ys[:-1])/2
        self.own = np.zeros((len(self.cx), len(self.cy)), 'i1')
        for n, rr in ((4, self.open), (1, body)):
            for r in rr:
                self.own[self.at(r)] = n
        free = self.own == 0
        m = np.zeros_like(free)
        m[self.cell(*R.SEED)] = True
        while True:
            q = m.copy()
            q[1:] |= m[:-1]
            q[:-1] |= m[1:]
            q[:, 1:] |= m[:, :-1]
            q[:, :-1] |= m[:, 1:]
            q &= free
            if (q == m).all():
                break
            m = q
        assert not (m[0].any() or m[-1].any() or m[:, 0].any() or m[:, -1].any()), '房间没有围合'
        self.free = m
        self.solidring = m & self.mask([cut(self.grow(r)) for r in body])
        self.ringed = m & self.mask([cut(self.grow(r)) for r in self.open]) & ~self.solidring
        self.inside = m & ~self.solidring & ~self.ringed

    def spans(self, mask, y0, y1):
        """y0 到 y1 都在 mask 里的 x 区间。"""
        j = [i for i, (a, b) in enumerate(zip(self.ys, self.ys[1:])) if b > y0+1e-6 and a < y1-1e-6]
        ok = mask[:, j].all(1)
        c = np.flatnonzero(np.diff(np.concatenate(([0], ok.astype(int), [0]))))
        return [(float(self.xs[a]), float(self.xs[b])) for a, b in zip(c[::2], c[1::2])]


def lining(g):
    P = Build()
    top = T.top(R.K)-.0215                                    # 到原有的板底刷白
    for r in g.fill:
        P.box(PLASTER, *r, Z0, top)
    for r in g.rects(g.solidring):
        P.box(WALLTILE, *r, Z0, Z0+R.DADO)
        P.box(PLASTER, *r, Z0+R.DADO, top)
    for q, lo, hi in g.holes:
        m = np.zeros_like(g.ringed)
        a = g.at(g.grow(q))
        m[a] = g.ringed[a]
        for r in g.rects(m):
            if lo:
                P.box(WALLTILE, *r, Z0, Z0+lo)
            P.box(PLASTER, *r, Z0+hi, top)
    solid(P, '墙裙与墙面', '墙砖高 1.30 m、砖格 0.30 × 0.10 m 由照片量得', '前后墙找平到柱面；'+SAME)


def floor(g):
    P = Build()
    j = R.JOINT
    m = g.inside.copy()
    for q, lo, hi in g.holes:                                 # 门洞前没有墙裙，面层铺到门框
        if not lo:
            a = g.at(g.grow(q))
            m[a] |= g.ringed[a]
    for r in g.rects(m):
        P.box(JOINT, *r, Z0, Z0+.0025)
        cutx = [r[0]]+[v for v in np.arange(R.JOINT0[0]-12*j, r[1], j) if r[0]+1e-6 < v < r[1]-1e-6]+[r[1]]
        cuty = [r[2]]+[v for v in np.arange(R.JOINT0[1]-12*j, r[3], j) if r[2]+1e-6 < v < r[3]-1e-6]+[r[3]]
        for a, b in zip(cutx, cutx[1:]):
            for c, d in zip(cuty, cuty[1:]):
                q = [a+.002*(a != r[0]), b-.002*(b != r[1]), c+.002*(c != r[2]), d-.002*(d != r[3])]
                if q[1]-q[0] > 1e-3 and q[3]-q[2] > 1e-3:
                    P.box(TERRAZZO, *q, Z0+.0025, Z0+R.FLOOR_T)
    solid(P, '水磨石地面', '浅色水磨石和分格缝按照片', '分格约 1 m，由照片估计；面层厚 4 mm 是为了盖在原楼板上')


def ceiling(g):
    P = Build()
    z = Z0+R.GRILLE
    holes = [(x-R.AC_CUT, x+R.AC_CUT, y-R.AC_CUT, y+R.AC_CUT) for x, y in R.AC]

    def less(a, b, c, d, axis):
        """去掉空调口。axis 0：沿 x 的条，c、d 是它的 y 范围。"""
        out = [(a, b)]
        for h in holes:
            u, v, s, t = (h[0], h[1], h[2], h[3]) if axis == 0 else (h[2], h[3], h[0], h[1])
            if d > s and c < t:
                out = [q for p0, p1 in out for q in ((p0, min(p1, u)), (max(p0, v), p1)) if q[1]-q[0] > .05]
        return out
    n = 0
    y = R.LAMP_Y[1]+R.SLAT/2-20*R.SLAT
    while y < g.ys[-1]:
        c, d = y-R.SLAT_W/2, y+R.SLAT_W/2
        if c > g.ys[0]:
            for a, b in g.spans(g.inside, c, d):
                for u, v in less(a+.02, b-.02, c, d, 0):
                    P.box(WHITEALU, u, v, c, d, z, z+R.SLAT_H)
                    n += 1
        y += R.SLAT
    under = T.top(R.K)-.0215
    for x in R.CARRY:
        i = g.cell(x, 13.4)[0]
        col = g.inside[i]
        c = np.flatnonzero(np.diff(np.concatenate(([0], col.astype(int), [0]))))
        for a, b in zip(c[::2], c[1::2]):
            for u, v in less(float(g.ys[a])+.02, float(g.ys[b])-.02, x-.015, x+.015, 1):
                P.box(CARRIER, x-.015, x+.015, u, v, z+R.SLAT_H, z+R.SLAT_H+.03)
                for q in cuts(u+.3, v-.3, 1.5) if v-u > 1. else ():
                    P.box(ROD, x-.004, x+.004, q-.004, q+.004, z+R.SLAT_H+.03, under)
    for x in R.LAMP_X:                                        # 灯的吊杆接长到板底
        for y in R.LAMP_Y:
            for s in (-.42, .42):
                P.box(ROD, x+s-.0025, x+s+.0025, y-.0025, y+.0025, Z0+R.LAMP_Z+.10, under)
    for x, y in R.AC:
        for a in (-.39, .39):
            for b in (-.39, .39):
                P.box(ROD, x+a-.004, x+a+.004, y+b-.004, y+b+.004, z+.17, under)
    for x, y in R.MIC:
        P.box(ROD, x-.004, x+.004, y-.004, y+.004, z+.10, under)
    x, ys = R.BOARD_LAMP
    for y in ys:
        for s in (-.42, .42):
            P.box(ROD, x-.0025, x+.0025, y+s*.94-.0025, y+s*.94+.0025, z+.10, under)
    solid(P, '格栅吊顶', '白色格栅片朝讲台方向、黑色龙骨按照片；片距由照片量得约 0.27 m', '格栅底 3.00 m 是按 jx07 推定的二层高度，一层照片里约 3.3 至 3.4 m；片宽、片高目测；吊杆排布推定', f'{NEWS}；{JX(7)}')
    return n


# ---------------------------------------------------------------- 讲台
def stage():
    P = Build()
    s = R.STAGE
    x0, x1, y0, y1, h, c = s['x'], R.XF, s['y0'], s['y1'], s['h'], s['cut']
    out = [(x1, y0), (x0+c, y0), (x0, y0+c), (x0, y1-c), (x0+c, y1), (x1, y1)]                    # 前角切斜
    e = .045
    t = e*(2**.5-1)                                           # 45° 转角处，内圈沿边线缩进的量
    inn = [(x1, y0+e), (x0+c+t, y0+e), (x0+e, y0+c+t), (x0+e, y1-c-t), (x0+c+t, y1-e), (x1, y1-e)]
    P.slab(WOOD, inn, Z0+R.FLOOR_T, Z0+h)
    back = [(x, y) for x, y in [(x1, y0+.004), (x0+c+.004*(2**.5-1), y0+.004), (x0+.004, y0+c+.004*(2**.5-1)), (x0+.004, y1-c-.004*(2**.5-1)), (x0+c+.004*(2**.5-1), y1-.004), (x1, y1-.004)]]
    for i in range(5):
        P.slab(WOOD, [back[i], back[i+1], inn[i+1], inn[i]], Z0+R.FLOOR_T, Z0+h-.055)
        P.slab(SILVER, [out[i], out[i+1], inn[i+1], inn[i]], Z0+h-.055, Z0+h+.002)
    solid(P, '讲台', '宽和进深由照片量得，长 5.0 m，与平面相符；木纹台面、金属包边、前角切斜按照片', '高 0.15 m 由照片估计，误差约 0.03 m；包边的截面目测', f'{NEWS}；{B.PLAN}')


# ---------------------------------------------------------------- 窗：上亮窗，下面两扇推拉
def sliding(P, x0, x1, side, y, z0, z1, bar):
    """一个窗单元。y：框的室外一面，side：室外方向。"""
    f = R.FRAME
    e, s, d = f['edge'], f['sash'], f['d']
    Y = lambda a, b: sorted((y-side*a, y-side*b))
    P.box(DARK, x0, x0+e, *Y(0, d), z0, z1)
    P.box(DARK, x1-e, x1, *Y(0, d), z0, z1)
    a, b = x0+e, x1-e
    P.box(DARK, a, b, *Y(0, d), z0, z0+e)
    P.box(DARK, a, b, *Y(0, d), z1-e, z1)
    P.box(DARK, a, b, *Y(0, d), bar-f['bar']/2, bar+f['bar']/2)
    P.box(GLASS, a, b, *Y(.040, .050), bar+f['bar']/2, z1-e)
    lo, hi, mid = z0+e, bar-f['bar']/2, (a+b)/2
    for i, (u, v) in enumerate(((a, mid+s/2), (mid-s/2, b))):  # 两扇在两条轨道上，中间搭接
        t0, t1 = (.012, .040) if i == 0 else (.046, .074)
        P.box(DARK, u, u+s, *Y(t0, t1), lo, hi)
        P.box(DARK, v-s, v, *Y(t0, t1), lo, hi)
        P.box(DARK, u+s, v-s, *Y(t0, t1), lo, lo+s)
        P.box(DARK, u+s, v-s, *Y(t0, t1), hi-s, hi)
        P.box(GLASS, u+s, v-s, *Y((t0+t1)/2-.004, (t0+t1)/2+.004), lo+s, hi-s)
    P.box(BLACKP, mid-.012, mid+.012, *Y(.074, .090), (lo+hi)/2-.06, (lo+hi)/2+.06)


def windows(g):
    P = Build()
    bar = Z0+1.90                                             # 横档高与同层其他窗一致
    for side in 'NS':
        r, pier, lo, hi = g.windows[side]
        out = 1 if side == 'N' else -1
        outer = r[3] if side == 'N' else r[2]
        y = outer-out*.09
        z0, z1 = Z0+lo, Z0+hi
        if side == 'N':
            bays = [[(r[0], R.UNITS_N[0][0][1]), (R.UNITS_N[0][1][0], pier[0])], [(pier[1], r[1])]]
        else:
            bays = [[(a, a+R.NARROW_S), (a+R.NARROW_S, b)] for a, b in ((r[0], pier[0]), (pier[1], r[1]))]
        for bay in bays:
            for i, (a, b) in enumerate(bay):
                sliding(P, a, b, out, y, z0, z1, bar)
        P.box(PLASTER, *pier, r[2]+.001, r[3]-.001, z0, z1)   # 墙垛，外皮与外廊墙面一致
        u, v = sorted((outer, outer+out*SKIN))
        P.box(TILE, *pier, u, v, z0, Z0+TILE_H)
        P.box(MAUVE, *pier, u, v, Z0+TILE_H, z1)
    solid(P, '推拉窗', '洞口按一层平面，不变；北面两窗之间的白墙垛和分格由照片量得，上亮窗、下推拉按照片', '窗顶 2.60 m 和横档 1.90 m 沿用同层其他窗，jx07 量得门窗顶约 2.83 m，待核；南窗的宽窄排法按 jx07 推定；墙垛外皮的做法推定；五金简化', f'{NEWS}；{JX(7)}')

    P = Build()                                               # 窗帘轨道
    for side, xs in (('N', R.CURTAIN_N), ('S', R.CURTAIN_S)):
        r = g.windows[side][0]
        y = r[2]-SKIN if side == 'N' else r[3]+SKIN
        s = -1 if side == 'N' else 1
        a, b = (r[0]-.26, r[1]-.02) if side == 'N' else (r[0]+.02, r[1]+.14)
        P.box(WHITEALU, a, b, *sorted((y+s*.0002, y+s*.075)), Z0+R.CURTAIN['top']-.002, Z0+R.CURTAIN['top']+.033)
    solid(P, '窗帘轨道', '照片看不清', '有无轨道和样式为推定')


def curtain(P):
    """束起打结的窗帘，原点在楼面，y = 0 是中心。上段成扇形褶，结下面散开一小段。"""
    c = R.CURTAIN
    n, pleat = 60, 10
    prof = [(c['top'], .150, .042, .18), (c['top']-.25, .140, .044, .18), (c['knot']+.35, .110, .046, .16), (c['knot']+.12, .070, .046, .12), (c['knot']+.05, .062, .046, .08), (c['knot']+.03, .092, .058, .03),
            (c['knot']-.03, .108, .062, .03), (c['knot']-.10, .098, .060, .04), (c['knot']-.13, .066, .048, .08), (c['knot']-.22, .088, .052, .16), (c['end']+.06, .104, .056, .20), (c['end'], .094, .050, .20)]
    P.names.append(CLOTH)
    rings = []
    for z, a, b, w in prof:
        ring = []
        for i in range(n):
            t = 2*pi*i/n
            k = 1+w*cos(pleat*t)
            ring.append(P.bm.verts.new((a*k*cos(t), b*k*sin(t), z+(.02*sin(3*t) if z == c['end'] else 0.))))
        rings.append(ring)
    for u, v in zip(rings, rings[1:]):
        for i in range(n):
            P.bm.faces.new((u[i], u[(i+1) % n], v[(i+1) % n], v[i])).smooth = True
    for r in (rings[0], rings[-1]):
        z = P.bm.verts.new(sum((v.co for v in r), Vector())/n)
        for i in range(n):
            P.bm.faces.new((r[i], r[(i+1) % n], z))


# ---------------------------------------------------------------- 小件，局部坐标：背面在 y = 0，朝 -y 挑出，与 STREAM 的陈设一致
def flag(P):
    """0.48 × 0.32 m，五角星按国旗法的 30 × 20 格，与 STREAM 的相同。星面从中心分成十个三角形。"""
    red, gold = 'ST_专项_国旗红', 'ST_专项_国旗黄'
    P.box(red, -.24, .24, -.004, 0, 1.37, 1.69)
    P.names.append(gold)
    k = .016
    big = (-.24+5*k, 1.69-5*k)
    new, face = P.bm.verts.new, P.bm.faces.new
    for i, j, r in ((5, 5, 3*k), (10, 2, k), (12, 4, k), (12, 7, k), (10, 9, k)):
        cx, cz = -.24+i*k, 1.69-j*k
        turn = pi/2 if (i, j) == (5, 5) else atan2(big[1]-cz, big[0]-cx)
        ring = [(cx+q*cos(turn+pi*n/5), cz+q*sin(turn+pi*n/5)) for n in range(10) for q in [r if n % 2 == 0 else r*.381966]]
        a, b = ([new((x, y, z)) for x, z in ring] for y in (-.004, -.0052))
        u, v = new((cx, -.004, cz)), new((cx, -.0052, cz))
        for n in range(10):
            m = (n+1) % 10
            for f in ((a[n], a[m], u), (b[n], b[m], v), (a[n], a[m], b[m], b[n])):
                face(f).material_index = 1


def wedge(P):
    P.box(CARRIER, -.025, .025, -.05, 0, -.04, .06)
    a, b = .085, .13                                          # 半宽、半高，箱体向下倾
    q = lambda x, y, z: (x, y+z*.35-.02, z-(y+.10)*.0)
    P.solid(BLACKP, [q(-a, -.045, -b), q(a, -.045, -b), q(a, -.045, b), q(-a, -.045, b)], [q(-a*.86, -.19, -b*.9), q(a*.86, -.19, -b*.9), q(a*.86, -.19, b*.9), q(-a*.86, -.19, b*.9)])


def dome(P):
    P.tube(SHELL, [(0, 0, 0), (0, -.035, 0)], .055, 20)
    P.box(SHELL, -.045, .045, -.13, -.03, -.012, .030)
    P.tube(SHELL, [(0, -.085, .034), (0, -.085, -.018)], .056, 20)
    P.tube(OFF, [(0, -.085, -.017), (0, -.085, -.045)], .042, 20)


SEG = {'8': 'abcdefg', '4': 'bcfg', '2': 'abdeg'}


def clock(P):
    w, h = .255, .085
    P.box(BLACKP, -w, w, -.045, 0, -h, h)
    P.box(OFF, -w+.012, w-.012, -.0465, -.045, -h+.012, h-.012)
    a, b, t = .030, .042, .010                                # 半字宽、半字高、笔画
    for cx, ch in ((-.13, '8'), (.03, '4'), (.13, '2')):
        for s in SEG[ch]:
            x0, x1, z0, z1 = {'a': (-a, a, b-t, b), 'd': (-a, a, -b, -b+t), 'g': (-a, a, -t/2, t/2), 'b': (a-t, a, t/2+.001, b-t-.001), 'c': (a-t, a, -b+t+.001, -t/2-.001), 'f': (-a, -a+t, t/2+.001, b-t-.001), 'e': (-a, -a+t, -b+t+.001, -t/2-.001)}[s]
            P.box(DIGIT, cx+x0, cx+x1, -.0475, -.0465, z0, z1)
    for z in (-.018, .018):
        P.box(DIGIT, -.057, -.047, -.0475, -.0465, z-.005, z+.005)


def mic(P):
    P.tube(ROD, [(0, 0, R.MIC_Z+.02), (0, 0, R.GRILLE+.12)], .008, 10)
    P.box(BLACKP, -.016, .016, -.016, .016, R.MIC_Z+.015, R.MIC_Z+.07)
    P.tube(BLACKP, [(0, -.13, R.MIC_Z), (0, .13, R.MIC_Z)], .014, 12)


def plate(P):
    P.box(SHELL, -.043, .043, -.009, 0, -.043, .043)
    P.box(SHELL, -.036, .036, -.0105, -.009, -.036, .036)


def meter(P):
    P.box(SHELL, -.19, .19, -.014, 0, -.10, .10)
    P.box(SHELL, -.178, .178, -.019, -.014, -.088, .062)


# ---------------------------------------------------------------- 班牌的字
def glyphs(text, size, face):
    """一行字的闭合网格，居中，正面朝 +z，厚 1 mm。"""
    font = bpy.data.fonts.load('C:/Windows/Fonts/'+face, check_existing=True)
    c = bpy.data.curves.new('t', 'FONT')
    c.font, c.body, c.size, c.resolution_u, c.fill_mode, c.extrude = font, text, size, 2, 'BOTH', .0005
    o = bpy.data.objects.new('t', c)
    bpy.context.scene.collection.objects.link(o)
    bpy.context.view_layer.update()
    bm = bmesh.new()
    bm.from_mesh(o.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh())
    bpy.data.objects.remove(o)
    bpy.data.curves.remove(c)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6)
    bmesh.ops.dissolve_limit(bm, angle_limit=.002, use_dissolve_boundaries=False, verts=bm.verts, edges=bm.edges)
    bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    assert all(e.is_manifold for e in bm.edges), text
    lo, hi = [[f(v.co[i] for v in bm.verts) for i in range(3)] for f in (min, max)]
    bmesh.ops.translate(bm, verts=bm.verts, vec=-Vector([(a+b)/2 for a, b in zip(lo, hi)]))
    return bm, hi[0]-lo[0], hi[1]-lo[1]


def words(P):
    """牌面 y 0.098–0.288、z 1.792–2.188（局部坐标，见 0.1.2 的 sign）。照片比例：中文在外侧，英文靠墙、顺时针转 90 度。"""
    y0, y1, z0, z1 = .098, D.SIGN['out']-.012, D.SIGN['z0']+.052, D.SIGN['z1']-.052
    H = z1-z0
    items = [(ch, GOLD, .62, zc, h, 'msyhbd.ttc', 0.) for ch, zc, h in (('高', .236, .137), ('三', .410, .115), ('(4)', .595, .122), ('班', .765, .128))]
    items.append(('Class 4 Grade 3', SAGE, .285, .50, .656, 'arialbd.ttf', -pi/2))
    for text, mat, across, down, tall, face, turn in items:
        if mat not in P.names:
            P.names.append(mat)
        slot = P.names.index(mat)
        for s in (1, -1):
            bm, w, h = glyphs(text, .05, face)
            k = tall*H/(w if turn else h)
            yc, zc = y0+across*(y1-y0), z1-down*H
            new = {}
            for v in bm.verts:
                x, y = v.co.x*k, v.co.y*k
                x, y = x*cos(turn)-y*sin(turn), x*sin(turn)+y*cos(turn)
                new[v] = P.bm.verts.new((s*(.0098+v.co.z), yc+s*x, zc+y))
            for f in bm.faces:
                P.bm.faces.new([new[v] for v in f.verts]).material_index = slot
            bm.free()


# ---------------------------------------------------------------- 陈设
def fittings(g):
    z = R.SIGN_Z
    k = R.K_BOARD
    half = 'STREAM 的同类构件按 5.4 m 白板估尺寸，这里白板量得 5.07 m，同比缩小到 0.94'
    board = put('白板_固定板与轨道', ME['固定板'], (R.XF, R.BOARD_Y, R.BOARD_Z), EAST, k, '位置、宽、高由照片量得，误差约 0.05 m；边框银灰按新照片和 jx07', half+'；2022 年照片的边框是香槟色', f'{NEWS}；{JX(7)}；{OPENING}')
    leaf = put('白板_横移书写板', ME['书写板'], None, parent=board, sure='照片里合上，遮住屏幕', unknown=half, source=NEWS)
    lock = leaf.constraints.new('LIMIT_LOCATION')
    lock.name, lock.owner_space, lock.use_transform_limit = '白板滑轨', 'LOCAL', True
    for a in 'xyz':
        setattr(lock, 'use_min_'+a, True)
        setattr(lock, 'use_max_'+a, True)
    lock.min_x = -2.13
    leaf.location.x = -2.13
    leaf['操作'] = '局部 X 从 -2.13 调到 0 露出屏幕'
    put('白板_交互屏', ME['交互屏'], None, parent=board, sure='合上的书写板后面，2022 年照片可见', unknown=half, source=OPENING)
    desk = put('讲桌_围板与柜体', ME['柜体'], (*R.LECTERN, R.FLOOR_T), EAST, R.K_LECTERN, '宽、高和位置由照片量得，与平面上的 1.26 × 0.65 m 相符', '由资产包的讲桌整体缩小到 0.9；照片里木围板正面右侧有一块带锁的小门，没有做；资产包正面的两扇柜门在照片里看不到缝', f'{NEWS}；{B.PLAN}')
    for key, name in (('键鼠', '键鼠与控制区'), ('斜玻璃', '斜玻璃与内嵌屏')):
        put('讲桌_'+name, ME[key], None, parent=desk, sure='沿用资产包', unknown='桌面上的布置在照片里看不清', source='models/blender/Classroom_Assets.blend')
    put('标语', ME['标语'], (R.XF, R.BOARD_Y, z), EAST, k, '新照片里被灰布遮住，位置按灰布；字按 2022 年照片，2024 年照片可见“做人成才”', half+'；2024 年照片里标语下面有一条底边装饰，看不全，没有做', f'{OPENING}；{JX(7)}')
    put('国旗', ME['国旗'], (R.XF, R.BOARD_Y, z), EAST, k, '位置和大小由照片量得')
    for i, y in enumerate(R.SPEAKERS):
        put('音箱'+'左右'[i], ME['音箱'], (R.XF, y, R.SPEAKER_Z), EAST, 1., '位置由照片量得')
    put('挂屏', ME['挂屏'], (R.XF, R.TV_Y, R.TV_Z), EAST, R.K_TV, '位置和大小由照片量得，熄屏')
    for i, y in enumerate(R.BOARD_LAMP[1], 1):
        put(f'黑板灯_{i}', ME['黑板灯'], (R.BOARD_LAMP[0], y, R.GRILLE), EAST, .94, '四盏，位置由照片量得', '离黑板的距离约 0.9 m，为推定')
    i = 0
    for x in R.LAMP_X:
        for y in R.LAMP_Y:
            i += 1
            put(f'长条灯_{i}', ME['长条灯'], (x, y, R.LAMP_Z), EAST, 1., '前两排共六盏由照片看到，长边朝讲台', '第三排按同样间距推定；灯底 2.65 m 按二层格栅高度推定', f'{NEWS}；{JX(7)}')
    for i, (x, y) in enumerate(R.AC, 1):
        put(f'嵌顶空调_{i}', ME['空调'], (x, y, R.GRILLE), 0., 1., '两台，新照片拍到一台，2022、2024 年照片各拍到两台', '南面一台按对称推定', f'{NEWS}；{JX(7)}；{OPENING}')
    M = {n: mesh_of(n, f) for n, f in (('小音箱', wedge), ('摄像头', dome), ('电子钟', clock), ('吊装话筒', mic), ('面板', plate), ('墙面白箱', meter), ('束起的窗帘', curtain))}
    put('电子钟', M['电子钟'], (R.XF, R.CLOCK_Y, R.CLOCK_Z), sure='位置和大小由照片量得', unknown='显示 8:42 按 jx07；新照片里没有点亮', source=f'{NEWS}；{JX(7)}')
    put('摄像头', M['摄像头'], (R.XF, *R.CCTV), sure='位置由照片量得', unknown='外形简化')
    put('墙面白箱', M['墙面白箱'], (R.XF, *R.METER), sure='位置和大小由照片量得', unknown='用途不明')
    for i, (x, y) in enumerate(R.MIC, 1):
        put(f'吊装话筒_{i}', M['吊装话筒'], (x, y, 0), 0., sure='两支，照片可见', unknown='高度按二层格栅推定')
    face = {'东': lambda s: (R.XF, s, EAST), '西': lambda s: (R.XR, s, pi/2), '北': lambda s: (s, g.closet-SKIN, 0.), '南': lambda s: (s, g.recess+SKIN, pi), '北柱': lambda s: (s, 17.0823-SKIN, 0.), '南柱': lambda s: (s, g.recess+SKIN, pi)}
    for i, (w, s, h) in enumerate(R.WEDGES, 1):
        x, y, t = face[w](s)
        put(f'小音箱_{i}', M['小音箱'], (x, y, h), t, sure='四只，照片可见', unknown='前面两只的位置由照片量得；后面两只的位置误差较大；箱体外形简化')
    for i, (w, s, h) in enumerate(R.PLATES, 1):
        x, y, t = face[w](s)
        put(f'面板_{i}', M['面板'], (x, y, h), t, sure='开关插座的位置按照片', unknown='只做拍到的几处，面板不分类型')
    r = g.windows
    for side, xs in (('N', R.CURTAIN_N), ('S', R.CURTAIN_S)):
        y = r[side][0][2]-.095 if side == 'N' else r[side][0][3]+.095
        for i, x in enumerate(xs, 1):
            put(f'窗帘_{"北" if side == "N" else "南"}{i}', M['束起的窗帘'], (x, y, 0), 0., sure='深灰绿色、束起打结按照片，北面三束的位置由照片量得', unknown='南面照片只拍到最前一束，其余按北面推定；高度随二层窗顶降低')


def seats():
    chairs = '款式由用户确认过，见 models/blender/Classroom_Set.md'
    for grp, row, s, x, y in R.seats:
        n = f'{grp}{row+1}{s+1}'
        put('课桌_'+n, ME['课桌'], (x, y, R.FLOOR_T), EAST, sure='四组、每组六行、双人并排，用户 2026-12-25 指定', unknown='前后间距 0.84 m 和过道 0.92 m 按房间尺寸排', source=f'{USER}；{chairs}')
        put('课椅_'+n, ME['课椅'], (x+R.TUCK, y, R.FLOOR_T), EAST, sure='四组、每组六行、双人并排，用户 2026-12-25 指定', unknown='前后间距 0.84 m 和过道 0.92 m 按房间尺寸排', source=f'{USER}；{chairs}')


def main():
    args = sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
    out = Path(args[0]).resolve() if args else OUT
    bpy.ops.wm.open_mainfile(filepath=str(BASE))
    root = bpy.data.collections['教学楼']
    for c in root.children:
        B.COLL[c.name[3:]] = c
    B.COLL['室内'] = bpy.data.collections.new('JX_室内')
    root.children.link(B.COLL['室内'])
    before = {o.name for o in bpy.data.objects if o.type == 'MESH'}
    fetch()
    materials()
    reskin()
    g = Room()
    g.closet, g.recess = g.fill[0][3], g.fill[0][2]
    # 原来的窗对象里去掉样板间的两扇
    keep = list(T.OPEN)
    mine = [o for o in keep if o[0] == R.BLOCK and o[1] == 'window' and any(o[3] is q[0] for q in g.windows.values())]
    assert len(mine) == 2
    T.OPEN[:] = [o for o in keep if o not in mine]
    N.WHY['now'] = '高三(4)班的两扇窗移到单独的对象里重做，其余窗不变'
    B.windows(R.K)
    T.OPEN[:] = keep
    assert N.CHANGED == [WINDOWS], N.CHANGED
    lining(g)
    floor(g)
    n = ceiling(g)
    stage()
    windows(g)
    fittings(g)
    seats()
    plate_ = bpy.data.objects[SIGN]
    P = Build()
    words(P)
    P.names = list(P.names)
    o = N._make(P, SIGN+'文字', '室内', (0, 0, 0), '“高三(4)班”由用户 2026-12-25 指定；字的排列、颜色和英文按照片', '背面的排法没有拍到，按正面；字体用相近的黑体', JX(1))
    o.data.name = 'ME_班牌文字_高三4班'
    o.matrix_world = plate_.matrix_world.copy()
    o[REVIEW] = '新增'
    plate_['未核实'] = '只在南面前门拍到，北面后门没有放；本间写字，见班牌文字对象'
    bpy.context.view_layer.update()
    now = {o.name for o in bpy.data.objects if o.type == 'MESH'}
    assert before <= now and not N.REMOVED and all(n.startswith(PRE) or n == SIGN+'文字' for n in now-before)
    room = [bpy.data.objects[n] for n in now-before]
    log = dict(变化=N.CHANGED, 新增=len(room), 网格份数=len({o.data.name for o in room}), 展开三角面=sum(len(o.data.loop_triangles) or sum(len(p.vertices)-2 for p in o.data.polygons) for o in room), 格栅片=n)
    s = bpy.context.scene
    s.name = f'教学楼 {VERSION}'
    s['版本'] = f'{VERSION} | 三栋楼、东侧长廊、转角平台和地下楼梯口、二层平台、电梯、五座连桥；门、班牌和门禁键盘按实景；南楼二层高三(4)班室内样板'
    print('LOG', json.dumps(log, ensure_ascii=False), flush=True)
    if out == OUT:
        PREV.mkdir(parents=True, exist_ok=True)
        (PREV/'changes.json').write_text(json.dumps(log, ensure_ascii=False, indent=1)+'\n', encoding='utf-8')
    bpy.data.orphans_purge(do_recursive=True)
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(out), compress=True)
    print('SAVED', out, flush=True)


if __name__ == '__main__':
    main()
