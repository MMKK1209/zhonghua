"""全校 0.4.0 验收。各任务互不依赖，可两个进程并行。教学楼自身的检查另用 audit_teaching_0_2_4.py，对全校文件再跑一遍。

blender -b models/blender/Zhonghua_Yuhua_0_4_0.blend --factory-startup --disable-autoexec --python-exit-code 1 -P scripts/audit_campus_0_4_0.py -- 任务
  ground stream admin walk diff seam teaching   沿用 audit_campus_0_3_5.py，断言不变。diff 与 0.3.5 比，只允许操场范围内变化
  keep     与 0.3.5 逐项比：STREAM、行政楼、教学楼不变，场地只有计划内的对象变化
  mesh     操场构件：封闭、朝外、属性齐全、没有重复材质；落在地面上；相互之间、与原有建筑之间不穿插
  field    操场地面：范围边里外接缝，关键点的材质，篮球场对齐，跑道长度，坡道和小路走查，跑道和网球场门洞通行
"""
import sys
from math import hypot, pi
from pathlib import Path

import bpy

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'scripts'))
job = sys.argv[-1]
OWN = ('keep', 'mesh', 'field')


def COLS(o, memo={}):
    """对象所在的集合。o.users_collection 每次都要翻遍全部集合，对象多时很慢，这里只建一次表。"""
    if memo.get('file') != bpy.data.filepath:
        memo.clear()
        memo.update(file=bpy.data.filepath, t={})
        for c in bpy.data.collections:
            for k in c.objects:
                memo['t'].setdefault(k.name, []).append(c)
    return memo['t'].get(o.name, [])


f5 = ROOT/'scripts/audit_campus_0_3_5.py'
t5 = f5.read_text(encoding='utf-8')
for a, b, n in (("('Campus_0_2_0', 'Campus_0_3_5', 2)", "('Campus_0_2_0', 'Campus_0_4_0', 2)", 1), ("'Zhonghua_Yuhua_0_3_4.blend'", "'Zhonghua_Yuhua_0_3_5.blend'", 1),
                ("any(G.inside((x, y), r) for r in RINGS)   # 两个院子和南院西侧一条", "G.inside((x, y), FIELD)   # 操场范围", 1),
                ("    return _compile(src, name, mode)\n", "    return _compile(fit(src), name, mode)\n", 1)):
    assert t5.count(a) == n, (a, t5.count(a))
    t5 = t5.replace(a, b)


def fit(src):
    """旧脚本只认得 ST_、XZ_、JX_ 三个前缀，加上操场的 CC_；集合改查表。"""
    keep = "for p in ('ST_', 'XZ_', 'JX_')"
    return src.replace(keep, '<前缀>').replace("('ST_', 'XZ_', 'JX_')", "('ST_', 'XZ_', 'JX_', 'CC_')").replace('<前缀>', keep).replace('o.users_collection)', 'COLS(o))')


import field_plan_0_4_0 as F
import teaching_yard_0_2_4 as G
FIELD = G.offset(F.RING, .02)
if job not in OWN:
    exec(compile(fit(t5), str(f5), 'exec'))
    raise SystemExit(0)

# 只借用旧脚本的公共函数
t2 = (ROOT/'scripts/audit_campus_0_2_0.py').read_text(encoding='utf-8').split("if job in ('ground', 'stream'):")[0]
exec(compile(fit(t2).replace('Campus_0_2_0', 'Campus_0_4_0'), 'audit_campus_0_2_0.py', 'exec'))
import campus_0_4_0 as C

NET = ('CC_围网_绿', 'CC_球网_白', 'CC_球网_黑', 'CC_球网_酒红')
down = Vector((0, 0, -1))

