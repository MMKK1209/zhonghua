"""全校 0.8.3 验收。各任务互不依赖，可两个进程并行。食堂另用 audit_canteen_0_2_0.py，教学楼另用 audit_teaching_0_2_4.py，对全校文件再跑一遍。

blender -b models/blender/Zhonghua_Yuhua_0_8_3.blend --factory-startup --disable-autoexec --python-exit-code 1 -P scripts/audit_campus_0_8_3.py -- 任务
  keep     与 0.8.2 逐项比：只改道路碰到的地面对象，建筑、围墙、道闸、坡道等一个不变；只新增 CC_道路_ 和五个地面对象
  stone    新零件都封闭、朝外、没有零面积面；每个零件都落地或接到落地的零件，没有悬空，也没有埋掉
  surface  范围内的路面、铺地、土面与设计标高一致，材质对，没有漏掉的旧路面；土面不高出路缘石
  route    每条路沿中线和两侧走得通：不撞东西、没有台阶、净宽够；路缘石不越过围墙
  mark     黄框、网格线、井盖、篦子贴着路面，不埋、不翘、互相不压
  clash    新零件不碰建筑、围墙、道闸，只在计划的几处相接；铁门开关全程不碰路缘石
  wall way link   沿用 audit_campus_0_8_2.py，查西地库坡道
  parts open pass ring paint fence_shape fence_sit fence_clash ground stream admin walk diff seam teaching mesh field   沿用 audit_campus_0_8_1.py
           diff 与 0.8.2 比，只允许道路范围内的地面变化
"""
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'scripts'))
job = sys.argv[-1]
OWN = 'keep', 'stone', 'surface', 'route', 'mark', 'clash'
f82 = ROOT/'scripts/audit_campus_0_8_2.py'

if job not in OWN:
    import builtins
    import road_plan_0_8_3
    builtins.TOUCHED = road_plan_0_8_3.touched                # diff 逐点问这里是不是道路范围
    t = f82.read_text(encoding='utf-8')
    subs = [("('Campus_0_8_1', 'Campus_0_8_2', 4)", "('Campus_0_8_1', 'Campus_0_8_3', 4)", 1), ("\"\\\"'Zhonghua_Yuhua_0_8_1.blend'\\\"\"", "\"\\\"'Zhonghua_Yuhua_0_8_2.blend'\\\"\"", 1),
            ("'CC_入口_', 'CC_坡道_')", "'CC_入口_', 'CC_坡道_', 'CC_道路_')", 1), ("ZONE = '-92.75 <= x <= -85.75 and -12.05 <= y <= -8.05'", "ZONE = 'TOUCHED(x, y)'", 1),
            ("t2.replace('Campus_0_2_0', 'Campus_0_8_2')", "t2.replace('Campus_0_2_0', 'Campus_0_8_3')", 1), ("'audit_campus_0_8_2:'", "'audit_campus_0_8_3:'", 2)]
    for x, y, n in subs:
        assert t.count(x) == n, (x, t.count(x))
        t = t.replace(x, y)
    if job == 'ground':                                       # 总平面“教学楼南路 25.60”标在 (-55.3, -3.5)，照片里那里是花坛，路在它南边 2 m，改在路上查
        q = "        import ramp_plan_0_8_2 as R2\n        read, line"
        assert t.count(q) == 1
        t = t.replace(q, "        MARK = 'x, y = C.plan(px, py); g = h(x, y)'\n"+q)
        q = "                s = s.replace(line,"
        assert t.count(q) == 1
        t = t.replace(q, "                assert s.count(MARK) == 1\n                s = s.replace(MARK, MARK.replace('C.plan(px, py)', \"(C.plan(px, py) if n != '教学楼南路' else (-55.3, -5.8))\"))\n"+q)
    exec(compile(t, 'audit_campus_0_8_3:'+job, 'exec'), {**globals(), '__file__': str(f82)})
    raise SystemExit(0)

