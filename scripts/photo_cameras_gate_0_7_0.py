"""西大门的照片机位。用法同 photo_cameras_garden_0_6_0.py。渲染图可以入库，照片和拼图不要入库。

    blender -b 模型.blend --factory-startup --disable-autoexec -P scripts/photo_cameras_gate_0_7_0.py -- 输出目录 前缀 [镜头名...]

GFront、GTop、GSouth、GNorthEye 四张联合反算：门的外框取总平面，已知点是食堂白框角、STREAM 檐口折点、广场草坪角。门上的点残差多在 5 像素内。
GAir   航拍，用食堂北面白框四角和门顶两角。GBack 是长焦，由北墩背面石缝反算；前后位置定不下来，假定站在 x = 45，只用来看门。
"""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import photo_cameras as old

W = '西大门/'
CAMERAS = old.CAMERAS
KEYS = {
    'GFront': dict(name='正面', file='IMG_7453.WEBP', size=(1918, 1438), eye=(113.119, -29.592, 4.258), angle=(3.21898, .23353, .00441), f=1446.1, centre=(959, 780.4), crop=(150, 620, 1918, 1300)),
    'GTop': dict(name='正面俯拍', file=W+'xd01_正面俯拍_小红书_2024-09.jpg', size=(1211, 682), eye=(103.284, -33.030, 9.381), angle=(3.09836, -.10506, -.00204), f=748.6, centre=(605.5, 316.5), crop=(0, 60, 1211, 682)),
    'GSouth': dict(name='偏南斜看', file=W+'xd02_正面偏南_小红书_2025-06.jpg', size=(1211, 908), eye=(99.119, -43.325, 4.657), angle=(2.68255, .19993, -.02048), f=817.5, centre=(605.5, 449.2), crop=(0, 100, 1211, 883)),
    'GNorthEye': dict(name='偏北斜看', file=W+'xd03_正面偏北_小红书_发布2026-09_拍摄约2022.jpg', size=(719, 908), eye=(92.509, -18.017, 4.441), angle=(3.81712, .39123, .09937), f=408.2, centre=(359.5, 444.4), crop=(0, 200, 719, 760)),
    'GAir': dict(name='航拍顶面', file='ref_00.jpg', size=(1700, 1323), eye=(130.250, -3.764, 45.779), angle=(-2.3186, -.0657, -.0029), f=1160.4, centre=(850, 661.5), crop=(760, 1100, 1700, 1323)),
    'GBack': dict(name='背面', file='085DED3D4E929CABF67ED83AFBC19731.png', size=(4032, 3024), eye=(45.0, -21.106, 5.554), angle=(-.0302, -.0006, -.0232), f=10600.3, centre=(2016, 1512), crop=(0, 650, 3500, 2050)),
}
CAMERAS.clear()
CAMERAS.update(KEYS)
project, ray, render = old.project, old.ray, old.render

if __name__ == '__main__':
    render()
