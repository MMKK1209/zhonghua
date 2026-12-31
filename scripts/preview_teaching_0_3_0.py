"""教学楼 0.3.0 的电梯，也能渲染 0.2.9 作对照。用法同 preview_teaching_0_1_0.py：输出目录 前缀 [draft] [镜头名...]。模型不保存。

PhotoN、PhotoS 是 B 站视频 219.68、217.22 秒的反算机位（见 teaching_lift_0_3_0.py），没有滚转。Open、Car、Ride 只能用于 0.3.0，先在内存里改“楼层”和“开度”。
"""
from math import cos, sin
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import preview_teaching_0_2_7 as P7

bpy, Q, Z = P7.bpy, P7.Q, P7.Z


def cam(x, y, h, yaw, pitch, lens=16):
    return (x, y, Z+h), (x+5*sin(yaw)*cos(pitch), y+5*cos(yaw)*cos(pitch), Z+h+5*sin(pitch)), lens


SHOTS = {'PhotoN': cam(-17.78, 66.97, 1.41, .20-.38, .09), 'PhotoS': cam(-18.77, 33.13, 1.45, .15-.38, .10), 'North': ((-17.0, 74.45, Z+1.6), (-21.6, 74.45, Z+1.3), 20), 'South': ((-17.9, 38.9, Z+1.6), (-21.6, 38.9, Z+1.3), 20),
         'Open': ((-20.2, 38.5, Z+1.6), (-23.7, 38.85, Z+1.1), 18), 'Car': ((-23.45, 38.2, Z+1.65), (-21.6, 39.35, Z+1.2), 16), 'Ride': ((-33.0, 33.5, 3.0), (-22.8, 38.9, 8.2), 24)}
POSE = {'Open': (2., 1.), 'Car': (2., 0.), 'Ride': (2.6, 0.)}

if __name__ == '__main__':
    Q.P.SHOTS = SHOTS
    Q.LIFTED.update(PhotoN=4.2, PhotoS=4.0, North=4.8, South=4.2, Open=3.2, Car=2.2)

    def pose(*_):
        k = next((k for k in POSE if k in bpy.context.scene.camera.name or k in bpy.context.scene.render.filepath), None)
        for n in ('南院电梯1', '北院电梯1', '北院电梯2'):
            o = bpy.data.objects.get(f'JX_{n}_轿厢')
            if o:
                o['楼层'], o['开度'] = POSE.get(k, (1., 0.))
                o.update_tag()
        bpy.context.view_layer.update()
    bpy.app.handlers.render_init.append(pose)
    Q.P.main()
