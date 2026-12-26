"""全校 0.4.1 验收。各任务互不依赖，可两个进程并行。教学楼自身的检查另用 audit_teaching_0_2_4.py，对全校文件再跑一遍。

blender -b models/blender/Zhonghua_Yuhua_0_4_1.blend --factory-startup --disable-autoexec --python-exit-code 1 -P scripts/audit_campus_0_4_1.py -- 任务
  ground stream admin walk diff seam teaching   沿用 audit_campus_0_4_0.py，断言不变。diff 与 0.4.0 比，只允许操场范围内变化
  keep     与 0.4.0 逐项比：STREAM、行政楼、教学楼不变，场地和操场只有计划内的对象变化
  mesh     操场构件：封闭、朝外、属性齐全、没有重复材质；落在地面上；相互之间、与原有建筑之间不穿插
  field    操场地面：范围边里外接缝，关键点的材质，篮球架，台阶级数和踏步高，小路走查，跑道、台阶口和器械区步道通行
"""
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'scripts'))
job = sys.argv[-1]
f4 = ROOT/'scripts/audit_campus_0_4_0.py'
t4 = f4.read_text(encoding='utf-8')


def swap(t, pairs):
    for a, b, n in pairs:
        assert t.count(a) == n, (a, t.count(a))
        t = t.replace(a, b)
    return t


t4 = swap(t4, (("('Campus_0_2_0', 'Campus_0_4_0', 2)", "('Campus_0_2_0', 'Campus_0_4_1', 2)", 1), ("\"'Zhonghua_Yuhua_0_3_5.blend'\"", "\"'Zhonghua_Yuhua_0_4_0.blend'\"", 1),
               ('import field_plan_0_4_0 as F', 'import field_plan_0_4_1 as F', 1), (".replace('Campus_0_2_0', 'Campus_0_4_0')", ".replace('Campus_0_2_0', 'Campus_0_4_1')", 1),
               ('import campus_0_4_0 as C', 'import campus_0_4_1 as C', 1), ("NET = ('CC_围网_绿',", "NET = ('CC_围网_绿',", 1)))
head, rest = t4.split("if job == 'keep':\n")
mesh, field = rest.split("elif job == 'mesh':\n")[1].split('\nelse:\n')
G4 = {k: v for k, v in globals().items() if k.startswith('__')}
G4['__file__'] = str(f4)

