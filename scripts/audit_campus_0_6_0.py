"""全校 0.6.0 验收。各任务互不依赖，可两个进程并行。食堂另用 audit_canteen_0_2_0.py，教学楼另用 audit_teaching_0_2_4.py，对全校文件再跑一遍。

blender -b models/blender/Zhonghua_Yuhua_0_6_0.blend --factory-startup --disable-autoexec --python-exit-code 1 -P scripts/audit_campus_0_6_0.py -- 任务
  ground stream admin walk diff seam teaching mesh field   沿用 audit_campus_0_5_1.py。diff 与 0.5.1 比，只允许花园范围内变化
  keep     与 0.5.1 逐项比：五栋楼、操场构件和主席台不变，场地只有坡地让出花园、新增花园地面
  shape    花园每个构件都是封闭体，没有零面积面，体积为正，没有完全重合的面
  land     花园地面和周围坡地的接缝逐边相同，没有朝下的面，水面高于池底
  route    小路、桥、三处平台、两条上亭踏步和石板路逐点走通：高差、净高、挡路的东西；桥栏和石台的临空边
"""
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'scripts'))
job = sys.argv[-1]
OWN = 'keep', 'shape', 'land', 'route'

if job in OWN:
    t2 = (ROOT/'scripts/audit_campus_0_2_0.py').read_text(encoding='utf-8').split("if job in ('ground', 'stream'):")[0]
    exec(compile(t2.replace('Campus_0_2_0', 'Campus_0_6_0'), 'audit_campus_0_2_0.py', 'exec'))
    import campus_0_6_0 as C
    import laolao_plan_0_6_0 as G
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
    need(not blank, f'花园构件都写了依据、可信度和未核实 {blank[:4]}')
    bpy.ops.wm.open_mainfile(filepath=str(C.BASE))
    old, rest0 = grab(), other()
    for i, n in ((0, 'STREAM'), (1, '行政楼'), (2, '教学楼'), (4, '食堂体育馆')):
        need(old[i] and new[i] == old[i], f'{n} {len(old[i])} 个网格与 0.5.1 逐项相同')
    need(rest == rest0, f'{len(rest0)} 个非网格对象不变')
    cc = sorted(k for k in old[3] if new[3].get(k) != old[3][k])
    add = sorted(new[3].keys()-old[3].keys())
    need(not cc and add and all(n.startswith(C.PRE) for n in add), f'操场、主席台、电梯原有 {len(old[3])} 个构件不变，新增花园构件 {len(add)} 个')
    ch = sorted(k for k in old[5] if new[5].get(k) != old[5][k])
    more = sorted(new[5].keys()-old[5].keys())
    need(ch == [C.BANK] and more == [C.NAME], f'场地原有 {len(old[5])} 个对象里只改 {ch}，新增 {more}')
    need(edited == set(ch) | set(more) | set(add), f'改动和新增的 {len(edited)} 个对象都有复核属性')
    save('keep', 场地变化=ch, 场地新增=more, 花园构件=len(add))
    raise SystemExit(0)