if job == 'keep':
    lost = [i.name for i in bpy.data.images if i.source == 'FILE' and not i.packed_file]
    linked = [d.name for q in (bpy.data.objects, bpy.data.meshes, bpy.data.materials, bpy.data.images) for d in q if d.library]
    need(not lost and not linked, f'贴图都已内嵌，没有外部链接 {lost[:4]} {linked[:4]}')
    pick = [(lambda n, p=p: n.startswith(p)) for p in ('ST_', 'XZ_', 'JX_')]+[lambda n: not n.startswith(('ST_', 'XZ_', 'JX_', 'CC_'))]
    grab = lambda: [{o.name: mesh_sig(o) for o in bpy.data.objects if o.type == 'MESH' and k(o.name)} for k in pick]
    other = lambda: {o.name: (o.type, [round(c, 4) for r in o.matrix_world for c in r]) for o in bpy.data.objects if o.type != 'MESH'}
    def shape(names):
        out = {}
        for n in names:
            o = bpy.data.objects[n]
            P = [I@o.matrix_world@v.co for v in o.data.vertices]
            out[n] = (sum(q.area for q in o.data.polygons), *[f(p[i] for p in P) for i in range(3) for f in (min, max)])
        return out
    DOTS = {'场地_校外_西区红线外人行道边', '场地_西区_南环路', '场地_西区_平台下地面', '场地_西区_食堂与训练馆间西口', '场地_西区_食堂前底层', '场地_西区_食堂西北台阶_1跑', '预留_训练馆'}
    new, rest, here = grab(), other(), shape(DOTS)
    edited = {o.name for o in bpy.data.objects if C.REVIEW in o.keys()}
    cc = {o.name for o in bpy.data.objects if o.name.startswith('CC_')}
    bpy.ops.wm.open_mainfile(filepath=str(C.BASE))
    old, rest0, there = grab(), other(), shape(DOTS)
    for i, n in enumerate(('STREAM', '行政楼', '教学楼')):
        need(old[i] and new[i] == old[i], f'{n} {len(old[i])} 个网格与 0.3.5 逐项相同')
    need(rest == rest0, f'{len(rest0)} 个非网格对象不变')
    ch = sorted(k for k in old[3] if k in new[3] and new[3][k] != old[3][k])
    gone, added = sorted(old[3].keys()-new[3].keys()), sorted(new[3].keys()-old[3].keys())
    plan = {'场地_西区_坡地', '场地_西区_25_60地面', '场地_西区_行政楼南场地', '场地_挡墙_西区_坡地'}
    need(set(ch) == plan | DOTS, f'场地 {len(old[3])} 个对象里挖开 {len(plan)} 个：{sorted(plan)}；另有 {len(DOTS)} 个只在边上加点')
    worst = max(abs(a-b) for n in DOTS for a, b in zip(here[n], there[n]))
    need(worst < .003, f'只加点的 {len(DOTS)} 个对象面积和外形不变，最大差 {worst:.5f}')
    need(gone == sorted(['场地_西区_田径场', '场地_西区_器械活动区', '场地_西区_网球场', '场地_西区_网球场坡道', '场地_挡墙_西区_器械活动区', '场地_挡墙_西区_田径场']), f'移除 {gone}')
    need(all(n.startswith('场地_操场_') for n in added) and set(ch) | set(added) | cc == edited, f'新增地面 {len(added)} 个、构件 {len(cc)} 个，都有复核属性')
    save('keep', 场地变化=ch, 场地移除=gone, 场地新增=added, 构件=sorted(cc))

