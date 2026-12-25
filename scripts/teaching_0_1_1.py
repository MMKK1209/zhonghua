"""教学楼单体 0.1.1：从 0.1.0 增量，按 2026-12-25 新增的实景改平台和南院电梯。

blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P scripts/teaching_0_1_1.py [-- 输出.blend]

用户 2026-12-25 要求核对走廊延伸出来的平台，并同意下列改动：
A 南院转角平台：0.1.0 误做成从长廊往上的大台阶。平面上的箭头标“下”，实景是与二层齐平的整块平台，下面是通往地下的楼梯口。
B 南楼北侧平台：边梁加深，斜柱按 A 的斜率。
C 北楼南侧平台：东南角补齐，边梁加深，斜柱分开。
D 南院电梯：北移 1 m，外凸 2.4 m，井顶加带百叶的机房盖。
A 平台西面、C 平台东西两面的边梁，下半截向外斜，与斜柱同在一个斜面上。尺寸怎么来的见 photo_cameras_teaching_0_1_1.py。
沿用 teaching_0_1_0.py 的函数，重算后与旧网格相同的对象原样保留，只换真正变了的。
"""
import json
from pathlib import Path
import sys

import bpy
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import teaching_plan as T
from teaching_plan import CX, F, GROUND, N0, S1, X, Y

ROOT = Path(__file__).resolve().parents[1]
BASE, OUT = ROOT/'models/blender/Teaching_0_1_0.blend', ROOT/'models/blender/Teaching_0_1_1.blend'
PREV = ROOT/'previews/Teaching_0_1_1'
VERSION, REVIEW = '0.1.1', '教学楼 0.1.1 复核'

from teaching_plan_0_1_1 import *                              # 尺寸，同时把平面数据换成 0.1.1 的
import teaching_0_1_0 as B
from stream_v6_9_2 import Build, cuts
from teaching_0_1_0 import AIR, BLUE, COAT, CONCRETE, DARK, GREY, JX, LIFT_DARK, LIFT_STEEL, PAVING, PLAN, SKIN, SOFFIT, STEEL, STONE, USER, WHITE, YARD, bars, rail, steps

REF = lambda n: 'references/'+n
SNOW, GROUP = '抖音雪景视频 '+REF('export_1798181436318.MP4'), '南楼三层合影的背景 '+REF('148F07F602893B5BE22C11AA196A0A43.png')
ASKED = '用户 2026-12-25 要求按实景核对平台并同意修改'
CHANGED, ADDED, SAME, REMOVED = [], [], [], []
WHY = {}


def sig(o):
    """顶点（世界坐标）、面和材质，按存放顺序。同一段代码重算的网格顺序相同。"""
    m = o.data
    c, n, i, v = np.empty(len(m.vertices)*3), *(np.empty(len(x), 'i4') for x in (m.polygons, m.polygons, m.loops))
    m.vertices.foreach_get('co', c)
    m.polygons.foreach_get('loop_total', n)
    m.polygons.foreach_get('material_index', i)
    m.loops.foreach_get('vertex_index', v)
    w = np.array(o.matrix_world)
    return c.reshape(-1, 3)@w[:3, :3].T+w[:3, 3], n, i, v, [x.name for x in m.materials]


def same(a, b):
    a, b = sig(a), sig(b)
    return a[4] == b[4] and all(x.shape == y.shape for x, y in zip(a[:4], b[:4])) and np.abs(a[0]-b[0]).max() < 1e-4 and all((x == y).all() for x, y in zip(a[1:4], b[1:4]))


_make = B.make


def make(P, name, col, origin, sure, unknown, source):
    old = bpy.data.objects.get(name)
    if old:
        me = old.data
        names = old.name, me.name
        old.name, me.name = 'OLD_'+name, 'OLD_ME_'+name
    o = _make(P, name, col, origin, sure, unknown, source)
    bpy.context.view_layer.update()
    if old and o and same(o, old):
        m = o.data
        bpy.data.objects.remove(o, do_unlink=True)
        bpy.data.meshes.remove(m)
        old.name, me.name = names
        SAME.append(name)
        return old
    if old:
        bpy.data.objects.remove(old, do_unlink=True)
        if not me.users:
            bpy.data.meshes.remove(me)
        if o is None:
            REMOVED.append(name)
            return None
    if o:
        (CHANGED if old else ADDED).append(name)
        o[REVIEW] = WHY.get('now', '')
    return o


B.make = make
B.TAG = '教学楼 '+VERSION


# ---------------------------------------------------------------- 构件
def swap(axis):
    return (lambda s, c, z: (s, c, z)) if axis == 'x' else (lambda s, c, z: (c, s, z))


