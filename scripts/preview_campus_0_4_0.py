"""全校 0.4.0 的操场，也能渲染 0.3.5 作对照。用法同 preview_campus_0_2_0.py：输出目录 前缀 [draft] [镜头名...]。模型不保存。
Photo 开头的镜头与 references/操场/ 的照片同机位，参数在 photo_field_0_4_0.py。"""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import preview_campus_0_2_0 as P
import photo_field_0_4_0 as Q
from mathutils import Matrix, Vector

bpy = P.bpy
PHOTO = {'PhotoStairs': 'cc03', 'PhotoStairsWest': 'cc04'}
P.SHOTS = {
    'Aerial': ((-150, -292, 125), (-52, -138, 0), 29),            # 从西南看全场
    'AerialEast': ((40, -36, 62), (-58, -140, 0), 26),            # 从东北看全场
    'PhotoStairs': None, 'PhotoStairsWest': None,
    'Track': ((-23.4, -112, 1.65), (-34, -160, 1.0), 24),         # 东直道
    'Pitch': ((-34, -100, 1.65), (-62, -160, 1.6), 24),           # 草坪往南
    'Tennis': ((-38.5, -216, 1.65), (-62, -201, 2.9), 22),        # 顶棚网球场
    'TennisIn': ((-49.0, -196.5, 1.65), (-72, -204, 2.2), 20),
    'Courts': ((-17.6, -140, 1.65), (2, -175, 2.2), 24),          # 南三片篮球场
    'CourtsTop': ((-60, -140, 42), (0, -140, 0), 24),
    'Hoop': ((-6.6, -161.2, 1.65), (-13.6, -156.2, 2.6), 30),
    'Nets': ((-42, -62, 3.6), (-68, -78, .8), 24),                # 北半圆的球网
    'Gym': ((-85, -66, 1.65), (-101, -54, 1.2), 28),
    'Garden': ((-84, -258, 30), (-114, -220, -1), 28)}
_camera = P.camera


def camera(key):
    if key not in PHOTO:
        return _camera(key)
    C, a, f, (cx, cy) = Q.CAMERAS[PHOTO[key]]
    r, d, w = [Vector(map(float, k)) for k in Q.axes(a)]
    m = Matrix((r, -d, -w)).transposed().to_4x4()
    m.translation = Vector(C)
    c = bpy.data.cameras.new('预览_'+key)
    c.sensor_width, c.lens, c.clip_end, c.clip_start = 36, f/Q.W*36, 1500, .05
    c.shift_x, c.shift_y = -(cx-Q.W/2)/Q.W, (cy-Q.H/2)/Q.W
    o = bpy.data.objects.new(c.name, c)
    bpy.context.scene.collection.objects.link(o)
    o.matrix_world = P.M@m
    s = bpy.context.scene.render                             # 与照片同宽高比
    s.resolution_x, s.resolution_y = Q.W, Q.H
    return o


def pick(key):
    s = bpy.context.scene.render
    s.resolution_x, s.resolution_y = 1440, 900
    return camera(key)


P.camera = pick

if __name__ == '__main__':
    P.main()
