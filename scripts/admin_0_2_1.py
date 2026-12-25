"""行政楼单体 0.2.1：北面按南面的做法重做。从 Admin_0_2_0.blend 增量构建。

blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P scripts/admin_0_2_1.py [-- 输出.blend]

坐标同 0.1.0：局部 x 向东、y 向北（米），z=0 对应绝对标高 25.60 m。没有改的做法调用旧脚本，不改旧脚本。
依据：西北角鸟瞰 references/ref_17.jpg 看得到北面顶部的白色板带和两端砖壁，与南面同款；往下被教学楼挡住。
用户 2026-12-25 定：一至四层都照南面做，竖片和窗的 x 坐标与南面相同，一层窗台一起降到 0.20。
"""
from pathlib import Path
import sys

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent))
import admin_0_1_0 as A
import admin_0_1_2 as C
import admin_0_2_0 as N
from admin_0_1_0 import (BEIGE, BRICK, CONCRETE, DARK, DEEP, DOOR_N, FL1, FL2, FL3, FL4, FLOOR, LIFT, NOTCH, PAR, PLASTER, RF, SEAM, SECTION, SOFFIT, STAIR_A, STAIR_B, STONE, VOID, WHITE, WIN_N,
                         X0, X1, XE, Y0, Y1, YN, YS, AX, Build, Face, cuts, rects)
from admin_0_1_1 import AIR, BAND, F3, F4, FIN, FIN_W, PLAN, S2, SECOND, SILL1, TOP, WEST_UP, EAST_UP, WIDE, glazing
from admin_0_1_2 import FIN_PANELS, JOINT, N34, PLATE, W3, W4, WEST_WIN

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT/'models/blender/Admin_0_2_0.blend'
OUT = ROOT/'models/blender/Admin_0_2_1.blend'
VERSION, TAG, REVIEW = '0.2.1', '行政楼 0.2.1', '行政楼 0.2.1 复核'

NW_AIR = '西北角鸟瞰 references/ref_17.jpg'
NE_P = '东北角 references/ref_15.jpg'
USER = '用户 2026-12-25 决定北面按南面的外观做'

NORTH_LOW, NORTH_UP, NORTH_OLD = 'XZ_外立面_北面_一二层灰砖墙与门窗', 'XZ_外立面_北面三四层_白色竖片与窗', 'XZ_外立面_北面三四层_灰砖墙与窗'
EDGE, PLATES = 'XZ_外立面_北面挑出底边', 'XZ_室内_楼板'
LINING, SKIRTING = 'XZ_一层_外墙内侧白墙面', 'XZ_一层_踢脚线'
REPLACED = [NORTH_LOW, EDGE, EAST_UP, WEST_UP, PLATES, LINING, SKIRTING]
ADDED, REMOVED = [NORTH_UP], [NORTH_OLD]
BACK = YN-1.25                                                # 三、四层后墙内皮，楼板到此为止


def copy_text(name):
    """旧对象的依据、可信度、未核实。"""
    o = bpy.data.objects[name]
    return o['可信度'], o['未核实'], o['依据']


# ---------------------------------------------------------------- 北面
def north_low():
    """同 admin_0_1_2.south_low，换成北墙的平面和北面一层的门窗位置。"""
    P = Build()
    F = Face(P, 'x', Y1, 1)
    first = [(a, b, SILL1, 3.90) for a, b in WIN_N]
    gate = [(a, b, FL1, 3.90) for a, b in DOOR_N]
    second = [(a, b, *S2) for bay in SECOND for a, b in bay]
    plates = [(a, b, d) for a, b, _, d in first]+[(a, b, d+.05) for a, b, _, d in gate]
    high = [(a, min(b, X1), SOFFIT-.01, JOINT[0]) for a, b, _ in plates if a < X1-.05]
    F.wall(BRICK, X0, XE, -.05, SOFFIT, [(a, b, c, SOFFIT) for a, b, c, _ in first+gate])
    F.wall(BRICK, X0, X1, SOFFIT, JOINT[0], high)
    F.box(SEAM, X0+.03, X1-.03, -.30, -.03, *JOINT)
    F.wall(BRICK, X0, X1, JOINT[1], FL3-.30, second)
    for a, b, d in plates:
        F.box(PLATE, a, b, -.25, -.015, d, SOFFIT)
        if a < X1-.05:
            F.box(PLATE, a, min(b, X1), -.25, -.015, SOFFIT, JOINT[0])
    for a, b, c, d in first:
        F.window(a, b, c, d, 2 if b-a < 2 else 3, 2.95)
    for a, b, c, d in second:
        w = b-a
        if w > 1:
            glazing(F, a, b, c, d, (a+w*(.34 if w > 2 else .60),), sash=1, set_=.20, trim=.10)
        else:
            glazing(F, a, b, c, d, set_=.20, trim=.10)
    for a, b, c, d in gate:
        F.door(a, b, c, d, head=2.55, leaves=2 if b-a > 1.2 else 1)
        F.box(DARK, a-.05, b+.05, -.30, .10, d, d+.05)
        F.box(STONE, a-.25, b+.25, 0, .90, -.05, FL1-.015)
    A.make(P, NORTH_LOW, 'XZ_外立面', ((X0+XE)/2, Y1, 3), '一层门窗的左右位置按平面。其余按南面推定，可信度低：'+USER,
           '一、二层没有照片，被教学楼挡住。二层窗的数量、位置和高度，一层窗下沿 0.20 m、门窗上方的平板和通长横缝都照搬南面；'
           '二层最西一跨的宽窗后面 5 cm 是西北楼梯间的墙，能隔着玻璃看到', f'{PLAN}；{USER}')


