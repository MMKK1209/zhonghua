"""全校 0.5.0 验收。各任务互不依赖，可两个进程并行。教学楼另用 audit_teaching_0_2_4.py，食堂另用 audit_canteen_0_1_0.py，对全校文件再跑一遍。

blender -b models/blender/Zhonghua_Yuhua_0_5_0.blend --factory-startup --disable-autoexec --python-exit-code 1 -P scripts/audit_campus_0_5_0.py -- 任务
  ground stream admin walk diff seam teaching mesh field   沿用 audit_campus_0_4_2.py，只改随这一版变化的几处，见 SUBS。diff 与 0.4.2 比，只允许食堂和主席台范围内变化
  keep     与 0.4.2 逐项比：STREAM、行政楼、教学楼、操场原有构件不变，场地只有计划内的对象变化
  canteen  食堂体育馆与单体 0.1.0 逐项相同
"""
from pathlib import Path
import sys
import types

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'scripts'))
job = sys.argv[-1]
f42 = ROOT/'scripts/audit_campus_0_4_2.py'
P4, P5 = "('ST_', 'XZ_', 'JX_', 'CC_')", "('ST_', 'XZ_', 'JX_', 'CC_', 'SG_')"
# 食堂楼体、走道、主席台和东侧台阶的范围
ZONE = "(17.1 <= x <= 77.6 and -192.1 <= y <= -58.6) or (-15.1 <= x <= 20.6 and -149.1 <= y <= -130.9) or (11.2 <= x <= 20.7 and -192.1 <= y <= -53.2)"
SUBS = [('for s in C.STAIRS:', "for s in [q for q in C.STAIRS if not any(k in q['name'] for k in ('食堂西北台阶', '主席台', '食堂后勤台阶'))]:"),     # 这三处改成构件，走查在 audit_canteen_0_1_0.py
        ("f'{len(C.STAIRS)} 段台阶已走查", "f'场地里 {len(C.STAIRS)-8} 段台阶已走查"),
        ("stair('食堂西北台阶上段', 'y', (12.6, 13.4, 14.3), -63.9, -60.3, 9, 2.667, 4.0)", "stair('食堂西北台阶上段', 'y', (12.7, 13.2, 14.2), -64.6, -60.6, 10, 2.519, 4.0)"),       # 按平面重做，十级
        ("[(11.4, 12.3, -54.9, -53.9)], N.PZ)", "[(11.4, 12.3, -54.9, -53.9), (15.4, 20.6, -61.0, -59.7)], N.PZ)"),      # 走道的花槽和四级台阶占去一角
        ("(N.MEET, N.CE, N.BACK_Y+.02, N.CN-1)], [], N.TOP)", "(N.MEET, N.CE, N.BACK_Y+.02, N.CN-1)], [(73.1, 74.5, -61.0, -60.1)], N.TOP)")]      # 食堂东北角的柱子立在走道上


def extra(src):
    """各层旧脚本执行前都经过这里。"""
    src = src.replace(P4, P5)
    for a, b in SUBS:
        src = src.replace(a, b)
    return src


m = types.ModuleType('audit_extra')
m.extra = extra
sys.modules['audit_extra'] = m


def swap(t, pairs):
    for a, b, n in pairs:
        assert t.count(a) == n, (a, t.count(a))
        t = t.replace(a, b)
    return t