def fascia(P, axis, s, out, c0, c1, low, knee, k, t=.25):
    """边梁。s：外皮位置，out：朝外的方向，knee 以下按斜率 k 向外斜。c0、c1：另一方向的范围。"""
    p = swap(axis)
    e = lambda z: s+out*k*max(knee-z, 0)
    for a, b in ((knee, Z2), (low, knee)):
        P.solid(COAT, [p(e(a), c0, a), p(e(a), c1, a), p(e(a)-out*t, c1, a), p(e(a)-out*t, c0, a)], [p(e(b), c0, b), p(e(b), c1, b), p(e(b)-out*t, c1, b), p(e(b)-out*t, c0, b)])
    return lambda z: e(z)-out*t


def between(P, axis, c, out, s0, s1, low, knee, t=.25):
    """夹在两道边梁之间的一道，端头跟着斜。s0、s1：端头位置随高度变化的函数。"""
    p = swap(axis)
    for a, b in ((knee, Z2), (low, knee)):
        P.solid(COAT, [p(s0(a), c, a), p(s1(a), c, a), p(s1(a), c-out*t, a), p(s0(a), c-out*t, a)], [p(s0(b), c, b), p(s1(b), c, b), p(s1(b), c-out*t, b), p(s0(b), c-out*t, b)])


def legs(P, axis, s, out, top, knee, k, rows, foot=GROUND-.06):
    """斜柱，外皮与斜面 s+out*k*(knee-z) 重合。"""
    p = swap(axis)
    e = lambda z: s+out*k*(knee-z)
    for h0, h1, f0, f1 in rows:
        P.solid(COAT, [p(e(foot), f0, foot), p(e(foot), f1, foot), p(e(foot)-out*LEG, f1, foot), p(e(foot)-out*LEG, f0, foot)],
                [p(e(top), h0, top), p(e(top), h1, top), p(e(top)-out*LEG, h1, top), p(e(top)-out*LEG, h0, top)])


def corner(log):
    """A 南院转角平台。"""
    WHY['now'] = '大台阶改成与二层齐平的平台'
    P, R = Build(), Build()
    x0, x1, y0, y1 = A['x0'], CX-.0005, S1+.0005, A['y1']
    w = fascia(P, 'x', x0, -1, y0, y1, A['low'], A['knee'], A['k'])
    between(P, 'x', y1, 1, w, lambda z: x1, A['low'], A['knee'])
    P.box(CONCRETE, x0+.25, x1, y0, y1-.25, Z2-.30, Z2-.03)
    P.box(PAVING, x0+.25, x1, y0, y1-.25, Z2-.03, Z2)
    P.box(COAT, x0+.25, x1, y0, y1-.25, Z2-.33, Z2-.3001)
    legs(P, 'x', x0, -1, A['low'], A['knee'], A['k'], A_LEGS)
    make(P, 'JX_南院转角平台', '平台', (-27, 24.4, Z2), f'轮廓按一层平面虚线，与雪景视频、庭院照片一致；栏板与二层长廊齐平见视频；{ASKED}。斜柱和边梁由两张照片交会，误差约 0.3 m',
         '铺地、板厚、底面梁格为推定；平台与外廊之间没有拍到，按敞开做', f'{PLAN}；{SNOW}；{YARD}；{JX(4)}')
    rail(R, 'y', x0+.06, S1+.02, y1-.09, Z2, inner=1)
    rail(R, 'x', y1-.06, x0+.04, CX-.03, Z2, inner=-1)
    make(R, 'JX_南院转角平台_栏板', '平台', (-27, 24.4, Z2+.6), '穿孔栏板按庭院照片和视频', '分格为推定', f'{YARD}；{SNOW}')
    log['转角平台'] = dict(宽=round(CX-x0, 2), 深=round(y1-S1, 2), 边梁=round(Z2-A['low'], 2))


