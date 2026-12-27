"""全校 0.7.0 验收。各任务互不依赖，可两个进程并行。食堂另用 audit_canteen_0_2_0.py，教学楼另用 audit_teaching_0_2_4.py，对全校文件再跑一遍。

blender -b models/blender/Zhonghua_Yuhua_0_7_0.blend --factory-startup --disable-autoexec --python-exit-code 1 -P scripts/audit_campus_0_7_0.py -- 任务
  ground stream admin walk diff seam teaching mesh field   沿用 audit_campus_0_5_1.py。diff 与 0.6.0 比，只允许门前铺地范围内变化
  keep     与 0.6.0 逐项比：五栋楼、操场、花园不变，场地只改门前铺地、去掉西大门预留块
  shape    大门每个构件都是封闭体，没有零面积面，体积为正，没有完全重合的面；零件不悬空
  land     门前铺地外圈与原来逐边相同，东边立面接到原路面，地面都朝上；慢行道压在路面上，不露缝
  route    从路面过路缘石、防撞柱、三条闸机通道进广场，到门卫门口；高差、净高、净宽
"""
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'scripts'))
job = sys.argv[-1]
OWN = 'keep', 'shape', 'land', 'route'

if job in OWN:
    t2 = (ROOT/'scripts/audit_campus_0_2_0.py').read_text(encoding='utf-8').split("if job in ('ground', 'stream'):")[0]
    exec(compile(t2.replace('Campus_0_2_0', 'Campus_0_7_0'), 'audit_campus_0_2_0.py', 'exec'))
    import campus_0_7_0 as C
    import gate_plan_0_7_0 as G
    mine = lambda: [o for o in bpy.data.objects if o.type == 'MESH' and o.name.startswith(C.PRE)]

if job == 'keep':
    KINDS = 'ST_', 'XZ_', 'JX_', 'CC_', 'SG_'
    pick = [(lambda n, p=p: n.startswith(p)) for p in KINDS]+[lambda n: not n.startswith(KINDS)]
    grab = lambda: [{o.name: mesh_sig(o) for o in bpy.data.objects if o.type == 'MESH' and k(o.name)} for k in pick]
    other = lambda: {o.name: (o.type, [round(c, 4) for r in o.matrix_world for c in r]) for o in bpy.data.objects if o.type != 'MESH'}
    lost = [i.name for i in bpy.data.images if i.source == 'FILE' and not i.packed_file]
    linked = [d.name for q in (bpy.data.objects, bpy.data.meshes, bpy.data.materials, bpy.data.images) for d in q if d.library]
    need(not lost and not linked, f'贴图都已内嵌，没有外部链接 {lost[:4]} {linked[:4]}')
    new, rest = grab(), other()
    edited = {o.name for o in bpy.data.objects if C.REVIEW in o.keys()}
    blank = [o.name for o in mine() if not all(o.get(k) for k in ('依据', '可信度', '未核实'))]
    need(not blank, f'大门构件都写了依据、可信度和未核实 {blank[:4]}')
    bpy.ops.wm.open_mainfile(filepath=str(C.BASE))
    old, rest0 = grab(), other()
    for i, n in ((0, 'STREAM'), (1, '行政楼'), (2, '教学楼'), (4, '食堂体育馆')):
        need(old[i] and new[i] == old[i], f'{n} {len(old[i])} 个网格与 0.6.0 逐项相同')
    need(rest == rest0, f'{len(rest0)} 个非网格对象不变')
    cc = sorted(k for k in old[3] if new[3].get(k) != old[3][k])
    add = sorted(new[3].keys()-old[3].keys())
    need(not cc and add and all(n.startswith(C.PRE) for n in add), f'操场、主席台、电梯、花园原有 {len(old[3])} 个构件不变，新增大门构件 {len(add)} 个')
    ch = sorted(k for k in old[5] if k in new[5] and new[5][k] != old[5][k])
    gone, more = sorted(old[5].keys()-new[5].keys()), sorted(new[5].keys()-old[5].keys())
    need(ch == [C.FORE] and gone == [C.RESERVE] and not more, f'场地原有 {len(old[5])} 个对象里只改 {ch}，去掉 {gone}')
    need(edited == set(ch) | set(add), f'改动和新增的 {len(edited)} 个对象都有复核属性')
    save('keep', 场地变化=ch, 去掉=gone, 大门构件=len(add))
    raise SystemExit(0)