if job in ('keep', 'canteen'):
    t2 = (ROOT/'scripts/audit_campus_0_2_0.py').read_text(encoding='utf-8').split("if job in ('ground', 'stream'):")[0]
    exec(compile(t2.replace('Campus_0_2_0', 'Campus_0_5_0'), 'audit_campus_0_2_0.py', 'exec'))
    import campus_0_5_0 as C
    KINDS = 'ST_', 'XZ_', 'JX_', 'CC_', 'SG_'
    pick = [(lambda n, p=p: n.startswith(p)) for p in KINDS]+[lambda n: not n.startswith(KINDS)]
    grab = lambda: [{o.name: mesh_sig(o) for o in bpy.data.objects if o.type == 'MESH' and k(o.name)} for k in pick]
    other = lambda: {o.name: (o.type, [round(c, 4) for r in o.matrix_world for c in r]) for o in bpy.data.objects if o.type != 'MESH'}
    new = grab()
    if job == 'canteen':
        bpy.ops.wm.open_mainfile(filepath=str(C.CANTEEN))
        there = grab()[4]
        d = sorted(k for k in new[4].keys() | there.keys() if new[4].get(k) != there.get(k))
        need(there and not d, f'食堂体育馆 {len(there)} 个对象与单体逐项相同 {d[:4]}')
        save('canteen', 对象=len(there), 差异=d)
        raise SystemExit(0)
    lost = [i.name for i in bpy.data.images if i.source == 'FILE' and not i.packed_file]
    linked = [d.name for q in (bpy.data.objects, bpy.data.meshes, bpy.data.materials, bpy.data.images) for d in q if d.library]
    need(not lost and not linked, f'贴图都已内嵌，没有外部链接 {lost[:4]} {linked[:4]}')
    rest = other()
    edited = {o.name for o in bpy.data.objects if C.REVIEW in o.keys()}
    bpy.ops.wm.open_mainfile(filepath=str(C.BASE))
    old, rest0 = grab(), other()
    for i, n in enumerate(('STREAM', '行政楼', '教学楼')):
        need(old[i] and new[i] == old[i], f'{n} {len(old[i])} 个网格与 0.4.2 逐项相同')
    need(rest == rest0, f'{len(rest0)} 个非网格对象不变')
    cc = sorted(k for k in old[3] if new[3].get(k) != old[3][k])
    stage = sorted(new[3].keys()-old[3].keys())
    need(not cc and stage and all(n.startswith('CC_主席台_') for n in stage), f'操场原有 {len(old[3])} 个构件不变，新增主席台 {len(stage)} 个 {cc[:3]}')
    ch = sorted(k for k in old[5] if k in new[5] and new[5][k] != old[5][k])
    gone, added = sorted(old[5].keys()-new[5].keys()), sorted(new[5].keys()-old[5].keys())
    stairs = {n for n in old[5] if n.startswith(tuple(C.STEPS.values()))}
    need(set(gone) == stairs | set(C.PADS), f'场地移除 {len(gone)} 个：两处台阶 {len(stairs)} 段和两个预留块 {sorted(set(gone) ^ (stairs | set(C.PADS)))}')
    want = {*C.STEPS, *C.PADS.values(), '场地_食堂前走道_南侧接食堂', '场地_食堂前走道_南侧接食堂栏杆', '场地_食堂东侧_下沉院栏杆', '场地_训练馆西南_土坡补块'}
    need(set(added) == want, f'场地新增 {len(added)} 个 {sorted(set(added) ^ want)}')
    plan = {'场地_挡墙_西区_坡地', '场地_挡墙_西区_食堂东坡道', '场地_挡墙_西区_食堂东路', '场地_挡墙_西区_食堂主入口前', '场地_西区_25_60地面', '场地_西区_训练馆东台阶_顶', '场地_西区_食堂东坡道',
            '场地_西区_食堂后勤台阶', '场地_西区_食堂后勤台阶_顶', '场地_食堂前走道_柱', '场地_食堂前_西侧平台栏杆'}
    need(set(ch) == plan, f'场地 {len(old[5])} 个对象里改 {len(ch)} 个 {sorted(set(ch) ^ plan)}')
    need(edited == set(ch) | set(added) | set(stage), f'改动和新增的 {len(edited)} 个对象都有复核属性 {sorted(edited ^ (set(ch) | set(added) | set(stage)))[:6]}')
    save('keep', 场地变化=ch, 场地移除=gone, 场地新增=added, 主席台=stage, 食堂=len(new[4]))
    raise SystemExit(0)

t = f42.read_text(encoding='utf-8')
t = swap(t, (("'Campus_0_4_2', 2)", "'Campus_0_5_0', 2)", 1), ("'Zhonghua_Yuhua_0_4_1.blend'", "'Zhonghua_Yuhua_0_4_2.blend'", 1), ("'Campus_0_2_0', 'Campus_0_4_2')", "'Campus_0_2_0', 'Campus_0_5_0')", 1),
             ("exec(compile(t, 'audit_campus_0_4_2:'+job", "t = LAST(t)\nexec(compile(t, 'audit_campus_0_4_2:'+job", 1)))


def last(t):
    """0.4.1 的脚本文本：在它读入 0.4.0 以后，把 extra 接到 fit 前面，并换掉差异检查的范围。"""
    k = "head, rest = t4.split("
    assert t.count(k) == 1
    t = t.replace(k, '''from audit_extra import extra as _extra
t4 = swap(t4, (("    keep = \\"for p in ('ST_', 'XZ_', 'JX_')\\"\\n", "    from audit_extra import extra\\n    keep = \\"for p in ('ST_', 'XZ_', 'JX_')\\"\\n    src = extra(src)\\n", 1),
               ("g = lambda x, y: gt.ray_cast(Vector((x, y, 40)), down)[0]", "g = lambda x, y: next(q for q in (gt.ray_cast(Vector((x+d, y+d*.7, 40)), down)[0] for d in (0, .002, -.002, .01, -.01)) if q is not None)   # 射线正好落在边上会漏", 1),
               ("G.inside((x, y), FIELD)   # 操场范围", ZONE_TEXT, 1)))
'''.replace('ZONE_TEXT', repr(ZONE+'   # 食堂和主席台'))+k)
    return t


exec(compile(t, 'audit_campus_0_5_0:'+job, 'exec'), {**globals(), 'LAST': last, '__file__': str(f42)})
