"""教学楼 0.2.8 的储物柜，也能渲染 0.2.7 作对照。用法同 preview_teaching_0_1_0.py：输出目录 前缀 [draft] [镜头名...]。模型不保存。

机位和灯光沿用 preview_teaching_0_2_7.py。Doors 要单独渲染：先在内存里转开几扇柜门，只能用于 0.2.8。
"""
from math import radians
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import preview_teaching_0_2_7 as P7

bpy, Q, Z = P7.bpy, P7.Q, P7.Z
SHOTS = {k: P7.SHOTS[k] for k in ('Photo', 'Store', 'StoreBack')}
SHOTS['Near'] = ((-55.35, 12.6, Z+1.35), (-56.3, 14.3, Z+.95), 28)              # 关闭的一间，近看锁和名牌
SHOTS['Doors'] = ((-81.55, 11.7, Z+1.5), (-82.95, 13.9, Z+.85), 22)             # 可打开的一间
TURN = {'西2上_柜门_上1': 95, '西2上_柜门_下2': 70, '西3上_柜门_上2': 100, '西3下_柜门_上1': 85, '西3下_柜门_下3': 60}


if __name__ == '__main__':
    if 'Doors' in sys.argv:
        for n, a in TURN.items():
            bpy.data.objects['JX_2F_储物柜_南1_'+n].rotation_euler.z = radians(a)
    Q.P.SHOTS = SHOTS
    Q.LIFTED.update({k: .6 for k in SHOTS})
    old = Q.P.sky
    Q.P.sky = lambda s: (old(s), P7.lamps())
    Q.P.main()