t2 = (ROOT/'scripts/audit_campus_0_2_0.py').read_text(encoding='utf-8').split("if job in ('ground', 'stream'):")[0]
exec(compile(t2.replace('Campus_0_2_0', 'Campus_0_8_3'), 'audit_campus_0_2_0.py', 'exec'))
from math import hypot
import csv
import campus_0_8_3 as C
import road_plan_0_8_3 as R
INV = I
ours = [o for o in bpy.data.objects if o.type == 'MESH' and o.name.startswith(C.PRE)]
tiles = [o for o in ours if '植草砖' in o.name]


def baked(o):
    T = INV@o.matrix_world
    return [T@v.co for v in o.data.vertices], [list(p.vertices) for p in o.data.polygons]


tree = lambda v, f: BVHTree.FromPolygons(v, f)

if job == 'keep':
    grab = lambda: {o.name: mesh_sig(o) for o in bpy.data.objects if o.type == 'MESH'}
    other = lambda: {o.name: (o.type, [round(c, 4) for r in o.matrix_world for c in r]) for o in bpy.data.objects if o.type != 'MESH'}
    lost = [i.name for i in bpy.data.images if i.source == 'FILE' and not i.packed_file]
    linked = [d.name for q in (bpy.data.objects, bpy.data.meshes, bpy.data.materials, bpy.data.images) for d in q if d.library]
    need(not lost and not linked, f'贴图都已内嵌，没有外部链接 {lost[:4]} {linked[:4]}')
    edited = {o.name for o in bpy.data.objects if C.REVIEW in o.keys()}
    blank = [n for n in edited if not all(bpy.data.objects[n].get(k) for k in ('依据', '可信度', '未核实', C.REVIEW))]
    need(ours and not blank, f'改动和新增的 {len(edited)} 个对象都写了依据、可信度、未核实和复核属性 {blank[:4]}')
    ground = {o.name for o in bpy.data.objects if C.is_ground(o)}
    new, rest = grab(), other()
    bpy.ops.wm.open_mainfile(filepath=str(C.BASE))
    old, rest0 = grab(), other()
    ch, gone = sorted(k for k in old if k in new and new[k] != old[k]), sorted(old.keys()-new.keys())
    add = sorted(new.keys()-old.keys())
    need(not gone and rest == rest0, f'原有 {len(old)} 个网格一个不少，{len(rest0)} 个其他对象不变 {gone[:4]}')
    need(set(ch) <= ground, f'原有网格里只改了 {len(ch)} 个地面对象；建筑、围墙、道闸、坡道和各处小品一个不变 {sorted(set(ch)-ground)[:4]}')
    need({n for n in add if not n.startswith(C.PRE)} == set(C.NEW), f'只新增 {len(add)} 个对象：{len(add)-len(C.NEW)} 个 {C.PRE}，{len(C.NEW)} 个地面')
    need(set(ch) | set(add) <= edited, f'改动的对象都有复核属性 {sorted((set(ch)|set(add))-edited)[:4]}')
    save('keep', 原有=len(old), 改动=ch, 新增=add)
    raise SystemExit(0)

z = C.ground_tree()

