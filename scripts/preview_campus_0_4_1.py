"""全校 0.4.1 的操场，也能渲染 0.4.0 作对照。用法同 preview_campus_0_2_0.py：输出目录 前缀 [draft] [镜头名...]。模型不保存。
Dy 开头的镜头与 references/操场/ 的视频截图同机位（没有加镜头畸变，画面边缘差几个像素），参数在 photo_field_0_4_1.py。"""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import preview_campus_0_2_0 as P
import photo_field_0_4_1 as Q
from mathutils import Matrix, Vector

bpy = P.bpy
PHOTO = {'DyGym': 'dy01', 'DyPath': 'dy04', 'DyStart': 'dy05', 'DyGarden': 'dy08', 'DyAll': 'dy09', 'DyCourts': 'dy06'}
P.SHOTS = {
    **dict.fromkeys(PHOTO),
    'HoopEast': ((7.2, -153.6, 1.65), (10.9, -156.4, 2.1), 24), 'HoopEastSide': ((9.6, -151.2, 1.65), (10.4, -156.2, 2.0), 24), 'HoopWest': ((-6.6, -161.2, 1.65), (-13.6, -156.2, 2.6), 30),
    'Courts': ((-17.6, -140, 1.65), (2, -175, 2.2), 24), 'Lamp': ((-9.5, -160.5, 1.65), (-5.2, -164.5, 2.6), 24),
    'Garden': ((-84, -258, 30), (-114, -220, -1), 28), 'GardenTop': ((-108, -222, 46), (-113, -222, 0), 32), 'GardenIn': ((-120.5, -218, .25), (-104, -213.5, -.6), 22), 'Stairs': ((-99.5, -207.0, 1.65), (-112, -219, -1.4), 22),
    'GardenWall': ((-120.5, -231.5, .15), (-114.5, -240.4, -1.1), 24), 'Gym': ((-85, -66, 1.65), (-101, -54, 1.2), 28), 'GymIn': ((-99.6, -61.6, 1.65), (-99.5, -48, 1.3), 20), 'Path': ((-117.6, -171, 1.65), (-118.6, -156, .8), 24),
    'Start': ((-21, -196.5, 1.75), (-21, -212, 0), 24), 'Aerial': ((-150, -292, 125), (-52, -138, 0), 29)}
_camera = P.camera


def camera(key):
    s = bpy.context.scene.render
    s.resolution_x, s.resolution_y = 1440, 900
    if key not in PHOTO:
        return _camera(key)
    C, a, f = Q.CAMERAS[PHOTO[key]]
    r, d, w = [Vector(map(float, k)) for k in Q.axes(a)]
    m = Matrix((r, -d, -w)).transposed().to_4x4()
    m.translation = Vector(C)
    c = bpy.data.cameras.new('预览_'+key)
    c.sensor_width, c.lens, c.clip_end, c.clip_start = 36, f/Q.W*36, 1500, .05
    o = bpy.data.objects.new(c.name, c)
    bpy.context.scene.collection.objects.link(o)
    o.matrix_world = P.M@m
    s.resolution_x, s.resolution_y = 1240, 697
    return o


P.camera = camera

if __name__ == '__main__':
    P.main()
