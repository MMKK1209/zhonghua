"""教学楼单体 0.2.3：从 0.2.2 增量，按实景抬高二层以上教室的门窗上沿，把样板间的内饰铺到其余 64 间。

blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P scripts/teaching_0_2_3.py [-- 输出.blend]

用户 2026-12-25 同意的计划：
1 西端教室（排法 C）仍放 48 座，第 1 组南移 0.10 m，讲台左侧小音箱装到门边墙上，北窗分格左右对调。
2 一层格栅底 3.35 m、灯底 3.00 m，二层以上同样板间。
3 二层以上的门窗上沿以实景为准，做到 2.83 m；外廊吊顶按同一张照片核对，不用动。
4 其余 64 间的后墙只做中间的大墙报板，留白；圆牌、五角星、弧线、斜线不做。
班牌：南楼二层由东到西写高三(1)至(5)班，其余空白；南楼东头一间补班牌和门禁键盘。
家具和设备是样板间网格的副本，整间平移；墙裙、格栅、窗按每间的墙位各做一份，二至五层共用。数据在 teaching_plan_0_2_3.py。
"""
import json
from math import pi
from pathlib import Path
import sys

import bpy
import numpy as np
from mathutils import Matrix, Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
import teaching_0_2_2 as V
import teaching_plan_0_2_3 as H
from stream_v6_9_2 import Build

W, N, B, R, D, Z = V.W, V.N, V.B, V.R, V.D, V.W.Z
T, F, PRE, SKIN = B.T, B.F, W.PRE, B.SKIN
ROOT = Path(__file__).resolve().parents[1]
BASE, OUT = V.OUT, ROOT/'models/blender/Teaching_0_2_3.blend'
PREV = ROOT/'previews/Teaching_0_2_3'
VERSION, REVIEW = '0.2.3', '教学楼 0.2.3 复核'
TAG = '教学楼 '+VERSION
N.REVIEW, W.REVIEW, Z.REVIEW, B.TAG, W.TAG, Z.TAG = REVIEW, REVIEW, REVIEW, TAG, TAG, TAG

_sill = B.sill
B.sill = lambda kind, k: H.sill(kind, k, _sill)
ZS = F[1]                                                     # 样板间的楼面
HEADS = f'{W.JX(7)} 量得约 2.83 m；{W.JX(1)} 反算机位复核'
SHELL = ('墙裙与墙面', '格栅吊顶', '推拉窗', '窗帘轨道')
SKIP = ('圆牌', '白色五角星', '红色弧线', '水磨石地面', '窗帘')+SHELL
UPPER = ('长条灯', '黑板灯', '嵌顶空调', '吊装话筒')           # 一层跟着格栅抬高
REAR = ('墙报板', '后墙摄像头', '小音箱_3', '小音箱_4', '面板_6')
STAND = ('课桌', '课椅', '讲桌_围板', '讲台')                  # 样板间有 4 mm 面层，其余直接放在楼板上
WALLOBJ = {f'JX_{f}_{b}_{n}' for f in B.FLOORS[1:] for b in ('南楼', '中楼', '北楼', '长廊') for n in ('墙体与柱', '外廊墙砖与涂料')}
WINOBJ = {f'JX_{f}_{b}_窗与百叶' for f in B.FLOORS for b in ('南楼', '中楼', '北楼', '长廊')}
world = lambda x, y, z: W.WORLD@Matrix.Translation(Vector((x, y, z)))@W.WORLD.inverted()


