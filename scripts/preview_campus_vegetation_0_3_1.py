"""植被 0.3.1 的预览：雕塑和前广场植物在一起。以前各批的镜头也能用。

    blender -b models/vegetation/Campus_Vegetation_0_3_1.blend --disable-autoexec --python-exit-code 1 -P scripts/preview_campus_vegetation_0_3_1.py -- 输出目录 [draft] [镜头名...]
"""
import ast
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
_t = ast.parse((Path(__file__).resolve().parent/'preview_campus_vegetation_0_3_0.py').read_text(encoding='utf-8'))
_t.body = _t.body[:-1]
exec(compile(_t, 'preview_campus_vegetation_0_3_0.py', 'exec'))
import preview_campus_0_8_5 as V
import photo_cameras_sculpture_0_1_0 as S
NEW = {'Sculpt'+k: V.P.SHOTS[k] for k in ('Lawn', 'Foot', 'FromSteps')}
SHOTS.update(NEW)
PHOTO.update({k: dict(S.KEYS[k], aspect=1) for k in ('SNear', 'SDiag')})
if __name__ == '__main__':
    if not [a for a in sys.argv[sys.argv.index('--')+2:] if a in PHOTO or a in SHOTS]:
        sys.argv += [*NEW, 'SNear', 'SDiag']
    main()
