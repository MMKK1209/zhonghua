"""行政楼单体 0.1.2：西面、东西凹槽和南面细部按录屏改正，补上机房西侧的屋面。从 Admin_0_1_1.blend 增量构建。

blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P scripts/admin_0_1_2.py [-- 输出.blend]

坐标同 0.1.0：局部 x 向东、y 向北（米），z=0 对应绝对标高 25.60 m。没有改的做法调用 admin_0_1_0.py 和 admin_0_1_1.py，不改那两个文件。
西面三、四层：2022 年的录屏和航拍是镂空砖，2025 年 5 月发布的白天照片已是四扇普通窗。用户 2026-12-24 决定按现状做窗。
"""
from pathlib import Path
import sys

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent))
import admin_0_1_0 as A
import admin_0_1_1 as B
from admin_0_1_0 import (BEIGE, BRICK, CONCRETE, DARK, DEEP, DOOR_S, FL1, FL2, FL3, NOTCH, PAR, PLASTER, RED, RF, SEAM, SOFFIT, STEEL, STONE, WHITE, WIN_S, X0, X1, XE, Y0, Y1, YN, YS,
                         AX, Build, Face, cuts)
from admin_0_1_1 import AIR, BAND, DAY, DOOR_W, EAST_UP, F3, F4, FIN, FIN_W, NIGHT, PLAN, S2, SCREEN_WALL, SECOND, SILL1, SOUTH_LOW, SOUTH_UP, TOP, WEST_LOW, WEST_UP, WIDE, glazing, material

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT/'models/blender/Admin_0_1_1.blend'
OUT = ROOT/'models/blender/Admin_0_1_2.blend'
VERSION, TAG, REVIEW = '0.1.2', '行政楼 0.1.2', '行政楼 0.1.2 复核'

# ---------------------------------------------------------------- 依据
VIDEO_W = '学校视频号“一镜到底”录屏（约 2022 年，有人像，只在本地用）第一段 8 至 17 秒，西侧上空'
VIDEO_E = '学校视频号“一镜到底”录屏第一段 0 至 0.8 秒，东面正面'
VIDEO_S = '学校视频号“一镜到底”录屏第二段 4 至 12 秒，南面东段'
RUN = '南墙近景 https://www.xiaohongshu.com/explore/6b079ebf000000001603f5b2（约 28 秒）'
MATCH = '南面全景 https://www.xiaohongshu.com/explore/6b1bb5e8000000000202ef68（约 13 秒）'

CANOPY, PATCH = 'XZ_外立面_西面_藕红雨篷', 'XZ_屋面_机房西侧补板'
REPLACED = [SOUTH_LOW, SOUTH_UP, WEST_LOW, WEST_UP, EAST_UP]
ADDED, REMOVED = [CANOPY, PATCH], [SCREEN_WALL]
PLATE = 'XZ_涂料_南墙深灰平板'

# ---------------------------------------------------------------- 尺寸
JOINT = 5.31, 5.39                                            # 南面二层窗下的通长横缝
FIN_PANELS = 5                                                # 每根竖片的板数
# 凹槽内的窗。三、四层由东面录屏量得，西面按东面推定；一、二层沿用 0.1.0
N34, N12 = [(9.40, 12.00), (13.15, 15.75)], [(.75, 3.90), (6.10, 8.60)]
GUARD = .75                                                   # 窗下部栏杆高出窗下沿
RECESS = (-34.70, -27.20, 5.30, 8.50)                         # 西面二层敞口
DECK = 5.56                                                   # 敞口内金属底板面
DOOR = (-34.85, -33.35, FL1, 2.80)                            # 西面一层门
ROOFLET = (-35.25, -32.95, 3.20, 3.45, 1.00)                  # 雨篷 y、z、挑出
WEST_WIN = [(-34.25, -30.95), (-30.15, -26.85)]               # 三、四层窗，上下对齐、两扇等宽；由白天照片按凹槽改正后量得
W3, W4 = (9.45, 12.25), (13.25, 16.05)
SHAFT = -57.004, -51.296, -35.104, -32.396                    # 屋面为梯井留的洞
ROOM = -56.0, -34.65                                          # 机房西墙、南墙外皮