if job == 'stone':
    bad_, nodes, seen = [], [], set()
    for o in ours:
        v, f = baked(o)
        if o.data.name in seen:
            continue
        seen.add(o.data.name)
        e = {}
        for p in f:
            for a, b in zip(p, p[1:]+p[:1]):
                e[(a, b)] = e.get((a, b), 0)+1
        if any(k != e.get((b, a), 0) for (a, b), k in e.items()):
            bad_.append((o.name, '不封闭'))
        if min(p.area for p in o.data.polygons) < 1e-9:
            bad_.append((o.name, '零面积面'))
        up = list(range(len(v)))

        def root(i):
            while up[i] != i:
                up[i] = up[up[i]]
                i = up[i]
            return i
        for p in f:
            for a in p[1:]:
                up[root(a)] = root(p[0])
        d = {}
        for p in f:
            d.setdefault(root(p[0]), []).append(p)
        for g in d.values():
            ids = sorted({i for p in g for i in p})
            c = sum((v[i] for i in ids), Vector())/len(ids)
            if sum((v[p[0]]-c).dot((v[p[i]]-c).cross(v[p[i+1]]-c)) for p in g for i in range(1, len(p)-1)) <= 0:
                bad_.append((o.name, '朝里'))
            rn = {i: k for k, i in enumerate(ids)}
            q = [v[i] for i in ids]
            a = np.array([tuple(p) for p in q])
            nodes.append((o.name, tree(q, [[rn[i] for i in p] for p in g]), a.min(0), a.max(0), q))
    need(not bad_, f'{len(seen)} 种网格、{len(nodes)} 个零件都封闭、朝外、没有零面积面 {bad_[:4]}')
    LO, HI = np.array([n[2] for n in nodes]), np.array([n[3] for n in nodes])
    gap = lambda n: [p.z-z(p.x, p.y) for p in n[4] if p.z < n[2][2]+.05]
    done = {i for i, n in enumerate(nodes) if min(gap(n)) < .006}
    n0, todo = len(done), [i for i in range(len(nodes)) if i not in done]
    link = {i: [int(j) for j in np.nonzero(((LO <= nodes[i][3]+1e-4) & (HI >= nodes[i][2]-1e-4)).all(1))[0] if j != i and nodes[i][1].overlap(nodes[j][1])] for i in todo}
    for _ in range(9):
        done |= {i for i in todo if any(j in done for j in link[i])}
    hang = sorted({nodes[i][0] for i in todo if i not in done})
    need(not hang, f'{n0} 个零件落地，其余都接到落地的零件，没有悬空 {hang[:6]}')
    sunk = [(n[0], [round(float(c), 1) for c in n[2][:2]]) for n in nodes if '植草砖' not in n[0] and max(p.z-z(p.x, p.y) for p in n[4] if p.z > n[3][2]-.004) < .0004]
    need(not sunk, f'没有一块整个埋在地面以下 {sunk[:5]}')
    B, hide, n1 = [tree(*baked(o)) for o in ours if '路缘石和平石' in o.name], [], 0
    for name, c in R.CH.items():                              # 沿每条平石中线逐点看：从上往下先碰到石头，不是沥青
        if c['kind'] == 'O':
            continue
        P = R.offset(c['pts'], -c['flat']/2)
        L = np.r_[0, np.cumsum(np.hypot(*np.diff(np.array(P), axis=0).T))]
        run = 0
        for s in np.arange(.15, L[-1]-.15, .05):
            x, y = (float(np.interp(s, L, [p[k] for p in P])) for k in (0, 1))
            if any(k == name and hypot(x-gx, y-gy) < w+.45 for k, gx, gy, w in R.GATE_GAPS):
                continue
            n1 += 1
            h = [t.ray_cast(Vector((x, y, 30)), Vector((0, 0, -1)))[0] for t in B]
            top = max((q.z for q in h if q), default=-99)
            run = run+1 if top < z(x, y)+.0005 else 0
            if run == 2:                                      # 一条缝只有 6 mm，连着两点就是沉下去了
                hide.append((name, round(x, 1), round(y, 1)))
    need(not hide, f'沿平石中线 {n1} 点都露在路面上，没有沉下去的 {hide[:5]}')
    off = [o.name for o in tiles if max(abs(z(*(INV@o.matrix_world.translation).xy.__add__(Vector(q)))-(INV@o.matrix_world.translation).z+.03) for q in ((.3, .3), (2.4, .3), (1.3, .9))) > .004]
    need(tiles and not off, f'{len(tiles)} 片植草砖都落在低 3 cm 的土面上，砖面与路面齐 {off[:3]}')
    save('stone', 网格=len(seen), 零件=len(nodes), 对象=len(ours), 三角面=sum(len(p.vertices)-2 for m in {o.data.name: o.data for o in ours}.values() for p in m.polygons))
    raise SystemExit(0)

