"""校门入口的照片机位，与 ref_00、ref_17 相同。用法同 photo_cameras_gate_0_7_0.py。渲染图可以入库，照片和拼图不要入库。

blender -b 模型.blend --factory-startup --disable-autoexec -P scripts/photo_cameras_entrance_0_8_1.py -- 输出目录 前缀 [镜头名...]

机位在这一带偏 0.5 至 3 m（见 measure_entrance_0_8_1.py），只比样子和相对位置。
"""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import photo_cameras_fence_0_8_0 as F

east, north = dict(F.KEYS['FEast']), dict(F.KEYS['FNorth'])
KEYS = {'ECanteen': dict(east, name='食堂东车行口', crop=(340, 1020, 640, 1200)), 'ENorth': dict(north, name='北门坡道口', crop=(540, 1070, 680, 1160)), 'EWest': dict(north, name='西地库坡道', crop=(1400, 1020, 1540, 1110))}
F.CAMERAS.clear()
F.CAMERAS.update(KEYS)

if __name__ == '__main__':
    F.render()
