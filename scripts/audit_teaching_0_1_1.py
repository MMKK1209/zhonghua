"""教学楼 0.1.1 的检查。单体和全校文件都能用。沿用 audit_teaching_0_1_0.py，断言不变，只把大台阶换成转角平台和地下楼梯口；另加 diff。

blender -b 模型.blend --factory-startup --disable-autoexec --python-exit-code 1 -P scripts/audit_teaching_0_1_1.py -- 任务 [输出目录]
  mesh walk rail doors faces   见 audit_teaching_0_1_0.py
  diff   只对单体：与 0.1.0 逐个对象比，只有计划内的变化，且都写了复核属性
"""
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'scripts'))
import teaching_0_1_1 as N                                    # 先导入，平面数据在这里换成 0.1.1 的

job = sys.argv[sys.argv.index('--')+1]
if job == 'diff':
    import bpy
    # 顺序无关的几何签名，与构建脚本用的比较方法不同
    def sig(o):
        w = o.matrix_world
        p = [tuple(round(c, 3)+0. for c in w@v.co) for v in o.data.vertices]
        return sorted((o.data.materials[f.material_index].name, tuple(sorted(p[i] for i in f.vertices))) for f in o.data.polygons)
    grab = lambda: {o.name: hash(str((sig(o), [c.name for c in o.users_collection]))) for o in bpy.data.objects if o.type == 'MESH'}
    new, marked = grab(), {o.name for o in bpy.data.objects if N.REVIEW in o.keys()}
    mats = {m.name for m in bpy.data.materials if m.users}
    bpy.ops.wm.open_mainfile(filepath=str(N.BASE))
    old = grab()
    ch, add, gone = sorted(k for k in old if k in new and old[k] != new[k]), sorted(new.keys()-old.keys()), sorted(old.keys()-new.keys())
    fails = []
    for ok, t in ((set(ch) <= N.PLANNED, f'变化的 {len(ch)} 个对象都在计划内'), (add == sorted(N.NEW), f'新增 {add}'), (gone == ['JX_南院大台阶', 'JX_南院大台阶_栏板'], f'移除 {gone}'),
                  (marked == set(ch+add), f'变化和新增的对象都写了复核属性 {sorted(marked ^ set(ch+add))[:4]}'), (mats <= {m.name for m in bpy.data.materials}, '没有新材质')):
        print(('通过 ' if ok else '失败 ')+t, flush=True)
        fails += [] if ok else [t]
    print('未变', len(old)-len(ch)-len(gone), '个对象')
    N.PREV.mkdir(parents=True, exist_ok=True)
    (N.PREV/'audit_diff.json').write_text(json.dumps(dict(变化=ch, 新增=add, 移除=gone, 未变=len(old)-len(ch)-len(gone), 失败=fails), ensure_ascii=False, indent=1)+'\n', encoding='utf-8')
    print('结果', '全部通过' if not fails else f'{len(fails)} 项失败', flush=True)
    raise SystemExit(1 if fails else 0)

f = ROOT/'scripts/audit_teaching_0_1_0.py'
t = f.read_text(encoding='utf-8')


def sub(a, b):
    global t
    assert t.count(a) == 1, (a, t.count(a))
    t = t.replace(a, b)


def cut(a, b, new):
    global t
    i, j = t.index(a), t.index(b)
    t = t[:i]+new+t[j:]


sub("ROOT/'previews/Teaching_0_1_0'", "ROOT/'previews/Teaching_0_1_1'")
cut("    for y in (21.2, 24.4, 27.6):\n", "    path('南楼二层南外廊 → 31.05 平台'", '''    for y in (21.2, 24.4, 27.6):
        path(f'南院地下楼梯 y={y}', [(-20.6, y), (-32.0, y)], 27, (F[0], N.PIT_LOW))
        path(f'长廊二层 → 转角平台 y={y}', [(-20.0, y), (-32.0, y)], 0, (F[1], F[1]))
    for x in (-31.5, -27., -22.5):
        path(f'转角平台 → 南楼二层北外廊 x={x}', [(x, 28.2), (x, 18.8)], 0, (F[1], F[1]))
''')
sub("path('南楼北侧平台', [(-64, 18.8), (-64, 22.5)], 0, (F[1], F[1]))", '''[path(f'南楼北侧平台 x={x}', [(x, 18.8), (x, 22.5)], 0, (F[1], F[1])) for x in (-71.6, -64, -56.8)]''')
sub("path('北楼南侧平台', [(-55, 88.5), (-55, 83.2)], 0, (F[1], F[1]))", '''[path(f'北楼南侧平台 x={x}', [(x, 88.5), (x, 83.0)], 0, (F[1], F[1])) for x in (-61.9, -55, -48.1)]''')
cut("    y0, y1 = T.STAIR_Y\n    line('大台阶顶平台西缘'", "    for (a, b, ks), g in ((T.BALCONY['北组'], 'N')", '''    q = N.A
    line('转角平台西缘', [(q['x0'], S1), (q['x0'], q['y1'])], F[1], (1, 0))
    line('转角平台北缘', [(q['x0'], q['y1']), (CX, q['y1'])], F[1], (0, -1))
    # 地下楼梯口：矮墙挡到 0.8 m，上面是竖杆，按 0.60 m 以下和扶手高度查，竖杆净空另查
    q, HS = N.PIT, (.16, .35, .60, .78, 1.128)
    for nm, a, b, i in (('西', (q['x0'], q['y0']), (q['x0'], q['y1']), (-1, 0)), ('北', (q['x0'], q['y1']), (q['x1'], q['y1']), (0, 1)), ('南', (q['x0'], q['y0']), (q['x1'], q['y0']), (0, -1))):
        line(f'地下楼梯口{nm}侧', [a, b], T.GROUND, i, always=True)
    for nm, (x, y), d in (('西', (q['x0']-.4, 0), 1), ('北', (0, q['y1']+.4), 0)):
        run = best = 0
        for s in np.arange(q['y0']+.2, q['y1']-.2, .005) if d else np.arange(q['x0']+.4, q['x1']-.2, .005):
            p = tree.ray_cast(Vector((x, s, 2.0)) if d else Vector((s, y, 2.0)), Vector((1, 0, 0)) if d else Vector((0, -1, 0)), .8)
            run = 0 if p[0] is not None else run+1
            best = max(best, run)
        need(best*.005 <= .111, f'地下楼梯口{nm}侧竖杆净空最大 {best*.005:.3f} m')
    HS = (.16, .35, .60, .85, 1.05)
''')
exec(compile(t, str(f), 'exec'))