if job in ('shape', 'land', 'route'):
    import gate_parts_0_7_0 as P
    f = bpy.data.objects[C.FORE]
    r_ = bpy.data.objects['场地_校外_育德路']                  # 原路面没有动，标高从它读
    P.ROADZ[:] = sorted({(round(q.y, 4), q.z) for q in ((I@r_.matrix_world)@v.co for v in r_.data.vertices) if abs(q.x-G.ROAD) < 1e-3 and G.ENDS[0]-.01 < q.y < G.ENDS[1]+.01})

if job == 'shape':
    open_, flat, neg, same, faces = [], [], [], [], 0
    part = []
    for o in mine():
        me = o.data
        T = I@o.matrix_world
        faces += sum(len(p.vertices)-2 for p in me.polygons)
        co = np.array([tuple(T@v.co) for v in me.vertices])
        e = {}
        for p in me.polygons:
            v = list(p.vertices)
            for a, b in zip(v, v[1:]+v[:1]):
                e[(a, b)] = e.get((a, b), 0)+1
        bad_ = [k for k, n in e.items() if n != e.get((k[1], k[0]), 0)]      # 字的笔画会在一点相碰，边可以共用偶数次
        if bad_:
            open_.append((o.name, len(bad_)))
        z = sum(p.area < 1e-8 for p in me.polygons)
        if z:
            flat.append((o.name, z))
        parent = list(range(len(co)))

        def root(i):
            while parent[i] != i:
                parent[i] = parent[parent[i]]
                i = parent[i]
            return i
        for a, b in e:
            parent[root(a)] = root(b)
        vol, group, seen = {}, {}, {}
        for p in me.polygons:
            v = p.vertices
            r = root(v[0])
            group.setdefault(r, []).append(tuple(v))
            c = co[v[0]]
            for i in range(1, len(v)-1):
                vol[r] = vol.get(r, 0)+np.dot(c-co[r], np.cross(co[v[i]]-co[r], co[v[i+1]]-co[r]))/6
            k = tuple(sorted(tuple(np.round(co[i], 4)) for i in v))
            seen[k] = seen.get(k, 0)+1
        n = sum(q <= 0 for q in vol.values())
        if n:
            neg.append((o.name, n, len(vol)))
        n = sum(q > 1 for q in seen.values())
        if n:
            same.append((o.name, n))
        for fs in group.values():
            ids = sorted({i for q in fs for i in q})
            k = {i: j for j, i in enumerate(ids)}
            vs = [Vector(co[i]) for i in ids]
            fat = [Vector() for _ in ids]
            for q in fs:
                m = (vs[k[q[1]]]-vs[k[q[0]]]).cross(vs[k[q[2]]]-vs[k[q[0]]])
                m = m.normalized() if m.length > 1e-12 else Vector()
                for i in q:
                    fat[k[i]] += m
            fat = [v+m.normalized()*.006 if m.length > 1e-9 else v for v, m in zip(vs, fat)]
            a = np.array(vs)
            part.append((o.name[len(C.PRE):], BVHTree.FromPolygons(fat, [tuple(k[i] for i in q) for q in fs]), a.min(0)-.007, a.max(0)+.007))
    need(not open_, f'{len(mine())} 个构件都封闭 {open_[:6]}')
    need(not flat, f'没有零面积面 {flat[:6]}')
    need(not neg, f'每一块体积为正，法线朝外 {neg[:6]}')
    need(not same, f'没有完全重合的面 {same[:6]}')
    LO, HI = np.array([p[2] for p in part]), np.array([p[3] for p in part])
    reach, todo = set(), []
    for i in range(len(part)):                                # 脚下：伸到地面或踩着地面
        x, y = (LO[i][:2]+HI[i][:2])/2
        g = C.ground(float(x), float(y)) if x > G.EDGE else 4.0
        if LO[i][2] < g+.012:
            reach.add(i)
            todo.append(i)
    foot = len(reach)
    while todo:
        i = todo.pop()
        for j in np.nonzero(((LO <= HI[i]) & (HI >= LO[i])).all(1))[0]:
            j = int(j)
            if j not in reach and part[i][1].overlap(part[j][1]):
                reach.add(j)
                todo.append(j)
    miss = [(part[i][0], [round(float(c), 2) for c in (LO[i]+HI[i])/2]) for i in range(len(part)) if i not in reach]
    need(not miss, f'{len(part)} 个零件（落地 {foot}）都连着，没有悬空 {len(miss)} {miss[:6]}')
    save('shape', 构件=len(mine()), 零件=len(part), 三角面=faces)
    raise SystemExit(0)