def pit(log):
    """A 平台下面通往地下的楼梯口。"""
    WHY['now'] = '平面标“下”，照片是矮墙和栏杆围着的楼梯口'
    P, R = Build(), Build()
    q = PIT
    x0, x1, y0, y1, ix, a, b, fl = q['x0'], q['x1'], q['y0'], q['y1'], q['ix'], q['iy0'], q['iy1'], q['floor']
    px0, px1, py = X(1172), X(1227), 20.42                    # 平面上的支承墙
    P.box(COAT, x0, ix, y0, y1, fl, q['top'])
    P.box(COAT, ix+.0005, x1, b, y1, fl, q['top'])
    P.box(COAT, ix+.0005, px0-.0005, y0, a, fl, q['top'])
    P.box(COAT, px1+.0005, x1, y0, a, fl, q['top'])
    P.box(COAT, px0, px1, y0, py, fl, Z2-.3301)
    s, z = x1, F[0]
    for i, n in enumerate(FLIGHTS):
        e = steps(P, 'x', a, b, s, -1, n, TREAD, z, -RISE, floor=fl, mat=STONE)
        z -= RISE*n
        t = e-1.46 if i < 2 else ix+.0005
        P.box(CONCRETE, t, e, a, b, fl, z-.03)
        P.box(STONE, t, e, a, b, z-.03, z)
        s = t
    assert abs(z-PIT_LOW) < 1e-6 and s >= ix
    make(P, 'JX_南院地下楼梯', '楼梯', (-27, 24.4, 0), '起步线、宽 8.1 m、12 级加平台再 12 级按一层平面，箭头标“下”；矮墙高 0.83 m 由庭院照片量得',
         f'每级 0.15 m 和往下的总深为推定，没有地下层平面；做到 {PIT_LOW+25.6:.2f} 处用墙封住，地下室没有做', f'{PLAN}；{YARD}；{JX(4)}')
    zt = q['rail']
    cw, cn, cs = (x0+ix)/2, (b+y1)/2, (y0+a)/2
    for axis, c, u, v in (('y', cw, y0+.02, y1-.02), ('x', cn, cw, x1-.05), ('x', cs, cw, px0+.02), ('x', cs, px1-.02, x1-.05)):
        p = swap(axis)
        R.tube(STEEL, [p(u, c, zt-.022), p(v, c, zt-.022)], .022, 8)
        for m in cuts(u+.03, v-.03, .11):
            g = p(m, c, 0)
            R.box(STEEL, g[0]-.008, g[0]+.008, g[1]-.008, g[1]+.008, q['top']-.01, zt-.03)
    make(R, 'JX_南院地下楼梯_矮墙栏杆', '楼梯', (-27, 24.4, 2), '矮墙上的竖杆栏杆和 2.15 m 顶高按庭院照片', '竖杆间距为推定；梯段中间的扶手没有拍到，没有做', f'{YARD}；{JX(4)}')
    log['地下楼梯'] = dict(级数=sum(FLIGHTS), 底标高=round(PIT_LOW+25.6, 2))


def south(log):
    """B 南楼北侧平台。"""
    WHY['now'] = '边梁按视频加深，斜柱按转角平台的斜率'
    P = Build()
    x0, x1, y1 = Bd['x0'], Bd['x1'], Bd['y1']
    y0, lo, bo = S1+.0005, Bd['low'], Bd['board']
    P.box(CONCRETE, x0+.25, x1-.25, y0, y1-.25, Z2-.30, Z2-.03)
    P.box(PAVING, x0+.25, x1-.25, y0, y1-.25, Z2-.03, Z2)
    P.box(SOFFIT, x0+.10, x1-.10, y0, y1-.10, bo+.03, bo+.05)
    for mat, a, b, t, d in ((COAT, lo, Z2, .25, 0), (WHITE, bo, lo-.0001, .10, .003)):
        P.box(mat, x0+d, x1-d, y1-t, y1-d, a, b)
        P.box(mat, x0+d, x0+t, y0, y1-t-.0001, a, b)
        P.box(mat, x1-t, x1-d, y0, y1-t-.0001, a, b)
    legs(P, 'y', y1-.001, 1, Bd['knee'], Bd['knee'], Bd['k'], B_LEGS)
    P.box(COAT, X(791), X(795.5), Y(1572), Y(1547), GROUND-.05, bo+.0299)
    make(P, 'JX_南楼北侧平台', '平台', (-64, 21.5, Z2), f'轮廓和斜柱平面位置按一层平面；东北角、边梁和白边的高度由雪景视频量得；{ASKED}',
         '斜柱被树挡住，斜率按转角平台；底面穿孔吊顶和铺地为推定。0.1.0 把庭院照片右上角的外廊吊顶认成了这座平台的底面，已更正', f'{PLAN}；{SNOW}')


