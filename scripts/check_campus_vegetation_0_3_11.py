"""检查植被 0.3.11，只读：链接换成全校 0.8.14，植物和 0.3.10 逐项一致，教学楼的书本和书包跟着链进来。

    blender -b models/vegetation/Campus_Vegetation_0_3_11.blend --disable-autoexec --python-exit-code 1 -P scripts/check_campus_vegetation_0_3_11.py -- 报告.txt

底图在 0.8.13 与 0.8.14 之间只有教学楼高三(4)班多了对象（audit_campus_0_8_14.py 的 keep，audit_teaching_0_3_2.py 的 diff），所以以前各批的落地、避让检查仍然有效，不重跑。
"""
from pathlib import Path
import sys

import bpy
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'scripts'))
import campus_vegetation_0_3_11 as N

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
base = next(c for c in bpy.data.collections if c.library is None and c.name.startswith('底图_全校_0_8_14'))
got = [o for o in base.all_objects if o.name.startswith('JX_2F_高三4班_') and '书' in o.name[11:]]
import json
want = json.loads((ROOT/'previews/Campus_0_8_14/audit_keep.json').read_text(encoding='utf-8'))['教学楼']
jx = [o for o in base.all_objects if o.name.startswith('JX_') and o.type == 'MESH']
need(len(jx) == want and len(got) == json.loads((ROOT/'previews/Teaching_0_3_2/changes.json').read_text(encoding='utf-8'))['新增'], f'底图里有教学楼 {len(jx)} 个对象，其中书本和书包 {len(got)} 个')
bpy.context.view_layer.update()
inv = next(o for o in base.all_objects if o.name == '场地_西区_广场草坪').matrix_world.inverted()
lost = [o.name for o in got if (inv@o.matrix_world).translation.length < 1]
need(not lost, f'书本和书包都在原位，没有堆到原点 {lost[:3]}')
mine = {o.name: sig(o) for o in bpy.data.objects if o.library is None}
bpy.ops.wm.open_mainfile(filepath=str(ROOT/'models/vegetation/Campus_Vegetation_0_3_10.blend'))      # N.SRC 会读到本脚本的参数，不能用
old = {o.name: sig(o) for o in bpy.data.objects if o.library is None}
ch = [k for k in old.keys() | mine.keys() if tuple(old.get(k, ()))[:4] != tuple(mine.get(k, ()))[:4]]
need(not ch, f'本文件的 {len(old)} 个对象与 0.3.10 逐项相同 {ch[:4]}')
OUT.parent.mkdir(parents=True, exist_ok=True)
OUT.write_text('\n'.join(rep)+'\n', encoding='utf-8')
assert not bad, bad
print('OK')