# ---------------------------------------------------------------- 二层以上的门框：网格重做，对象和开合不变
def frames(k):
    done = []
    for no, b, kind, axis, r, p in D.doors(k):
        c = p['cls']
        if c not in (Z.CLASS, Z.STORE, Z.STAIR):
            continue
        s0, s1 = r[:2] if axis == 'x' else r[2:]
        d0, d1 = r[2:] if axis == 'x' else r[:2]
        lo, hi = B.sill(kind, k)
        w, h, deep, f, out = round(s1-s0, 3), round(hi-lo, 3), round(d1-d0, 3), .05, p['swing']
        flip = {('x', 1): 1, ('x', -1): -1, ('y', 1): -1, ('y', -1): 1}[axis, out]
        big, small, a = p['main']*flip if c in Z.NARROW else 0, Z.NARROW.get(c, 0), w/2

        def build(P):
            Z.casing(P, w, h, deep, f, Z.TAUPE, Z.HEAD, .12, 0., f)
            if c == Z.CLASS:                                  # 磁力锁，做法同 0.1.2
                e = -big
                x = big*(a-f)+e*(w-2*f-small)
                P.box(Z.LIFT_STEEL, *sorted((x-e*.035, x-e*.255)), -.083, -.0492, Z.HEAD-.045, Z.HEAD+.0035)
        name = f'{D.NAMES[c]}框_{w:.3f}_{h:.2f}_{deep:.3f}_{big}'
        me = bpy.data.meshes.get('ME_门_'+name) or W.mesh_of(name, build)
        me.name = 'ME_门_'+name
        o = bpy.data.objects[f'JX_{B.FLOORS[k]}_{no}_门框']
        assert max(abs(x-y) for x, y in zip(o.dimensions[:2], (max(v.co.x for v in me.vertices)*2, 9)) if y != 9) < .003, o.name
        o.data = me
        o['依据'], o['版本'], o[REVIEW] = o['依据']+'；'+HEADS, TAG, '亮窗上沿由 2.60 改到 2.83 m，门扇不变'
        done.append(o.name)
    return done


def spare(k):
    """南楼东头一间按教室做，补班牌和门禁键盘。"""
    for no, b, kind, axis, r, p in D.doors(k):
        if b == '南楼' and no[-3:] in ('M09', 'M10'):
            south = no.endswith('10')
            win = next(q for c, w, _, q, e in T.OPEN if c == b and w == 'window' and (e['side'] < 0) == south and abs(q[0]-(r[1]+.56) if not south else q[1]-(r[0]-.43)) < .4)
            to = -1 if south else 1
            Z.fit(k, f'JX_{B.FLOORS[k]}_{no}', dict(x=r[0] if south else r[1], to=to, y=win[2] if south else win[3], out=-1 if south else 1, sign=south))


def lettering():
    """南楼二层其余四间写班号。"""
    draw = W.glyphs
    for no, n in (('M02', 5), ('M06', 3), ('M08', 2), ('M10', 1)):
        W.glyphs = lambda text, size, face: draw(text.replace('(4)', f'({n})').replace('Class 4', f'Class {n}'), size, face)
        plate, P = bpy.data.objects[f'JX_2F_南楼_{no}_班牌'], Build()
        W.words(P)
        o = N._make(P, plate.name+'文字', '室内', (0, 0, 0), f'班号由用户 2026-12-25 指定：南楼二层由东到西是高三(1)至(5)班；字的排列、颜色和英文按照片', '背面的排法没有拍到，按正面；字体用相近的黑体', W.JX(1))
        o.data.name = f'ME_班牌文字_高三{n}班'
        o.matrix_world = plate.matrix_world.copy()
        o[REVIEW] = '新增'
        plate['未核实'] = '只在南面前门拍到，北面后门没有放；本间写字，见班牌文字对象'
        plate[REVIEW], plate['版本'] = '写班号', TAG
    W.glyphs = draw