if job == 'land':
    def rim(objs):
        co, e = [], {}
        for o in objs:
            T = I@o.matrix_world
            c = [tuple(round(x, 3) for x in T@v.co) for v in o.data.vertices]
            for p in o.data.polygons:
                for a, b in zip(p.vertices, list(p.vertices)[1:]+[p.vertices[0]]):
                    e[(c[a], c[b])] = 1
        return {k for k in e if (k[1], k[0]) not in e}
    new = rim([f])
    with bpy.data.libraries.load(str(C.BASE), link=False) as (src, dst):
        dst.objects = [C.FORE, C.RESERVE]
    for o in dst.objects:
        bpy.context.scene.collection.objects.link(o)
    bpy.context.view_layer.update()
    was = rim(dst.objects)
    need(new == was, f'门前铺地外圈 {len(was)} 条边与 0.6.0 逐边相同，没有新缝 {list(new ^ was)[:3]}')
    side = [p for p in f.data.polygons if p.material_index == 1]
    top = [p for p in f.data.polygons if p.material_index == 0]
    need(all(p.normal.z > .9 for p in top) and len(side) > 5, f'{len(top)} 个铺地面都朝上，东边立面 {len(side)} 个')
    V, F, own = soup(lambda o: o.name.startswith('场地_') or o.name.startswith(C.PRE+'慢行道'))
    tree = BVHTree.FromPolygons(V, F)
    down, bad_, step = Vector((0, 0, -1)), [], 0
    hi = 0
    for y in np.arange(G.ENDS[0]+.03, G.ENDS[1]-.03, .23):
        z0 = None
        for x in np.arange(78.05, 97.0, .11):
            p = tree.ray_cast(Vector((x, y, 9)), down)
            if p[0] is None:
                bad_.append((round(x, 2), round(y, 2), '空'))
                continue
            want = C.ground(x, y) if x < G.BANDS[-1] else P.road(y)
            if x < G.BANDS[-1]-.01 and abs(p[0].z-want) > .02:
                bad_.append((round(x, 2), round(y, 2), round(p[0].z-want, 3)))
            if z0 is not None:
                d = abs(p[0].z-z0)
                hi = max(hi, d)
                if d > .02 and abs(x-G.BANDS[-1]) > .12:
                    bad_.append((round(x, 2), round(y, 2), '台阶', round(d, 3)))
            z0 = p[0].z
    need(not bad_, f'铺地和慢行道连续，相邻测点高差 2 cm 以内，与设计标高相差 2 cm 以内，只在路缘石处有一级，最高 {hi:.3f} m {bad_[:4]}')
    save('land', 外圈=len(was), 路缘石=round(hi, 3))
    raise SystemExit(0)

