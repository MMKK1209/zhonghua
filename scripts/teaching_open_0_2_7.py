"""教学楼 0.2.7 打通的位置，普通 Python 也能导入。坐标同 teaching_plan.py。

STORES  两间教室之间的小房间，后来打通做储物间。每层 6 间，一至五层相同，由用户 2026-12-30 在平面图上圈出。
PASSES  教室 2、3 之间三部楼梯通北面走廊的通道，二至五层打开；一层不动，由用户 2026-12-30 选定。
"""
import teaching_plan_0_1_2 as D
from teaching_plan import X, Y, DM

SKIN = .015                                                    # 墙砖和涂料的厚度，同 teaching_0_1_0.py
STORE_FLOORS, PASS_FLOORS = range(5), range(1, 5)


def _store(a, c, dy=0.):
    """小房间净宽的两侧墙面，隔墙的南北面。a、c：两侧轴线像素。"""
    return X(a+1.7), X(c-1.7), Y(1660.5+dy), Y(1657+dy)


_north = lambda r: (r[0]+3., r[1]+3., r[2]+37.2, r[3]+37.2)
STORES = {('南楼', 1): _store(419.1, 456.5), ('南楼', 2): _store(793, 831), ('中楼', 1): _store(518.9, 556.2, DM), ('中楼', 2): _store(876.6, 914.3, DM)}
STORES.update({('北楼', i): _north(STORES['中楼', i]) for i in (1, 2)})
PASSES = {'南楼': (X(582.8), X(609), Y(1612.4), Y(1609)), '中楼': (X(682.9), X(709), Y(1000.2), Y(996.8))}
PASSES['北楼'] = _north(PASSES['中楼'])
DOOR = {'南楼': 'M15', '中楼': 'M14', '北楼': 'M13'}               # 二层以上的编号


def left(old):
    """包住 D.doors：去掉已拆的门，其余编号不变。"""
    def doors(k):
        return (d for d in old(k) if not (k in PASS_FLOORS and d[5]['cls'] == D.STAIR))
    return doors


# ---------------------------------------------------------------- 储物间内饰
# 照 2024-11 实景 references/储物柜 cw01、cw02、cw09，量法见 references/教学楼 图 22：用尽端的门反算机位，再按墙裙 1.30 m 和门框修正，误差约 0.05 m
BORDER, CEMENT, JOINT = .20, .34, .004                         # 地面沿墙和隔墙两侧的深色边带，补墙处的水泥，正中的纵缝
FLOOR_T, JOINT_T = .004, .0025                                 # 面层盖在原楼板上，厚度同教室
DADO, CEIL = 1.30, 3.03                                        # 墙砖高，平顶离地
BEAD, BEAD_IN = .014, .008                                     # 凸角圆条的半径，圆心从砖角往里收
LAMP_OFF, LAMP_DROP = 2.0, .28                                 # 灯中心到门一侧的墙面，灯底到平顶
AC_Z, AC_L, AC_OFF = 2.32, .90, .83                            # 空调底边离地，长，中心到原隔墙中线
AC_SIDE = '西'                                                 # 用户 2026-12-30 选定，照片认不准朝向


def is_part(r):
    """平面数据里的一道墙是不是已拆的隔墙。"""
    return any(max(abs(a-b) for a, b in zip(r, q)) < .01 for q in STORES.values())
