"""检查植被 0.3.3，只读：链接换成全校 0.8.7，植物和 0.3.2 逐项一致，场馆室内跟着链进来，没有植物伸进场馆。

    blender -b models/vegetation/Campus_Vegetation_0_3_3.blend --disable-autoexec --python-exit-code 1 -P scripts/check_campus_vegetation_0_3_3.py -- 报告.txt

底图在 0.8.6 与 0.8.7 之间，食堂以外逐项相同（audit_campus_0_8_7.py 的 keep），食堂的外立面没有变（audit_canteen_0_4_0.py 的 diff），所以以前各批的落地、避让检查仍然有效，不重跑。
"""
from pathlib import Path
import sys

import bpy
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'scripts'))
import campus_vegetation_0_3_3 as N

OUT = Path(sys.argv[sys.argv.index('--')+1:][0]).resolve()
rep, bad = [], []
say = lambda *a: (rep.append(' '.join(map(str, a))), print('REP', rep[-1], flush=True))


def need(ok, t):
    say('通过' if ok else '失败', t)
    if not ok:
        bad.append(t)


def sig(o):
    d, g = o.data, ()
    if o.type == 'MESH':
        c = np.empty(len(d.vertices)*3, 'f4')
        d.vertices.foreach_get('co', c)
        g = (len(d.vertices), len(d.polygons), hash(c.tobytes()), tuple(m.name for m in d.materials if m))
    return (o.type, tuple(round(x, 5) for r in o.matrix_basis for x in r), o.instance_collection.name if o.instance_collection else '', g, tuple(sorted(c.name for c in o.users_collection if c.library is None)))


libs = list(bpy.data.libraries)
names = [Path(l.filepath.replace('\\', '/')).name for l in libs]
need(all(l.filepath.startswith('//') and Path(bpy.path.abspath(l.filepath)).exists() for l in libs) and N.NEW in names and N.OLD not in names, f'{len(libs)} 个链接都是相对路径，都找得到；底图是 {N.NEW}')
base = next(c for c in bpy.data.collections if c.library is None and c.name.startswith('底图_全校_0_8_7'))
sg = [o for o in base.all_objects if o.name.startswith('SG_')]
new = [o for o in sg if o.name.startswith(('SG_2F_羽毛球馆_', 'SG_2F_门厅_', 'SG_3F_', 'SG_4F_'))]
ds = [o for o in base.all_objects if o.name.startswith('DS_')]
import json
want = json.loads((ROOT/'previews/Campus_0_8_7/audit_keep.json').read_text(encoding='utf-8'))['食堂']
need(len([o for o in sg if o.type == 'MESH']) == want and len(ds) == 28, f'底图里有食堂 {len(sg)} 个对象（场馆和三、四层 {len(new)} 个）、雕塑 {len(ds)} 个对象')
missing = [o.name for o in bpy.data.objects if o.library and o.is_missing] if hasattr(bpy.types.Object, 'is_missing') else []
need(not missing, f'没有断掉的引用 {missing[:3]}')
inv = next(o for o in base.all_objects if o.name == '场地_西区_广场草坪').matrix_world.inverted()
lost = [o.name for o in new if (inv@o.matrix_world).translation.length < 1]
need(not lost, f'场馆对象都在原位，没有堆到原点 {lost[:3]}')
inside = []
for o in bpy.data.objects:                                    # 单株的根部不在馆内
    if o.library is None and o.instance_collection:
        x, y, z = (inv@o.matrix_world).translation
        if (20.6 < x < 74.3 and -165.5 < y < -61.3 and z < 19) or (20.6 < x < 37 and -183 < y < -165.5 and z < 16):
            inside.append((o.name, round(x, 1), round(y, 1), round(z, 1)))
need(not inside, f'单株植物都不在食堂体育馆里面 {inside[:3]}')
mine = {o.name: sig(o) for o in bpy.data.objects if o.library is None}
bpy.ops.wm.open_mainfile(filepath=str(ROOT/'models/vegetation/Campus_Vegetation_0_3_2.blend'))      # N.SRC 会读到本脚本的参数，不能用
old = {o.name: sig(o) for o in bpy.data.objects if o.library is None}
ch = [k for k in old.keys() | mine.keys() if tuple(old.get(k, ()))[:4] != tuple(mine.get(k, ()))[:4]]
need(not ch, f'本文件的 {len(old)} 个对象与 0.3.2 逐项相同 {ch[:4]}')
OUT.parent.mkdir(parents=True, exist_ok=True)
OUT.write_text('\n'.join(rep)+'\n', encoding='utf-8')
assert not bad, bad
print('OK')
