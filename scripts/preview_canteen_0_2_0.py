"""食堂 0.2.0 的室内、楼梯和红色楼梯，也能渲染 0.1.0 作对照。用法同 preview_campus_0_2_0.py：输出目录 前缀 [draft] [镜头名...]。模型不保存。

室内镜头把条形灯的发光调亮，只影响渲染。单体里没有场地，室外镜头的地面是空的。
"""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import preview_campus_0_2_0 as P

bpy = P.bpy
INSIDE = {'Hall1South': ((35.3, -68.6, 1.72), (42.0, -104, 1.35), 21), 'Hall1West': ((44.0, -98.5, 1.72), (22, -84.5, 1.4), 20), 'Serve1': ((42.2, -99.2, 1.72), (46.4, -103.6, 1.75), 24), 'ServeRow': ((44.7, -84.5, 1.72), (45.8, -112, 1.5), 22),
          'Plant1': ((27.0, -105.6, 1.6), (24.5, -111.5, 1.35), 26), 'Set1': ((31.2, -88.6, 1.45), (29.2, -91.6, .55), 30), 'Hall2North': ((36.5, -73.5, 6.2), (35.2, -60.8, 5.75), 24), 'Hall2South': ((35.3, -68.6, 6.22), (42.0, -104, 5.85), 21),
          'Hall2East': ((44, -75.5, 6.22), (74, -75.2, 5.8), 21), 'Entry2': ((51.0, -65.4, 6.2), (49.5, -90, 5.7), 22), 'Corridor2': ((44.8, -117.3, 6.2), (22, -117, 5.7), 21), 'Teacher2': ((38.2, -119.2, 6.2), (45.5, -125, 5.5), 18),
          'Kitchen1': ((49.8, -84.0, 1.7), (47.4, -100, 1.2), 20), 'StairH1': ((28.9, -64.2, 6.3), (22, -62.2, 5.9), 16), 'StairH2': ((29.0, -122.2, 1.8), (22, -124.2, 1.6), 16), 'StairH4': ((66.0, -124.4, 6.2), (72, -126.0, 4.6), 17),
          'Hall1Dine': ((22.2, -70.2, 1.72), (46, -74, 1.4), 20)}
OUTSIDE = {'RedStair': ((3.5, -196.5, 1.65), (17.2, -187.4, 2.1), 28), 'RedStairFoot': ((12.6, -194.2, 1.65), (17.1, -190.2, 1.0), 26), 'RedStairTop': ((18.4, -180.5, 4.75), (16.9, -188.5, 2.2), 22),
           'WestDoor1': ((9.5, -78.6, 1.65), (20.5, -78.4, 1.8), 24), 'StairH3': ((66.0, -57.0, 6.4), (71, -62.8, 5.6), 20)}
P.SHOTS = {**INSIDE, **OUTSIDE}
_camera, _sky = P.camera, P.sky


def camera(k):
    s = bpy.context.scene
    s.view_settings.exposure = .75 if k in INSIDE else -.1
    for m in bpy.data.materials:
        if m.name == 'ST_专项_线灯扩散面':
            p = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
            p.inputs['Emission Color'].default_value, p.inputs['Emission Strength'].default_value = (1, .97, .92, 1), 14. if k in INSIDE else 5.
    return _camera(k)


P.camera = camera

if __name__ == '__main__':
    P.main()