KEEP = '''
lost = [i.name for i in bpy.data.images if i.source == 'FILE' and not i.packed_file]
linked = [d.name for q in (bpy.data.objects, bpy.data.meshes, bpy.data.materials, bpy.data.images) for d in q if d.library]
need(not lost and not linked, f'贴图都已内嵌，没有外部链接 {lost[:4]} {linked[:4]}')
pick = [(lambda n, p=p: n.startswith(p)) for p in ('ST_', 'XZ_', 'JX_', 'CC_')]+[lambda n: not n.startswith(('ST_', 'XZ_', 'JX_', 'CC_'))]
grab = lambda: [{o.name: mesh_sig(o) for o in bpy.data.objects if o.type == 'MESH' and k(o.name)} for k in pick]
other = lambda: {o.name: (o.type, [round(c, 4) for r in o.matrix_world for c in r]) for o in bpy.data.objects if o.type != 'MESH'}
place = lambda: {o.name: [round(c, 4) for r in I@o.matrix_world for c in r] for o in bpy.data.objects if o.name.startswith('CC_')}
def shape(names):
    out = {}
    for n in names:
        o = bpy.data.objects[n]
        P = [I@o.matrix_world@v.co for v in o.data.vertices]
        out[n] = (sum(q.area for q in o.data.polygons), *[f(p[i] for p in P) for i in range(3) for f in (min, max)])
    return out
DOTS = {'场地_校外_西区红线外人行道边'}
new, rest, here, at1 = grab(), other(), shape(DOTS), place()
edited = {o.name for o in bpy.data.objects if C.REVIEW in o.keys()}
bpy.ops.wm.open_mainfile(filepath=str(C.BASE))
old, rest0, there, at0 = grab(), other(), shape(DOTS), place()
for i, n in enumerate(('STREAM', '行政楼', '教学楼')):
    need(old[i] and new[i] == old[i], f'{n} {len(old[i])} 个网格与 0.4.0 逐项相同')
need(rest == rest0, f'{len(rest0)} 个非网格对象不变')
ch = sorted(k for k in old[4] if k in new[4] and new[4][k] != old[4][k])
plan = {'场地_操场_'+k for k in ('小花园', '器械区', '西侧步道', '跑道与红色塑胶', '坡地', '挡墙')}
need(set(ch) == plan | {'场地_西区_坡地'} | DOTS, f'场地 {len(old[4])} 个对象里重做 {len(plan)} 个操场地面，「场地_西区_坡地」东南角让出 32.8 m²，{len(DOTS)} 个只在边上加点 {ch}')
need(new[4].keys() == old[4].keys(), '场地没有增减对象')
worst = max(abs(a-b) for n in DOTS for a, b in zip(here[n], there[n]))
need(worst < .003, f'只加点的对象面积和外形不变，最大差 {worst:.5f}')
cc = sorted(k for k in old[3] if new[3].get(k) != old[3][k] or at1.get(k) != at0[k])
want = {f'CC_篮球架_{a}_{b}' for a in C.F.HOOPS_Y for b in '东西'} | {f'CC_球场灯_{i+1:02d}' for i in range(10)} | {'CC_器械', 'CC_高杆灯_西', 'CC_园林高杆灯'}
need(set(cc) == want, f'操场原有 {len(old[3])} 个构件里改 {len(cc)} 个：篮球架 12、球场灯 10、器械 1、坡上两座灯的脚高 {sorted(set(cc) ^ want)}')
added = sorted(new[3].keys()-old[3].keys())
need(not old[3].keys()-new[3].keys() and len(added) == 13, f'新增构件 {len(added)} 个，没有删除 {added}')
need(edited == set(ch) | set(cc) | set(added), f'改动和新增的 {len(edited)} 个对象都有复核属性 {sorted(edited ^ (set(ch) | set(cc) | set(added)))[:5]}')
save('keep', 场地变化=ch, 构件变化=cc, 构件新增=added)
'''

if job == 'mesh':
    mesh = swap(mesh, (("o.name.startswith(('CC_高杆灯', 'CC_园林高杆灯'))", "o.name.startswith(('CC_高杆灯', 'CC_园林高杆灯', 'CC_花园_台阶边石')) or '坐凳墙' in o.name", 1),
                       ("save('mesh',", "need(hoops() == [], '东侧六副篮球架离食堂一侧的边界都有余量')\n    save('mesh',", 1)))
    mesh = '''    def hoops():
        out = []
        for n in F.HOOPS_Y:
            o = bpy.data.objects[f'CC_篮球架_{n}_东']
            x = max((I@o.matrix_world@v.co).x for v in o.data.vertices)
            if x > 12.95:
                out.append((n, round(x, 2)))
        return out
'''+mesh
    code = head+'if True:\n'+mesh
elif job == 'keep':
    code = head+KEEP