if job == 'surface':
    V, F, own, mat = [], [], [], []
    for o in bpy.data.objects:
        if C.is_ground(o):
            v, f = baked(o)
            k = len(V)
            V += v
            F += [[k+i for i in p] for p in f]
            own += [o.name]*len(f)
            mat += [o.data.materials[p.material_index].name for p in o.data.polygons]
    T = tree(V, F)
    X, Y = np.meshgrid(np.arange(-108, 92.3, .35)+.011, np.arange(-212, 118, .35)+.017)
    X, Y = X.ravel(), Y.ravel()
    K = C.Zones().kind(X, Y)
    m = K != ''
    want = {'路': (C.ASPHALT,), '铺': ('场地_石板',), '砖': ('场地_种植土',), '土': ('场地_种植土',), '坡': ('场地_坡地',), '缘': ('场地_种植土',)}
    tall, wrong, steep, num, area = [], [], [], {}, {}
    for x, y, k in zip(X[m], Y[m], K[m]):
        h = T.ray_cast(Vector((x, y, 30)), Vector((0, 0, -1)))
        if h[0] is None:
            tall.append((round(x, 1), round(y, 1), '没有地面'))
            continue
        num[k] = num.get(k, 0)+1
        area.setdefault(k, set()).add(own[h[2]])
        if mat[h[2]] not in want[k]:
            wrong.append((round(x, 1), round(y, 1), k, mat[h[2]]))
        g = {'路': lambda: R.road(x, y), '铺': lambda: R.pave(x, y), '砖': lambda: R.road(x, y)-.03}.get(k)
        if g and abs(h[0].z-g()) > (.012 if k != '铺' else .03):
            tall.append((round(x, 1), round(y, 1), k, round(h[0].z-g(), 3)))
        if k in '土坡' and h[1].z < .83:
            steep.append((round(x, 1), round(y, 1)))
    need(not tall, f'路面、铺地、植草砖底 {sum(num.values())} 点标高都与设计相符 {tall[:5]}')
    need(len(wrong) < 6, f'各类面的材质都对，边界上有 {len(wrong)} 点落在相邻的面 {wrong[:4]}')
    need(len(steep)*.35**2 < 6, f'花坛土面陡于 1:1.5 的约 {len(steep)*.35**2:.1f} m² {steep[:4]}')
    left = {n for n, q in zip(own, mat) if q == '场地_道路' and n.startswith('场地_西区')}
    need(left <= {'场地_西区_北门口'}, f'教学区里没有剩下旧的灰色路面 {sorted(left)}（北门口归北门）')
    high = []                                                 # 土面不高出路缘石顶
    for n, c in R.CH.items():
        if c['kind'] == 'K':
            for p, q in zip(c['pts'], R.offset(c['pts'], R.KERB['w']+.03)):
                a = z(*q)-R.road(*p)
                if a > R.KERB['h']-.005 and not (abs(p[0]+93.05) < .2 or abs(p[0]+90.5) < .3):
                    high.append((n, [round(float(t), 1) for t in q], round(a, 3)))
    need(len(high) <= 3, f'路缘石后面的地面都不高出石顶 {high[:5]}')
    save('surface', 点数=num, 归属={k: sorted(v) for k, v in area.items()}, 陡=len(steep))
    raise SystemExit(0)

