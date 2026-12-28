"""食堂 0.3.0 场馆室内的预览。用法同 preview_campus_0_2_0.py：输出目录 前缀 [draft] [镜头名...]。模型不保存。

Photo 开头的镜头用照片反算的机位和视角，可以和照片直接对照：机位、偏航、俯仰、滚转（弧度）、焦距（按 1211 像素宽）。
室内镜头把灯的发光调亮，只影响渲染。
"""
from math import cos, sin
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import preview_campus_0_2_0 as P

bpy, Vector, Matrix = P.bpy, P.Vector, P.Matrix
POSE = {'PhotoArena': (55.10, -69.65, 10.674, -1.558, .036, -.003, 858.5),      # cg14，2025-04
        'PhotoArena22': (71.37, -83.76, 11.03, 3.13, .14, 0., 420.),            # st01，约 2022 年
        'PhotoGymW': (47.51, -135.26, 4.82, 3.81, .03, .01, 554.),              # cg05，2026-05
        'PhotoGymE': (45.98, -134.72, 4.68, -.91, 0., .02, 1057.),              # cg04，2026-05
        'PhotoPP': (28.95, -113.5, 14.85, 1.62, -.03, 0., 540.)}                # cg10，2026-09
SHOTS = {'ArenaEast': ((40.5, -104, 10.8), (73, -96, 12.2), 22), 'ArenaNorth': ((52, -113, 10.8), (57, -68, 12.6), 22), 'ArenaBooth': ((62, -104, 10.8), (73, -114, 10.6), 26),
         'Track': ((33.6, -70.5, 10.8), (33.6, -100, 10.2), 20), 'Lobby3': ((62, -64.8, 10.8), (32, -64.4, 10.6), 20), 'Hallway': ((71, -119.9, 10.8), (40, -120.0, 10.5), 20), 'Gym3': ((28.6, -91.5, 10.8), (20, -70, 10.6), 18), 'Office3': ((28.6, -94, 10.8), (20, -104, 10.5), 18),
         'PPnorth': ((34.8, -85, 15.0), (31, -61, 15.0), 22), 'PPwest': ((29.4, -71, 14.9), (19.5, -80, 14.7), 22), 'PPsouth': ((30.2, -100, 14.9), (31.5, -121, 14.7), 24), 'Lobby4': ((70, -64.8, 15.0), (36, -64.2, 14.8), 20), 'Stair4': ((28.9, -61.6, 14.9), (22, -63.8, 13.2), 16),
         'GymSouth': ((40, -168, 4.9), (47, -135, 6.6), 18), 'GymDoor': ((49.3, -147, 4.8), (47, -133, 5.2), 20), 'GymStand': ((30, -141, 4.8), (22, -147, 4.6), 26), 'GymWood': ((57, -160, 4.8), (70, -140, 5.6), 18),
         'Lobby2': ((30.6, -129.6, 4.7), (51, -129.7, 5.6), 20), 'Lobby2West': ((50, -129.6, 4.7), (30, -129.3, 5.6), 20), 'LobbyStair': ((51.8, -126.9, 4.8), (53.6, -132, 4.4), 16),
         'Out': ((-2, -112, 14), (40, -118, 9), 26), 'OutNorth': ((40, -30, 16), (46, -62, 13), 24)}
P.SHOTS = {**SHOTS, **{k: None for k in POSE}}
_camera = P.camera


def camera(k):
    s = bpy.context.scene
    r = s.render
    r.resolution_x, r.resolution_y = (1440, 810) if k in POSE else (1440, 900)
    s.view_settings.exposure = -.1 if k.startswith('Out') else 2.6 if 'Arena' in k else 1.6
    for m in bpy.data.materials:
        if m.name == 'ST_专项_线灯扩散面':
            p = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
            p.inputs['Emission Color'].default_value, p.inputs['Emission Strength'].default_value = (1, .97, .92, 1), 5. if k.startswith('Out') else 16.
    if k not in POSE:
        return _camera(k)
    x, y, z, a, b, c, f = POSE[k]
    fw = Vector((cos(b)*cos(a), cos(b)*sin(a), sin(b)))
    rt = fw.cross(Vector((0, 0, 1))).normalized()
    up = rt.cross(fw)
    rt, up = rt*cos(c)+up*sin(c), up*cos(c)-rt*sin(c)
    d = bpy.data.cameras.new('照片_'+k)
    d.lens, d.sensor_width, d.clip_start, d.clip_end = 36*f/1211, 36, .05, 1500
    o = bpy.data.objects.new(d.name, d)
    s.collection.objects.link(o)
    o.matrix_world = P.M@Matrix.Translation(Vector((x, y, z)))@Matrix((rt, up, -fw)).transposed().to_4x4()
    return o


P.camera = camera
if __name__ == '__main__':
    P.main()