# ---------------------------------------------------------------- 南面
def south_low():
    P = Build()
    F = Face(P, 'x', Y0, -1)
    first = [(a, b, SILL1, 3.90) for a, b in WIN_S]
    gate = [(a, b, FL1, DOOR_W if i == 0 else 3.90) for i, (a, b) in enumerate(DOOR_S)]
    second = [(a, b, *S2) for bay in SECOND for a, b in bay]
    plates = [(a, b, d) for a, b, _, d in first]+[(a, b, d+.05) for a, b, _, d in gate]          # 门窗上方到横缝都是平板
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
        if w > 2:                                             # 宽窗竖梃偏西约三分之一，中窗偏东，窄窗不分
            glazing(F, a, b, c, d, (a+w*.34,), sash=1, set_=.20, trim=.10)
        elif w > 1:
            glazing(F, a, b, c, d, (a+w*.60,), sash=1, set_=.20, trim=.10)
        else:
            glazing(F, a, b, c, d, set_=.20, trim=.10)
    for a, b, c, d in gate:
        F.door(a, b, c, d, head=2.55 if d > 3 else d-c, leaves=2 if b-a > 1.2 else 1)
        F.box(DARK, a-.05, b+.05, -.30, .10, d, d+.05)
        F.box(STONE, a-.25, b+.25, 0, .90, -.05, FL1-.015)
    A.make(P, SOUTH_LOW, 'XZ_外立面', ((X0+XE)/2, Y0, 3), '一层门窗左右位置按平面，窗下沿 0.20 m 和最西门洞顶 2.80 m 按白天实拍。二层窗第 2 至 5 跨按航拍、白天和夜景，误差约 0.3 m；'
           '最西一跨中、窄、宽的次序由南面全景核对过。一层门窗上方的深灰平板和二层窗下的通长横缝按录屏和近景',
           '二层最西一跨宽窗的位置误差可能超过 0.3 m。窗的分格按夜景中亮灯的几扇类推；窗套尺寸、门的材质、平板的厚度和颜色、横缝宽 0.08 m 为推定。南墙白色标识未建',
           f'{PLAN}；{DAY}；{NIGHT}；{AIR}；{VIDEO_S}；{RUN}；{MATCH}')


def south_up():
    P = Build()
    F = Face(P, 'x', YS, -1)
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
    for x in FIN_W:                                           # 竖片：五块板，缝里露出深色内芯
        F.box(SEAM, x+.006, x+FIN-.006, -.914, .014, BAND[1]+.02, TOP-.02)
        for i in range(FIN_PANELS):
            F.box(WHITE, x, x+FIN, -.92, .02, BAND[1]+i*step+(gap if i else 0), BAND[1]+(i+1)*step-(gap if i < FIN_PANELS-1 else 0))
    W = Face(P, 'x', YS+1.0, -1)
    holes = [(x+u, x+v, *z) for x in AX[:5] for u, v in WIDE for z in (F3, F4)]
    W.wall(BEIGE, a, b, BAND[1], RF-.35, holes, .25)
    for u, v, c, d in holes:
        w = (v-u)/3
        glazing(W, u, v, c, d, (u+w, u+2*w), sash=1 if (u-AX[0]) % 8.4 > 2 else 0)
    A.make(P, SOUTH_UP, 'XZ_外立面', ((X0+X1)/2, YS, 13), '白色带、竖片和窗的高度按白天与夜景，误差约 0.3 m。竖片西侧 21 根两张照片互相核对，差值不超过 0.21 m；东端 5 根只有夜景。每根竖片 5 块板按录屏',
           '竖片背后的窗边看不到，按每跨两扇三联窗连通。窗的分格由亮灯的几扇类推；后墙颜色、竖片厚度和板缝宽 12 mm 为推定', f'{NIGHT}；{DAY}；{AIR}；{VIDEO_S}')


# ---------------------------------------------------------------- 东西面
def notches(P, side, z0, z1, wins, rail):
    """凹槽：两侧砖壁；背面的窗之间是藕红板，窗下部有栏杆。rail：哪几扇窗有栏杆。"""
    x, out = (X0, -1) if side == 'W' else (X1, 1)
    for a, b in NOTCH:
        for y, o in ((a, 1), (b, -1)):
            u, v = sorted((x-out*.30, x-out*(DEEP+.25)))
            Face(P, 'x', y, o).box(BRICK, u, v, -.25, 0, z0, z1)
        G = Face(P, 'y', x-out*DEEP, out)
        for c, d in wins:                                     # 窗两侧各 0.12 m
            G.box(RED, a, a+.12, -.25, 0, c, d)
            G.box(RED, b-.12, b, -.25, 0, c, d)
        edges = [z0]+[z for w in wins for z in w]+[z1]
        for lo, hi in zip(edges[::2], edges[1::2]):
            G.box(SEAM, a, b, -.25, -.012, lo, hi)
            marks = cuts(lo, hi, 1.1)
            for p, q in zip(marks, marks[1:]):
                G.box(RED, a, b, -.012, 0, p+(.005 if p > lo else 0), q-(.005 if q < hi else 0))
        for (c, d), on in zip(wins, rail):
            G.window(a+.12, b-.12, c, d, 1, c+(d-c)*.84, trim=0)
            if on:
                s0, s1 = a+.001, b-.001
                G.box(STEEL, s0, s1, .03, .07, c+GUARD-.04, c+GUARD)
                G.box(STEEL, s0, s1, .035, .065, c+.06, c+.09)
                n = round((s1-s0)/.11)
                for i in range(1, n):
                    s = s0+(s1-s0)*i/n
                    G.box(STEEL, s-.009, s+.009, .041, .059, c+.09, c+GUARD-.04)