elif job == 'mesh':
    import bmesh
    obs = [o for o in bpy.data.objects if o.name.startswith('CC_')]
    loose, seen, tris = [], set(), 0
    for o in obs:
        for k in ('依据', '可信度', '未核实', '全校版本'):
            if not o.get(k):
                loose.append(f'{o.name} 缺 {k}')
        me = o.data
        me.calc_loop_triangles()
        tris += len(me.loop_triangles)
        if me.name in seen:
            continue
        seen.add(me.name)
        b = bmesh.new()
        b.from_mesh(me)
        net = {i for i, m in enumerate(me.materials) if m.name in NET}
        bmesh.ops.delete(b, geom=[q for q in b.faces if q.material_index in net], context='FACES')
        if any(not e.is_manifold for e in b.edges) or any(q.calc_area() < 1e-8 for q in b.faces):
            loose.append(o.name)
        b.verts.ensure_lookup_table()
        left = set(b.verts)
        while left:                                          # 每个封闭体的体积都应为正，说明朝外
            stack, part = [left.pop()], set()
            while stack:
                v = stack.pop()
                part.add(v)
                for e in v.link_edges:
                    w = e.other_vert(v)
                    if w in left:
                        left.discard(w)
                        stack.append(w)
            fs = {q for v in part for q in v.link_faces}
            c0 = next(iter(part)).co                         # 相对自身的点算，离原点远时才准
            vol = sum((p.verts[0].co-c0).dot((p.verts[i].co-c0).cross(p.verts[i+1].co-c0)) for p in fs for i in range(1, len(p.verts)-1))/6
            if fs and vol <= 0:
                loose.append(f'{o.name} 体积 {vol:.6f}')
                break
        b.free()
    need(not loose, f'操场构件 {len(obs)} 个、网格 {len(seen)} 种、{tris} 个三角面：封闭、朝外、无零面积面，属性齐全 {loose[:5]}')
    dup = [m.name for m in bpy.data.materials if m.name[-4:-3] == '.' and m.name[-3:].isdigit()]
    need(not dup, f'没有重复材质 {dup[:4]}')
    for o in bpy.data.objects:                               # 地面对象的属性
        if o.name.startswith('场地_操场_') and not all(o.get(k) for k in ('依据', '可信度', '未核实')):
            need(False, o.name+' 缺属性')
    V, FF, own = soup(lambda o: any(c.name in ('场地_地面', '场地_台阶') for c in COLS(o)))
    gt = BVHTree.FromPolygons(V, FF)
    g = lambda x, y: gt.ray_cast(Vector((x, y, 40)), down)[0]
    rough, bad_feet = {}, []
    for o in obs:
        T = I@o.matrix_world
        W = [T@v.co for v in o.data.vertices]
        z = min(p.z for p in W)
        feet = [p for p in W if p.z < z+.005]
        gap = [p.z-g(p.x, p.y).z for p in feet]
        if '膜与檩条' in o.name:
            continue
        rough[o.name] = (round(min(gap), 3), round(max(gap), 3))
        lamp = o.name.startswith(('CC_高杆灯', 'CC_园林高杆灯'))
        if max(gap) > (-.05 if lamp else .031) or min(gap) < (-.6 if lamp else -.02):      # 网和横杆可离地 3 cm；高杆灯的脚埋进地里
            bad_feet.append((o.name, rough[o.name]))
    need(not bad_feet, f'{len(rough)} 个构件都立在地面上 {bad_feet[:5]}')
    trees = {}

    def tree(o):
        if o.name not in trees:
            T = I@o.matrix_world
            P = [T@v.co for v in o.data.vertices]
            bb = [(min(p[i] for p in P), max(p[i] for p in P)) for i in range(3)]
            trees[o.name] = (BVHTree.FromPolygons(P, [list(p.vertices) for p in o.data.polygons]), bb)
        return trees[o.name]
    meet = lambda a, b: all(a[i][0] < b[i][1]+.001 and b[i][0] < a[i][1]+.001 for i in range(3))
    hit = []
    for i, a in enumerate(obs):
        ta, ba = tree(a)
        for b in obs[i+1:]:
            if {a.name[:5], b.name[:5]} == {'CC_顶棚'} or a.name.startswith('CC_顶棚') and b.name.startswith('CC_顶棚'):
                continue                                     # 桁架与檩条、膜本来就相接
            tb, bb = tree(b)
            if meet(ba, bb) and ta.overlap(tb):
                hit.append((a.name, b.name))
    need(not hit, f'构件之间没有穿插 {hit[:5]}')
    X, Y = zip(*F.RING)
    near, n = [], 0
    for o in bpy.data.objects:
        if o.type == 'MESH' and (o.name.startswith(('ST_', 'XZ_', 'JX_')) or any(c.name in ('场地_台阶', '场地_食堂前走道', '场地_各楼预留位置') for c in COLS(o))):
            T = I@o.matrix_world
            q = [T@Vector(c) for c in o.bound_box]
            bx = [(min(p[i] for p in q), max(p[i] for p in q)) for i in range(3)]
            k = [c for c in obs if meet(tree(c)[1], bx)]
            if k:
                n += 1
                near += [(c.name, o.name) for c in k if tree(c)[0].overlap(tree(o)[0])]
    need(not near, f'与原有建筑、台阶没有穿插（包围盒相交的 {n} 个逐一查过）{near[:5]}')
    save('mesh', 构件=len(obs), 网格种类=len(seen), 三角面=tris, 离地=rough)

