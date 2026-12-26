"""操场的照片机位和量测比对（全校 0.4.0）。照片在 D:/zhzx/references/操场/，不入库。

机位由跑道外圈、篮球架、球场角点、球门反算，三帧画面按 1211 × 680 像素计。
普通 Python：python scripts/photo_field_0_4_0.py   写 previews/Campus_0_4_0/measure.csv
Blender 里由 preview_campus_0_4_0.py 引用 CAMERAS，渲染同机位画面。
"""
import csv
from pathlib import Path

import numpy as np

import field_plan_0_4_0 as F

W, H = 1211, 680
# 名称: 位置, (偏航, 俯仰, 滚转), 焦距像素, 主点
CAMERAS = {
    'cc03': ((-16.2935, -54.7996, 7.4105), (3.560086, -.104793, .041677), 1070.65, (605, 340)),
    'cc04': ((-16.0809, -53.5276, 7.7756), (3.879695, -.083557, .013636), 1070.65, (605, 340)),
    'cc01': ((-40.5350, -38.9881, 16.3105), (3.200105, -.238124, .010208), 1384.96, (605.5, 340))}


def axes(a):
    y, p, r = a
    f = np.array([np.sin(y)*np.cos(p), np.cos(y)*np.cos(p), np.sin(p)])
    e = np.array([np.cos(y), -np.sin(y), 0])
    u = np.cross(e, f)
    return np.cos(r)*e+np.sin(r)*u, np.sin(r)*e-np.cos(r)*u, f          # 右、下、前


def project(cam, X):
    c, a, f, (cx, cy) = CAMERAS[cam]
    q = np.array(axes(a))@(np.array(X, float)-c)
    return cx+f*q[0]/q[2], cy+f*q[1]/q[2], q[2]


