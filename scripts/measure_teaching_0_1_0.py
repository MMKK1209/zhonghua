"""教学楼 0.1.0 与照片、一层平面的量测比对。普通 Python（要 numpy、Pillow），照片在仓库外的 references/。

python scripts/measure_teaching_0_1_0.py        写 previews/Teaching_0_1_0/measure.csv 和 plan.csv

照片：读数是人工在放大图上取的像素，用 photo_cameras_teaching_0_1_0.py 的机位换成米，与模型的数比。
      “拟合用过”的点参与过求机位，只能说明模型与照片自洽；其余的点没有参与，是独立比对。
平面：沿每段墙边、柱边在原图上找最近的墨线，与模型的边比。模型的数据就取自这张图，这一项查的是抄录和换算有没有错。
"""
import csv
from pathlib import Path
import sys

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
import photo_cameras_teaching_0_1_0 as C
import teaching_plan as T
from teaching_plan import AXIS0, CX, F, FRAME_STEP, FRAME_W, FRAME_X, M0, N0, S0

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT/'previews/Teaching_0_1_0'
REF = ROOT.parent/'references/ref_bd.jpg'
crop = lambda x0, y0, s: (lambda x, y: (x0+x/s, y0+y/s))
g1, g2, b1, b2, b3, b4 = crop(560, 1040, 5.5), crop(840, 940, 4.6), crop(380, 980, 3.4), crop(840, 900, 3.4), crop(380, 620, 3.4), crop(700, 520, 2.6)
a1, a2, a4 = crop(400, 180, 2.4), crop(400, 880, 2.4), crop(760, 1200, 2.2)
e1, e2 = crop(360, 60, 2), crop(1040, 0, 2)
u1, u3, t7 = crop(540, 880, 3), crop(980, 1240, 3), crop(1200, 1150, 2.4)
rows = []


def add(what, photo, uv, axis, at, comp, model, fitted=False):
    p = C.ray(photo, *uv, axis, at)
    v = float(p['xyz'.index(comp)])
    rows.append((what, C.CAMERAS[photo]['name'], comp, round(v+(25.6 if comp == 'z' else 0), 2), round(model+(25.6 if comp == 'z' else 0), 2), round(v-model, 2), '是' if fitted else '否'))


fx = lambda b, c, end=0: AXIS0[b]+FRAME_X+FRAME_STEP*'ABCDEF'.index(c)+(FRAME_W if end else 0)
# 白框，航拍：左缘取框与边梁相交处，右缘取前沿
for f, c, l, r in ((5, 'A', g1(215, 345), g1(845, 200)), (4, 'B', g1(868, 398), g1(1455, 235)), (3, 'A', g1(290, 770), g1(905, 615)), (2, 'B', g1(920, 800), g1(1492, 635)),
                   (5, 'E', g2(805, 185), g2(1245, 75)), (4, 'D', g2(383, 503), g2(828, 368)), (4, 'F', g2(1243, 243), g2(1650, 122)), (3, 'E', g2(830, 540), g2(1250, 402)), (2, 'D', g2(405, 828), g2(842, 695))):
    add(f'南楼 {f} 层白框 {c} 左缘', 'TAir', l, 'y', S0, 'x', fx('南楼', c))
    add(f'南楼 {f} 层白框 {c} 右缘', 'TAir', r, 'y', S0-.85, 'x', fx('南楼', c, 1))
for f, c, l, r in ((5, 'A', b3(632, 722), b3(942, 655)), (4, 'B', b3(960, 773), b3(1252, 697)), (3, 'A', b3(672, 955), b3(975, 878)), (2, 'B', b3(990, 997), b3(1280, 912)), (5, 'C', b4(112, 708), b4(330, 655)),
                   (5, 'E', b4(537, 605), b4(742, 560)), (4, 'D', b4(340, 740), b4(548, 690)), (3, 'E', b4(553, 775), b4(752, 722))):
    add(f'中楼 {f} 层白框 {c} 左缘', 'TAir', l, 'y', M0, 'x', fx('中楼', c))
    add(f'中楼 {f} 层白框 {c} 右缘', 'TAir', r, 'y', M0-.85, 'x', fx('中楼', c, 1))