def west_low():
    P = Build()
    F = Face(P, 'y', X0, -1)
    y0, y1, z0, z1 = RECESS
    for a, b in ((Y0+.30, NOTCH[0][0]), (NOTCH[0][1], NOTCH[1][0]), (NOTCH[1][1], Y1-.30)):
        F.wall(BRICK, a, b, -.05, FL3-.30, [(*DOOR[:3], DOOR[3]+.05), RECESS])
    F.door(*DOOR, head=DOOR[3]-DOOR[2])
    F.box(DARK, DOOR[0]-.05, DOOR[1]+.05, -.30, .06, DOOR[3], DOOR[3]+.05)
    F.box(STONE, DOOR[0]-.25, DOOR[1]+.25, 0, .90, -.05, FL1-.015)
    notches(P, 'W', -.05, FL3-.30, N12, (False, True))
    back = DEEP+.07
    F.box(DARK, y0, y1, -.30, .03, z0, DECK)                  # 敞口下沿的金属收边
    F.box(DARK, y0, y1, -back, -.30, FL2, DECK)
    F.box(PLASTER, y0, y1, -back, -.30, z1, z1+.04)
    F.box(BRICK, y0-.15, y0, -back, -.30, FL2, z1+.04)
    F.box(BRICK, y1, y1+.15, -back, -.30, FL2, z1+.04)
    F.box(PLASTER, y0-.15, y1+.15, -back+.01, -DEEP-.01, z1+.04, FL3-.30)
    n = 6
    glazing(F, y0, y1, DECK, z1, [y0+(y1-y0)*i/n for i in range(1, n)], rails=(), set_=DEEP)
    A.make(P, WEST_LOW, 'XZ_外立面', (X0, -31, 3), '门和凹槽的左右位置按一层平面。二层敞口的边线按录屏，误差约 0.3 m；0.1.1 的敞口偏北约 0.7 m，已改正',
           '可信度低：敞口后墙做成一排落地窗，录屏只看得到深浅相间的竖条，分成 6 格为推定。敞口深 1.2 m 为推定，录屏中底板的进深与它相符。门洞顶 2.80 m 为推定，与南面最西一樘门相同。'
           '凹槽内的藕红板和栏杆按东面推定。凹槽宽 1.5 m 按平面，录屏和航拍中只有约 1.0 至 1.2 m，未改。墙边的空调外机未建', f'{PLAN}；{VIDEO_W}；{AIR}；{DAY}；{VIDEO_E}')


def sides_up():
    for name, side, x, out in ((EAST_UP, 'E', X1, 1), (WEST_UP, 'W', X0, -1)):
        P = Build()
        F = Face(P, 'y', x, out)
        wins = [(a, b, *z) for a, b in WEST_WIN for z in (W3, W4)] if side == 'W' else []
        for a, b in ((YS, NOTCH[0][0]), (NOTCH[0][1], NOTCH[1][0]), (NOTCH[1][1], YN-.30)):
            F.wall(BRICK, a, b, FL3-.30, PAR-.10, wins)
            F.box(DARK, a-(.03 if a > YS else 0), b+(.03 if b < YN-.3 else -.03), -.33, .03, PAR-.10, PAR)
        for a, b, c, d in wins:
            glazing(F, a, b, c, d, ((a+b)/2,), rails=(.30,), set_=.18)
        F.box(BRICK, YS, Y0, -.30, 0, BAND[0], FL3-.30)
        notches(P, side, FL3-.30, PAR-.10, N34, (True, True))
        for a, b in NOTCH:
            u, v = sorted((x-out*(DEEP-.03), x-out*(DEEP+.28)))
            P.box(DARK, u, v, a-.27, b+.27, PAR-.10, PAR)
            for y in (a, b):
                u, v = sorted((x-out*.33, x-out*(DEEP-.03)))
                P.box(DARK, u, v, *((y-.27, y+.03) if y == a else (y-.03, y+.27)), PAR-.10, PAR)
        u, v = sorted((x-out*.30, x-out*.42))
        P.box(BRICK, u, v, YS, YS+1.25, BAND[0], PAR-.10)
        if side == 'E':
            sure = '轮廓和凹槽按平面与航拍，南端挑出部分的下沿 8.20 m 按白天和夜景。凹槽内的窗、藕红板和栏杆按录屏，窗高误差约 0.2 m'
            unknown = '大屏后面 2022 年照片中有窗和镂空砖，现已挡住，未建。凹槽板的厚度、横缝和栏杆间距为推定。录屏中中段墙面看起来比两侧靠前，尺寸没有量准，未改'
            source = f'{PLAN}；{AIR}；{A.EAST_P}；{VIDEO_E}'
        else:
            sure = '轮廓和凹槽按平面与航拍，南端挑出部分的下沿 8.20 m 按白天和夜景。三、四层的四扇窗按 2025 年 5 月发布的白天照片，边线误差约 0.3 m'
            unknown = ('2022 年的录屏和航拍中这里是一整片镂空砖，2025 年照片中已是普通窗，用户 2026-12-24 决定按现状做窗；改动的时间和做法没有资料。窗的分格和退进 0.18 m 为推定。'
                       '凹槽内的窗高、藕红板和栏杆按东面推定')
            source = f'{PLAN}；{AIR}；{DAY}；{VIDEO_W}；{VIDEO_E}'
        A.make(P, name, 'XZ_外立面', (x, -31, 13), sure, unknown, source)


