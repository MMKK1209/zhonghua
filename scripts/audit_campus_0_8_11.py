"""全校 0.8.11 与行政楼 0.2.2 验收。各任务互不依赖，可两个进程并行。

blender -b models/blender/Zhonghua_Yuhua_0_8_11.blend --factory-startup --disable-autoexec --python-exit-code 1 -P scripts/audit_campus_0_8_11.py -- 任务
  keep     与 0.8.10 逐个对象比：行政楼只变四个对象，场地只变计划内的六个；行政楼与单体 0.2.2 相同
  door     小路范围的地面无缝、无坎、高度对；从路上沿小路走到新门再进屋，除门扇外没有东西挡着；新门洞的抹灰、踢脚断开
  faces indoor   沿用 audit_campus_0_2_4.py，查行政楼的重合面和一层走查
  其余     沿用 audit_campus_0_8_5.py 的任务名。diff 与 0.8.10 比，只允许小路范围内的地面变化
"""
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'scripts'))
job = sys.argv[-1]
import road_plan_0_8_11 as W
W.apply()                                                     # 道路的旧检查按新平面查
read = Path.read_text
f85 = ROOT/'scripts/audit_campus_0_8_5.py'


def sub(t, subs):
    for a, b, n in subs:
        assert t.count(a) == n, (a, t.count(a))
        t = t.replace(a, b)
    return t


if job in ('faces', 'indoor'):
    f = ROOT/'scripts/audit_campus_0_2_4.py'
    t = sub(read(f, encoding='utf-8'), [("'Campus_0_2_4'", "'Campus_0_8_11'", 1), ("'Admin_0_2_1.blend'", "'Admin_0_2_2.blend'", 1), ("'Zhonghua_Yuhua_0_2_3.blend'", "'Zhonghua_Yuhua_0_8_10.blend'", 2)])
    if job == 'faces':                                        # 全校太大：只查本版变动的对象（地面和石块只查小路范围），与行政楼一带的构件和地面比
        import bpy
        import admin_0_2_2, campus_0_8_11
        from mathutils import Vector
        PICK = {*admin_0_2_2.REPLACED, *W.GROUND, *W.STONES}

        def CLOSE(o):
            q = [campus_0_8_11.I@o.matrix_world@Vector(c) for c in o.bound_box]
            return o.name.startswith('XZ_') or max(c.x for c in q) > -77 and min(c.x for c in q) < -20 and max(c.y for c in q) > -20 and min(c.y for c in q) < -6
        globals().update(PICK=PICK, CLOSE=CLOSE)

        def narrowed(self, *a, **k):
            s = read(self, *a, **k)
            return sub(s, [("soup(lambda o: not o.name.startswith('ST_') or any(k in o.name for k in near))", "soup(CLOSE)", 1),
                           ("if n.startswith('XZ_') or bpy.data.objects[n].users_collection[0].name in PROPS]", "if n in PICK and (n.startswith('XZ_') or W.zone(*(sum(V[j][k] for j in F[i])/len(F[i]) for k in (0, 1)), .3))]", 1),
                           # 同一平面上相邻的窄三角形，面心离邻面不到 0.7 mm，会误报；它们不叠由 door 的“边边相接”保证
                           ("if j != i and normal(j)", "if j != i and not (own[i][:3] == own[j][:3] == '场地_' and {tuple(V[a].to_tuple(3)) for a in F[i]} & {tuple(V[a].to_tuple(3)) for a in F[j]}) and normal(j)", 1)]) if self.name == 'audit_campus_0_2_0.py' else s
        Path.read_text = narrowed
    exec(compile(t, 'audit_campus_0_8_11:'+job, 'exec'), {**globals(), '__file__': str(f)})
    raise SystemExit(0)