for f, c, l, r in ((5, 'A', b3(470, 215), b3(742, 162)), (5, 'C', b3(998, 110), b3(1252, 60)), (4, 'B', b3(760, 268), b3(1015, 210)), (3, 'A', b3(510, 418), b3(775, 372)), (3, 'C', b3(1032, 318), b3(1275, 258)), (5, 'E', b4(312, 270), b4(492, 233)), (4, 'D', b4(133, 383), b4(322, 343)), (3, 'E', b4(328, 425), b4(502, 380))):
    add(f'北楼 {f} 层白框 {c} 左缘', 'TAir', l, 'y', N0, 'x', fx('北楼', c))
    add(f'北楼 {f} 层白框 {c} 右缘', 'TAir', r, 'y', N0-.85, 'x', fx('北楼', c, 1))
for f, uv in ((5, g1(262, 542)), (4, g1(905, 562)), (3, g1(335, 950)), (2, g1(950, 960))):
    add(f'南楼 {f} 层白框 下沿', 'TAir', uv, 'y', S0-.85, 'z', F[f-1]-.15)
# 边梁和栏板，西南角
for f, p, q, r in ((5, (921, 857), (921, 1063), (921, 683)), (2, (918, 868), (918, 1063), (918, 690))):
    a = a1 if f == 5 else a2
    add(f'南楼 {f} 层边梁 上沿', 'TSouthWest', a(p[0]+4, p[1]), 'y', S0, 'z', F[f-1])
    add(f'南楼 {f} 层边梁 白板下沿', 'TSouthWest', a(q[0]+4, q[1]), 'y', S0+.18, 'z', F[f-1]-1.25)
    add(f'南楼 {f} 层栏板 顶', 'TSouthWest', a(r[0]+4, r[1]+2), 'y', S0+.06, 'z', F[f-1]+1.205)
add('南楼 3 层边梁 白板下沿', 'TSouthWest', a2(922, 487), 'y', S0+.18, 'z', F[2]-1.25)
add('南楼 女儿墙压顶 下沿', 'TSouthWest', a1(930, 205), 'y', S0, 'z', F[5]+.72)
# 一层门窗
W = 8.90
s1 = AXIS0['南楼']
for n, uv, c, v in (('窗 1 右缘', a4(338, 480), 'x', T.X(294.2+87.3)), ('窗 2 左缘', a4(785, 500), 'x', T.X(456.5+17.3)), ('窗 2 右缘', a4(1052, 510), 'x', T.X(456.5+91.3)), ('窗 1 台', a4(338, 590), 'z', F[0]+.75), ('窗 1 顶', a4(338, 372), 'z', F[0]+2.85),
                    ('窗 2 台', a4(785, 590), 'z', F[0]+.75), ('窗 2 顶', a4(785, 415), 'z', F[0]+2.85), ('墙砖 顶', a4(360, 540), 'z', F[0]+1.2), ('墙砖 顶（东段）', a4(620, 540), 'z', F[0]+1.2)):
    add(f'南楼一层 {n}', 'TSouthWest', uv, 'y', W, c, v, fitted=c == 'x')
add('南楼一层 门扇顶', 'TSouthWest', a4(393, 458), 'y', 9.60, 'z', F[0]+2.05)
# 西山墙竖缝
for n, uv, y in (('五层淡紫板 南缘', a1(597, 700), 8.28), ('五层淡紫板 北缘', a1(559, 700), 8.81), ('四层淡紫板 南缘', a1(694, 1200), 7.00), ('四层淡紫板 北缘', a1(654, 1200), 7.53), ('二层淡紫板 南缘', a2(595, 600), 8.34), ('二层淡紫板 北缘', a2(557, 600), 8.85), ('一层淡紫板 南缘', a2(486, 1200), 9.94)):
    add(f'南楼西山墙 {n}', 'TSouthWest', uv, 'x', T.GAB['南楼'][0], 'y', y)