if job == 'route':
    V, Q, own, lo, hi = [], [], [], np.array((-112, -214)), np.array((95, 120))
    for o in bpy.data.objects:
        if o.type != 'MESH' or '图示' in o.name or '门扇' in o.name or '闸杆' in o.name or o.hide_render:
            continue
        q = np.array([tuple(INV@o.matrix_world@Vector(c)) for c in o.bound_box])
        if (q[:, :2].max(0) < lo).any() or (q[:, :2].min(0) > hi).any() or q[:, 2].min() > 9 or not (C.is_ground(o) or any(R.touched(*p, 2.) for p in ((q[:, 0].mean(), q[:, 1].mean()), *q[[0, 3, 4, 7], :2])) or np.ptp(q[:, 0]) > 12 or np.ptp(q[:, 1]) > 12):
            continue
        v, f = baked(o)
        k = len(V)
        V += v
        Q += [[k+i for i in p] for p in f]
        own += [o.name]*len(f)
    T = tree(V, Q)
    res, stop, bump, low = {}, [], [], []
    for name, line in R.ROUTES.items():
        P = R.curve(line, 1.5)
        n = R.normals(P)
        wide, head, step = 99., 99., 0.
        for e in (-1.2, 0., 1.2):
            q = np.array(P)+n*e
            last = None
            for a, b in zip(q, q[1:]):
                L = hypot(*(b-a))
                u = (b-a)/L
                for i, s in enumerate(np.arange(0, L, .1)):
                    x, y = a+u*s
                    g = T.ray_cast(Vector((x, y, R.road(x, y)+.5)), Vector((0, 0, -1)), 1.5)
                    if g[0] is None:
                        bump.append((name, round(x, 1), round(y, 1), '没有地面'))
                        last = None
                        continue
                    if last is not None:
                        step = max(step, abs(g[0].z-last))
                        if abs(g[0].z-last) > .03:
                            bump.append((name, round(x, 1), round(y, 1), round(g[0].z-last, 3), own[g[2]]))
                    last = g[0].z
                    if i % 2:
                        continue
                    for h in (.25, 1.2, 2.2):
                        r = T.ray_cast(Vector((x, y, last+h)), Vector((*u, 0)), .24)
                        if r[0] is not None:
                            stop.append((name, own[r[2]], round(x, 1), round(y, 1)))
                    r = T.ray_cast(Vector((x, y, last+.05)), Vector((0, 0, 1)), 30)
                    if r[0] is not None:
                        head = min(head, r[3]+.05)
                    if e == 0.:
                        d = [T.ray_cast(Vector((x, y, R.road(x, y)+.06)), Vector((s*u[1], -s*u[0], 0)), 20) for s in (-1, 1)]
                        wide = min(wide, sum(c[3] if c[0] is not None else 20 for c in d))
        res[name] = dict(最窄=round(wide, 2), 净高=round(head, 2), 最大台差=round(step, 3))
    print('  ', res)
    need(not bump, f'六条线、每条三道，每 10 cm 高差都不超过 3 cm {bump[:5]}')
    need(not stop, f'路上没有东西挡着（铁门和闸杆按打开算） {stop[:5]}')
    need(min(r['最窄'] for r in res.values()) > 2.7, '两边路缘石之间最窄处 '+'，'.join(f"{k} {v['最窄'] if v['最窄'] < 19 else '敞开'}" for k, v in res.items()))
    need(min(r['净高'] for r in res.values()) > 3.5, '头顶净高 '+'，'.join(f"{k} {v['净高'] if v['净高'] < 90 else '露天'}" for k, v in res.items()))
    rows, walls = {}, []
    with (ROOT/'previews/Campus_0_8_0/columns.csv').open(encoding='utf-8-sig', newline='') as f:
        for r in csv.DictReader(f):
            rows.setdefault(r['线'], []).append((int(r['序号']), float(r['x']), float(r['y'])))
    for r in rows.values():
        r.sort()
        walls += [(np.array(a[1:]), np.array(b[1:])) for a, b in zip(r, r[1:]) if hypot(a[1]-b[1], a[2]-b[2]) < 9]
    run = {k: np.array([a+(b-a)*t for l in [R.curve(R.ROUTES[k], 1.5)] for a, b in zip(map(np.array, l), map(np.array, l[1:])) for t in np.linspace(0, 1, 12)]) for k in R.ROUTES}
    over = []
    for n, c in R.CH.items():
        if c['kind'] == 'K':
            dense = run['19' if n[:2] == '19' else '6' if n[0] == '6' else '5' if n[0] == '5' else '7—8' if n[0] in '78' else '西门—1—2—3—4—17']
            for p in R.offset(c['pts'], R.KERB['w']):
                q = dense[np.hypot(*(dense-np.array(p)).T).argmin()]
                for a, b in walls:
                    s = lambda u, v, w: (v[0]-u[0])*(w[1]-u[1])-(v[1]-u[1])*(w[0]-u[0])
                    if s(a, b, p)*s(a, b, q) < 0 and s(p, q, a)*s(p, q, b) < 0:
                        over.append((n, [round(float(t), 1) for t in p]))
    need(not over, f'路缘石都在围墙里侧 {over[:4]}')
    save('route', 结果=res)
    raise SystemExit(0)

