"""教学楼 0.1.2 的门与照片、平面的量测比对。普通 Python（要 numpy）。

python scripts/measure_teaching_0_1_2.py        写 previews/Teaching_0_1_2/measure.csv

照片：把人工读的像素沿视线投到门所在的墙面，读出沿墙坐标或离地高度，与模型比。机位是 0.1.0 反算的，没有用到任何一樘门。
横向先扣掉同一面墙上的机位偏差：西南角照片用窗边，庭院照片用两樘管井门的四条边平均（管井门的横向只比宽度）。
平面：在 ref_bd.jpg 上重新读的两侧墙垛净距，与模型洞宽比。
「定尺寸用过」的项参与过定模型尺寸，只说明自洽。
"""
import csv
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import teaching_plan_0_1_2 as D
import photo_cameras_teaching_0_1_0 as C
from teaching_plan import F, X, Y

OUT = Path(__file__).resolve().parents[1]/'previews/Teaching_0_1_2'
G = {no: (r, p, axis) for no, b, kind, axis, r, p in D.doors(0)}
rows = []


def add(what, src, got, model, used):
    rows.append((what, src, round(got, 2), round(model, 2), round(got-model, 2), '是' if used else '否'))


Q = lambda u, v: (930+u/11, 1370+v/11)                         # 放大图读数换回照片像素
W = lambda u, v: (370+u/6, 1520+v/6)
Z = lambda u, v: (960+u/9, 1540+v/9)
K = lambda u, v: (600+u/12, 1550+v/12)
SW, YD = 'TSouthWest', 'TYard'
at = lambda cam, uv, ax, val: C.ray(cam, *uv, ax, val)
hh = lambda p: p[2]-F[0]
sw, yd = '2022 年西南角照片', '2022 年庭院照片'
# 1 教室门，南楼 M02。门扇开着，在 x = 合页处的竖直面上读
r = G['南楼_M02'][0]
x = r[1]-.05
add('教室门 亮窗顶', sw, hh(at(SW, Q(300, 140), 'y', r[3])), 2.80, False)
add('教室门 门扇顶', sw, hh(at(SW, Q(518, 430), 'x', x)), D.HEAD, True)
add('教室门 观察窗上沿', sw, hh(at(SW, Q(362, 575), 'x', x)), 1.84, True)
add('教室门 观察窗下沿', sw, hh(at(SW, Q(365, 830), 'x', x)), 1.26, True)
add('教室门 执手高', sw, hh(at(SW, Q(490, 900), 'x', x)), 1.04, True)
r8 = G['中楼_M08'][0]
add('教室门 中楼 亮窗顶', yd, hh(at(YD, W(400, 155), 'y', r8[3])), 2.80, False)
# 2 小房间门，南楼 M12
r = G['南楼_M12'][0]
l, q = (at(SW, Q(u, 300), 'y', r[2])[0] for u in (1050, 1500))
add('小房间门 洞宽', sw, q-l, r[1]-r[0], False)
add('小房间门 亮窗顶', sw, hh(at(SW, Q(1300, 153), 'y', r[2])), 2.80, False)
add('小房间门 横档下沿', sw, hh(at(SW, Q(1460, 460), 'y', r[2])), D.HEAD, False)
e = at(SW, Q(1230, 480), 'x', r[1]-.05)[1]-at(SW, Q(1415, 480), 'x', r[1]-.05)[1]
add('小房间门 小扇宽（开着）', sw, e, D.NARROW[D.STORE], False)
# 4 管井门，长廊中段两樘。墙面在 x0
x0 = G['长廊_M06'][0][0]
edge = {n: [at(YD, Z(u, 400), 'x', x0)[1] for u in uv] for n, uv in {'长廊_M06': (1088, 1205), '长廊_M07': (1360, 1488)}.items()}
off = sum(a-b for n, (a0, a1) in edge.items() for a, b in ((a0, G[n][0][3]), (a1, G[n][0][2])))/4
for n, vb, vt, us in (('长廊_M06', 838, 383, (1100, 1146)), ('长廊_M07', 850, 378, (1370, 1424))):
    r = G[n][0]
    add(f'管井门 {n[-3:]} 洞宽', yd, edge[n][0]-edge[n][1], r[3]-r[2], False)
    add(f'管井门 {n[-3:]} 下沿离地', yd, hh(at(YD, Z(us[0], vb), 'x', x0)), .22, True)
    add(f'管井门 {n[-3:]} 上沿', yd, hh(at(YD, Z(us[1], vt), 'x', x0)), 2.17, True)