elif job == 'field':
    a, b = field.index("('花园', (-112, -226)"), field.index("('步道', (-117.9, -160)")
    e = field.index("]\n", b)
    field = field[:a]+'''('花园淡紫', (-119, -224), 'CC_花园_淡紫'), ('花园蓝', (-108, -219), 'CC_花园_蓝'), ('花园白', (-109.5, -228.5), 'CC_花园_白'), ('种植池', (-116, -214.5), '场地_种植土'), ('树池', F.TREES['北'], '场地_种植土'),
             ('台阶平台', tuple(F.FOOT[0][k]+F.ALONG[k]*4+F.UP[k]*4.2 for k in (0, 1)), 'CC_石材_浅灰'), ('器械区黄', (-97, -49), 'CC_器械区_黄'), ('器械区浅蓝', (-103.5, -61.5), 'CC_器械区_浅蓝'), ('器械区深蓝', (-98.5, -56), 'CC_器械区_深蓝'),
             ('步道', (-118.4, -160), 'CC_步道_淡紫'), ('器械区步道', (-108.3, -76), 'CC_步道_淡紫'), ('起跑区红边内', (-14.5, -211), 'CC_塑胶_红'), ('起跑线', (-20.0, F.START_LINE), 'CC_场线_白'), ('百米起跑线', (-20.0, F.MID_LINE), 'CC_场线_白'), ('端线', (-20.0, F.END_LINE), 'CC_场线_白'),
             *[(f'直道线 {i}', (F.STRAIGHT-F.LANE*i, -207.0), 'CC_场线_白') for i in range(F.LANES+1)]'''+field[e:]
    a, b = field.index('    for s in (.15, .5, .85):'), field.index('    # 通行：0.3 m 半径')
    field = field[:a]+'''    from math import hypot as _h
    rise = []
    for s in (.6, 4.0, 7.4):                                 # 台阶：从跑道边走到花园
        p = [F.FOOT[0][k]+F.ALONG[k]*s for k in (0, 1)]
        z = [at(p[0]+F.UP[0]*t, p[1]+F.UP[1]*t)[0] for t in np.arange(6.5, -1.0, -.02)]
        d = [round(float(z[i+1]-z[i]), 3) for i in range(len(z)-1) if abs(z[i+1]-z[i]) > .005]
        rise.append(d)
    need(all(len(d) == F.STEPS and all(abs(q+F.RISE) < .002 for q in d) for d in rise), f'台阶三处走查都是 {F.STEPS} 级、每级高 {F.RISE} m，{z[0]+25.6:.2f} → {z[-1]+25.6:.2f}')
    for nm, P, lim in (('西侧步道', F.WEST_PATH, .07), ('南侧小路', F.SOUTH_PATH, .07)):
        q = [at(*p)[0] for p in P]
        g_ = max(abs(b-a)/_h(d[0]-c[0], d[1]-c[1]) for a, b, c, d in zip(q, q[1:], P, P[1:]))
        need(g_ < lim, f'{nm} 从 {q[0]+25.6:.2f} 到 {q[-1]+25.6:.2f}，最陡 {g_*100:.1f}%')
        for a, b in zip(P, P[1:]):
            k = max(int(_h(b[0]-a[0], b[1]-a[1])/.05), 1)
            z = [at(a[0]+(b[0]-a[0])*i/k, a[1]+(b[1]-a[1])*i/k)[0] for i in range(k+1)]
            need(max(abs(v-u) for u, v in zip(z, z[1:])) < .02, f'{nm} 一段没有台坎') if max(abs(v-u) for u, v in zip(z, z[1:])) >= .02 else None
'''+field[b:]
    a, b = field.index("    q = clear([(-79, -51.2)"), field.index("    save('field'")
    field = field[:a]+'''    mid = [((a[0]+b[0])/2, (a[1]+b[1])/2) for a, b in zip(F.GYM_PATH_N[1:-2], F.GYM_PATH_N[1:-2])]
    q = clear([(x+.55*.4, y-.55) if x > -95 else (x+.55, y-.45) for x, y in mid])
    need(not q, f'器械区步道能走通 {q[:4]}')
    q = clear(F.WEST_PATH[1:-1])
    need(not q, f'西侧步道能走通 {q[:4]}')
    c = [F.FOOT[0][k]+F.ALONG[k]*4 for k in (0, 1)]
    q = clear([(c[0]+F.UP[0]*6, c[1]+F.UP[1]*6), (c[0]-F.UP[0]*1.5, c[1]-F.UP[1]*1.5), (-111.5, -224), (-119.5, -227.5), (-120.5, -207.5), F.WEST_PATH[-1], F.WEST_PATH[-2]])
    need(not q, f'从跑道下台阶、穿过花园、从北端小路出去能走通 {q[:4]}')
    q = clear([(-119.5, -227.5), (-110.5, -231.8), (-104.5, -235.0), *F.SOUTH_PATH[1:-1]])
    need(not q, f'从花园沿南侧小路出去能走通 {q[:4]}')
'''+field[b:]
    field = swap(field, (('-12.5 < s[0] < 13.1 and s[1] < -190', '-22.5 < s[0] < 13.1 and s[1] < -190', 1), ("and '步道' not in q[1]]", "and '步道' not in q[1] and '石材' not in q[1]]", 1)))
    code = head+'if True:\n'+field
else:
    code = t4
exec(compile(code, 'audit_campus_0_4_1:'+job, 'exec'), G4)