# ---------------------------------------------------------------- 一间教室的墙位，平移到样板间的坐标
class Room(W.Room):
    def __init__(self, r, k):
        near = lambda q: q[1] > r['x0']-1. and q[0] < r['x1']+1.
        cols = [(x-u, x+u, y-v, y+v) for x, y, u, v in T.COLS[r['b']] if r['x0']-.7 < x < r['x1']+.7]
        mids = [q for q in cols if q[1]-q[0] < .45 and q[3]-q[2] > .45 and q[1]-q[0] > .40]
        front = min(q[0] for q in mids if q[0] > r['x1']-1.)
        self.type, self.dx, self.dy = r['type'], front-R.COL_E, r['dy']
        s = lambda q: (q[0]-self.dx, q[1]-self.dx, q[2]-self.dy, q[3]-self.dy)
        x0, x1, y0, y1 = R.BOUND
        x0 -= .4
        hit = lambda q: q[1] > x0 and q[0] < x1 and q[3] > y0 and q[2] < y1
        cut = lambda q: (max(q[0], x0), min(q[1], x1), max(q[2], y0), min(q[3], y1))
        walls = [s(q) for b, q in T.WALLS if b == r['b'] and near(q)]
        gable = s(T.GAB[r['b']])
        if r['type'] == 'C':
            walls.append(gable)
        long_ = [q for q in walls if q[3]-q[2] > 7. and q[1]-q[0] < .7]
        east, west = min(q[0] for q in long_ if q[0] > -73), max(q[1] for q in long_ if q[1] < -79)
        self.back = H.GABLE_FACE[r['b']]-self.dx if r['type'] == 'C' else max(q[1] for q in mids if q[0] < r['x0']+1.)-self.dx
        c, d = 17.0823, R.Y_RECESS                            # 北门凹口的南面、前门凹口的北面
        near_ = lambda v, i: min((q[i] for q in walls), key=lambda t: abs(t-v))
        assert abs(near_(c, 2)-c) < .02 and abs(near_(d, 3)-d) < .02 and abs(near_(R.Y_CLOSET, 2)-R.Y_CLOSET) < .02, r
        c, d, closet = near_(c, 2), near_(d, 3), near_(R.Y_CLOSET, 2)
        self.north, self.recess, self.closet = c, d, closet
        self.fill = [(R.COL_E, east, d, c if r['type'] == 'C' else closet), (west, self.back, 9.525, closet if r['type'] == 'C' else c)]
        self.holes, self.windows, self.doors, pier = [], {}, {}, []
        for b, kind, axis, q, p in T.OPEN:
            if b != r['b'] or kind == 'louver' or p.get('free') or not near(q):
                continue
            q = s(q)
            if not hit(q) or not (west-.1 < (q[0]+q[1])/2 < east+.1):
                continue
            lo, hi = B.sill(kind, k)
            if kind == 'window':
                side = 'N' if p['side'] > 0 else 'S'
                a, w = H.PIER_N
                m = (q[1]-a-w, q[1]-a) if r['type'] == 'C' else (q[0]+a, q[0]+a+w)
                g = m if side == 'N' else ((q[0]+q[1])/2-p['pier']/2, (q[0]+q[1])/2+p['pier']/2)
                self.windows[side] = q, g, lo, hi
                pier.append((*g, q[2], q[3]))
                self.holes += [((q[0], g[0], q[2], q[3]), lo, hi), ((g[1], q[1], q[2], q[3]), lo, hi)]
            else:
                self.holes.append((q, lo, hi))
                self.doors['N' if q[2] > 13.4 else 'S'] = q
        assert len(self.windows) == len(self.doors) == 2, (r, self.windows, self.doors)
        cols = [cut(s(q)) for q in cols if hit(s(q))]
        self.walls, self.cols, self.pier = [cut(q) for q in walls if hit(q)], cols, pier
        body = self.walls+cols+self.fill+pier
        self.open = [h[0] for h in self.holes]
        ring = [cut(self.grow(q, SKIN)) for q in body+self.open]
        self.xs = np.unique(np.round([v for q in body+self.open+ring for v in q[:2]]+[x0, x1], 4))
        self.ys = np.unique(np.round([v for q in body+self.open+ring for v in q[2:]]+[y0, y1], 4))
        self.cx, self.cy = (self.xs[1:]+self.xs[:-1])/2, (self.ys[1:]+self.ys[:-1])/2
        self.own = np.zeros((len(self.cx), len(self.cy)), 'i1')
        for n, rr in ((4, self.open), (1, body)):
            for q in rr:
                self.own[self.at(q)] = n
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
        assert not (m[0].any() or m[-1].any() or m[:, 0].any() or m[:, -1].any()), f'房间没有围合 {r}'
        self.free = m
        self.solidring = m & self.mask([cut(self.grow(q)) for q in body])
        self.ringed = m & self.mask([cut(self.grow(q)) for q in self.open]) & ~self.solidring
        self.inside = m & ~self.solidring & ~self.ringed


