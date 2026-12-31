"""行政楼单体 0.2.2：北面按正面照片改。从 Admin_0_2_1.blend 增量构建。用户 2026-12-31 批准。

blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P scripts/admin_0_2_2.py [-- 输出.blend]

坐标同 0.1.0：局部 x 向东、y 向北（米），z=0 对应绝对标高 25.60 m。没有改的做法调用旧脚本，不改旧脚本。
依据：references/行政楼/xz01_北面正面_抖音MR373_日期未核实.webp。照片左边是东。机位在 measure_admin_0_2_2.py。
"""
from pathlib import Path
import sys

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent))
import admin_0_1_0 as A
import admin_0_1_1 as S1
import admin_0_2_0 as N
import admin_0_2_1 as O
from admin_0_1_0 import AX, BEIGE, BRICK, DARK, DOOR_N, FL1, FL3, GLASS, PAR, PLASTER, RF, SEAM, SOFFIT, STEEL, STONE, WHITE, WIN_N, X0, X1, XE, Y1, YN, Build, Face, cuts
from admin_0_1_1 import BAND, F3, F4, FIN_W, PLAN, S2, SECOND, SILL1, TOP, WIDE, glazing
from admin_0_1_2 import FIN_PANELS, JOINT, PLATE

ROOT = Path(__file__).resolve().parents[1]
BASE, OUT = ROOT/'models/blender/Admin_0_2_1.blend', ROOT/'models/blender/Admin_0_2_2.blend'
VERSION, TAG, REVIEW = '0.2.2', '行政楼 0.2.2', '行政楼 0.2.2 复核'
PHOTO = '北面正面照片 references/行政楼/xz01（抖音号 MR373，拍摄日期未核实）'
USER = '用户 2026-12-31'

LOW, UP, LINING, SKIRTING = O.NORTH_LOW, O.NORTH_UP, O.LINING, O.SKIRTING
REPLACED = [LOW, UP, LINING, SKIRTING]
BACK = 'XZ_涂料_北面后墙米灰'

OLD_WIN = (-46.40, -45.05)                                    # 平面上的窗，照片里是门
ENTRY = (-47.85, -45.17)                                      # 北面中间的门：洞口两边由深灰平板的边线量得
LEAF = 1.80                                                   # 双扇门总宽，推定；两侧补固定玻璃
FIN = .21                                                     # 竖片正面宽，24 根读数平均 0.22
BAYS = [(u+.17, v+.17) for u, v in WIDE]                       # 三、四层窗比南面整体偏东 0.17 m，照片 8 条边线的平均
SPLIT = .30, .70                                              # 三、四层三联窗两道竖梃占窗宽的比例
RAILS_UP, RAILS_LOW = (.27, .755), (.29, .765)                # 横梃占窗高的比例，三、四层和二层
CASE = .09                                                    # 二层窗套正面宽
WIDER = .10                                                   # 二层窗套外沿比原来的窗洞每边宽这么多，照片 16 条边线的平均
WINDOWS = [w for w in WIN_N if w != OLD_WIN]
UPPER = [(a-(WIDER if i else 0), b+(WIDER if i else 0), *S2) for i, bay in enumerate(SECOND) for a, b in bay]      # 最西一跨被树挡住，不动


def bars(F, a, b, z0, z1, d):
    """窗后的护栏：细竖杆和上面一根横杆。"""
    n = max(2, round((b-a)/.11))
    for i in range(1, n):
        x = a+(b-a)*i/n
        F.box(STEEL, x-.007, x+.007, d-.014, d, z0, z1-.02)
    F.box(STEEL, a, b, d-.02, d+.004, z1-.02, z1+.01)


def case(F, a, b, c, d, out=.10):
    """深灰窗套，返回里面的净口。"""
    F.box(DARK, a, a+CASE, -.30, out, c, d)
    F.box(DARK, b-CASE, b, -.30, out, c, d)
    F.box(DARK, a+CASE, b-CASE, -.30, out, d-.06, d)
    F.box(DARK, a+CASE, b-CASE, -.30, out, c, c+.06)
    return a+CASE, b-CASE, c+.06, d-.06


def panel(F, u, v, lo, hi, a, b, g=.045):
    """一扇开启扇的框。"""
    F.box(DARK, u, u+g, a, b, lo, hi)
    F.box(DARK, v-g, v, a, b, lo, hi)
    F.box(DARK, u+g, v-g, a, b, lo, lo+g)
    F.box(DARK, u+g, v-g, a, b, hi-g, hi)


