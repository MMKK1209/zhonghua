"""植被 0.3.3 的预览：食堂体育馆连同窗外的植物。以前各批的镜头也能用。

    blender -b models/vegetation/Campus_Vegetation_0_3_3.blend --disable-autoexec --python-exit-code 1 -P scripts/preview_campus_vegetation_0_3_3.py -- 输出目录 [draft] [镜头名...]
"""
import ast
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
_t = ast.parse((Path(__file__).resolve().parent/'preview_campus_vegetation_0_3_2.py').read_text(encoding='utf-8'))
_t.body = _t.body[:-1]
exec(compile(_t, 'preview_campus_vegetation_0_3_2.py', 'exec'))
NEW = {'CanteenCourt': ((-6, -150, 6.5), (24, -140, 7), 24), 'GymSouth': ((24, -164.6, 5.0), (44, -175.5, 4.0), 20), 'CanteenAir': ((-40, -215, 62), (44, -120, 6), 30)}
SHOTS.update(NEW)
if __name__ == '__main__':
    if not [a for a in sys.argv[sys.argv.index('--')+2:] if a in PHOTO or a in SHOTS]:
        sys.argv += [*NEW]
    main()
