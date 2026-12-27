"""劳劳亭花园的照片机位。用法同 photo_cameras_canteen_0_2_0.py。渲染图可以入库，照片和拼图不要入库。

    blender -b 模型.blend --factory-startup --disable-autoexec -P scripts/photo_cameras_garden_0_6_0.py -- 输出目录 前缀 [镜头名...]

都用 STREAM 檐口、东北体块和教学楼东墙藕红阳台的角点反算。远处的点对得准（残差多在 3 像素内），但花园在近处，机位沿视线方向仍可能差 1 至 2 m。
GAir    俯拍帧，站在教学楼东墙五层外阳台。GPond、GBridge、GBed：A06、A05、A04。GWest、GNorth、GEast：A11、A10、A12，与亭子一起平差。
GFront  C03，只有亭子可用，按亭子的柱、台、檐口、宝顶反算。GOld：2024 年截帧 G2。
"""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import photo_cameras as old

P = '劳劳亭花园/照片/'
CAMERAS = old.CAMERAS
KEYS = {
    'GAir': dict(name='俯拍全园', file='劳劳亭花园/视频帧/O_高处俯拍全园.jpg', size=(576, 864), eye=(-11.115, 84.092, 19.438), angle=(0.08897, -0.36417, -0.04982), f=564.0, centre=(288.0, 432.0), crop=(72, 222, 504, 572)),
    'GPond': dict(name='大池和桥', file='劳劳亭花园/照片/A06.jpg', size=(1440, 1080), eye=(41.849, 100.034, 5.272), angle=(-2.10498, -0.00382, 0.00531), f=1005.2, centre=(720.0, 540.0), crop=(0, 0, 1440, 1080)),
    'GBridge': dict(name='小路和桥', file='劳劳亭花园/照片/A05.jpg', size=(1440, 1080), eye=(46.592, 99.317, 5.188), angle=(-2.78048, 0.10455, -0.03449), f=1169.3, centre=(720.0, 540.0), crop=(0, 0, 1440, 1080)),
    'GBed': dict(name='南岸叠石', file='劳劳亭花园/照片/A04.jpg', size=(1080, 1440), eye=(65.193, 91.024, 7.07), angle=(-2.60846, -0.03302, -0.00398), f=1093.0, centre=(540.0, 720.0), crop=(0, 300, 1080, 1440)),
    'GWest': dict(name='亭上向西', file='劳劳亭花园/照片/A11.jpg', size=(1440, 1080), eye=(71.137, 93.881, 8.807), angle=(-2.61201, 0.02765, -0.02291), f=935.6, centre=(720.0, 540.0), crop=(0, 0, 1440, 1080)),
    'GNorth': dict(name='亭子北面', file='劳劳亭花园/照片/A10.jpg', size=(1440, 1080), eye=(73.636, 95.495, 8.953), angle=(-2.06899, 0.2516, 0.02069), f=795.6, centre=(720.0, 540.0), crop=(0, 0, 1440, 1080)),
    'GEast': dict(name='亭上向东南', file='劳劳亭花园/照片/A12.jpg', size=(1440, 1080), eye=(73.165, 92.821, 8.846), angle=(-1.15736, 0.00483, -0.01419), f=973.8, centre=(720.0, 540.0), crop=(0, 0, 1440, 1080)),
    'GFront': dict(name='亭子南面', file='劳劳亭花园/照片/C03.jpg', size=(2327, 1080), eye=(66.475, 75.638, 6.353), angle=(1.37558, 0.16539, 0.00938), f=1483.6, centre=(1163.5, 540.0), crop=(500, 60, 2100, 1080)),
    'GOld': dict(name='亭上看全池', file='劳劳亭花园/视频帧/G2_亭子向西看全池_15.5秒.jpg', size=(1211, 681), eye=(72.192, 94.479, 9.807), angle=(-3.12129, -0.12311, -0.0132), f=961.6, centre=(605.5, 340.5), crop=(0, 0, 1211, 681)),
    'GShore': dict(name='对岸看北面', file='劳劳亭花园/照片/A03.jpg', size=(1080, 1440), eye=(67.239, 81.5, 6.954), angle=(-2.8536, -0.05527, -0.01793), f=900.6, centre=(540.0, 720.0), crop=(0, 400, 1080, 1440)),
}
CAMERAS.clear()
CAMERAS.update(KEYS)
project, ray, render = old.project, old.ray, old.render

if __name__ == '__main__':
    render()
