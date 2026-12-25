"""全校 0.3.0 验收。各任务互不依赖，可两个进程并行。教学楼自身的检查另用 audit_teaching_0_1_0.py，对全校文件再跑一遍。

blender -b models/blender/Zhonghua_Yuhua_0_3_0.blend --factory-startup --disable-autoexec --python-exit-code 1 -P scripts/audit_campus_0_3_0.py -- 任务
  ground stream admin walk diff   沿用 audit_campus_0_2_0.py，断言不变；STREAM 与 V6.9.4 比，行政楼与 0.2.1 比，地面与 0.2.4 比，只允许教学楼范围内变化
  keep     与 0.2.4 逐项比：STREAM、行政楼和地面只有计划内的对象变化
  teaching 教学楼与单体逐项相同
"""
import json
import sys
from pathlib import Path

import bpy

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'scripts'))
job = sys.argv[-1]
f = ROOT/'scripts/audit_campus_0_2_0.py'
t = f.read_text(encoding='utf-8')
subs = [('Campus_0_2_0', 'Campus_0_3_0', 2), ('Admin_0_1_0.blend', 'Admin_0_2_1.blend', 1), ("'Zhonghua_Yuhua_0_1_1.blend'", "'Zhonghua_Yuhua_0_2_4.blend'", 1),
        ("('STREAM_V6_9_2.blend', 'STREAM_V6_9_3.blend'), ('单体 V6.9.2', '单体 V6.9.3')", "('STREAM_V6_9_2.blend', 'STREAM_V6_9_4.blend'), ('单体 V6.9.2', '单体 V6.9.4')", 1),
        ("not o.name.startswith(('ST_', 'XZ_')) and not any", "not o.name.startswith(('ST_', 'XZ_', 'JX_')) and not any", 1), ("not o.name.startswith(('ST_', 'XZ_')) and not prop(o)", "not o.name.startswith(('ST_', 'XZ_', 'JX_')) and not prop(o)", 1),
        ('zone = lambda x, y: -42 <= x <= 78.1 and -61.1 <= y <= 5.4 or -75.2 <= x <= -29.5 and -45 <= y <= -16   # 后者为原行政楼预留位置',
         'zone = lambda x, y: -93.0 <= x <= -12.6 and 5.4 <= y <= 101.1 or (-83.1 <= x <= -73.4 or -35.8 <= x <= -12.6) and 101 <= y <= 103.9   # 预留位置和北侧散水', 1),
        ('and worst < .05', 'and not out', 1), ('（坡地重新剖分，允许 0.05 m）', '（应为 0）', 1)]
for a, b, n in subs:
    assert t.count(a) == n, (a, t.count(a))
    t = t.replace(a, b)
if job not in ('keep', 'teaching'):
    exec(compile(t, str(f), 'exec'))
    raise SystemExit(0)

exec(compile(t.split("if job in ('ground', 'stream'):")[0], str(f), 'exec'))
import campus_0_3_0 as C

sig = lambda pick: {o.name: mesh_sig(o) for o in bpy.data.objects if o.type == 'MESH' and pick(o.name)}
ST, XZ, JX = [(lambda n, p=p: n.startswith(p)) for p in ('ST_', 'XZ_', 'JX_')]
site = lambda n: not n.startswith(('ST_', 'XZ_', 'JX_'))
if job == 'teaching':
    here = sig(JX)
    bpy.ops.wm.open_mainfile(filepath=str(MODEL/'Teaching_0_1_0.blend'))
    there = sig(lambda n: True)
    d = sorted(k for k in here.keys() | there.keys() if here.get(k) != there.get(k))
    need(there and not d, f'教学楼 {len(there)} 个对象与单体逐项相同 {d[:4]}')
    save('teaching', 对象=len(there), 差异=d)
else:
    lost = [i.name for i in bpy.data.images if i.source == 'FILE' and not i.packed_file]
    linked = [d.name for g in (bpy.data.objects, bpy.data.meshes, bpy.data.materials, bpy.data.images) for d in g if d.library]
    need(not lost and not linked, f'贴图都已内嵌，没有外部链接 {lost[:4]} {linked[:4]}')
    new = [sig(k) for k in (ST, XZ, site)]
    edited = {o.name for o in bpy.data.objects if C.REVIEW in o.keys()}
    bpy.ops.wm.open_mainfile(filepath=str(MODEL/'Zhonghua_Yuhua_0_2_4.blend'))
    old = [sig(k) for k in (ST, XZ, site)]
    need(new[1] == old[1], f'行政楼 {len(old[1])} 个对象与 0.2.4 逐项相同')
    note = json.loads((ROOT/'previews/V6_9_4/changes_STREAM.json').read_text(encoding='utf8'))
    ch = sorted(k for k in old[0] if new[0].get(k) != old[0][k])
    need(ch == sorted(n for n, _ in note['punched']) and sorted(new[0].keys()-old[0].keys()) == sorted(note['added']), f'STREAM 只有计划内的 {len(ch)} 个对象变化、{len(note["added"])} 个新增')
    ch = sorted(k for k in old[2] if k in new[2] and new[2][k] != old[2][k])
    gone, added = sorted(old[2].keys()-new[2].keys()), sorted(new[2].keys()-old[2].keys())
    need(added == [C.NEW] and set(ch) | {C.NEW} == edited and C.PAD in gone and all('挡墙' in n or n == C.PAD for n in gone), f'场地 {len(old[2])} 个对象中变化 {ch}，移除 {gone}，新增 {added}')
    save('keep', 场地变化=ch, 场地移除=gone, 场地新增=added)
