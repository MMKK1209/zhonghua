"""植被 0.2.0 第二批的预览。用法同 preview_campus_vegetation_0_1_0.py；第一批的镜头也能用。

    blender -b models/vegetation/Campus_Vegetation_0_2_0.blend --disable-autoexec --python-exit-code 1 -P scripts/preview_campus_vegetation_0_2_0.py -- 输出目录 [draft] [镜头名...]
"""
import ast
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
_t = ast.parse((Path(__file__).resolve().parent/'preview_campus_vegetation_0_1_0.py').read_text(encoding='utf-8'))
_t.body = _t.body[:-1]                                         # 去掉最后的 main()
exec(compile(_t, 'preview_campus_vegetation_0_1_0.py', 'exec'))
import photo_cameras_fence_0_8_0 as Fc
import photo_cameras_gate_0_7_0 as Gt
OLD = list(PHOTO)+list(SHOTS)
PHOTO.update({k: dict(Fc.KEYS[k]) for k in ('FDy01', 'FDy04', 'FDy05', 'FDy07', 'FDy09')})
PHOTO.update({'WTop': dict(Gt.KEYS['GTop']), 'WBack': dict(Gt.KEYS['GBack'])})
CLIP['WBack'] = .3
NEW = {'Plaza1': ((69, -23, 5.7), (40, -18.5, 5.6), 24), 'Plaza2': ((22, -31, 6.4), (50, -31, 4.6), 22), 'PlazaTop': ((47, -66, 36), (47, -31, 4), 24), 'Road1': ((-26, -8, 1.8), (-60, -7, 2.4), 24), 'Road2': ((-93, -4, 1.9), (-60, 1, 2.2), 24), 'RoadTop': ((-66, -17, 30), (-66, -3.5, 0), 22),
       'Track1': ((-116.6, -147, 1.8), (-118, -170, 1.6), 24), 'Track2': ((-107, -100, 2.2), (-115, -112, 2.4), 24), 'Track3': ((-92, -57.5, 1.9), (-104, -68, 1.2), 24), 'TrackTop': ((-88, -75, 30), (-110, -75, 0), 24), 'Garden6': ((-112, -214, 1.6), (-125, -230, .4), 22),
       'Canteen': ((-24, -83, 2), (-2, -68, 3.4), 24), 'Planter1': ((-4, -110, 1.8), (15, -92, 4.4), 24), 'Planter2': ((-21, -56, 6.9), (-3, -20, 7.5), 24), 'Hall': ((6, -199, 2), (24, -186, 2.6), 24), 'East1': ((88.4, -62, 6.6), (81, -100, 4.2), 24), 'AllTop': ((-20, -210, 170), (-20, -70, 0), 24)}
SHOTS.update(NEW)
if __name__ == '__main__':
    if not [a for a in sys.argv[sys.argv.index('--')+2:] if a in PHOTO or a in SHOTS]:
        sys.argv += [k for k in [*PHOTO, *SHOTS] if k not in OLD]
    main()