if job == 'shape':
    done, open_, flat, neg, same, faces, inst = {}, [], [], [], [], 0, 0
    for o in mine():
        me = o.data
        inst += sum(len(p.vertices)-2 for p in me.polygons)
        if me.name in done:
            continue
        done[me.name] = o.name
        faces += sum(len(p.vertices)-2 for p in me.polygons)
        co = np.empty(len(me.vertices)*3)
        me.vertices.foreach_get('co', co)
        co = co.reshape(-1, 3)
        e = {}
        for p in me.polygons:
            v = list(p.vertices)
            for a, b in zip(v, v[1:]+v[:1]):
                e[(a, b)] = e.get((a, b), 0)+1
        bad_ = [k for k, n in e.items() if n != 1 or e.get((k[1], k[0]), 0) != 1]
        if bad_:
            open_.append((o.name, len(bad_)))
        z = sum(p.area < 1e-8 for p in me.polygons)
        if z:
            flat.append((o.name, z))
        parent = list(range(len(co)))                         # 分块求体积

        def root(i):
            while parent[i] != i:
                parent[i] = parent[parent[i]]
                i = parent[i]
            return i
        for a, b in e:
            parent[root(a)] = root(b)
        vol = {}
        for p in me.polygons:
            v = p.vertices
            c = co[v[0]]
            for i in range(1, len(v)-1):
                r = root(v[0])
                vol[r] = vol.get(r, 0)+np.dot(c-co[r], np.cross(co[v[i]]-co[r], co[v[i+1]]-co[r]))/6
        n = sum(q <= 0 for q in vol.values())
        if n:
            neg.append((o.name, n, len(vol)))
        seen = {}
        for p in me.polygons:
            k = tuple(sorted(tuple(np.round(co[i], 4)) for i in p.vertices))
            seen[k] = seen.get(k, 0)+1
        n = sum(q > 1 for q in seen.values())
        if n:
            same.append((o.name, n))
    need(not open_, f'{len(done)} 份网格都封闭 {open_[:6]}')
    need(not flat, f'没有零面积面 {flat[:6]}')
    need(not neg, f'每一块体积为正，法线朝外 {neg[:6]}')
    need(not same, f'没有完全重合的面 {same[:6]}')
    # 悬空：一组构件拆成零件，互相距离 6 mm 以内算连着，每一块都要连到脚下
    loose = {}
    for tag, names in (('亭子', ('亭_瓦顶', '亭_木构', '亭_柱础', '亭_匾额楹联', '石台')), ('桥', ('桥_桥面与桩', '桥_木栏杆')), ('平台', ('平台_北岸与西侧木平台', '平台_木桩铁链和救生圈')), ('人防口', ('人防口_墙和踏步', '人防口_花架栏杆')), ('桌椅', ('露台_木地板', '露台_桌椅'))):
        part = []
        for n in names:
            o = bpy.data.objects[C.PRE+n]
            T = I@o.matrix_world
            co = [T@v.co for v in o.data.vertices]
            up_ = list(range(len(co)))

            def root(i):
                while up_[i] != i:
                    up_[i] = up_[up_[i]]
                    i = up_[i]
                return i
            for p in o.data.polygons:
                for i in p.vertices[1:]:
                    up_[root(i)] = root(p.vertices[0])
            group = {}
            for p in o.data.polygons:
                group.setdefault(root(p.vertices[0]), []).append(tuple(p.vertices))
            for fs in group.values():
                ids = sorted({i for q in fs for i in q})
                k = {i: j for j, i in enumerate(ids)}
                vs = [co[i] for i in ids]
                fat = [Vector() for _ in ids]                 # 沿法线胖 6 mm
                for q in fs:
                    m = (vs[k[q[1]]]-vs[k[q[0]]]).cross(vs[k[q[2]]]-vs[k[q[0]]])
                    m = m.normalized() if m.length > 1e-12 else Vector()
                    for i in q:
                        fat[k[i]] += m
                fat = [v+m.normalized()*.006 if m.length > 1e-9 else v for v, m in zip(vs, fat)]
                fs = [tuple(k[i] for i in q) for q in fs]
                lo = np.array([min(v[i] for v in vs) for i in range(3)])-.007
                hi = np.array([max(v[i] for v in vs) for i in range(3)])+.007
                part.append((n, vs, BVHTree.FromPolygons(fat, fs), lo, hi))
        LO, HI = np.array([p[3] for p in part]), np.array([p[4] for p in part])
        big = max(range(len(part)), key=lambda i: np.prod(HI[i][:2]-LO[i][:2]) if part[i][0] in ('石台', '桥_桥面与桩', '人防口_墙和踏步', '露台_木地板', '平台_北岸与西侧木平台') else 0)
        reach, todo = {big}, [big]
        if tag in ('桥', '平台'):                              # 桩、木桩直接立在池底或地面，都算脚下
            for i in range(len(part)):
                if LO[i][2] < G.DECK-.6 or (part[i][0].startswith('平台_木桩') and HI[i][2]-LO[i][2] < .16 and LO[i][2] < G.DECK):
                    reach.add(i)
                    todo.append(i)
        while todo:
            i = todo.pop()
            for j in np.nonzero(((LO <= HI[i]) & (HI >= LO[i])).all(1))[0]:
                j = int(j)
                if j not in reach and part[i][2].overlap(part[j][2]):
                    reach.add(j)
                    todo.append(j)
        miss = [(part[i][0], [round(float(c), 2) for c in (LO[i]+HI[i])/2]) for i in range(len(part)) if i not in reach]
        need(not miss, f'{tag} {len(part)} 个零件都连着，没有悬空 {len(miss)} {miss[:5]}')
        loose[tag] = len(part)
    save('shape', 构件=len(mine()), 网格=len(done), 三角面=faces, 含重复三角面=inst)
    raise SystemExit(0)

