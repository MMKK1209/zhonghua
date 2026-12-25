"""给 photo_cameras.py 加上看得到行政楼北端的两个机位。用法相同。渲染图可以入库，照片和拼图不要入库。

blender -b 模型.blend --factory-startup --disable-autoexec -P scripts/photo_cameras_0_2_1.py -- 输出目录 前缀 [镜头名...]
像素按照片原尺寸计。模型不保存。
"""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import photo_cameras as C

C.CAMERAS.update({
    'NorthAir': dict(name='西北角鸟瞰', file='ref_17.jpg', size=(1700, 1484), eye=(-150.5694, 224.6898, 96.8175), angle=(-.8852, -.1729, .0048), f=1307.3667, centre=(850, 742), crop=(1110, 850, 1420, 990),
                     note='檐口四角中的三角、栏板三角、两道凹槽、机房两角和 STREAM 屋顶三角共 13 点，均方残差 3.4 像素；行政楼檐口和凹槽各点不超过 1.6 像素，约合 0.3 m。机房两角差 4 至 5 像素'),
    'NorthEast': dict(name='东北角', file='ref_15.jpg', size=(1700, 1158), eye=(-8.3766, -22.8550, 7.2083), angle=(2.1662, -.0278, .0197), f=897.8419, centre=(850, 770.1293), crop=(0, 60, 400, 800),
                      note='平台花槽角点 8 个和行政楼东北角檐口，花槽沿高一并求解得 0.72 m（模型 0.45 m），均方残差 8 像素')})

if __name__ == '__main__':
    C.render()