def north_up():
    """同 admin_0_1_2.south_up，换成北面的外皮。女儿墙内侧一并做。"""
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
    holes = [(x+u, x+v, *z) for x in AX[:5] for u, v in WIDE for z in (F3, F4)]
    W.wall(BEIGE, a, b, BAND[1], RF-.35, holes, .25)
    for u, v, c, d in holes:
        w = (v-u)/3
        glazing(W, u, v, c, d, (u+w, u+2*w), sash=1 if (u-AX[0]) % 8.4 > 2 else 0)
    F.box(PLASTER, a, b, -.30, -.06, RF-.40, PAR-.004)        # 女儿墙内侧，南面的在屋面白色栏板里
    A.make(P, NORTH_UP, 'XZ_外立面', ((X0+X1)/2, YN, 13), '顶部的白色板带和两端砖壁按西北角鸟瞰，与南面同款。竖片、窗和下面的白色带被教学楼挡住，按南面推定，可信度低：'+USER,
           '竖片的根数和位置照搬南面的 26 根，x 坐标相同；窗、后墙颜色、板缝也照搬。没有照片能看到北面三、四层的窗', f'{NW_AIR}；{USER}')


def edge():
    P = Build()
    P.box(DARK, X0+.30, X1-.30, YS+1.42-.02, Y0-.001, FL3-.33, FL3-.301)
    P.box(DARK, X0+.30, X1-.30, Y1+.001, YN-1.42+.02, FL3-.33, FL3-.301)
    A.make(P, EDGE, 'XZ_外立面', ((X0+X1)/2, YN, FL3), '南北两面都挑出约 1.5 m，按平面虚线', '北面的底板改为与南面相同的白板，在三四层对象里；这里只留吊顶以上的封板，看不见', f'{PLAN}；{NE_P}')


def ends():
    """东西面三、四层。南端、凹槽和窗与 admin_0_1_2.sides_up 相同，北端改成与南端对称。"""
    for name, side, x, out in ((EAST_UP, 'E', X1, 1), (WEST_UP, 'W', X0, -1)):
        sure, unknown, source = TEXT[name]
        P = Build()
        F = Face(P, 'y', x, out)
        wins = [(a, b, *z) for a, b in WEST_WIN for z in (W3, W4)] if side == 'W' else []
        for a, b in ((YS, NOTCH[0][0]), (NOTCH[0][1], NOTCH[1][0]), (NOTCH[1][1], YN)):
            F.wall(BRICK, a, b, FL3-.30, PAR-.10, wins)
            F.box(DARK, a-(.03 if a > YS else 0), b+(.03 if b < YN else 0), -.33, .03, PAR-.10, PAR)
        for a, b, c, d in wins:
            glazing(F, a, b, c, d, ((a+b)/2,), rails=(.30,), set_=.18)
        F.box(BRICK, YS, Y0, -.30, 0, BAND[0], FL3-.30)
        F.box(BRICK, Y1, YN, -.30, 0, BAND[0], FL3-.30)
        C.notches(P, side, FL3-.30, PAR-.10, N34, (True, True))
        for a, b in NOTCH:
            u, v = sorted((x-out*(DEEP-.03), x-out*(DEEP+.28)))
            P.box(DARK, u, v, a-.27, b+.27, PAR-.10, PAR)
            for y in (a, b):
                u, v = sorted((x-out*.33, x-out*(DEEP-.03)))
                P.box(DARK, u, v, *((y-.27, y+.03) if y == a else (y-.03, y+.27)), PAR-.10, PAR)
        u, v = sorted((x-out*.30, x-out*.42))
        P.box(BRICK, u, v, YS, YS+1.25, BAND[0], PAR-.10)
        P.box(BRICK, u, v, YN-1.25, YN, BAND[0], PAR-.10)
        A.make(P, name, 'XZ_外立面', (x, -31, 13), sure.replace('南端挑出部分的下沿 8.20 m 按白天和夜景', '南端挑出部分的下沿 8.20 m 按白天和夜景，北端照南端'),
               unknown+'。北端的砖壁厚度按西北角鸟瞰，下沿高度照南端', f'{source}；{NW_AIR}；{NE_P}')