def windows(g, k):
    """做法同 0.2.0，横档高和北窗的左右排法按参数。"""
    P = Build()
    base = W.Z0
    bar = base+H.BAR[min(k, 1)]
    for side in 'NS':
        r, pier, lo, hi = g.windows[side]
        out = 1 if side == 'N' else -1
        outer = r[3] if side == 'N' else r[2]
        y, z0, z1 = outer-out*.09, base+lo, base+hi
        if side == 'S':
            bays = [[(a, a+R.NARROW_S), (a+R.NARROW_S, b)] for a, b in ((r[0], pier[0]), (pier[1], r[1]))]
        elif g.type == 'C':
            bays = [[(r[0], pier[0])], [(pier[1], r[1]-H.UNIT_N), (r[1]-H.UNIT_N, r[1])]]
        else:
            bays = [[(r[0], r[0]+H.UNIT_N), (r[0]+H.UNIT_N, pier[0])], [(pier[1], r[1])]]
        for bay in bays:
            for a, b in bay:
                W.sliding(P, a, b, out, y, z0, z1, bar)
        P.box(B.PLASTER, *pier, r[2]+.001, r[3]-.001, z0, z1)
        u, v = sorted((outer, outer+out*SKIN))
        P.box(B.TILE, *pier, u, v, z0, base+B.TILE_H)
        P.box(B.MAUVE, *pier, u, v, base+B.TILE_H, z1)
    W.solid(P, '推拉窗', '洞口平面位置不变；北面白墙垛和分格由照片量得，上亮窗、下推拉按照片'+('；上沿 2.83 m 和横档按照片量得' if k else ''),
            ('西端教室没有照片，北窗分格按样板间左右对调；' if g.type == 'C' else '')+'南窗的宽窄排法按 jx07 推定；墙垛外皮的做法推定；五金简化', f'{W.NEWS}；{HEADS}')
    P = Build()
    top = H.CURTAIN[min(k, 1)]['top']
    for side in 'NS':
        r = g.windows[side][0]
        y = r[2]-SKIN if side == 'N' else r[3]+SKIN
        s = -1 if side == 'N' else 1
        a, b = (r[0]+.02, r[1]+.14) if side == 'S' else (r[0]+.02, r[1]+.22) if g.type == 'C' else (r[0]-.26, r[1]-.02)
        P.box(W.WHITEALU, a, b, *sorted((y+s*.0002, y+s*.075)), base+top-.002, base+top+.033)
    W.solid(P, '窗帘轨道', '照片看不清', '有无轨道和样式为推定')


def drapes(g):
    """六束窗帘的平面位置。"""
    (n, np_, *_), (s, sp, *_) = g.windows['N'], g.windows['S']
    xn = (n[0]+.21, sum(np_)/2, n[1]+.05) if g.type == 'C' else (n[0]-.09, sum(np_)/2, n[1]-.21)
    return [(f'北{i}', x, n[2]-.095) for i, x in enumerate(xn, 1)]+[(f'南{i}', x, s[3]+.095) for i, x in enumerate((s[0]+.21, sum(sp)/2, s[1]-.03), 1)]


def shell(g, k):
    """在样板间坐标里做墙裙、格栅、窗和轨道。W 的函数读模块里的尺寸，做完由调用者还原。"""
    W.lining(g)
    W.ceiling(g)
    windows(g, k)


def clean(o):
    for q in [q for q in o.keys() if '复核' in q]:
        del o[q]
    o['版本'] = TAG


WHY = '样板间的内饰铺到各间，用户 2026-12-25 认可样板间并同意计划'