if job == 'land':
    g, b = bpy.data.objects[C.NAME], bpy.data.objects[C.BANK]
    need(g.matrix_world == b.matrix_world, '花园地面与坡地用同一个变换')

    def rim(o):
        co = [tuple(round(c, 5) for c in v.co) for v in o.data.vertices]
        e = {(co[a], co[b]) for p in o.data.polygons for a, b in zip(p.vertices, list(p.vertices)[1:]+[p.vertices[0]])}
        return {k for k in e if (k[1], k[0]) not in e}
    old = rim(g)
    out = rim(b)
    hang = [k for k in old if (k[1], k[0]) not in out]
    with bpy.data.libraries.load(str(C.BASE), link=False) as (src, dst):
        dst.objects = [C.BANK]
    was = rim(dst.objects[0])
    free = [k for k in hang if k not in was]                  # 原来就是坡地的外边，不算新缝
    need(not free, f'花园外圈 {len(old)} 条边：{len(old)-len(hang)} 条与坡地相接，{len(hang)-len(free)} 条是坡地原来的外边，没有新缝 {free[:2]}')
    need(all(p.normal.z > 1e-3 for p in g.data.polygons), f'{len(g.data.polygons)} 个地面都朝上')
    V, F, _ = soup(lambda o: o.name == C.NAME)
    tree = BVHTree.FromPolygons(V, F)
    down = Vector((0, 0, -1))
    dep = []
    for ring, w in ((G.smooth(G.POND, .4), G.WATER), (G.smooth(G.CASCADE, .4), G.UPPER)):
        x0, x1, y0, y1 = min(p[0] for p in ring), max(p[0] for p in ring), min(p[1] for p in ring), max(p[1] for p in ring)
        inner = G.offset(ring, -.40)
        for x in np.arange(x0, x1, .31):
            for y in np.arange(y0, y1, .31):
                if G.inside((x, y), inner):
                    dep.append(w-tree.ray_cast(Vector((x, y, 20)), down)[0].z)
        for p in ring:                                        # 池边高过水面，水不外溢
            z = tree.ray_cast(Vector((p[0], p[1], 20)), down)[0]
            if z is None or z.z < w+.12:
                dep.append(-9)
    need(min(dep) > .02, f'水面都高于池底、低于池边，水深 {min(dep):.2f} 至 {max(dep):.2f} m')
    save('land', 外圈=len(old), 水深=[round(min(dep), 3), round(max(dep), 3)])
    raise SystemExit(0)