# 东墙
xw, xo = T.EW[2], T.BALCONY_X
for n, uv, c, v in (('五层洞口 北缘', e1(750, 60), 'y', 84.40), ('南组四层洞口 北缘', e1(262, 940), 'y', 69.95), ('二层镂空砖 北缘', (1617, 700), 'y', 97.50), ('二层镂空砖 南缘', (1083, 760), 'y', 92.40), ('二层镂空砖 顶', (1617, 497), 'z', F[1]+2.27), ('二层镂空砖 底', (1617, 860), 'z', F[1]-.55),
                    ('三层镂空砖 顶', (1083, 310), 'z', F[2]+2.42), ('三层镂空砖 底', (1617, 357), 'z', F[2]-.46), ('四层镂空砖 底', (1083, 205), 'z', F[3]-.20), ('五层南镂空砖 北缘', e1(400, 600), 'y', 75.80), ('五层南镂空砖 南缘', e1(180, 880), 'y', 65.45), ('五层南镂空砖 底', e1(180, 970), 'z', F[4]-.05)):
    add(f'东墙 {n}', 'TEast', uv, 'x', xw, c, v)
for n, uv, c, v in (('北组阳台 北缘', e1(600, 1300), 'y', 84.68), ('北组阳台 南缘', e1(340, 1500), 'y', 78.45), ('南组阳台 北缘', e1(157, 1300), 'y', 71.00), ('南组阳台 南缘', e1(49, 1370), 'y', 64.25), ('室外斜梯 下端', e1(355, 1260), 'y', 78.45), ('北组二层阳台 封板顶', e1(602, 1600), 'z', F[1]), ('北组三层阳台 封板顶', e1(600, 1145), 'z', F[2])):
    add(f'东墙 {n}', 'TEast', uv, 'x', xo, c, v, fitted='北组阳台' in n)
# 屋顶
zr = F[5]+3.6
for n, uv, c, v in (('楼梯一出屋面 西缘', b3(795, 345), 'x', T.STAIRHEAD['中楼_楼梯1'][0]), ('楼梯一出屋面 东缘', b3(1062, 432), 'x', T.STAIRHEAD['中楼_楼梯1'][1]), ('楼梯一出屋面 南缘', b3(1062, 432), 'y', T.STAIRHEAD['中楼_楼梯1'][2]), ('楼梯二出屋面 西缘', b4(675, 340), 'x', T.STAIRHEAD['中楼_楼梯2'][0]),
                    ('楼梯二出屋面 南缘', b4(862, 405), 'y', T.STAIRHEAD['中楼_楼梯2'][2]), ('楼梯二出屋面 东缘', b4(862, 405), 'x', T.STAIRHEAD['中楼_楼梯2'][1])):
    add(f'中楼 {n}', 'TAir', uv, 'z', zr, c, v)
for n, uv, c, v in (('南楼屋面白带 1', b1(1310, 70), 'x', -65.1), ('南楼屋面白带 2', b2(692, 65), 'x', -39.0)):
    add(n, 'TAir', uv, 'z', F[5]+.15, c, v)
# 南院大台阶平台
add('大台阶平台 西北角 x', 'TYard', (1374, 1371.7), 'z', F[1], 'x', T.LAND_W)
add('大台阶平台 西北角 y', 'TYard', (1374, 1371.7), 'z', F[1], 'y', T.STAIR_Y[1]+.20)
add('大台阶斜柱 南腿脚', 'TYard', (1395, 1753), 'z', T.GROUND, 'x', -36.45)
add('大台阶斜柱 北腿脚', 'TYard', (1245, 1734.6), 'z', T.GROUND, 'x', -36.45)

# ---------------------------------------------------------------- 平面
im = np.asarray(Image.open(REF).convert('L')).astype(float)
sx, sy = 1/.0719882, 1/.0720648
px, py = lambda x: (x+113.530)*sx, lambda y: (132.9625-y)*sy
P = []


