"""西地库坡道的照片机位。用法同 photo_cameras_gate_0_7_0.py。渲染图可以入库，照片和拼图不要入库。

    blender -b 模型.blend --factory-startup --disable-autoexec -P scripts/photo_cameras_ramp_0_8_2.py -- 输出目录 前缀 [镜头名...]

RAir 是南面高清航拍，机位同教学楼 TAir，坡道一带照片比模型偏东约 0.22 m；RNorth 是 ref_17，这一带偏 0.5 至 1 m，只比样子。
"""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import photo_cameras_fence_0_8_0 as F
import photo_cameras_teaching_0_1_0 as T

KEYS = {'RAir': dict(T.CAMERAS['TAir'], name='西地库坡道，南面航拍', crop=(330, 1300, 760, 1572)), 'RNorth': dict(F.KEYS['FNorth'], name='西地库坡道，北面航拍', crop=(1390, 1000, 1560, 1130))}
F.CAMERAS.clear()
F.CAMERAS.update(KEYS)

if __name__ == '__main__':
    F.render()