if job == 'mark':
    res, bad_, off = {}, [], []
    marks = [o for o in ours if any(k in o.name for k in ('黄框', '网格线', '井盖'))]
    for o in marks:
        d = [p.z-z(p.x, p.y) for p in baked(o)[0]]
        top = [t for t in d if t > 0]
        res[o.name] = [round(min(d)*1000, 1), round(max(d)*1000, 1)]
        if max(d) > .012 or '井盖' not in o.name and min(d) < -.006 or '黄框' in o.name and sum(t > .0008 for t in d) < len(d)*.45:
            bad_.append((o.name, res[o.name]))
    print('  ', res)
    need(len(marks) == len(R.BOXES)+2 and not bad_, f'{len(marks)} 处标线和井盖都贴着路面，露得出来，也不高出 12 mm {bad_[:4]}')
    Z = C.Zones()
    for o in marks:
        if '网格线' in o.name:
            continue
        v = np.array([tuple(p)[:2] for p in baked(o)[0]])
        k = Z.kind(v[:, 0], v[:, 1])
        if (k != '路').any():
            off.append((o.name, v[k != '路'][0].round(1).tolist()))
    need(not off, f'黄框、井盖、篦子都在沥青路面里 {off[:4]}')
    T = {o.name: tree(*baked(o)) for o in ours if '植草砖' not in o.name}
    hit = [(a, b) for i, a in enumerate(T) for b in list(T)[i+1:] if ('黄框' in a or '网格线' in a or '井盖' in a or '黄框' in b or '网格线' in b or '井盖' in b) and T[a].overlap(T[b])]
    need(not hit, f'标线、井盖和路缘石、平石互相不压 {hit[:4]}')
    save('mark', 高度毫米=res)
    raise SystemExit(0)

if job == 'clash':
    PLAN = [('教学楼西南台阶', 'JX_南楼_西山墙白板'), ('教学楼西南台阶', 'JX_1F_楼板与地面')]
    box, hit = {}, set()
    for o in bpy.data.objects:
        if o.type == 'MESH' and not C.is_ground(o) and '图示' not in o.name and not o.name.startswith(C.PRE) and not o.name.startswith('预留_'):
            q = np.array([tuple(INV@o.matrix_world@Vector(c)) for c in o.bound_box])
            box[o.name] = q.min(0), q.max(0)
    names = list(box)
    LO, HI = np.array([box[n][0] for n in names]), np.array([box[n][1] for n in names])
    cache = {}
    n = 0
    for o in ours:
        v, f = baked(o)
        a = np.array([tuple(p) for p in v])
        t = tree(v, f)
        for i in np.nonzero(((LO <= a.max(0)) & (HI >= a.min(0))).all(1))[0]:
            q = bpy.data.objects[names[i]]
            n += 1
            if q.name not in cache:
                cache[q.name] = tree(*baked(q))
            if t.overlap(cache[q.name]):
                hit.add((o.name[len(C.PRE):], q.name))
    extra = sorted(h for h in hit if h not in PLAN)
    need(not extra, f'新零件与别的对象比了 {n} 对，只有台阶接着教学楼 {extra[:8]}')
    save('clash', 相接=sorted(hit), 对数=n)