if job not in ('keep', 'door'):
    import campus_0_3_5
    campus_0_3_5.TEACH = ROOT/'models/blender/Teaching_0_2_8.blend'

    def patched(self, *a, **k):
        s = read(self, *a, **k)
        return sub(s, [("'Admin_0_2_1.blend'", "'Admin_0_2_2.blend'", 1)]) if self.name == 'audit_campus_0_3_0.py' else s
    Path.read_text = patched
    t = sub(read(f85, encoding='utf-8'), [("'Campus_0_8_5'", "'Campus_0_8_11'", 1), ("Zhonghua_Yuhua_0_8_4.blend", "Zhonghua_Yuhua_0_8_10.blend", 1),
                                          ('"lambda x, y: abs(x-49.5) < 1.8 and abs(y+31) < 1.8"', "\"lambda x, y: __import__('road_plan_0_8_11').zone(x, y)\"", 1)])
    exec(compile(t, 'audit_campus_0_8_11:'+job, 'exec'), {**globals(), '__file__': str(f85)})
    raise SystemExit(0)

import bpy
import json
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
import admin_0_2_2 as A
import campus_0_8_11 as C
t = read(f85, encoding='utf-8')
exec(t[t.index('def snap('):t.index("mine = lambda")])        # snap 和 need


def save(**k):
    C.PREV.mkdir(parents=True, exist_ok=True)
    (C.PREV/f'audit_{job}.json').write_text(json.dumps(dict(fails=fails, **k), ensure_ascii=False), encoding='utf-8')
    assert not fails, fails
    print('OK', job)


if job == 'keep':
    mine = lambda o: o.name.startswith('XZ_')
    house = lambda: {o.name: (len(o.data.polygons), len(o.data.vertices), [round(c, 3) for r in o.matrix_world for c in r], tuple(m.name for m in o.data.materials)) for o in bpy.data.objects if o.type == 'MESH' and mine(o)}
    lost = [i.name for i in bpy.data.images if i.source == 'FILE' and not i.packed_file]
    linked = [d.name for q in (bpy.data.objects, bpy.data.meshes, bpy.data.materials, bpy.data.images) for d in q if d.library]
    need(not lost and not linked, f'贴图都已内嵌，没有外部链接 {lost[:3]} {linked[:3]}')
    ready = [o.name for o in bpy.data.objects if (A.REVIEW in o.keys() or C.REVIEW in o.keys()) and not all(o.get(k) for k in ('依据', '可信度', '未核实'))]
    marked = {o.name for o in bpy.data.objects if A.REVIEW in o.keys() or C.REVIEW in o.keys()}
    new, sg = snap(lambda o: True), house()
    bpy.ops.wm.open_mainfile(filepath=str(C.BASE))
    old = snap(lambda o: True)
    ch = {k for k in old.keys() & new.keys() if old[k] != new[k]}
    plan = set(A.REPLACED) | {C.SOIL, C.PAVING, C.RISER, '场地_西区_25_60地面', '场地_西区_行政楼北路', *C.W.STONES}
    need(old.keys() == new.keys(), f'{len(old)} 个对象不多不少 {sorted(old.keys() ^ new.keys())[:4]}')
    need(ch == plan, f'只变了计划内的 {len(plan)} 个对象，其余 {len(old)-len(ch)} 个不变 {sorted(ch ^ plan)[:6]}')
    need(not ready and marked >= set(A.REPLACED) | {C.SOIL, C.PAVING, *C.W.STONES}, f'改动对象的依据、可信度、未核实和复核属性齐全 {ready}')
    bpy.ops.wm.open_mainfile(filepath=str(A.OUT))
    one = house()
    odd = sorted(k for k in one.keys() | sg.keys() if one.get(k) != sg.get(k))
    need(not odd, f'行政楼 {len(sg)} 个对象与单体 {A.VERSION} 相同 {odd[:4]}')
    bpy.ops.wm.open_mainfile(filepath=str(A.BASE))
    was = snap(lambda o: True)
    bpy.ops.wm.open_mainfile(filepath=str(A.OUT))
    now = snap(lambda o: True)
    need({k for k in was if was[k] != now.get(k)} == set(A.REPLACED) and was.keys() == now.keys(), f'单体 0.2.2 与 0.2.1 比，{len(was)} 个对象里只变 {sorted(A.REPLACED)}')
    save(对象=len(old), 变化=sorted(ch))
    raise SystemExit(0)