if job == 'route':
    V, F, own = [], [], []
    for o in bpy.data.objects:
        if o.type != 'MESH' or not o.name.startswith((C.PRE, '场地_')):
            continue
        T = I@o.matrix_world
        q = [T@Vector(c) for c in o.bound_box]
        if max(p.x for p in q) < 65 or min(p.x for p in q) > 105 or max(p.y for p in q) < -60 or min(p.y for p in q) > 0:
            continue
        k = len(V)
        V += [T@v.co for v in o.data.vertices]
        for p in o.data.polygons:
            F.append([k+i for i in p.vertices])
            own.append(o.name)
    tree = BVHTree.FromPolygons(V, F)
    down, up = Vector((0, 0, -1)), Vector((0, 0, 1))
    res = {}

    def go(name, line, step=.18, half=.25):
        a = Vector(line[0])
        z = tree.ray_cast(Vector((a.x, a.y, 6.0)), down)[0].z
        bad_, lo, hi, top, wide = [], 99, -99, 99, 9
        for a, b in zip(line, line[1:]):
            a, b = Vector(a), Vector(b)
            u = (b-a).normalized()
            m = max(1, int((b-a).length/.05))
            for i in range(m+1):
                p = a+(b-a)*i/m
                r = tree.ray_cast(Vector((p.x+.0013, p.y+.0007, z+step+.02)), down, 2.)
                if r[0] is None or abs(r[0].z-z) > step:
                    bad_.append(('踏空', round(p.x, 2), round(p.y, 2)))
                    continue
                z = r[0].z
                lo, hi = min(lo, z), max(hi, z)
                w = tree.ray_cast(Vector((p.x, p.y, z+.25)), up, 30)
                if w[0] is not None:
                    top = min(top, w[0].z-z)
                    if w[0].z-z < 2.05:
                        bad_.append(('碰头', round(p.x, 2), round(p.y, 2), own[w[2]]))
                for h in (.2, .45, .9, 1.2, 1.6):
                    d = [tree.ray_cast(Vector((p.x, p.y, z+h)), Vector((-u.y*s, u.x*s, 0)), 3) for s in (-1, 1)]
                    for q in d:
                        if q[0] is not None and q[3] < half:
                            bad_.append(('挡路', round(p.x, 2), round(p.y, 2), h, own[q[2]]))
                    if all(q[0] is not None for q in d):
                        wide = min(wide, d[0][3]+d[1][3])
        res[name] = dict(最低=round(lo+25.6, 2), 最高=round(hi+25.6, 2), 净高=round(top, 2), 最窄=round(wide, 2))
        need(not bad_, f'{name}：{lo+25.6:.2f} 至 {hi+25.6:.2f}，净高 {top:.2f}，最窄 {wide:.2f} m {bad_[:3]}{len(bad_) if bad_ else ""}')
    B = G.BOLLARDS
    y = lambda k: B['y0']+B['step']*(k+.5)
    gap = min((y(k) for k in range(B['n']-1)), key=lambda q: abs(q+22.9))
    for k in range(3):
        m = (G.POSTS[k]+G.POSTS[k+1])/2
        go(f'闸机通道 {k+1}', [(99, gap), (91.5, gap), (84.5, m), (78.6, m), (72, m)])
    go('进广场到门卫门口', [(79.4, -22.9), (77.2, -20.5), (77.2, -16.57), (80.4, -16.57)])
    go('顺慢行道', [(95.1, -51), (95.1, -7)])
    go('南墩外侧', [(91.5, gap), (91.5, -47.0), (77.0, -47.0)])
    r = tree.ray_cast(Vector((79.8, -16.57, 5.2)), Vector((1, 0, 0)), 3)
    need(r[0] is not None and own[r[2]].startswith(C.PRE+'门卫'), f'门卫玻璃门关着，在 x = {r[0].x if r[0] else 0:.2f}')
    wide = 0
    for a, b in ((G.YS+G.REACH-.1, G.WALL['foot'][0]+.1), (G.WALL['foot'][1]-.1, G.POSTS[-1]+.05)):      # 从墩子到矮墙、从矮墙到闸机，竖着看有没有能钻过去的空档
        run = 0
        for q in np.arange(a, b, .01):
            hit = any(tree.ray_cast(Vector((83.0, q, C.ground(82.35, q)+h)), Vector((-1, 0, 0)), 1.4)[0] is not None for h in (.55, 1.2, 1.3))
            run = 0 if hit else run+.01
            wide = max(wide, run)
    need(wide < .45, f'两道伸缩门关着，最宽的空档 {wide:.2f} m，人过不去')
    save('route', 路线=res)
    raise SystemExit(0)

f51 = ROOT/'scripts/audit_campus_0_5_1.py'
t = f51.read_text(encoding='utf-8')
a, b = t.index('ZONE = "'), t.index('\nt = f50')
t = t[:a]+'ZONE = "77.9 <= x <= 96.2 and -52.6 <= y <= -4.9"'+t[b:]
for x, y, n in (("'Zhonghua_Yuhua_0_5_0.blend'", "'Zhonghua_Yuhua_0_6_0.blend'", 1), ("('CC_电梯_食堂', 'CC_红色楼梯')", "('CC_电梯_食堂', 'CC_红色楼梯', 'CC_劳劳亭_', 'CC_西大门_')", 1), ("'Campus_0_5_1', 2)", "'Campus_0_7_0', 2)", 1), ("'Campus_0_2_0', 'Campus_0_5_1')", "'Campus_0_2_0', 'Campus_0_7_0')", 2)):
    assert t.count(x) == n, (x, t.count(x))
    t = t.replace(x, y)
exec(compile(t, 'audit_campus_0_7_0:'+job, 'exec'), {**globals(), '__file__': str(f51)})
