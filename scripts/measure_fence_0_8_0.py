"""围墙柱顶与照片像素比对，写 previews/Campus_0_8_0/measure.csv。普通 Python：python scripts/measure_fence_0_8_0.py。

照片上量的是柱顶石面的中心，模型取 columns.csv 里最近的一根柱。横向差 = 像素差 × 距离 ÷ 焦距，只说明垂直视线方向的误差。
标“定位”的柱定过那一段的排法，不能当独立验证；其余的柱是按 5 m 柱距排出来的。
"""
import csv
from pathlib import Path

import numpy as np

import photo_cameras_fence_0_8_0 as P
import photo_field_0_4_2 as D

OUT = Path(__file__).resolve().parents[1]/'previews/Campus_0_8_0'
TOP = 2.65
z = lambda ox, oy, k, L: [(ox+x/k, oy+y/k, *r) for x, y, *r in L]
# 截图: [(像素u, 像素v, 是否宽柱, 是否参加定位)]
PICKS = {
    'dy01': z(200, 0, 2000/560, [(195, 158, 0, 1), (525, 95, 0, 1), (840, 88, 0, 1), (1138, 62, 0, 1)]),
    'dy04': z(0, 0, 3.6, [(283, 1025, 0, 0), (685, 765, 0, 0), (1000, 555, 1, 1), (1235, 425, 0, 0), (1415, 305, 0, 0)]),
    'dy05': [(188, 126.5, 0, 0), (329, 112.5, 0, 0), (456, 84, 1, 1), (561, 58, 0, 0), (653, 40, 0, 0), (728, 27, 0, 0)],
    'dy07': z(0, 0, 3.3, [(893, 645, 0, 0), (995, 597, 0, 0), (1200, 508, 0, 0), (1380, 415, 0, 0), (1466, 377, 0, 0), (1550, 339, 1, 0), (1634, 303, 0, 0), (1712, 268, 0, 0), (1788, 232, 0, 0), (1861, 202, 0, 0), (1938, 170, 1, 0)]),
    'dy09': z(560, 0, 4.2, [(698, 518, 1, 1), (1015, 737, 1, 1), (1095, 795, 0, 0), (1155, 843, 0, 0), (1227, 893, 0, 0), (1300, 948, 0, 0), (1388, 1012, 1, 1), (1478, 1070, 0, 0), (1562, 1130, 0, 0), (1750, 1265, 0, 0), (1850, 1330, 1, 1)]),
    'FNorth': z(820, 1180, 5, [(370, 750, 0, 1), (555, 860, 1, 1), (723, 940, 0, 1), (957, 985, 0, 1), (1165, 1000, 0, 1), (1432, 912, 0, 1), (1503, 862, 0, 1)])+z(380, 1000, 4, [(528, 345, 0, 0), (598, 388, 1, 1), (712, 375, 0, 1), (812, 348, 0, 1), (910, 308, 0, 1), (1003, 268, 0, 1), (757, 498, 0, 1), (1575, 1010, 0, 0)]),
    'FEast': z(60, 1000, 3.6, [(1573, 432, 0, 1), (1708, 500, 0, 1), (1852, 580, 0, 1)])+z(560, 1060, 4, [(233, 490, 0, 1), (1035, 735, 0, 1), (1225, 825, 0, 1)]),
    'FCorner': [(x/2.5, 830+y/2.5, w, u) for x, y, w, u in ((305, 147, 1, 1), (675, 178, 0, 1), (957, 170, 0, 1), (1180, 172, 0, 0), (1370, 175, 0, 0), (1545, 175, 1, 0), (1692, 195, 0, 0), (1818, 195, 0, 0))]}


def main():
    with (OUT/'columns.csv').open(encoding='utf-8-sig', newline='') as f:
        posts = [(r['线']+'_'+r['序号'], r['种类'], np.array([float(r['x']), float(r['y']), float(r['柱脚z'])+TOP]), r['段']) for r in csv.DictReader(f)]
    rows, gap, kind = [], {0: [], 1: []}, []
    for cam, L in PICKS.items():
        field = cam.startswith('dy')
        eye = np.array(D.CAMERAS[cam][0] if field else P.CAMERAS[cam]['eye'])
        foc = D.CAMERAS[cam][2] if field else P.CAMERAS[cam]['f']
        proj = (lambda X: D.project(cam, X)[:2]) if field else (lambda X: P.project(cam, X))
        ahead = [p for p in posts if (D.project(cam, p[2])[2] if field else (p[2]-eye)@P.old.basis(P.CAMERAS[cam])[0]) > 1]
        for u, v, wide, used in L:
            side = cam == 'FCorner'                           # 这张机位的高低定不准（柱顶差约 1 m），只比左右，也只和育群路北段的柱比
            n, k, X, part = min((p for p in ahead if not side or p[3] == '育群路北段'), key=lambda p: np.hypot(*((np.array(proj(p[2]))-(u, v))*(1, not side))))
            q = proj(X)
            e = float(np.hypot(q[0]-u, 0 if side else q[1]-v))
            m = e*float(np.linalg.norm(X-eye))/foc
            gap[used].append(m)
            kind.append((k == '宽柱') == bool(wide))
            rows.append([cam, n, part, k, '宽柱' if wide else '标准柱', *(f'{a:.2f}' for a in X), f'{u:.1f}', f'{v:.1f}', f'{q[0]:.1f}', f'{q[1]:.1f}', f'{e:.1f}', f'{m:.2f}', '定位' if used else ''])
    with (OUT/'measure.csv').open('w', encoding='utf-8-sig', newline='') as f:
        t = csv.writer(f)
        t.writerow(['照片', '柱', '段', '模型种类', '照片种类', 'x', 'y', '柱顶z', '照片u', '照片v', '模型u', '模型v', '像素差', '横向差（米）', '参加定位'])
        t.writerows(rows)
    for u, n in ((1, '参加定位'), (0, '没有参加')):
        a = np.array(gap[u])
        print(n, len(a), '点，横向差中位', round(float(np.median(a)), 2), '最大', round(float(a.max()), 2), 'm')
    print('宽柱标准柱对得上', sum(kind), '/', len(kind), [r[:5] for r, k in zip(rows, kind) if not k])
    for r in sorted(rows, key=lambda r: -float(r[13]))[:10]:
        print(*r[:4], r[12], '像素', r[13], 'm', r[14])


if __name__ == '__main__':
    main()
