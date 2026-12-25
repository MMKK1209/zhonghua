"""全校 0.3.4 验收。各任务互不依赖，可两个进程并行。教学楼自身的检查另用 audit_teaching_0_2_3.py，对全校文件再跑一遍。

blender -b models/blender/Zhonghua_Yuhua_0_3_4.blend --factory-startup --disable-autoexec --python-exit-code 1 -P scripts/audit_campus_0_3_4.py -- 任务
  ground stream admin walk diff   沿用 audit_campus_0_3_0.py，断言不变；地面与 0.3.3 比，不允许任何变化
  keep     与 0.3.3 逐项比：STREAM、行政楼和场地都不变
  teaching 教学楼与单体 0.2.3 逐项相同
"""
import sys
from pathlib import Path

import bpy

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'scripts'))
job = sys.argv[-1]
from teaching_plan_0_2_3 import PATTERN
INDOOR = lambda n: bool(PATTERN.match(n)) and not n.endswith(('推拉窗', '墙裙与墙面'))       # 教室里的陈设与平台、道路无关，面数太多，走查时不载入
g = ROOT/'scripts/audit_campus_0_3_0.py'
s = g.read_text(encoding='utf-8')
a, b = s.index("         'zone = lambda x, y: -93.0"), s.index("        ('and worst < .05'")
s = s[:a]+"         'zone = lambda x, y: False   # 本版没有改地面', 1),\n"+s[b:]
for a, b, n in (("subs = [", "subs = [(\"if o.type != 'MESH' or not keep(o):\", \"if o.type != 'MESH' or INDOOR(o.name) or not keep(o):\", 1), ", 1), ("('Campus_0_2_0', 'Campus_0_3_0', 2)", "('Campus_0_2_0', 'Campus_0_3_4', 2)", 1), ("\"'Zhonghua_Yuhua_0_2_4.blend'\"", "\"'Zhonghua_Yuhua_0_3_3.blend'\"", 1)):
    assert s.count(a) == n, (a, s.count(a))
    s = s.replace(a, b)
if job not in ('keep', 'teaching'):
    exec(compile(s, str(g), 'exec'))
    raise SystemExit(0)

exec(compile(s.split("import campus_0_3_0 as C")[0], str(g), 'exec'))
import campus_0_3_4 as C

grab = lambda pick: {o.name: mesh_sig(o) for o in bpy.data.objects if o.type == 'MESH' and pick(o.name)}
ST, XZ, JX = [(lambda n, p=p: n.startswith(p)) for p in ('ST_', 'XZ_', 'JX_')]
site = lambda n: not n.startswith(('ST_', 'XZ_', 'JX_'))
if job == 'teaching':
    here = grab(JX)
    bpy.ops.wm.open_mainfile(filepath=str(C.TEACH))
    there = grab(lambda n: True)
    d = sorted(k for k in here.keys() | there.keys() if here.get(k) != there.get(k))
    need(there and not d, f'教学楼 {len(there)} 个对象与单体逐项相同 {d[:4]}')
    save('teaching', 对象=len(there), 差异=d)
else:
    lost = [i.name for i in bpy.data.images if i.source == 'FILE' and not i.packed_file]
    linked = [d.name for q in (bpy.data.objects, bpy.data.meshes, bpy.data.materials, bpy.data.images) for d in q if d.library]
    need(not lost and not linked, f'贴图都已内嵌，没有外部链接 {lost[:4]} {linked[:4]}')
    new = [grab(k) for k in (ST, XZ, site)]
    bpy.ops.wm.open_mainfile(filepath=str(C.BASE))
    old = [grab(k) for k in (ST, XZ, site)]
    for i, n in enumerate(('STREAM', '行政楼', '场地')):
        need(old[i] and new[i] == old[i], f'{n} {len(old[i])} 个对象与 0.3.3 逐项相同')
    save('keep', STREAM=len(old[0]), 行政楼=len(old[1]), 场地=len(old[2]))