def north(log):
    """C 北楼南侧平台。"""
    WHY['now'] = '东南角补齐，边梁加深，斜柱分开'
    P, R = Build(), Build()
    x0, x1, y0, y1 = C['x0'], C['x1'], C['y0'], N0-.0005
    lo, kn = C['low'], C['knee']
    w = fascia(P, 'x', x0, -1, y0, y1, lo, kn, C['kw'])
    e = fascia(P, 'x', x1, 1, y0, y1, lo, kn, C['ke'])
    between(P, 'x', y0, -1, w, e, lo, kn)
    P.box(CONCRETE, x0+.25, x1-.25, y0+.25, y1, Z2-.30, Z2-.03)
    P.box(PAVING, x0+.25, x1-.25, y0+.25, y1, Z2-.03, Z2)
    z = lo+.04
    P.box(SOFFIT, w(z)-.05, e(z)+.05, y0+.20, y1, z, z+.02)
    legs(P, 'x', x0, -1, lo, kn, C['kw'], C_WEST)
    legs(P, 'x', x1, 1, lo, kn, C['ke'], C_EAST)
    make(P, 'JX_北楼南侧平台', '平台', (-54, 85, Z2), f'外轮廓、边梁和斜柱由 2026 年照片反算，斜柱脚与一层平面相符；{ASKED}',
         '只有一张照片，南北方向误差可能到 0.5 m；西侧斜柱被树和人挡住一部分；底面和铺地为推定', f'{PLAN}；{JX(24)}')
    rail(R, 'y', x0+.06, y0+.09, N0-.02, Z2, inner=1)
    rail(R, 'y', x1-.06, y0+.09, N0-.02, Z2, inner=-1)
    rail(R, 'x', y0+.06, x0+.04, x1-.04, Z2, inner=1)
    make(R, 'JX_北楼南侧平台_栏板', '平台', (-54, 85, Z2+.6), '样式按 2026 年照片', '分格为推定', JX(24))
    log['北楼南侧平台'] = dict(宽=round(x1-x0, 2), 深=round(N0-y0, 2), 边梁=round(Z2-lo, 2))


def lift(log):
    """D 南院电梯。做法同 0.1.0 的 lifts，井顶加机房盖。"""
    WHY['now'] = '按合影改位置、外凸和井顶'
    P, G = Build(), Build()
    y0, y1, (c,), dw = LIFT
    x0, x1 = SHAFT_X, CX-.02
    zt, zb = GLASS_TOP, GROUND+.35
    P.box(STONE, x0-.05, x1, y0-.05, y1+.05, GROUND-.05, zb)
    lv = [zb]+[F[k]-.05 for k in range(1, 5)]+[zt]
    zs = sorted(lv+[(a+b)/2 for a, b in zip(lv, lv[1:]) if b-a > 2])
    h, d = .03, .07                                            # 照片里外面看不到框，框收在玻璃后面
    u0, v0, v1 = x0+d, y0+d, y1-d
    for x, y in [(u0, y) for y in cuts(v0, v1, 1.55)]+[(x, y) for x in cuts(u0, x1, 1.4)[1:-1] for y in (v0, v1)]:
        P.box(LIFT_DARK, x-h, x+h, y-h, y+h, zb, zt)
    for z in zs[1:-1]:
        P.box(LIFT_DARK, u0-.02, u0+.02, v0+.01, v1-.01, z-.025, z+.025)
        for y in (v0, v1):
            P.box(LIFT_DARK, u0+.01, x1-.001, y-.02, y+.02, z-.025, z+.025)
    G.box(BLUE, x0-.006, x0+.006, y0+.02, y1-.02, zb-.010, zt+.010)
    for y in (y0, y1):
        G.box(BLUE, x0+.02, x1, y-.006, y+.006, zb-.010, zt+.010)
    g = .006                                                  # 玻璃分缝
    for y in cuts(y0+.02, y1-.02, 1.55)[1:-1]:
        P.box(GREY, x0-.009, x0-.005, y-g, y+g, zb, zt)
    for z in zs[1:-1]:
        P.box(GREY, x0-.0085, x0-.0051, y0+.02, y1-.02, z-g, z+g)
        for y, s in ((y0, -1), (y1, 1)):
            P.box(GREY, x0+.02, x1-.001, *sorted((y+s*.005, y+s*.009)), z-g, z+g)
    # 机房盖：白色，两层线脚，西面百叶
    m = CAP_TOP-.20
    P.box(WHITE, x0-.07, x1, y0-.07, y1+.07, zt, m)
    P.box(WHITE, x0-.13, x1, y0-.13, y1+.13, m+.0001, m+.11)
    P.box(WHITE, x0-.20, x1, y0-.20, y1+.20, m+.1101, CAP_TOP)
    for z in np.linspace(zt+.10, m-.14, 14):
        P.box(GREY, x0-.095, x0-.0701, 38.31, 39.47, z, z+.035)
    for k in range(5):
        a, b, z = c-dw/2, c+dw/2, F[k]
        for u, v in ((a+.0005, a+.05), (b-.05, b-.0005)):
            P.box(LIFT_STEEL, CX+.03, CX+.20, u, v, z, z+2.15)
        P.box(LIFT_STEEL, CX+.03, CX+.20, a+.0005, b-.0005, z+2.15, z+2.1995)
        for u, v in ((a+.05, c-.002), (c+.002, b-.05)):
            P.box(LIFT_STEEL, CX+.07, CX+.11, u, v, z+.006, z+2.146)
        P.box(STEEL, CX+.006, CX+.20, a+.05, b-.05, z-.01, z+.003)
        q = b+.18
        P.box(LIFT_STEEL, CX+.1805+SKIN, CX+.205+SKIN, q, q+.09, z+1.05, z+1.27)
    P.box(LIFT_STEEL, x0+.35, x1-.12, y0+.22, y1-.22, F[0]-.02, F[0]+2.45)
    make(P, 'JX_南院电梯_井架与轿厢', '电梯', ((x0+x1)/2, (y0+y1)/2, 10), f'一部，一到五层都停，{USER}；井宽 3.0 m、位置、外凸 2.4 m、机房盖和百叶由合影背景反算，误差约 0.2 m；{ASKED}',
         '厅门在井内的偏移由录屏推得，误差约 0.5 m；轿厢和井内构件为推定；照片里是点支玻璃，驳接爪没有做', f'{GROUP}；{JX(12, 25)}')
    make(G, 'JX_南院电梯_蓝玻璃', '电梯', ((x0+x1)/2, (y0+y1)/2, 10), '蓝玻璃和分格按合影背景', '颜色目测', GROUP)
    log['南院电梯'] = dict(宽=round(y1-y0, 2), 外凸=round(CX-x0, 2), 盖顶=round(CAP_TOP+25.6, 2))