def furnish(r, k, g, src, cloth, shells):
    """复制样板间的陈设。src：名字 → 对象。"""
    pre = f'JX_{B.FLOORS[k]}_{H.key(r, k)}_'
    low, dz = min(k, 1), F[k]-ZS
    made = {}
    unsure = {'C': '本间没有照片，摆法是推定', 'B': '本间没有照片，照样板间', 'A': '本间没有照片，照样板间'}[r['type']]
    for name, s in src.items():
        if name.startswith(SKIP):
            continue
        o = s.copy()                                          # 共用网格，约束和说明一起带来
        o.name = pre+name
        assert o.name == pre+name, o.name
        B.COLL['室内'].objects.link(o)
        made[name] = o
        clean(o)
        o['未核实'], o[REVIEW] = f'{unsure}；{s["未核实"]}', WHY
        if s.parent:
            continue
        d = [g.dx, g.dy, dz]
        if name.startswith(STAND):
            d[2] -= R.FLOOR_T
        if name.startswith(UPPER):
            d[2] += H.LIFT[low]
        if name.startswith(REAR):
            d[0] += g.back-R.COL_W
        at = (W.WORLD.inverted()@s.matrix_world).translation
        if name in ('面板_7', '面板_8'):                       # 北门旁边
            q, e = g.doors['N'], .075 if name[-1] == '7' else .165
            d[0] += (q[0]-e if r['type'] == 'C' else q[1]+e)-at.x
        if name == '面板_9':
            d[0] += g.doors['S'][0]-.125-at.x
        if name == '小音箱_1' and r['type'] == 'C':
            d = [d[0]-72.12-at.x, d[1]+g.north-SKIN-at.y, d[2]+2.39-(at.z-ZS)]
            o['未核实'] = '本间没有照片：空调小间不在讲台一侧，改装在北门边的墙上，与南面一只对称；'+s['未核实']
        if r['type'] == 'C' and name.startswith(('课桌', '课椅')):
            i = int(name[-3])-1
            d[1] += H.GROUPS_C[i]-V.Q.GROUPS[i]
            o['未核实'] = f'本间没有照片；前后间距 0.84 m 和过道 {H.GROUPS_C[0]-H.GROUPS_C[1]-1.204:.2f} m 按房间尺寸排，第 1 组避开空调小间'
        o.matrix_world = world(*d)@s.matrix_world
    for name, s in src.items():
        if s.parent and name in made:
            o = made[name]
            o.parent = made[s.parent.name[len(PRE):]]
            o.matrix_parent_inverse = s.matrix_parent_inverse.copy()
            o.matrix_basis = s.matrix_basis.copy()
    for tail, x, y in drapes(g):
        o = bpy.data.objects.new(pre+'窗帘_'+tail, cloth[low])
        B.COLL['室内'].objects.link(o)
        o.matrix_world = W.WORLD@Matrix.Translation(Vector((x+g.dx, y+g.dy, F[k])))
        W.note(o, '深灰绿色、束起打结按照片', f'{unsure}；北面三束按样板间，南面照片只拍到最前一束；高度随窗上沿', W.NEWS, WHY)
        made['窗帘_'+tail] = o
    for name, (me, m, note) in shells.items():
        o = bpy.data.objects.new(pre+name, me)
        B.COLL['室内'].objects.link(o)
        assert o.name == pre+name
        o.matrix_world = world(g.dx, g.dy, dz if k else 0.)@m
        for q, v in note.items():
            o[q] = v
        o['未核实'], o['版本'], o[REVIEW] = f'{unsure}；{note["未核实"]}', TAG, WHY
        made[name] = o
    return made


