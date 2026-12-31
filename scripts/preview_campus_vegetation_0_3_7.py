"""植被 0.3.7 的预览：两个院子的草坪。给 0.3.6 和 0.3.7 各跑一次就是前后对照。以前各批的镜头也能用。

    blender -b models/vegetation/Campus_Vegetation_0_3_7.blend --disable-autoexec --python-exit-code 1 -P scripts/preview_campus_vegetation_0_3_7.py -- 输出目录 [draft] [镜头名...]
"""
import ast
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
_t = ast.parse((Path(__file__).resolve().parent/'preview_campus_vegetation_0_3_3.py').read_text(encoding='utf-8'))
_t.body = _t.body[:-1]
exec(compile(_t, 'preview_campus_vegetation_0_3_3.py', 'exec'))
# 正上方 7 m 往下看
NEW = {'LawnSouth': ((-83.5, 27, 8), (-83.5, 27.01, .95), 36), 'LawnNorth': ((-78, 67, 8), (-78, 67.01, .95), 36)}
SHOTS.update(NEW)
if __name__ == '__main__':
    if not [a for a in sys.argv[sys.argv.index('--')+2:] if a in PHOTO or a in SHOTS]:
        sys.argv += [*NEW, 'SouthTop', 'NorthTop', 'South1', 'North1']
    main()