# ---------------------------------------------------------------- 文件
PLANNED = {'JX_南院大台阶', 'JX_南院大台阶_栏板', 'JX_南楼北侧平台', 'JX_北楼南侧平台', 'JX_北楼南侧平台_栏板', 'JX_南院电梯_井架与轿厢', 'JX_南院电梯_蓝玻璃'} | {
    f'JX_{f}_长廊_{n}' for f in B.FLOORS for n in ('墙体与柱', '外廊墙砖与涂料', '平顶', '外廊筒灯')} | {f'JX_{f}_穿孔栏板' for f in B.FLOORS[1:]}
NEW = ['JX_南院地下楼梯', 'JX_南院地下楼梯_矮墙栏杆', 'JX_南院转角平台', 'JX_南院转角平台_栏板']


def main():
    args = sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
    out = Path(args[0]).resolve() if args else OUT
    bpy.ops.wm.open_mainfile(filepath=str(BASE))
    for c in bpy.data.collections['教学楼'].children:
        B.COLL[c.name[3:]] = c
    before = len([o for o in bpy.data.objects if o.type == 'MESH'])
    log = {}
    for n in ('JX_南院大台阶', 'JX_南院大台阶_栏板'):
        o = bpy.data.objects[n]
        me = o.data
        bpy.data.objects.remove(o, do_unlink=True)
        bpy.data.meshes.remove(me)
        REMOVED.append(n)
    WHY['now'] = '南院电梯移位，厅门洞和栏板跟着移'
    for k in range(5):
        B.walls(k, {})
    WHY['now'] = '平台和电梯处的栏板重新断开'
    for k in range(1, 5):
        B.edges(k, {})
    corner(log)
    pit(log)
    south(log)
    north(log)
    lift(log)
    assert set(CHANGED) <= PLANNED and sorted(ADDED) == sorted(NEW), (sorted(set(CHANGED)-PLANNED), ADDED)
    s = bpy.context.scene
    s.name = f'教学楼 {VERSION}'
    s['版本'] = f'{VERSION} | 三栋楼、东侧长廊、转角平台和地下楼梯口、二层平台、电梯、五座连桥'
    log.update(变=sorted(CHANGED), 增=sorted(ADDED), 减=sorted(REMOVED), 重算后相同=len(SAME))
    now = len([o for o in bpy.data.objects if o.type == 'MESH'])
    assert now == before+len(ADDED)-len(REMOVED), (before, now)
    assert not [o.name for o in bpy.data.objects if o.name.startswith('OLD_')]
    print('LOG', json.dumps(log, ensure_ascii=False), flush=True)
    print('COUNT', now, flush=True)
    if out == OUT:
        PREV.mkdir(parents=True, exist_ok=True)
        (PREV/'changes.json').write_text(json.dumps(log, ensure_ascii=False, indent=1)+'\n', encoding='utf-8')
    bpy.data.orphans_purge(do_recursive=True)
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(out), compress=True)
    print('SAVED', out, flush=True)


if __name__ == '__main__':
    main()