def main():
    args = sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
    out = Path(args[0]).resolve() if args else OUT
    bpy.ops.wm.open_mainfile(filepath=str(BASE))
    for c in bpy.data.collections['教学楼'].children:
        B.COLL[c.name[3:]] = c
    before = {o.name for o in bpy.data.objects if o.type == 'MESH'}
    log = {}
    # 1 门窗上沿
    N.WHY['now'] = '教室门、窗和百叶的上沿由 2.60 改到 2.83 m，墙和饰面跟着重做；外廊吊顶不变'
    pane = B.pane
    for k in range(1, 5):
        B.walls(k, {})
    assert set(N.CHANGED) <= WALLOBJ and not N.ADDED and not N.REMOVED, (N.CHANGED, N.ADDED)
    log['重做的墙'] = sorted(N.CHANGED)
    rooms_of = lambda q: any(r['b'] == q[0] and r['x0'] < (q[3][0]+q[3][1])/2 < r['x1'] for r in H.ROOMS)
    keep = list(T.OPEN)
    T.OPEN[:] = [q for q in keep if not (q[1] == 'window' and rooms_of(q))]
    assert len(keep)-len(T.OPEN) == 26
    N.CHANGED.clear()
    N.WHY['now'] = '教室的窗移到各间单独的对象里重做；其余窗和百叶上沿改到 2.83 m'
    for k in range(5):
        B.pane = lambda P, s0, s1, y0, y1, z0, z1, n, bar: pane(P, s0, s1, y0, y1, z0, z1, n, F[k]+H.BAR[1] if bar and k else bar)
        B.windows(k)
    B.pane = pane
    T.OPEN[:] = keep
    assert set(N.CHANGED) <= WINOBJ and not N.ADDED, (N.CHANGED, N.ADDED)
    for n in N.CHANGED:
        o = bpy.data.objects[n]
        o['未核实'] = o['未核实'].replace('窗顶按吊顶高度降到 2.60 m', '教室一侧的窗和百叶上沿 2.83 m 按照片，厕所高窗仍按 2.60 m 以下推定')
    log['重做的窗'], log['去掉的窗对象'] = sorted(N.CHANGED), sorted(N.REMOVED)
    log['门框'] = [n for k in range(1, 5) for n in frames(k)]
    # 2 班牌和键盘
    for name in ('班牌', '门禁键盘'):
        Z.SHARED[name] = next(o.data for o in bpy.data.objects if o.name.endswith('_'+name))
    for k in range(5):
        spare(k)
    lettering()
    # 3 样板间：墙裙、窗、窗帘随上沿重做
    src = {o.name[len(PRE):]: o for o in bpy.data.objects if o.name.startswith(PRE)}
    cloth = {}
    was = dict(R.CURTAIN)
    for low in (0, 1):
        R.CURTAIN.update(H.CURTAIN[low])
        cloth[low] = W.mesh_of('束起的窗帘_'+('一层' if low == 0 else '二层以上'), W.curtain)
    R.CURTAIN.update(was)
    N.CHANGED.clear()
    sample = next(r for r in H.ROOMS if (r['b'], r['i']) == SAMPLE_AT)
    g = Room(sample, 1)
    assert abs(g.dx) < 1e-6 and abs(g.back-R.COL_W) < 1e-6
    W.lining(g)
    windows(g, 1)
    for tail, x, y in drapes(g):
        o = bpy.data.objects[PRE+'窗帘_'+tail]
        o.data = cloth[1]
        assert abs((W.WORLD.inverted()@o.matrix_world).translation.x-x) < .012, (tail, x)
        o['版本'], o[REVIEW] = TAG, '随窗上沿抬高'
    for name in ('墙裙与墙面', '推拉窗', '窗帘轨道'):
        bpy.data.objects[PRE+name][REVIEW] = '窗和门的上沿改到 2.83 m'
    assert sorted(N.CHANGED) == sorted(PRE+n for n in ('墙裙与墙面', '推拉窗', '窗帘轨道')), N.CHANGED
    log['样板间重做'] = sorted(N.CHANGED)+[PRE+'窗帘_'+t for t, *_ in drapes(g)]
    src = {n: bpy.data.objects[PRE+n] for n in src}
    # 4 其余 64 间
    fixed = dict(GRILLE=R.GRILLE, LAMP_Z=R.LAMP_Z, MIC_Z=R.MIC_Z)
    count = {}
    for r in H.ROOMS:
        for low in (0, 1):
            R.K, W.Z0 = low, F[low]
            for q, v in fixed.items():
                setattr(R, q, v+H.LIFT[low])
            W.PRE = 'TMP_'
            g = Room(r, low)
            shell(g, low)
            shells = {}
            for n in SHELL:
                o = bpy.data.objects['TMP_'+n]
                me = o.data
                me.name = f'ME_{r["b"]}教室{r["i"]}_{"一层" if low == 0 else "二层以上"}_{n}'
                shells[n] = me, o.matrix_world.copy(), {q: o[q] for q in ('依据', '可信度', '未核实')}
                bpy.data.objects.remove(o, do_unlink=True)
            W.PRE = PRE
            for k in ((0,) if low == 0 else (1, 2, 3, 4)):
                if (r['b'], r['i'], k) == H.SAMPLE:
                    continue
                made = furnish(r, k, g, src, cloth, shells)
                count[f'{B.FLOORS[k]} {H.key(r, k)}'] = dict(排法=r['type'], 平移=[round(g.dx, 4), round(g.dy, 4), round(F[k]-ZS, 4)], 后墙=round(g.back-R.COL_W, 4), 对象=len(made))
    R.K, W.Z0 = 1, ZS
    for q, v in fixed.items():
        setattr(R, q, v)
    bpy.context.view_layer.update()
    now = {o.name for o in bpy.data.objects if o.type == 'MESH'}
    assert len(count) == 64 and not [n for n in now if n.startswith(('TMP_', 'OLD_'))]
    gone = before-now
    assert gone == set(log['去掉的窗对象']), gone
    log['教室'], log['新增'], log['对象'] = count, len(now-before), len(now)
    s = bpy.context.scene
    s.name = f'教学楼 {VERSION}'
    assert '0.2.2 |' in s['版本']
    s['版本'] = s['版本'].replace('0.2.2 |', VERSION+' |')+'；65 间教室都有内饰，二层以上门窗上沿 2.83 m'
    print('LOG', json.dumps({q: v if isinstance(v, int) else len(v) for q, v in log.items()}, ensure_ascii=False), flush=True)
    if out == OUT:
        PREV.mkdir(parents=True, exist_ok=True)
        (PREV/'changes.json').write_text(json.dumps(log, ensure_ascii=False, indent=1)+'\n', encoding='utf-8')
    bpy.data.orphans_purge(do_recursive=True)
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(out), compress=True)
    print('SAVED', out, flush=True)


SAMPLE_AT = H.SAMPLE[:2]
if __name__ == '__main__':
    main()
