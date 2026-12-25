"""教学楼 0.2.3 的数据：二层以上教室门窗的上沿，65 间教室的位置和三种排法。普通 Python 也能导入。

门窗上沿按实景：jx07 从室内量得约 2.83 m；jx01 是南楼二层南外廊，用 10 处墙角和班牌的平面位置反算机位（均方 2.1 像素），
取外廊吊顶 2.70 m、墙砖顶 1.20 m 时，窗上沿 2.85 m、横档中线约 2.14 m、班牌 1.79 至 2.20 m，与 jx07、jx21 的量值相符。窗上沿高过吊顶，被吊顶边条遮在后面，所以外廊吊顶不动。

每间教室都平移到样板间（南楼二层西起第二间）的坐标里来做：东墙的柱面对齐，南北按楼平移。
"""
import re

import teaching_plan_0_2_2 as Q
import teaching_plan as T
import teaching_room_0_2_0 as R

X = T.X
HEAD, BAR = 2.83, {0: 2.10, 1: 2.13}                           # 二层以上门、窗、百叶的上沿；窗横档中线，一层和二层以上
RAISED = ('door', 'window', 'louver')


def sill(kind, k, old):
    lo, hi = old(kind, k)
    return (lo, HEAD) if k and kind in RAISED else (lo, hi)


# ---------------------------------------------------------------- 教室。A 与样板间相同；B 南窗偏西 0.3 m；C 在西端，空调小间在西北，两樘门都靠讲台
_DM = -T.DM*.0720648                                          # 中楼比南楼靠北多少，平面数据就是这样平移的
_south = [(294.2, 419.1, 'C'), (456.5, 581.1, 'A'), (669, 793, 'B'), (831, 956, 'B'), (956, 1081, 'A')]
_mid = [(393.7, 518.9, 'C'), (556.2, 681.2, 'A'), (752.9, 876.6, 'B'), (914.3, 1039.4, 'B')]
ROOMS = [dict(b=b, i=i, x0=X(a)+e, x1=X(c)+e, dy=dy, type=t) for b, rows, e, dy in (('南楼', _south, 0., 0.), ('中楼', _mid, 0., _DM), ('北楼', _mid, 3.0, _DM+37.2)) for i, (a, c, t) in enumerate(rows, 1)]
CLASSES = {1: 5, 2: 4, 3: 3, 4: 2, 5: 1}                      # 南楼二层由西到东的班号，用户 2026-12-25 定
SAMPLE = ('南楼', 2, 1)
GABLE_FACE = {'南楼': X(296.0), '中楼': X(396.4), '北楼': X(396.4)+3.0}          # 西山墙内侧小柱的凸出面，比墙面多约 0.06 m


def key(r, k):
    return f'高三{CLASSES[r["i"]]}班' if r['b'] == '南楼' and k == 1 else f'{r["b"]}教室{r["i"]}'


PATTERN = re.compile(r'^JX_\dF_(高三\d班|[南中北]楼教室\d)_')

# ---------------------------------------------------------------- 高度：一层格栅按 IMG_7455 量得的 3.3 至 3.4 m，用户 2026-12-25 同意
LIFT = {0: .35, 1: 0.}                                         # 一层的格栅、灯、空调、话筒比样板间高多少
CURTAIN = {0: dict(top=3.127, knot=2.27, end=1.77), 1: dict(top=2.95, knot=2.25, end=1.75)}        # 随窗上沿抬高；二层以上顶到格栅下面
GROUPS_C = tuple(round(15.52-(15.52-Q.GROUPS[3])*i/3, 4) for i in range(4))                        # C 的第 1 组南移 0.10 m，避开空调小间
PIER_N = 2.559, .270                                           # 北窗白墙垛：离窗口西边、宽。C 左右对调
UNIT_N = .84                                                   # 北窗西边窄窗的宽

if __name__ == '__main__':
    for r in ROOMS:
        print(r['b'], r['i'], r['type'], round(r['x0'], 2), round(r['x1'], 2))
    print(len(ROOMS)*5, GROUPS_C, round(GROUPS_C[0]-GROUPS_C[1]-1.204, 3))
