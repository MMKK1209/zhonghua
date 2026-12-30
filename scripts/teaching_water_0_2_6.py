"""教学楼 0.2.6 的饮水机布置。普通 Python 也能导入。

坐标同 teaching_plan.py：x 向东、y 向北，z 从室内地面算；墙面坐标是结构墙面，墙砖另加 TILE。
台数和靠哪面墙由用户 2026-12-30 看图 3 选定：长廊饮水机间每层一台，靠东墙居中；南楼一层饮水间一台，靠北墙居中，正对门。
"""
from teaching_restroom_0_2_5 import CEIL, DOOR_TOP, TILE
import teaching_plan_0_2_2 as Q

E, N, S, W = (1, 0), (0, 1), (0, -1), (-1, 0)                  # 朝哪边
# 房间：门内一点, 有这间的楼层, 室内地面比楼面高, 靠的墙面上的中点, 朝向, 筒灯, 地漏
ROOMS = {'廊饮': dict(at=(-15.0, 55.1), floors=range(5), rise=Q.WET_T, wall=(-13.812, 54.674), face=W, lamps=[(-14.95, 54.67)], drain=(-14.02, 53.86)),
         '南饮': dict(at=(-34.5, 12.0), floors=range(1), rise=Q.RISE, wall=(-34.4975, 13.2917), face=S, lamps=[(-34.50, 12.40), (-34.50, 10.90)], drain=(-33.65, 13.07))}
WHAT = {'廊饮': '长廊饮水机间', '南饮': '南楼一层饮水间'}
PARTS = ('饮水机', '前置滤芯', '进水软管', '排水管')
COUNT = sum(len(r['floors'])*(4+len(PARTS)) for r in ROOMS.values())      # 墙砖、吊顶、筒灯、地漏和一台四件