R, I = C.R, C.I
V, F, own = [], [], []
for o in bpy.data.objects:
    if o.type != 'MESH' or o.hide_render:
        continue
    T = I@o.matrix_world
    b = np.array([tuple(T@Vector(c)) for c in o.bound_box])
    if b[:, 0].max() < -55 or b[:, 0].min() > -38 or b[:, 1].max() < -26 or b[:, 1].min() > -4 or b[:, 2].min() > 6:
        continue
    k = len(V)
    V += [T@v.co for v in o.data.vertices]
    F += [[k+i for i in p.vertices] for p in o.data.polygons]
    own += [o]*len(o.data.polygons)
tree = BVHTree.FromPolygons(V, F)
g = C.D.ground_tree()
path = [tuple(p) for p in R.PAVE['北面小路2']]
hole, bad = [], []
for x in np.arange(-51.9, -43.9, .05)+.0013:                  # 地面：无缝，铺地平，土面在 0 至 0.10
    for y in np.arange(-15.9, -8.5, .05)+.0017:
        z = g(x, y)
        if z is None or z < -5:
            hole.append((round(x, 2), round(y, 2)))
            continue
        out = R.dist((x, y), [*path, path[0]]) > .01
        if R.inside(x, y, path) and out and abs(z) > .002 or not -.002 < z < .102:
            bad.append((round(x, 2), round(y, 2), round(z, 3)))
need(not hole, f'小路范围每 5 cm 一点都有地面，没有缝 {hole[:4]}')
need(not bad, f'小路铺地平整，标高 25.60；两侧土面在 25.60 至 25.70 {bad[:4]}')
E = {}
for n in C.W.GROUND+('场地_西区_25_60地面', '场地_西区_行政楼北路', C.RISER):      # 边对边：小路一带没有只有一边的边
    o = bpy.data.objects[n]
    T = I@o.matrix_world
    for p in o.data.polygons:
        c = [C.k3(T@o.data.vertices[i].co) for i in p.vertices]
        for a, b in zip(c, c[1:]+c[:1]):
            if a != b:
                E.setdefault((min(a, b), max(a, b)), []).append(n)
one = [e for e, w in E.items() if len(w) == 1 and all(-51.6 < q[0] < -44.1 and -15.7 < q[1] < -8.7 for q in e)]
need(not one, f'小路一带的地面边边相接 {one[:4]}')
door = bpy.data.objects[A.LOW]
mid = sum(A.ENTRY)/2
stop, step, leaf = [], [], 0
for e in (-.6, -.3, 0., .3, .6):                              # 从路上走到屋里
    last = None
    for y in np.arange(-7.5, -20.5, -.05)+.0013:            # 错开网格边线，射线正好打在边上会漏
        h = tree.ray_cast(Vector((mid+e, y, 1.2)), Vector((0, 0, -1)), 3)
        if h[0] is None:
            stop.append(('没有地面', round(y, 2)))
            continue
        z = h[0].z
        if own[h[2]] is door and -18.22 < y < -17.92 and z > .5:
            continue
        if last is not None and abs(z-last) > .001:
            step.append((round(y, 2), round(z-last, 3)))
        last = z
    for z in (.4, 1.2, 2.0):
        p = Vector((mid+e, -7.5, z))
        while True:
            h = tree.ray_cast(p, Vector((0, -1, 0)), p.y+20.5)
            if h[0] is None:
                break
            n = own[h[2]]
            if n is door and h[0].y < -17.9:
                leaf += 1
            else:
                stop.append((n.name, round(h[0].y, 2), z))
            p = h[0]+Vector((0, -.001, 0))
need(leaf and not stop, f'从路上到屋里五条线、三个高度，只碰到门扇本身 {leaf} 次 {stop[:5]}')
need(max(abs(s[1]) for s in step) < .16, f'一路最大台差 {max(abs(s[1]) for s in step):.3f} m，各处 {sorted({s for s in step})}')
side = []
for x in np.arange(A.ENTRY[0]+.1, A.ENTRY[1]-.1, .1):         # 门洞里侧没有抹灰和踢脚
    for z in (.2, .3, 1.5, 3.5):
        h = tree.ray_cast(Vector((x, -18.9, z)), Vector((0, 1, 0)), 1.2)
        if h[0] is not None and own[h[2]] is not door:
            side.append((own[h[2]].name, round(x, 2), z))
need(not side, f'新门洞里侧没有抹灰、踢脚和柱子挡着 {side[:4]}')
save(台差=sorted({s[1] for s in step}))