def wall(name, r):
    """整道墙在图上是两条细线（薄墙连成一条）。沿法向移动 ±5 像素，找与“两线深、中间浅、外侧白”最像的位置。"""
    thin = 'x' if r[1]-r[0] < r[3]-r[2] else 'y'              # 厚度方向
    lo, hi = (px(r[0]), px(r[1])) if thin == 'x' else (py(r[3]), py(r[2]))
    a, b = (py(r[3])+3, py(r[2])-3) if thin == 'x' else (px(r[0])+3, px(r[1])-3)
    if hi-lo > 5.5 or b-a < 9:
        return
    q = np.arange(int(np.ceil(a)), int(b))
    k = np.arange(int(lo)-9, int(hi)+11)
    prof = 255-(im[np.ix_(q, k)].mean(0) if thin == 'x' else im[np.ix_(k, q)].mean(1))
    fine = np.arange(k[0], k[-1], .1)
    p = np.interp(fine, k+.5, prof)
    best = []
    for d in np.arange(-5, 5.01, .1):
        def at(v):
            return np.interp(v+d, fine, p)
        e = .8
        out = (at(lo-1.2)+at(hi+1.2))/2
        ink = (at(lo+e)+at(hi-e))/2
        best.append((ink-out-.15*abs(at(lo+e)-at(hi-e)), -abs(d), d, ink))
    s, _, d, ink = max(best)
    if ink > 90:
        P.append((name, thin, round((r[0]+r[1])/2 if thin == 'x' else (r[2]+r[3])/2, 3), round(d/sx*(1 if thin == 'x' else -1), 3), round(float(255-ink))))


for i, (b, r) in enumerate(T.WALLS):
    if b in ('南楼', '中楼', '长廊') and not any(y0-.1 < r[2] and r[3] < y1+.1 and r[1] < CX+.3 and r[0] > CX-.1 for y0, y1, *_ in T.LIFTS.values()):
        wall(f'{b}_墙{i:03d}', r)
cols = []
for b, cs in T.COLS.items():
    for x, y, u, v in cs:
        k = im[int(py(y))-14:int(py(y))+15, int(px(x))-14:int(px(x))+15] < 90
        yy, xx = np.nonzero(k)
        near = (abs(xx-14) < 7) & (abs(yy-14) < 7)
        assert near.sum() > 15, (b, x, y)
        lum = im[int(round(py(y))), int(round(px(x-(.2 if u == .24 else 0))))]       # 靠西山墙的柱只露出东半边
        cols.append((b, x, y, lum))

OUT.mkdir(parents=True, exist_ok=True)
with (OUT/'measure.csv').open('w', encoding='utf-8-sig', newline='') as f:
    w = csv.writer(f)
    w.writerow(('部位', '照片', '方向', '照片量得', '模型', '差值', '拟合用过'))
    w.writerows(rows)
with (OUT/'plan.csv').open('w', encoding='utf-8-sig', newline='') as f:
    w = csv.writer(f)
    w.writerow(('墙', '厚度方向', '模型墙中线', '图上位置减模型位置（米）', '墨线灰度'))
    w.writerows(P)
d = np.array([abs(r[5]) for r in rows])
free = np.array([r[6] == '否' for r in rows])
print(f'照片比对 {len(rows)} 项，{(d <= .30).sum()} 项在 0.30 m 内；独立点 {free.sum()} 项，{(d[free] <= .30).sum()} 项在 0.30 m 内')
for r in rows:
    if abs(r[5]) > .30:
        print('  超出', r)
q = np.array([abs(r[3]) for r in P])
print(f'平面比对 {len(P)} 道墙，{(q <= .10).sum()} 条在 0.10 m 内，中位 {np.median(q):.3f} m；柱心落在图上黑块内 {sum(c[3] < 90 for c in cols)} / {len(cols)}')
for r in P:
    if abs(r[3]) > .10:
        print('  超出', r)
for c in cols:
    if c[3] >= 90:
        print('  柱', c)
