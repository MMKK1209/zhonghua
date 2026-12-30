"""教学楼 0.2.9 的熄屏前后对照，也能渲染 0.2.8。用法同 preview_teaching_0_1_0.py：输出目录 前缀。白板只在内存里推开，模型不保存。"""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import preview_teaching_0_2_8 as P8

bpy, Q, Z, P7 = P8.bpy, P8.Q, P8.Z, P8.P7
SHOTS = {'Board': ((-76.6, 11.9, Z+1.65), (-72.0, 14.2, Z+1.35), 28),
         'Lectern': ((-72.25, 13.9, Z+1.65), (-73.25, 13.9, Z+.9), 24)}


if __name__ == '__main__':
    bpy.data.objects['JX_2F_高三4班_白板_横移书写板'].location.x = 0
    Q.P.SHOTS = SHOTS
    Q.LIFTED.update({k: .6 for k in SHOTS})
    old = Q.P.sky
    Q.P.sky = lambda s: (old(s), P7.lamps())
    Q.P.main()
