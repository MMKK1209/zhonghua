"""全校 0.8.4 验收。各任务互不依赖，可两个进程并行。食堂另用 audit_canteen_0_2_1.py，教学楼另用 audit_teaching_0_2_4.py，对全校文件再跑一遍。

blender -b models/blender/Zhonghua_Yuhua_0_8_4.blend --factory-startup --disable-autoexec --python-exit-code 1 -P scripts/audit_campus_0_8_4.py -- 任务
  keep     与 0.8.3 逐项比：食堂换成 0.2.1，另外只改四个地面对象和一组柱子，只新增 CC_食堂北走道_
  hollow   走道里空着，净高够，坡度对，四周和顶上没有缝；广场顶面没有变；柱子都落到地面；新零件封闭朝外
  stone surface route mark clash   沿用 audit_campus_0_8_3.py，查教学区道路
  wall way link parts open pass ring paint fence_shape fence_sit fence_clash ground stream admin walk diff seam teaching mesh field   沿用 audit_campus_0_8_3.py。diff 与 0.8.3 比，只允许走道范围内变化
"""
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'scripts'))
job = sys.argv[-1]
f83 = ROOT/'scripts/audit_campus_0_8_3.py'

if job not in ('keep', 'hollow'):
    import builtins
    t = f83.read_text(encoding='utf-8')
    subs = [("'Campus_0_8_3'", "'Campus_0_8_4'", 3), ("Zhonghua_Yuhua_0_8_2.blend", "Zhonghua_Yuhua_0_8_3.blend", 1), ("'CC_道路_')\"", "'CC_道路_', 'CC_食堂北走道_')\"", 1),
            ("builtins.TOUCHED = road_plan_0_8_3.touched", "builtins.TOUCHED = lambda x, y: 20.5 < x < 64.1 and -62.25 < y < -53.3", 1)]
    for a, b, n in subs:
        assert t.count(a) == n, (a, t.count(a))
        t = t.replace(a, b)
    exec(compile(t, 'audit_campus_0_8_4:'+job, 'exec'), {**globals(), '__file__': str(f83)})
    raise SystemExit(0)

t2 = (ROOT/'scripts/audit_campus_0_2_0.py').read_text(encoding='utf-8').split("if job in ('ground', 'stream'):")[0]
exec(compile(t2.replace('Campus_0_2_0', 'Campus_0_8_4'), 'audit_campus_0_2_0.py', 'exec'))
import campus_0_8_4 as C
N = C.N
ours = [o for o in bpy.data.objects if o.type == 'MESH' and o.name.startswith(C.PRE)]

if job == 'keep':
    mine = lambda o: o.name.startswith('SG_')
    grab = lambda: {o.name: mesh_sig(o) for o in bpy.data.objects if o.type == 'MESH' and not mine(o)}
    other = lambda: {o.name: (o.type, [round(c, 4) for r in o.matrix_world for c in r]) for o in bpy.data.objects if o.type != 'MESH'}
    house = lambda: {o.name: (len(o.data.polygons), len(o.data.vertices), [round(c, 3) for r in o.matrix_world for c in r], tuple(m.name for m in o.data.materials)) for o in bpy.data.objects if o.type == 'MESH' and mine(o)}
    lost = [i.name for i in bpy.data.images if i.source == 'FILE' and not i.packed_file]
    linked = [d.name for q in (bpy.data.objects, bpy.data.meshes, bpy.data.materials, bpy.data.images) for d in q if d.library]
    need(not lost and not linked, f'贴图都已内嵌，没有外部链接 {lost[:4]} {linked[:4]}')
    edited = {o.name for o in bpy.data.objects if C.REVIEW in o.keys()}
    blank = [n for n in edited if not all(bpy.data.objects[n].get(k) for k in ('依据', '可信度', '未核实', C.REVIEW))]
    need(ours and not blank, f'改动和新增的 {len(edited)} 个对象都写了依据、可信度、未核实和复核属性 {blank[:4]}')
    new, rest, sg = grab(), other(), house()
    bpy.ops.wm.open_mainfile(filepath=str(C.BASE))
    old, rest0 = grab(), other()
    ch, gone, add = {k for k in old if k in new and new[k] != old[k]}, old.keys()-new.keys(), new.keys()-old.keys()
    need(not gone and rest == rest0, f'食堂以外原有 {len(old)} 个网格一个不少，{len(rest0)} 个其他对象不变 {sorted(gone)[:4]}')
    need(ch == C.CHANGED, f'只改了 {sorted(ch)} {sorted(ch ^ C.CHANGED)}')
    need(add and all(n.startswith(C.PRE) for n in add) and edited == ch | add, f'只新增 {sorted(add)}；复核属性与实际改动一致')
    bpy.ops.wm.open_mainfile(filepath=str(C.CANTEEN))
    one = house()
    bad_ = sorted(k for k in one.keys() | sg.keys() if one.get(k) != sg.get(k))
    need(not bad_ or all(one.get(k) and sg.get(k) and one[k][:2] == sg[k][:2] and one[k][3] == sg[k][3] for k in bad_), f'食堂 {len(sg)} 个对象与单体 0.2.1 相同 {bad_[:4]}')
    save('keep', 原有=len(old), 改动=sorted(ch), 新增=sorted(add))
    raise SystemExit(0)