# 3 厕所类门和高窗
r = G['长廊_M04'][0]
TR = D.trims(r, 'y', -1)
add('厕所类门 长廊 M04 黑框南边', yd, at(YD, Z(828, 400), 'x', x0)[1]-off, r[2]-TR[0], True)
add('厕所类门 长廊 M04 框顶', yd, hh(at(YD, Z(828, 362), 'x', x0)), 2.30, True)
add('厕所类门 长廊 M03 框顶', yd, hh(at(YD, Z(500, 370), 'x', x0)), 2.30, True)
r = G['长廊_M03'][0]
TR = D.trims(r, 'y', -1)
add('厕所类门 长廊 M03 黑框北边', yd, at(YD, Z(455, 400), 'x', x0)[1]-off, r[3]+TR[1], True)
r = G['中楼_M17'][0]
TR = D.trims(r, 'y', -1)
add('厕所类门 中楼 M17 黑框宽', yd, at(YD, K(805, 310), 'x', r[0])[1]-at(YD, K(980, 300), 'x', r[0])[1], r[3]-r[2]+sum(TR), True)
add('厕所类门 中楼 M17 框顶', yd, hh(at(YD, K(890, 303), 'x', r[0])), 2.30, False)
(a, b), (c, _) = D.VENT_Y
for n, uv, v in (('南扇 南边', (432, 300), a), ('南扇 北边', (290, 300), b), ('北扇 南边', (222, 300), c)):
    add('长廊高窗 '+n, yd, at(YD, Z(*uv), 'x', x0)[1]-off, v, True)
add('长廊高窗 下沿', yd, hh(at(YD, Z(360, 405), 'x', x0)), 2.10, True)
add('长廊高窗 上沿', yd, hh(at(YD, Z(360, 230), 'x', x0)), 2.90, True)
# 平面：重新读的墙垛净距，像素
for n, (p0, p1), axis in (('南楼_M02', (392.3, 409.3), 'x'), ('南楼_M11', (427.5, 448.0), 'x'), ('南楼_M12', (427.8, 448.3), 'x'), ('中楼_M14', (685.5, 706.0), 'x'), ('长廊_M06', (1112.0, 1123.0), 'y'), ('长廊_M02', (993.0, 1006.7), 'y')):
    r = G[n][0]
    s = r[:2] if axis == 'x' else r[2:]
    add(f'{D.NAMES[G[n][1]["cls"]]} {n} 洞宽', '一层平面', (p1-p0)*(.0719882 if axis == 'x' else .0720648), s[1]-s[0], n not in ('南楼_M11', '南楼_M12'))

OUT.mkdir(parents=True, exist_ok=True)
with (OUT/'measure.csv').open('w', encoding='utf-8-sig', newline='') as f:
    w = csv.writer(f)
    w.writerow(('部位', '来源', '量得（米）', '模型（米）', '差（米）', '定尺寸用过'))
    w.writerows(rows)
d = [abs(r[4]) for r in rows]
free = [abs(r[4]) for r in rows if r[5] == '否']
print(f'{len(rows)} 项，{sum(v <= .10 for v in d)} 项在 0.10 m 内；没用来定尺寸的 {len(free)} 项，{sum(v <= .10 for v in free)} 项在 0.10 m 内。庭院照片在长廊墙面上的横向偏差 {off:.2f} m')
for r in rows:
    print('  超出' if abs(r[4]) > .10 else '      ', *r)
