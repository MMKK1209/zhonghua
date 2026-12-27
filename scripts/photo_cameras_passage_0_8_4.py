"""全校 0.8.4 食堂北走道的两个照片机位，沿用 photo_cameras_canteen_0_1_0.py 的反算结果，只换裁切范围。渲染图可以入库，照片不要入库。

    blender -b 全校.blend --factory-startup --disable-autoexec -P scripts/photo_cameras_passage_0_8_4.py -- 输出目录 前缀 [CNorthWest CExt]
"""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import photo_cameras_canteen_0_1_0 as C

for k in [k for k in C.CAMERAS if k not in ('CNorthWest', 'CExt')]:
    del C.CAMERAS[k]
C.CAMERAS['CNorthWest']['crop'] = (1100, 1120, 2030, 1340)
C.CAMERAS['CExt']['crop'] = (690, 1160, 1440, 1350)

if __name__ == '__main__':
    C.render()