def second(F, a, b, c, d):
    """二层窗。照片左边是东，即 x 大的一边：开启扇都在东侧。"""
    f, set_ = .05, .20
    a, b, c, d = case(F, a, b, c, d)
    w, h = b-a, d-c
    lo, hi = c+h*RAILS_LOW[0], c+h*RAILS_LOW[1]
    if w > 1.6:                                               # 宽窗：竖梃通高，东边约三分之一是开启扇
        m = b-w*.35
        glazing(F, a, b, c, d, (m,), rails=RAILS_LOW, sash=1, set_=set_)
    else:
        glazing(F, a, b, c, d, rails=RAILS_LOW, set_=set_)
        if w > .8:                                            # 中窗：上亮不分，中段东边六成是开启扇
            m = b-w*.60
            F.box(DARK, m-f/2, m+f/2, -set_-.07, -set_, lo+f/2, hi-f/2)
            panel(F, m+f/2, b-f, lo+f/2, hi-f/2, -set_-.06, -set_+.012)
    bars(F, a+f, b-f, c+f, lo-f/2, -set_-.075)


def entry(F):
    """北面中间的双扇玻璃门，两侧固定玻璃，上带亮窗。"""
    a, b = ENTRY
    top, head = 3.90, 2.55
    for u, v in ((a, a+.06), (b-.06, b)):                     # 两侧深灰窗套，与相邻窗同款
        F.box(DARK, u, v, -.30, .10, FL1-.01, top)
    F.box(DARK, a+.06, b-.06, -.30, .10, top-.05, top)
    u, v, z = (a+b-LEAF)/2, (a+b+LEAF)/2, top-.05
    F.door(u, v, FL1, z, head=head, leaves=2)
    for p, q in ((a+.06, u), (v, b-.06)):
        F.window(p, q, FL1, z, 1, FL1+head-.03, trim=0, set_=.145)
    F.box(STONE, a-.25, b+.25, 0, .90, -.05, FL1-.015)


def north_low():
    P = Build()
    F = Face(P, 'x', Y1, 1)
    first = [(a, b, SILL1, 3.90) for a, b in WINDOWS]
    gate = [(a, b, FL1, 3.90) for a, b in DOOR_N]
    mid = (*ENTRY, FL1, 3.90)
    up = UPPER
    plates = [(a, b, d) for a, b, _, d in first+[mid]]+[(a, b, d+.05) for a, b, _, d in gate]
    high = [(a, min(b, X1), SOFFIT-.01, JOINT[0]) for a, b, _ in plates if a < X1-.05]
    F.wall(BRICK, X0, XE, -.05, SOFFIT, [(a, b, c, SOFFIT) for a, b, c, _ in first+gate+[mid]])
    F.wall(BRICK, X0, X1, SOFFIT, JOINT[0], high)
    F.box(SEAM, X0+.03, X1-.03, -.30, -.03, *JOINT)
    F.wall(BRICK, X0, X1, JOINT[1], FL3-.30, up)
    for a, b, d in plates:
        parts = [(a, b)]
        if (a, b) == ENTRY:                                   # 两块拼，中间留缝
            m = (a+b)/2
            parts = [(a, m-.004), (m+.004, b)]
            F.box(SEAM, m-.004, m+.004, -.25, -.025, d, JOINT[0])
        for u, v in parts:
            F.box(PLATE, u, v, -.25, -.015, d, SOFFIT)
            if u < X1-.05:
                F.box(PLATE, u, min(v, X1), -.25, -.015, SOFFIT, JOINT[0])
    for a, b, c, d in first:
        F.window(a, b, c, d, 2 if b-a < 2 else 3, 2.95)
    for w in up:
        second(F, *w)
    for a, b, c, d in gate:
        F.door(a, b, c, d, head=2.55, leaves=2 if b-a > 1.2 else 1)
        F.box(DARK, a-.05, b+.05, -.30, .10, d, d+.05)
        F.box(STONE, a-.25, b+.25, 0, .90, -.05, FL1-.015)
    entry(F)
    A.make(P, LOW, 'XZ_外立面', ((X0+XE)/2, Y1, 3), '二层窗的位置、窗套、分格和窗后栏杆按照片，误差约 0.2 m。一层门窗左右位置按平面，照片能看到的几处相符。中间的门：洞口宽度和上面两块拼的平板按照片，双扇玻璃门由用户确认',
           '中间的门：门扇总宽 1.80 m、两侧固定玻璃、门头高和台阶为推定，被树挡住。一、二层的高度照片读数比模型低约 0.2 m，与误差相当，没有改。一层窗的分格、最西两跨和西北角被树挡住，仍照南面推定；'
           '二层最西一跨的宽窗后面 5 cm 是西北楼梯间的墙', f'{PHOTO}；{PLAN}；{USER}')