else:
    V, FF, own = soup(lambda o: any(c.name in ('场地_地面', '场地_挡墙') for c in COLS(o)))
    mats = []
    for o in bpy.data.objects:
        if o.type == 'MESH' and any(c.name in ('场地_地面', '场地_挡墙') for c in COLS(o)):
            mats += [o.data.materials[p.material_index].name for p in o.data.polygons]
    assert len(mats) == len(FF)
    T = BVHTree.FromPolygons(V, FF)

    def at(x, y):
        r = T.ray_cast(Vector((x, y, 40)), down)
        return (r[0].z, mats[r[2]], own[r[2]], r[1].z) if r[0] else None
    # 接缝
    out, in_ = G.offset(F.RING, .03), G.offset(F.RING, -.03)
    miss, step, n = [], [], 0
    for i in range(len(F.RING)):
        j = (i+1) % len(F.RING)
        a, b = F.RING[i], F.RING[j]
        k = max(int(hypot(b[0]-a[0], b[1]-a[1])/.2), 1)
        for t in (np.arange(k)+.5)/k:
            z = [at(r[i][0]+(r[j][0]-r[i][0])*t, r[i][1]+(r[j][1]-r[i][1])*t) for r in (in_, out)]
            n += 1
            if None in z:
                miss.append((round(a[0]+(b[0]-a[0])*t, 2), round(a[1]+(b[1]-a[1])*t, 2)))
            elif abs(z[0][0]-z[1][0]) > (.02 if '坡地' not in z[0][2] else .06):          # 坡地本身有坡，6 cm 间隔内放宽
                step.append((round(a[0]+(b[0]-a[0])*t, 1), round(a[1]+(b[1]-a[1])*t, 1), round(z[1][0]-z[0][0], 2)))
    need(not miss, f'范围边里外 {n} 处都有地面 {miss[:4]}')
    print('  外侧低', [tuple(map(float, s)) for s in step if s[2] < 0])
    need(all(-12.5 < s[0] < 13.1 and s[1] < -190 and 0 < s[2] < .8 for s in step), f'高差只出现在东南角与南环路之间，外侧高 {min((s[2] for s in step), default=0)} 至 {max((s[2] for s in step), default=0)} m，{len(step)} 处')
    # 材质
    x0, y0, x1, y1 = F.PITCH
    xm = (F.COURT[0]+F.COURT[1])/2
    wants = [('球场四角', p, 'CC_场线_白') for p in ((x0, y0), (x1, y0), (x0, y1), (x1, y1))]+[('中线', (F.CX+20, (y0+y1)/2), 'CC_场线_白'), ('中圈', (F.CX+9.15, (y0+y1)/2+.2), 'CC_场线_白'), ('点球点', (F.CX, y1-11), 'CC_场线_白'),
             ('草坪北边带', (F.CX+30, -92.6), 'CC_人造草_边'), ('沙坑', (-95, -88), 'CC_沙坑'), ('网球场内', (-70, -204), 'CC_网球_内'), ('网球场外', (-80, -200), 'CC_网球_外'), ('花园', (-112, -226), 'CC_花园_紫'),
             ('坡道', (-106.6, -212.7), 'CC_花园_浅紫'), ('器械区', (-100, -55.4), 'CC_器械区_蓝'), ('步道', (-117.9, -160), 'CC_步道_灰紫')]
    for i in range(F.LANES+1):
        wants += [(f'跑道线 {i}', p, 'CC_场线_白') for p in ((F.CX-F.R_OUT+F.LANE*i, -140), (F.CX, F.CY+F.HALF+F.R_OUT-F.LANE*i), (F.CX+F.R_OUT-F.LANE*i, -120), (F.CX+(F.R_OUT-F.LANE*i)*.7071, F.CY-F.HALF-(F.R_OUT-F.LANE*i)*.7071))]
        if i < F.LANES:
            wants += [(f'道面 {i}', (F.CX-F.R_OUT+F.LANE*(i+.5), -150), 'CC_塑胶_红')]
    for k, y in F.HOOPS_Y.items():
        wants += [(f'篮球场{k} 端线', (x, y+3.5), 'CC_场线_白') for x in F.COURT[:2]]+[(f'篮球场{k} 边线', (xm+3, y+s*7), 'CC_场线_白') for s in (-1, 1)]+[(f'篮球场{k} 场内', (xm+4, y+3), 'CC_塑胶_绿'), (f'篮球场{k} 禁区', (F.COURT[0]+3, y+1), 'CC_塑胶_红')]
    wrong = [(a, p, at(*p)[1]) for a, p, m in wants if at(*p)[1] != m]
    need(not wrong, f'{len(wants)} 个关键点的材质都对 {wrong[:5]}')
    hp = {o.name: I@o.matrix_world.translation for o in bpy.data.objects if o.name.startswith('CC_篮球架')}
    wx, ex = [{round(p.x, 3) for n_, p in hp.items() if n_.endswith(k)} for k in ('西', '东')]
    need(len(hp) == 12 and len(wx) == len(ex) == 1, f'篮球架 12 个，西侧立柱都在 x = {wx}，东侧都在 x = {ex}')
    L = 4*F.HALF+2*pi*(F.R_IN+.30)
    need(abs(L-400) < 2.5, f'第一道实跑线 {L:.1f} m（线外 0.30 m 处），按总平面的半径和直段，没有调整')
    # 走查
    flat = [at(x, y) for x in np.arange(-111, 12.5, 1.03) for y in np.arange(-226, -53, 1.07) if G.inside((x, y), G.offset(F.RING, -.05))]
    hard = [q for q in flat if q[1].startswith('CC_') and '花园' not in q[1] and '步道' not in q[1]]
    need(all(abs(q[0]) < .001 for q in hard), f'运动场地 {len(hard)} 个测点都在 25.60')

    def walk(name, a, b, lim):
        k = int(hypot(b[0]-a[0], b[1]-a[1])/.05)
        z = [at(a[0]+(b[0]-a[0])*i/k, a[1]+(b[1]-a[1])*i/k)[0] for i in range(k+1)]
        d = np.abs(np.diff(z))
        need(d.max() < .05*lim+.002, f'{name} {hypot(b[0]-a[0], b[1]-a[1]):.1f} m，{z[0]+25.6:.2f} → {z[-1]+25.6:.2f}，最陡 {d.max()/.05*100:.1f}%')
    for s in (.15, .5, .85):
        p, q = [tuple(F.RAMP[i][k]+(F.RAMP[j][k]-F.RAMP[i][k])*s for k in (0, 1)) for i, j in ((0, 3), (1, 2))]
        e = ((q[0]-p[0])/11.8, (q[1]-p[1])/11.8)
        walk('花园坡道', (p[0]-e[0], p[1]-e[1]), (q[0]+e[0]*.6, q[1]+e[1]*.6), .14)
    P = F.SOUTH_PATH
    for a, b in zip([(-103, -237.6), *P[1:-1]], [*P[1:-1], (-69.5, -226.2)]):
        walk('南侧小路', a, b, .07)
    # 通行：0.3 m 半径、离地 0.15 至 1.8 m
    K, KF, _ = soup(lambda o: o.name.startswith('CC_') or any(c.name == '场地_台阶' for c in COLS(o)))
    kt = BVHTree.FromPolygons(K, KF)

    def clear(path, r=.30):
        out = []
        for a, b in zip(path, path[1:]):
            k = max(int(hypot(b[0]-a[0], b[1]-a[1])/.15), 1)
            for i in range(k):
                x, y = a[0]+(b[0]-a[0])*i/k, a[1]+(b[1]-a[1])*i/k
                z = at(x, y)[0]
                if any(kt.find_nearest(Vector((x, y, z+h)), r)[0] is not None for h in (.45, .75, 1.05, 1.35, 1.6)):
                    out.append((round(x, 1), round(y, 1)))
        return out
    block = {}
    for i in range(F.LANES):
        q = clear([*F.oval(F.R_IN+F.LANE*(i+.5), 40), F.oval(F.R_IN+F.LANE*(i+.5), 40)[0]])
        if q:
            block[f'第 {i+1} 道'] = q[:3]
    need(not block, f'八条跑道整圈没有障碍 {block}')
    dx = F.FENCE[2]-2.4
    q = clear([(dx, F.FENCE[3]+3.0), (dx, F.FENCE[3]-3.0), (F.TENNIS[0]+8, F.TENNIS[1]+3)])
    need(not q, f'从草坪经门洞能走进网球场 {q[:4]}')
    q = clear([(-79, -51.2), (-92, -52.8), (-96, -58.5), (-109.5, -74), (-110.8, -80)])
    need(not q, f'器械区小路能走通 {q[:4]}')
    save('field', 接缝测点=n, 高差处=len(step), 关键点=len(wants), 跑道长=round(L, 1))
