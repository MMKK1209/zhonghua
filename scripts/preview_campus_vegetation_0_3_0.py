"""植被 0.3.0 屋面的预览，前两批的镜头也能用。

    blender -b models/vegetation/Campus_Vegetation_0_3_0.blend --disable-autoexec --python-exit-code 1 -P scripts/preview_campus_vegetation_0_3_0.py -- 输出目录 [draft] [镜头名...]
"""
import ast
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
_t = ast.parse((Path(__file__).resolve().parent/'preview_campus_vegetation_0_2_0.py').read_text(encoding='utf-8'))
_t.body = _t.body[:-1]
exec(compile(_t, 'preview_campus_vegetation_0_2_0.py', 'exec'))
import photo_cameras_teaching_0_1_0 as Tc
PHOTO['TAir'] = dict(Tc.CAMERAS['TAir'], aspect=1)
SHOTS.update({'Roof1': ((-88, 8.2, 22.9), (-40, 14, 21.4), 24), 'Roof2': ((-17, 24, 22.9), (-17, 80, 21.2), 24), 'Roof3': ((-70.5, -42.5, 18.9), (-50, -30, 17.4), 24), 'RoofClose': ((-46, 91, 22.6), (-49, 94.5, 21.2), 28), 'RoofTop': ((-52, 45, 130), (-52, 45.1, 0), 24)})
if __name__ == '__main__':
    if not [a for a in sys.argv[sys.argv.index('--')+2:] if a in PHOTO or a in SHOTS]:
        sys.argv += ['TAir', 'Roof1', 'Roof2', 'Roof3', 'RoofClose', 'RoofTop']
    main()