def canopy():
    P = Build()
    y0, y1, z0, z1, deep = ROOFLET
    near, far = X0-.001, X0-deep
    m = cuts(y0, y1, 1.15)
    for u, v in zip(m, m[1:]):
        P.box(RED, far, far+.03, u+.004, v-.004, z0, z1)
        P.box(RED, far+.03, near, u+.004, v-.004, z0, z0+.03)
        P.box(RED, far+.03, near, u+.004, v-.004, z1-.03, z1)
    for u, v in ((y0+.004, y0+.034), (y1-.034, y1-.004)):
        P.box(RED, far+.03, near, u, v, z0+.03, z1-.03)
    P.box(SEAM, far+.01, near, y0+.02, y1-.02, z0+.01, z1-.01)
    A.make(P, CANOPY, 'XZ_外立面', (X0-.5, -34.1, 3.3), '位置、宽 2.3 m 和顶面高度由录屏的机位反算，误差约 0.3 m',
           '挑出 1.0 m、厚 0.25 m 和板缝为推定', VIDEO_W)


def patch():
    x0, x1, y0, y1 = SHAFT
    P = Build()
    for a, b, c, d in ((x0, ROOM[0]+.17, y0, y1), (ROOM[0]+.17, x1, y0, ROOM[1]+.12)):
        P.box(CONCRETE, a, b, c, d, RF-.35, RF)
    A.make(P, PATCH, 'XZ_屋面', (-56.5, -33.8, RF), '高。屋面按梯井留洞，梯井比机房往西多 1.0 m、往南多 0.45 m，补上机房外露出的一条',
           '板厚与屋面相同；机房和梯井的相对位置由航拍反算，误差约 0.5 m', f'{AIR}；{PLAN}')


def main():
    args = sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
    out = Path(args[0]).resolve() if args else OUT
    bpy.ops.wm.open_mainfile(filepath=str(BASE))
    before = {o.name for o in bpy.data.objects}
    for n in REPLACED+REMOVED:
        o = bpy.data.objects[n]
        me = o.data
        bpy.data.objects.remove(o, do_unlink=True)
        bpy.data.meshes.remove(me)
    A.TAG = TAG
    material(PLATE, BRICK, (.060, .072, .088), .55, (VIDEO_S, '颜色由同一光照下与灰砖的亮度比估算；板材品种未知；单色，没有引擎贴图'))
    south_low()
    south_up()
    west_low()
    sides_up()
    canopy()
    patch()
    for n in REPLACED+ADDED:
        bpy.data.objects[n][REVIEW] = '新建' if n in ADDED else '按录屏和现状改正'
    assert {o.name for o in bpy.data.objects} == (before | set(ADDED))-set(REMOVED)
    s = bpy.context.scene
    s.name = f'行政楼 {VERSION}'
    s['版本'] = f'{VERSION} | 行政楼、31.05 平台、报告厅外壳、南端下行楼梯'
    s['未建'] = '房间隔墙和装修、报告厅室内、管线灯具、绿篱、东面大屏后和架空层的镂空砖、南墙白色标识、西墙空调外机'
    for n in REPLACED+ADDED:
        print('OBJ', n, len(bpy.data.objects[n].data.polygons))
    bpy.data.orphans_purge(do_recursive=True)
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(out), compress=True)
    print('SAVED', out, flush=True)


if __name__ == '__main__':
    main()
