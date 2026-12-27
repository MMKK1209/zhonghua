"""教学区道路的照片机位。用法同 photo_cameras_gate_0_7_0.py。渲染图可以入库，照片和拼图不要入库。

    blender -b 模型.blend --factory-startup --disable-autoexec -P scripts/photo_cameras_road_0_8_3.py -- 输出目录 前缀 [镜头名...]

DWest 是南面高清航拍（机位同教学楼 TAir，这一带照片偏东约 0.22 m）；DEast 是 ref_00（食堂东一带偏 3 至 5 m，只比样子）；DNorth 是 ref_17（西北转角偏约 1 m）。
"""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import photo_cameras_fence_0_8_0 as F
import photo_cameras_teaching_0_1_0 as T

KEYS = {'DWest': dict(T.CAMERAS['TAir'], name='西门内环路，南面航拍', crop=(330, 1130, 1010, 1572)), 'DEast': dict(F.KEYS['FEast'], name='食堂东路，东北面航拍', crop=(200, 960, 700, 1240)),
        'DNorth': dict(F.KEYS['FNorth'], name='西北转角，北面航拍', crop=(880, 1230, 1240, 1430))}
F.CAMERAS.clear()
F.CAMERAS.update(KEYS)

if __name__ == '__main__':
    F.render()