if job == 'route':
    keep = lambda o: o.name.startswith((C.PRE, '场地_')) and not o.name.startswith(C.PRE+'大池') and '水面' not in o.name and '水帘' not in o.name
    V, F, own = [], [], []
    for o in bpy.data.objects:
        if o.type != 'MESH' or not keep(o) and not o.name.startswith('ST_外立面_北面') and not (o.name.startswith('ST_1F') and '柱' in o.name):
            continue
        T = I@o.matrix_world
        q = [T@Vector(c) for c in o.bound_box]
        if max(p.x for p in q) < 5 or min(p.x for p in q) > 95 or max(p.y for p in q) < 60:
            continue
        k = len(V)
        V += [T@v.co for v in o.data.vertices]
        for p in o.data.polygons:
            F.append([k+i for i in p.vertices])
            own.append(o.name)
    tree = BVHTree.FromPolygons(V, F)
    down, up = Vector((0, 0, -1)), Vector((0, 0, 1))
    res = {}

    def go(name, line, z0, step=.20, head=2.05, half=.24, ends=None):
        """从 z0 出发沿线走，脚下每 5 cm 找一次地面，上下不超过 step。"""
        z, bad_, hi, lo, top, steps = z0, [], -99, 99, 99, 0
        for a, b in zip(line, line[1:]):
            a, b = Vector(a[:2]), Vector(b[:2])
            m = max(1, int((b-a).length/.05))
            u = (b-a).normalized()
            for i in range(m+1):
                p = a+(b-a)*i/m
                r = max((tree.ray_cast(Vector((p.x+dx, p.y+dy, z+step+.02)), down, 2.) for dx, dy in ((.0013, .0007), (.017, -.011), (-.013, .019))), key=lambda q: q[0].z if q[0] else -99)      # 板缝里会漏
                if r[0] is None or z-r[0].z > step+.005:
                    bad_.append(('踏空', round(p.x, 2), round(p.y, 2), r[0] and round(r[0].z-z, 2)))
                    if r[0] is None:
                        continue
                if abs(r[0].z-z) > .04:
                    steps += 1
                z = r[0].z
                hi, lo = max(hi, z), min(lo, z)
                w = tree.ray_cast(Vector((p.x, p.y, z+.25)), up, 30)
                if w[0] is not None and w[0].z-z < head:
                    bad_.append(('碰头', round(p.x, 2), round(p.y, 2), round(w[0].z-z, 2), own[w[2]]))
                elif w[0] is not None:
                    top = min(top, w[0].z-z)
                for h in (.45, .9, 1.5):
                    for s in (-1, 1):
                        w = tree.ray_cast(Vector((p.x, p.y, z+h)), Vector((-u.y*s, u.x*s, 0)), half)
                        if w[0] is not None:
                            bad_.append(('挡路', round(p.x, 2), round(p.y, 2), h, own[w[2]]))
        if ends is not None and abs(z-ends) > .06:
            bad_.append(('终点标高', round(z, 2), ends))
        res[name] = dict(最低=round(lo+25.6, 2), 最高=round(hi+25.6, 2), 踏步=steps)
        need(not bad_, f'{name}：{lo+25.6:.2f} 至 {hi+25.6:.2f}，上下 {steps} 次 {bad_[:3]}{len(bad_) if bad_ else ""}')
        return z
    ground = lambda x, y: tree.ray_cast(Vector((x+.0013, y+.0007, 6.2)), down)[0].z
    curve = lambda r: G.smooth(r, .4, closed=False)
    main = curve(G.LANES[0][:-1])
    go('北面和西面小路', main, ground(*main[0]))
    s = curve(G.LANES[3][:-1])
    go('桥南端到车道', s, ground(*s[0]))
    w = [(20.2, 98.0), (21.0, 96.95), *G.BRIDGE[1:3], (35.0, 83.36), (35.3, 82.4), (35.7, 81.9)]
    go('过桥', w, ground(*w[0]), half=.40)
    w = [(15.6, 91.2), (18.0, 90.75), (20.9, 90.7)]
    go('到西侧木平台', w, ground(*w[0]), ends=G.DECK)
    w = [(51.65, 98.9), (52.2, 95.4), (52.0, 93.2)]
    go('到北岸木平台', w, ground(*w[0]), ends=G.DECK)
    w = [(37.4, 98.3), (34.6, 96.4)]
    go('到桥头小方石平台', w, ground(*w[0]))
    for key, f in G.FLIGHTS.items():
        line = G.smooth(f['line'], .1, closed=False)
        inside = G.own(-1.9, 4.2) if key == '西北' else G.own(1.7, 2.95)
        z = go(f'{key}踏步下亭', [G.own(0, 3.2), inside, *line], G.TERRACE, half=.30)
        res[key+'踏步脚'] = round(z+25.6, 2)
    go('亭内', [G.own(0, 3.2), G.own(0, 0), G.own(0, -.9)], G.TERRACE, ends=G.TERRACE)
    s = curve(G.SLABS[0][:-1])
    go('石板路到车道', s, ground(*s[0])+.03)
    e = curve(G.EAST[:-1])
    go('东南小路', e, ground(*e[0]))
    go('车道到露台', [(59.0, 74.0), (62.0, 74.0), (63.4, 74.0), (66, 77.4), (74, 77.4)], 4.0, ends=G.TERRACE_DECK['z'])
    miss = []                                                 # 临空边
    for h in (1, -1):
        s = C.side(G.BRIDGE, h*(G.BRIDGE_W/2-.45))
        for a, b in zip(s, s[1:]):
            a, b = Vector(a), Vector(b)
            u = (b-a).normalized()
            for i in range(3, int((b-a).length/.1)-3):
                p = a+u*i*.1
                d = Vector((-u.y*h, u.x*h, 0))
                if all(tree.ray_cast(Vector((p.x, p.y, G.DECK+q)), d, .7)[0] is None for q in np.arange(1.0, 1.1, .01)):
                    miss.append((round(p.x, 1), round(p.y, 1)))
    need(not miss, f'桥两侧栏杆连续，高 1.08 m {miss[:3]}')
    x0, x1, y0, y1 = G.SLAB
    gap = []
    for k in range(4):                                        # 亭子四面有美人靠，北面留口
        d = Vector((0, 1)) if k == 0 else [None, Vector((-1, 0)), Vector((0, -1)), Vector((1, 0))][k]
        for i in range(-13, 14):
            t = i*.1
            if k == 0 and abs(t) < .62:
                continue
            p = Vector((t, 0)) if d.x == 0 else Vector((0, t))
            a, b = Vector(G.own(*p)), Vector(G.own(*(p+d)))
            if all(tree.ray_cast(Vector((a.x, a.y, G.TERRACE+q)), Vector((*(b-a), 0)).normalized(), 2.2)[0] is None for q in np.arange(.9, 1.0, .01)):
                gap.append((k, round(t, 1)))
    need(not gap, f'亭子四面靠背栏连续，北面留 1.12 m 口 {gap[:3]}')
    save('route', 路线=res)
    raise SystemExit(0)

f51 = ROOT/'scripts/audit_campus_0_5_1.py'
t = f51.read_text(encoding='utf-8')
a, b = t.index('ZONE = "'), t.index('\nt = f50')
t = t[:a]+'ZONE = "9.0 <= x <= 97.0 and 73.5 <= y <= 113.0"'+t[b:]
for x, y, n in (("'Zhonghua_Yuhua_0_5_0.blend'", "'Zhonghua_Yuhua_0_5_1.blend'", 1), ("('CC_电梯_食堂', 'CC_红色楼梯')", "('CC_电梯_食堂', 'CC_红色楼梯', 'CC_劳劳亭_')", 1), ("'Campus_0_5_1', 2)", "'Campus_0_6_0', 2)", 1), ("'Campus_0_2_0', 'Campus_0_5_1')", "'Campus_0_2_0', 'Campus_0_6_0')", 2)):
    assert t.count(x) == n, (x, t.count(x))
    t = t.replace(x, y)
exec(compile(t, 'audit_campus_0_6_0:'+job, 'exec'), {**globals(), '__file__': str(f51)})
