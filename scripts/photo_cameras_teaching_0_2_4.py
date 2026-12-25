"""教学楼 0.2.4 院子用的机位，连同 0.1.0、0.1.1 的一起用。用法同 photo_cameras_teaching_0_1_1.py。渲染图可以入库，照片和拼图不要入库。

    blender -b 模型.blend --factory-startup --disable-autoexec -P scripts/photo_cameras_teaching_0_2_4.py -- 输出目录 前缀 [镜头名...]

YardWest  jx30。中楼一层 18 个门窗角点，均方残差 2.8 像素（画面宽 791）；机位高按站在南楼二层平台固定为 6.9 m，不固定时只有 4.6 m，说明高度和俯仰分不开。小房间的门比平面偏东约 0.3 m，残差主要在这里。
YardEast  jx36。北院电梯井两条棱、北楼三个白框角和栏板，11 点，残差多在 3 像素内。
Pond      jx21。中楼一层两扇窗的角点，残差 1.3 像素；画面是截图，主点取中心，机位高约束在 2.6 m 附近。
"""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import photo_cameras_teaching_0_1_1 as old

old.NEW.update({
    'YardWest': dict(name='南院西半', file='教学楼/jx30_南院西半全景_2.15秒_2024-12.jpg', size=(791, 443), eye=(-75.80989, 23.28287, 6.88448), angle=(1.29483, -0.11699, -0.01621), f=590.06, centre=(395.5, 221.8), crop=(0, 0, 791, 443), clip=4.0, note='华雨视界，2.15 秒'),
    'YardEast': dict(name='北院东侧', file='教学楼/jx36_北院东半边_2026-12.jpg', size=(791, 443), eye=(-33.41193, 61.61342, 2.75221), angle=(1.30035, -0.00726, 0.01218), f=663.46, centre=(395.5, 221.5), crop=(0, 0, 791, 443), clip=0.1, note='华雨视界，3.7 秒'),
    'Pond': dict(name='南院水池', file='教学楼/jx21_水池木桥与一层门窗_2024-12.jpg', size=(546, 305), eye=(-57.06736, 37.43061, 2.56654), angle=(1.24928, -0.18182, -0.0229), f=459.1, centre=(273.0, 152.5), crop=(0, 0, 546, 305), clip=0.1, note='截图')})
CAMERAS = old.CAMERAS
CAMERAS.update(old.NEW)
project, ray, render = old.project, old.ray, old.render

if __name__ == '__main__':
    render()