x0, y0, x1, y1 = F.PITCH
P = F.COURT[0]-F.POST
G = F.GOALS['南大门'][0]
S = F.SHED
# 照片, 部位, 模型点, 像素, 是否参与反算
POINTS = [
    ('cc03', '球场东北角', (x1, y1, 0), (525, 414), 1), ('cc04', '球场东北角', (x1, y1, 0), (157, 455), 1),
    *[('cc03', f'篮球架脚 {n}', (P, F.HOOPS_Y[n], 0), q, 1) for n, q in (('北1', (73, 455)), ('北2', (90, 377)), ('北3', (99, 336)), ('南1', (114, 292)))],
    *[('cc01', f'篮球架脚 {n}', (P, F.HOOPS_Y[n], 0), q, 1) for n, q in (('北3', (96, 278)), ('南1', (217, 199)), ('南2', (253, 175)), ('南3', (281, 157)))],
    ('cc03', '篮球架顶 北1', (P, F.HOOPS_Y['北1'], 3.9), (73, 325), 0), ('cc03', '篮球架顶 北2', (P, F.HOOPS_Y['北2'], 3.9), (90, 288), 0), ('cc01', '篮球架顶 北3', (P, F.HOOPS_Y['北3'], 3.9), (89, 215), 1),
    ('cc03', '南大门横梁东端', (G[0]+3.66, G[1], 2.5), (508, 262), 1), ('cc03', '南大门横梁西端', (G[0]-3.66, G[1], 2.5), (563, 262), 1),
    ('cc04', '南大门横梁东端', (G[0]+3.66, G[1], 2.5), (134, 289), 1), ('cc04', '南大门横梁西端', (G[0]-3.66, G[1], 2.5), (199, 288), 1),
    ('cc04', '草坪西北角', (F.TURF[0], F.TURF[3], 0), (1068, 354), 1),
    ('cc04', '西小门_南 北柱脚', (-98.4, F.GOALS['西小门_南'][0][1]+2.56, 0), (528, 313), 0), ('cc04', '西小门_北 北柱脚', (-98.4, F.GOALS['西小门_北'][0][1]+2.56, 0), (838, 339), 0),
    ('cc04', '西小门_北 南柱脚', (-98.4, F.GOALS['西小门_北'][0][1]-2.56, 0), (791, 336), 0),
    ('cc04', '排球网_东 南柱脚', (F.VOLLEY['东'][0], F.VOLLEY['东'][1]-5, 0), (920, 443), 0), ('cc04', '排球网_西 南柱脚', (F.VOLLEY['西'][0], F.VOLLEY['西'][1]-5, 0), (1143, 399), 0),
    ('cc04', '羽毛球网_南 北柱脚', (F.BADMINTON['南'][0], F.BADMINTON['南'][1]+3.05, 0), (907, 404), 0), ('cc04', '羽毛球网_南 南柱顶', (F.BADMINTON['南'][0], F.BADMINTON['南'][1]-3.05, 1.55), (805, 361), 0),
    ('cc04', '沙坑东南角', (F.SAND[2], F.SAND[1], 0), (1060, 366), 0),
    ('cc03', '顶棚檐口西北角', (S[0], S[3], F.EAVE), (645, 238), 0), ('cc04', '顶棚檐口西北角', (S[0], S[3], F.EAVE), (288, 262), 0), ('cc03', '顶棚檐口东北角', (S[2], S[3], F.EAVE), (376, 228), 0),
    ('cc01', '顶棚檐口西北角', (S[0], S[3], F.EAVE), (908, 100), 1), ('cc01', '顶棚檐口东北角', (S[2], S[3], F.EAVE), (574, 100), 0),
    ('cc03', '储物箱_东 西北角', (F.BOXES['东'][0], F.BOXES['东'][3], 0), (382, 278), 0), ('cc03', '储物箱_西 东北角', (F.BOXES['西'][2], F.BOXES['西'][3], 0), (643, 281), 0), ('cc01', '储物箱_西 西北角', (F.BOXES['西'][0], F.BOXES['西'][3], 0), (940, 157), 0),
    *[('cc01', f'场灯脚 {i}', (*F.LAMPS[i], 0), q, 0) for i, q in ((4, (132, 186)), (6, (176, 166)), (7, (26, 165)), (8, (210, 149)), (9, (77, 148)))],
    ('cc04', '西高杆灯顶（只比左右）', (*F.MASTS['西'], F.MAST_H-1.7-1.7), (488, 180), 0), ('cc03', '西高杆灯顶（只比左右）', (*F.MASTS['西'], F.MAST_H-1.7-1.7), (843, 170), 0),
    ('cc01', '东南高杆灯脚', (*F.MASTS['东南'], 0), (251, 140), 0)]


def rows():
    out = []
    for cam, name, X, px, used in POINTS:
        u, v, d = project(cam, X)
        f = CAMERAS[cam][2]
        du, dv = u-px[0], v-px[1]
        if '只比左右' in name:
            dv = 0
        out.append((cam, name, *[round(c, 2) for c in X], *px, round(u, 1), round(v, 1), round(float(np.hypot(du, dv)), 1), round(float(d*np.hypot(du, dv)/f), 2), '是' if used else '否'))
    return out


if __name__ == '__main__':
    o = Path(__file__).resolve().parents[1]/'previews/Campus_0_4_0/measure.csv'
    o.parent.mkdir(parents=True, exist_ok=True)
    r = rows()
    with o.open('w', encoding='utf-8-sig', newline='') as f:
        csv.writer(f).writerows([('照片', '部位', 'x', 'y', 'z', '照片像素u', '照片像素v', '模型像素u', '模型像素v', '差（像素）', '横向差（米）', '参与反算'), *r])
    for k in sorted(r, key=lambda t: -t[10])[:12]:
        print(k)
    print(len(r), '处；没有参与反算的', sum(k[-1] == '否' for k in r), '处；横向差中位', np.median([k[10] for k in r]), '最大', max(k[10] for k in r))