def north_up():
    """白色板带、女儿墙与 0.2.1 相同，改竖片宽度、后墙颜色和窗。"""
    P = Build()
    F = Face(P, 'x', YN, 1)
    a, b, g = X0+.42, X1-.42, .004
    for x0, x1 in zip(cuts(a, b, 1.2), cuts(a, b, 1.2)[1:]):
        F.box(WHITE, x0+g, x1-g, -.04, 0, *BAND)
        F.box(WHITE, x0+g, x1-g, -.04, .10, TOP, 16.42)
        F.box(WHITE, x0+g, x1-g, -.04, 0, 16.42, 16.80)
        F.box(WHITE, x0+g, x1-g, -.04, .10, 16.80, PAR)
    F.box(SEAM, a, b, -.06, -.04, BAND[0]+.02, BAND[1]-.02)
    F.box(SEAM, a, b, -.06, -.04, TOP+.02, PAR-.02)
    F.box(WHITE, a, b, -1.0, -.06, BAND[1]-.07, BAND[1])
    F.box(WHITE, a, b, -1.0, -.06, TOP, TOP+.06)
    F.box(WHITE, a, b, -1.419, -.06, BAND[0]+.02, BAND[0]+.06)
    step, gap = (TOP-BAND[1])/FIN_PANELS, .006
    for x in FIN_W:
        F.box(SEAM, x+.006, x+FIN-.006, -.914, .014, BAND[1]+.02, TOP-.02)
        for i in range(FIN_PANELS):
            F.box(WHITE, x, x+FIN, -.92, .02, BAND[1]+i*step+(gap if i else 0), BAND[1]+(i+1)*step-(gap if i < FIN_PANELS-1 else 0))
    W = Face(P, 'x', YN-1.0, 1)
    holes = [(x+u, x+v, *z) for x in AX[:5] for u, v in BAYS for z in (F3, F4)]
    W.wall(BACK, a, b, BAND[1], RF-.35, holes, .25)
    f, set_ = .05, .10
    for u, v, c, d in holes:
        m = [u+(v-u)*k for k in SPLIT]
        glazing(W, u, v, c, d, m, rails=RAILS_UP, set_=set_)
        for q in m:                                           # 竖梃比横梃粗
            W.box(DARK, q-.045, q+.045, -set_-.075, -set_+.004, c+f, d-f)
        lo, hi = (c+(d-c)*r for r in RAILS_UP)
        p, q = m[0]+.045, m[1]-.045                           # 中间一格两扇推拉，前后错开
        s = (p+q)/2
        panel(W, p, s+.025, lo+f/2, hi-f/2, -set_-.028, -set_+.012)
        panel(W, s-.025, q, lo+f/2, hi-f/2, -set_-.066, -set_-.042)
        bars(W, u+f, v-f, c+f, lo-f/2, -set_-.08)
    F.box(PLASTER, a, b, -.30, -.06, RF-.40, PAR-.004)
    A.make(P, UP, 'XZ_外立面', ((X0+X1)/2, YN, 13), '竖片按照片：看得清的 24 根与模型相差不超过 0.12 m，正面宽 0.21 m。窗的位置、分格、推拉扇和窗后栏杆按照片，误差约 0.2 m',
           '最西 2 根竖片在画面外，照南面。窗的分格各扇统一用 3:4:3，照片中个别窗差约 0.1 m。后墙颜色由照片目测。照片里竖片上的两块白色板状设备和一个摄像头，用户决定不做', f'{PHOTO}；{O.NW_AIR}；{USER}')


def main():
    args = sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
    out = Path(args[0]).resolve() if args else OUT
    bpy.ops.wm.open_mainfile(filepath=str(BASE))
    before = {o.name for o in bpy.data.objects}
    for n in REPLACED:
        o = bpy.data.objects[n]
        me = o.data
        bpy.data.objects.remove(o, do_unlink=True)
        bpy.data.meshes.remove(me)
    A.TAG = TAG
    S1.material(BACK, BEIGE, (.50, .47, .425), .55, (PHOTO, '颜色由阴天照片目测，没有引擎贴图'))
    north_low()
    north_up()
    moved = 0
    for i, (axis, plane, a, b, c, d) in enumerate(N.HOLES):   # 同 0.2.1：北窗窗台 0.20；中间一扇换成门洞
        if axis == 'x' and plane == N.IN[3] and c == .75:
            N.HOLES[i] = (axis, plane, *ENTRY, FL1-.1, 3.95) if (a, b) == OLD_WIN else (axis, plane, a, b, SILL1, d)
            moved += 1
    assert moved == len(WIN_N) and (('x', N.IN[3], *ENTRY, FL1-.1, 3.95) in N.HOLES)
    N.lining()
    N.skirting()
    for n in REPLACED:
        o = bpy.data.objects[n]
        for k in list(o.keys()):
            if '复核' in k:
                del o[k]
        o[REVIEW], o['版本'] = '北面按照片改', TAG
    assert {o.name for o in bpy.data.objects} == before
    s = bpy.context.scene
    s.name = f'行政楼 {VERSION}'
    assert '0.2.1' in s['版本'], s['版本']
    s['版本'] = s['版本'].replace('0.2.1', VERSION)
    for n in REPLACED:
        print('OBJ', n, len(bpy.data.objects[n].data.polygons))
    bpy.data.orphans_purge(do_recursive=True)
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(out), compress=True)
    print('SAVED', out, flush=True)


if __name__ == '__main__':
    main()