def floors():
    """同 admin_0_1_0.inside 里的楼板，三、四层的北边缩到后墙内皮。"""
    P = Build()
    full = (X0+.30, X1-.30, Y0+.30, Y1-.30)
    over, roof = (X0+.30, X1-.30, YS+1.25, BACK), (X0+.30, X1-.30, YS+1.25, YN-.30)
    grooves = [(x0, x1, a-.25, b+.25) for a, b in NOTCH for x0, x1 in ((X0, X0+DEEP+.25), (X1-DEEP-.25, X1))]
    west = grooves[::2]
    gap = lambda r: (r[0]-.004, r[1]+.004, r[2]-.004, r[3]+.004)
    A_, B_, L_ = gap(STAIR_A), gap(STAIR_B), gap(LIFT)
    wells = [A_, B_, L_]
    ground = [(X0+.30, XE-.30, Y0+.30, Y1-.30)]
    recess = [(X1-.75, X1, -36.70, -31.20), (X1-.75, X1, -30.30, -24.75)]
    for add, cut, z, t in ((ground, west, FL1, .20), ([full], west+wells+recess, FL2, .30), ([over], grooves+wells+[VOID], FL3, .30), ([over], grooves+wells+[VOID], FL4, .30),
                           ([roof], grooves+[B_, L_, VOID], RF, .35)):
        for x0, x1, y0, y1 in rects(add, cut):
            if z < RF:
                P.box(FLOOR, x0, x1, y0, y1, z-.03, z)
                P.box(CONCRETE, x0, x1, y0, y1, z-t, z-.03)
            else:
                P.box(CONCRETE, x0, x1, y0, y1, z-t, z)
    sure, unknown, source = TEXT[PLATES]
    A.make(P, PLATES, 'XZ_结构与楼板', (-52, -31, 9), sure, unknown+'。三、四层的北边随后墙退进', source)


TEXT = {}


def main():
    args = sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
    out = Path(args[0]).resolve() if args else OUT
    bpy.ops.wm.open_mainfile(filepath=str(BASE))
    before = {o.name for o in bpy.data.objects}
    TEXT.update({n: copy_text(n) for n in REPLACED})
    for n in REPLACED+REMOVED:
        o = bpy.data.objects[n]
        me = o.data
        bpy.data.objects.remove(o, do_unlink=True)
        bpy.data.meshes.remove(me)
    A.TAG = TAG
    north_low()
    north_up()
    edge()
    ends()
    floors()
    moved = 0
    for i, (axis, plane, a, b, c, d) in enumerate(N.HOLES):   # 一层北窗窗台降低，抹灰和踢脚随之断开
        if axis == 'x' and plane == N.IN[3] and c == .75:
            N.HOLES[i] = (axis, plane, a, b, SILL1, d)
            moved += 1
    assert moved == len(WIN_N)
    N.lining()
    N.skirting()
    for n in REPLACED+ADDED:
        o = bpy.data.objects[n]
        for k in list(o.keys()):
            if '复核' in k:
                del o[k]
        o[REVIEW] = '新建' if n in ADDED else '随北面改动'
        o['版本'] = TAG
    assert {o.name for o in bpy.data.objects} == (before | set(ADDED))-set(REMOVED)
    s = bpy.context.scene
    s.name = f'行政楼 {VERSION}'
    s['版本'] = s['版本'].replace('0.2.0', VERSION)
    for n in REPLACED+ADDED:
        print('OBJ', n, len(bpy.data.objects[n].data.polygons))
    bpy.data.orphans_purge(do_recursive=True)
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(out), compress=True)
    print('SAVED', out, flush=True)


if __name__ == '__main__':
    main()