INV = I
V, P, own = [], [], []
for o in bpy.data.objects:
    if o.type != 'MESH' or o.hide_render or '_桌椅_' in o.name or not o.name.startswith(('SG_', 'CC_', '场地_')):
        continue
    A = np.array(INV@o.matrix_world)
    c = np.empty(len(o.data.vertices)*3)
    o.data.vertices.foreach_get('co', c)
    w = c.reshape(-1, 3)@A[:3, :3].T+A[:3, 3]
    if len(w) == 0 or (w.min(0) > (78, -44, 9)).any() or (w.max(0) < (10, -72, -2)).any():
        continue
    k = len(V)
    V += w.tolist()
    P += [[k+i for i in f.vertices] for f in o.data.polygons]
    own += [o.name]*len(o.data.polygons)
tree = BVHTree.FromPolygons(V, P)
cast = lambda p, d, far=60.: tree.ray_cast(Vector(p), Vector(d), far)
xs, ys = np.arange(C.XW+.15, C.END-.05, .43)+.007, np.arange(C.YS+.11, C.YN-.05, .37)+.003
post = lambda x, y: 55.1 < x < 55.9 and (y < -60.55 or -54.8 < y < -54.1)
grid = [(x, y) for x in xs for y in ys if not post(x, y)]
bad_ = [(round(x, 2), round(y, 2), own[r[2]] if r[0] else None) for x, y in grid if (r := cast((x, y, 1.5), (0, 0, -1)))[0] is None or abs(r[0].z-C.LOW) > .002 or own[r[2]] != C.FLOOR]
need(not bad_, f'入口广场下面 {len(grid)} 点都落在走道面 {C.LOW} {bad_[:3]}')
h = [cast((x, y, 1.), (0, 0, 1))[0].z-C.LOW for x, y in grid]
need(min(h) > 2.6, f'广场下面净高最低 {min(h):.2f} m（低梁下），一般 {np.median(h):.2f} m')
hit = [(round(x, 2), round(y, 2), z) for x, y in grid for z in (.6, 1.5, 2.3) for d in ((1, 0, 0), (0, 1, 0)) if (r := cast((x, y, z), d))[0] is None]
need(not hit, f'东头和北边都有墙，没有漏缝 {hit[:3]}')
west = [(round(y, 2), z) for y in ys if y > -60.45 and not -54.85 < y < -54.05 for z in (.3, 1.2, 2.2) if (r := cast((C.XW+1, y, z), (-1, 0, 0), 20.))[0] is not None and r[0].x > 30.5 and not own[r[2]].startswith(C.POSTS)]
need(not west, f'往西看走道一路敞开 {west[:3]}')
top = [(round(x, 2), round(y, 2)) for x in xs for y in np.arange(-59.3, -53.4, .5) if (r := cast((x, y, 4.3), (0, 0, -1)))[0] is None or abs(r[0].z-4.) > .002]
need(not [p for p in top if not post(*p) and not (55.1 < p[0] < 55.9)], f'入口广场顶面仍是 4.00 {top[:3]}')
sl = [(x, cast((x, -57., 1.5), (0, 0, -1))[0].z) for x in np.arange(21, 46.8, .5)]
need(max(abs(z-C.slope(x)) for x, z in sl) < .03, f'西段地面由 {sl[0][1]:.2f} 降到 {sl[-1][1]:.2f}，坡度 {abs(C.LOW)/(C.XW-C.X0)*100:.2f}%')
gap = []
for x in (29.4, 37.5, 46.5, 55.5):                            # 柱脚：从旁边贴地看过去要碰到柱子
    z = cast((x+.6 if x != 46.5 else x-.6, -54.44, 1.), (0, 0, -1))[0].z
    for s in ((x, -55.4, z+.02), (x, -55.4, z+.10)):
        r = cast(s, (0, 1, 0), 1.2)
        if r[0] is None or r[0].y > -54.6:
            gap.append((x, round(z, 3)))
need(not gap, f'北排四根柱子都落到地面 {gap}')
import bmesh
for o in ours:
    b = bmesh.new()
    b.from_mesh(o.data)
    need(all(e.is_manifold for e in b.edges) and min(f.calc_area() for f in b.faces) > 1e-8 and b.calc_volume(signed=True) > 0, f'{o.name} 封闭、朝外')
    b.free()
save('hollow', 点=len(grid))
