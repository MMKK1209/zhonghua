"""全校 0.8.1 验收。各任务互不依赖，可两个进程并行。食堂另用 audit_canteen_0_2_0.py，教学楼另用 audit_teaching_0_2_4.py，对全校文件再跑一遍。

blender -b models/blender/Zhonghua_Yuhua_0_8_1.blend --factory-startup --disable-autoexec --python-exit-code 1 -P scripts/audit_campus_0_8_1.py -- 任务
  keep     与 0.8.0 逐项比：原有对象一个不变，只新增 CC_入口_
  parts    新零件都封闭、朝外、没有零面积面；每个零件都接到别的零件或地面，没有悬空
  open     “开度”从 0 到 1：杆长不变、竖杆保持竖直、角度对；整个过程不碰围墙、墙面、地面
  pass     关着时三道门和两处道闸挡得住；打开后走得通；西门仍是空的
  ring     北门坡道所在的矩形地块围成一圈：两头接上原有的柱，每跨都接到柱子，墙底埋进地面，不伸进坡道，只有坡口是开的
  paint    坡道涂装贴着坡面，不出坡道、不高出 2 cm；截水沟贴地
  fence_shape fence_sit fence_clash   围墙的旧检查，沿用 audit_campus_0_8_0.py
  ground stream admin walk diff seam teaching mesh field   沿用 audit_campus_0_8_0.py。diff 与 0.8.0 比，不允许任何地面变化
"""
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'scripts'))
job = sys.argv[-1]
OWN = 'keep', 'parts', 'open', 'pass', 'paint', 'ring'
f80 = ROOT/'scripts/audit_campus_0_8_0.py'

if job not in OWN:
    t = f80.read_text(encoding='utf-8')
    subs = [("t2.replace('Campus_0_2_0', 'Campus_0_8_0')", "t2.replace('Campus_0_2_0', 'Campus_0_8_1')", 1), ("'Campus_0_8_0', 2)", "'Campus_0_8_1', 2)", 1), ("'Campus_0_8_0')", "'Campus_0_8_1')", 1),
            ("'Zhonghua_Yuhua_0_7_0.blend'", "'Zhonghua_Yuhua_0_8_0.blend'", 1), ("'CC_西大门_', 'CC_围墙_')", "'CC_西大门_', 'CC_围墙_', 'CC_入口_')", 1), ("ZONE = '-255.1 <= y <= -44.9 and -.65 <= x+136-.12326*(y+255) <= 1.9'", "ZONE = 'x > 1e9'", 1),
            ("'audit_campus_0_8_0:'+job", "'audit_campus_0_8_1:'+job", 2)]
    for x, y, n in subs:
        assert t.count(x) == n, (x, t.count(x))
        t = t.replace(x, y)
    if job.startswith('fence_'):
        job = job[6:]
        sys.argv[-1] = job
        if job == 'clash':                                    # 矮栏杆一头固定在围墙柱上，插入深度在 parts 里查
            q = "if o.type != 'MESH' or o.name.startswith(C.PRE) or C.is_ground(o)"
            assert t.count(q) == 1
            t = t.replace(q, "if o.type != 'MESH' or o.name.startswith(C.PRE) or o.name == 'CC_入口_食堂东_识别立柱和矮栏杆' or C.is_ground(o)")
            q = "            if tree_of(o).overlap(tree_of(q)):"      # 新补的坡道围墙接在原有的两根柱上，在 ring 里查
            assert t.count(q) == 1
            t = t.replace(q, "            if {o.name, q.name} in ({'CC_围墙_北线_西_049_标准柱', 'CC_围墙_北门坡道_000_普通跨'}, {'CC_围墙_北线_东_000_标准柱', 'CC_围墙_北门坡道_008_普通跨'}):\n                continue\n"+q)
        t = t.replace('job = sys.argv[-1]', f'job = {job!r}').replace(f"save('{job}'", f"save('fence_{job}'")
    exec(compile(t, 'audit_campus_0_8_1:'+job, 'exec'), {**globals(), '__file__': str(f80)})
    raise SystemExit(0)

t2 = (ROOT/'scripts/audit_campus_0_2_0.py').read_text(encoding='utf-8').split("if job in ('ground', 'stream'):")[0]
exec(compile(t2.replace('Campus_0_2_0', 'Campus_0_8_1'), 'audit_campus_0_2_0.py', 'exec'))
from math import cos, hypot, radians, sin
import campus_0_8_1 as C
import entrance_plan_0_8_1 as E
ours = [o for o in bpy.data.objects if o.type == 'MESH' and o.name.startswith((C.PRE, C.RING))]
mine = [o for o in ours if o.name.startswith(C.PRE)]

if job == 'keep':
    KINDS = 'ST_', 'XZ_', 'JX_', 'CC_', 'SG_'
    grab = lambda: {o.name: mesh_sig(o) for o in bpy.data.objects if o.type == 'MESH'}
    other = lambda: {o.name: (o.type, [round(c, 4) for r in o.matrix_world for c in r]) for o in bpy.data.objects if o.type != 'MESH'}
    lost = [i.name for i in bpy.data.images if i.source == 'FILE' and not i.packed_file]
    linked = [d.name for q in (bpy.data.objects, bpy.data.meshes, bpy.data.materials, bpy.data.images) for d in q if d.library]
    need(not lost and not linked, f'贴图都已内嵌，没有外部链接 {lost[:4]} {linked[:4]}')
    blank = [o.name for o in ours if not all(o.get(k) for k in ('依据', '可信度', '未核实', C.REVIEW))]
    need(ours and not blank, f'新增 {len(ours)} 个对象都写了依据、可信度、未核实和复核属性 {blank[:4]}')
    need(all(o['开度'] == 0 for o in mine if '开度' in o.keys()), '道闸和铁门都关着')
    new, rest = grab(), other()
    bpy.ops.wm.open_mainfile(filepath=str(C.BASE))
    old, rest0 = grab(), other()
    ch = [k for k in old if new.get(k) != old[k]]
    add = sorted(new.keys()-old.keys())
    need(not ch and rest == rest0, f'原有 {len(old)} 个网格和 {len(rest0)} 个其他对象与 0.8.0 逐项相同 {ch[:4]}')
    need(add and all(n.startswith((C.PRE, C.RING)) for n in add), f'只新增 {len(add)} 个对象，前缀 {C.PRE} 或 {C.RING}')
    save('keep', 原有=len(old), 新增=add)
    raise SystemExit(0)

INV = I


def baked(o):
    """算上驱动后的顶点（局部坐标系）和面。"""
    e = o.evaluated_get(bpy.context.evaluated_depsgraph_get())
    me = e.to_mesh()
    T = INV@e.matrix_world
    v, f = [T@q.co for q in me.vertices], [list(p.vertices) for p in me.polygons]
    e.to_mesh_clear()
    return v, f


def islands(v, f):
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
    return list(d.values())


def set_open(a):
    for o in mine:
        if '开度' in o.keys():
            o['开度'] = float(a)
            o.update_tag()
    bpy.context.view_layer.update()


z = C.ground_tree()

if job == 'parts':
    bad_, seen, nodes = [], set(), []
    for o in mine:
        v, f = baked(o)
        if o.data.name not in seen:
            seen.add(o.data.name)
            e = {}
            for p in f:
                for a, b in zip(p, p[1:]+p[:1]):
                    e[(a, b)] = e.get((a, b), 0)+1
            if any(k != e.get((b, a), 0) for (a, b), k in e.items()):
                bad_.append((o.name, '不封闭'))
            if min(p.area for p in o.data.polygons) < 1e-9:
                bad_.append((o.name, '零面积面'))
        for g in islands(v, f):
            vol = sum(v[p[0]].dot(v[p[i]].cross(v[p[i+1]])) for p in g for i in range(1, len(p)-1))/6
            c = sum((v[i] for p in g for i in p), Vector())/sum(map(len, g))
            vol = sum((v[p[0]]-c).dot((v[p[i]]-c).cross(v[p[i+1]]-c)) for p in g for i in range(1, len(p)-1))/6
            if vol <= 0:
                bad_.append((o.name, '朝里'))
            ids = sorted({i for p in g for i in p})
            rn = {i: k for k, i in enumerate(ids)}
            q = [v[i] for i in ids]
            lo, hi = np.array([tuple(p) for p in q]).min(0), np.array([tuple(p) for p in q]).max(0)
            nodes.append((o.name, BVHTree.FromPolygons(q, [[rn[i] for i in p] for p in g]), lo, hi, q))
    need(not bad_, f'{len(seen)} 种网格、{len(nodes)} 个零件都封闭、朝外、没有零面积面 {bad_[:4]}')
    LO, HI = np.array([n[2] for n in nodes]), np.array([n[3] for n in nodes])
    link = {i: set() for i in range(len(nodes))}
    for i, n in enumerate(nodes):
        for j in np.nonzero(((LO <= n[3]+1e-4) & (HI >= n[2]-1e-4)).all(1))[0]:
            if j > i and n[1].overlap(nodes[j][1]):
                link[i].add(int(j))
                link[int(j)].add(i)
    ground = {i for i, n in enumerate(nodes) if min(p.z-z(p.x, p.y) for p in n[4] if p.z < n[2][2]+.05) < .004}
    done, todo = set(ground), list(ground)
    while todo:
        for j in link[todo.pop()]:
            if j not in done:
                done.add(j)
                todo.append(j)
    hang = sorted({nodes[i][0] for i in range(len(nodes)) if i not in done})
    need(not hang, f'{len(ground)} 个零件落地，其余都一个接一个连到落地的零件，没有悬空 {hang[:6]}')
    rail, col = bpy.data.objects[C.PRE+'食堂东_识别立柱和矮栏杆'], bpy.data.objects['CC_围墙_东线_门南_008_标准柱']
    (v, f), (w, g) = baked(rail), baked(col)
    u = E.UNIT(E.HANDRAIL['a'], E.HANDRAIL['b'])
    T = (INV@col.matrix_world).inverted()
    q = [T@p for p in v]
    deep = [min(.25-abs(p.x), .30-abs(p.y)) for p in q if abs(p.x) < .25 and abs(p.y) < .30]
    need(BVHTree.FromPolygons(v, f).overlap(BVHTree.FromPolygons(w, g)) and deep and max(deep) <= .05, f'矮栏杆固定在围墙柱上，插入 {max(deep, default=0)*100:.1f} cm')
    save('parts', 网格=len(seen), 零件=len(nodes), 对象=len(mine), 三角面=sum(len(p.vertices)-2 for o in mine for p in o.data.polygons))
    raise SystemExit(0)

if job == 'ring':
    cols = E.RING
    new = {o.name[len(C.RING):]: o for o in ours if o.name.startswith(C.RING)}
    need(len(new) == 2*len(cols)-3, f'新增 {len(cols)-2} 根柱、{len(cols)-1} 跨')
    post = [bpy.data.objects[E.RING_ENDS[0]]]+[new[f'{i:03d}_标准柱'] for i in range(1, len(cols)-1)]+[bpy.data.objects[E.RING_ENDS[1]]]
    off = [round(hypot((INV@o.matrix_world).translation.x-c[0], (INV@o.matrix_world).translation.y-c[1]), 3) for o, c in zip(post, cols)]
    need(max(off) < .01, f'两头正好落在原有的柱上 {off[0]} {off[-1]}')
    tree = lambda v, f: BVHTree.FromPolygons(v, f)
    PT = [tree(*baked(o)) for o in post]
    miss, open_, in_, bury, deep = [], [], [], [], []
    for i in range(len(cols)-1):
        o = new[f'{i:03d}_普通跨']
        v, f = baked(o)
        names = [m.name for m in o.data.materials]
        for k, n in enumerate(names):
            t = tree(v, [list(p.vertices) for p in o.data.polygons if p.material_index == k])
            miss += [(i, j, n) for j in (i, i+1) if not t.overlap(PT[j])]
        e = {}
        for p in f:
            for a, b in zip(p, p[1:]+p[:1]):
                e[(a, b)] = e.get((a, b), 0)+1
        open_ += [i] if any(c != e.get((b, a), 0) for (a, b), c in e.items()) else []
    need(not miss and not open_, f'每跨的基座、压顶、栏杆两头都接到柱子，网格都封闭 {miss[:3]} {open_}')
    r = bpy.data.objects['场地_西区_北地库坡道']
    for n, o in new.items():
        v, f = baked(o)
        zz = (INV@o.matrix_world).translation.z
        for p in v:
            if p.z < zz+.62 and len(E.inside([(p.x-.001, p.y-.001), (p.x+.001, p.y-.001), (p.x, p.y+.001)], E.RAMP_N, 0)) >= 3:
                in_.append((n, round(p.x, 2), round(p.y, 2)))
            if p.z < zz-.5:
                g = z(p.x, p.y)-zz
                deep.append(g)
                if g < -.52 or g > .59:
                    bury.append((n, round(g, 2)))
    need(not in_, f'基座不伸进坡道 {in_[:4]}')
    need(not bury, f'基座都埋进地面，也没有埋过压顶；地面相对墙底 {min(deep):.2f} 至 {max(deep):.2f} m {bury[:4]}')
    T = tree(*(lambda q: (sum((a for a, _ in q), []), sum(([[i+k for i in p] for p in b] for (a, b), k in zip(q, np.cumsum([0]+[len(a) for a, _ in q[:-1]]))), [])))([baked(o) for o in bpy.data.objects if o.type == 'MESH' and o.name.startswith('CC_围墙_北')]))
    loop = [(-.75, 103.8), (-.75, 98.9)]+cols+[(8.5, 93.5), (8.5, 98.5), (8.9, 102.8)]
    gap, n = [], 0
    for a, b in zip(loop, loop[1:]):
        u = E.UNIT(a, b)
        for s in np.arange(0, hypot(b[0]-a[0], b[1]-a[1]), .05):
            x, y = a[0]+u[0]*s, a[1]+u[1]*s
            g = z(x+u[1]*.4, y-u[0]*.4)
            n += 1
            if all(T.ray_cast(Vector((x+u[1]*.7, y-u[0]*.7, g+h)), Vector((-u[1], u[0], 0)), 1.4)[0] is None for h in (.2, .35, .5)):
                gap.append((round(x, 1), round(y, 1)))
    need(not gap, f'从坡口西柱绕到东柱，{n} 处都有基座挡着，只有坡口是开的 {gap[:4]}')
    other = [o for o in bpy.data.objects if o.type == 'MESH' and o not in ours and not C.is_ground(o) and '图示' not in o.name and o.name not in E.RING_ENDS]
    hit = []
    for o in other:
        q = [INV@o.matrix_world@Vector(c) for c in o.bound_box]
        if min(p.x for p in q) < 9 and max(p.x for p in q) > -1.3 and min(p.y for p in q) < 94 and max(p.y for p in q) > 74.4 and min(p.z for p in q) < 7 and max(p.z for p in q) > 2:
            t = tree(*baked(o))
            hit += [(n, o.name) for n, k in new.items() if t.overlap(tree(*baked(k)))]
    need(not hit, f'不碰别的东西 {hit[:4]}')
    save('ring', 柱=len(cols)-2, 跨=len(cols)-1)
    raise SystemExit(0)

if job == 'open':
    invalid = [(o.name, d.data_path) for o in mine for a in (o.animation_data, o.data.shape_keys and o.data.shape_keys.animation_data) if a for d in a.drivers if not d.driver.is_valid]
    n = sum(len(a.drivers) for o in mine for a in (o.animation_data, o.data.shape_keys and o.data.shape_keys.animation_data) if a)
    need(n == 12 and not invalid, f'{n} 个驱动都有效，不靠自动执行脚本 {invalid}')
    arms, leaves = [o for o in mine if '闸杆' in o.name], [o for o in mine if '门扇' in o.name]
    need(len(arms) == 4 and len(leaves) == 4, '四根闸杆、四扇门')
    set_open(0)
    base = {o.name: baked(o)[0] for o in arms+leaves}
    fixed = {}
    pts = np.array([tuple(p) for o in arms+leaves for p in base[o.name]])
    lo, hi = pts.min(0), pts.max(0)
    near = []
    for o in bpy.data.objects:                                # 开合范围附近的东西：围墙、墙面、机箱、门柱
        if o.type != 'MESH' or o in arms+leaves or C.is_ground(o) or '图示' in o.name or '涂装' in o.name or '截水沟' in o.name:
            continue
        q = [INV@o.matrix_world@Vector(c) for c in o.bound_box]
        a, b = [min(v[k] for v in q) for k in range(3)], [max(v[k] for v in q) for k in range(3)]
        if any(a[0] < cx+5 and b[0] > cx-5 and a[1] < cy+5 and b[1] > cy-5 for cx, cy in ((92, -89.4), (4, 102.7), (87.7, -98.8), (87.7, -79.15))):
            v, f = baked(o)
            near.append((o, BVHTree.FromPolygons(v, f)))
    hits, low, wrong = [], [], []
    for a in (0, .15, .35, .5, .7, .85, 1):
        set_open(a)
        now = {}
        for o in arms+leaves:
            v, f = baked(o)
            now[o.name] = t = BVHTree.FromPolygons(v, f)
            own = o.name.replace('闸杆', '闸机') if '闸杆' in o.name else o.name.rsplit('_', 2)[0]+'_门柱'
            for q, b in near:
                if q.name != own and t.overlap(b):
                    hits.append((a, o.name, q.name))
            d = min(p.z-z(p.x, p.y) for p in v)
            if d < .02:
                low.append((a, o.name, round(d, 3)))
            if o in arms:                                     # 上杆：远端的转角和长度
                L = max(p.co.x for p in o.data.vertices)
                T = INV@o.matrix_world
                k = max(range(len(v)), key=lambda i: (round(o.data.vertices[i].co.x, 4), o.data.vertices[i].co.z))
                c = o.data.vertices[k].co
                th = radians(E.OPEN)*a
                w = T@Vector((c.x*cos(th)-c.z*sin(th), c.y, c.x*sin(th)+c.z*cos(th)))
                if (w-v[k]).length > 1e-3 or abs(L-c.x) > 1e-4:
                    wrong.append((a, o.name, round((w-v[k]).length, 4)))
        for i, p in enumerate(arms+leaves):
            for q in (arms+leaves)[i+1:]:
                if now[p.name].overlap(now[q.name]):
                    hits.append((a, p.name, q.name))
    need(not wrong, f'闸杆七档角度都对，杆长不变 {wrong[:3]}')
    need(not hits, f'七档开度，闸杆和门扇与附近 {len(near)} 个对象、互相之间都不碰 {hits[:6]}')
    need(not low, f'始终离地 2 cm 以上 {low[:5]}')
    set_open(1)
    turn = []
    for o in leaves:
        u, v = base[o.name], baked(o)[0]
        k = max(range(len(o.data.vertices)), key=lambda i: o.data.vertices[i].co.x)
        c = INV@o.matrix_world.translation
        p, q = u[k]-c, v[k]-c
        turn.append(round(np.degrees(np.arccos((p.x*q.x+p.y*q.y)/(hypot(p.x, p.y)*hypot(q.x, q.y))))))
    need(all(abs(t-90) <= 1 for t in turn), f'四扇门开到 {turn} 度')
    top = {o.name: round(max(p.z for p in baked(o)[0])-z(*(INV@o.matrix_world.translation).xy), 2) for o in arms}
    save('open', 抬起高度=top)
    raise SystemExit(0)

if job == 'pass':
    LINES = {'食堂东道闸': ((91.88, -92.98), (91.88, -85.79), (1, 0)), '北门道闸': ((.54, 102.48), (7.46, 102.48), (0, 1)), '食堂东南侧铁门': ((85.82, -98.8), (89.58, -98.8), (0, 1)), '食堂东北侧铁门': ((85.82, -79.15), (89.58, -79.15), (0, 1))}
    res = {}
    for a in (0, 1):
        set_open(a)
        V, Q, own = [], [], []
        for o in bpy.data.objects:
            if o.type == 'MESH' and o.name.startswith(('CC_', '场地_')):
                q = [INV@o.matrix_world@Vector(c) for c in o.bound_box]
                if not any(min(v.x for v in q) < cx+9 and max(v.x for v in q) > cx-9 and min(v.y for v in q) < cy+9 and max(v.y for v in q) > cy-9 for cx, cy in ((92, -89.4), (4, 102.7), (87.7, -98.8), (87.7, -79.15), (-108, -36))):
                    continue
                v, f = baked(o)
                k = len(V)
                V += v
                Q += [[k+i for i in p] for p in f]
                own += [o.name]*len(f)
        tree = BVHTree.FromPolygons(V, Q)
        for name, (p, q, n) in LINES.items():
            L, step = hypot(q[0]-p[0], q[1]-p[1]), .004
            gap = big = 0.
            for s in np.arange(0, L, step):                   # 横着射线，量最大的空档
                x, y = p[0]+(q[0]-p[0])*s/L, p[1]+(q[1]-p[1])*s/L
                g = z(x, y)
                if any(tree.ray_cast(Vector((x+n[0]*.8, y+n[1]*.8, g+h)), Vector((-n[0], -n[1], 0)), 1.6)[0] is not None for h in (.5, .7, .9)):
                    gap = 0.
                else:
                    gap += step
                    big = max(big, gap)
            res[(name, a)] = (round(big, 2), round(L, 2))
        if a == 1:
            bad_ = []
            for x in np.arange(-110.5, -98, .1):              # 西门仍然空着
                if any(tree.ray_cast(Vector((x, -36, z(x, -36)+h)), Vector((1, 0, 0)), .1)[0] is not None for h in (.5, 1.5)):
                    bad_.append(round(x, 1))
            need(not bad_, f'西门开口没有放东西 {bad_[:3]}')
    print('  ', res)
    need(all(res[(k, 1)][0] >= res[(k, 1)][1]-.01 for k in LINES), '打开后四处都没有东西挡着：'+'，'.join(f'{k} {res[(k, 1)][0]:.1f} m' for k in LINES))
    need(all(res[(k, 0)][0] <= .30 for k in LINES), '关着时最大的空档：'+'，'.join(f'{k} {res[(k, 0)][0]:.2f} m' for k in LINES))
    save('pass', 结果={f'{k}_{"开" if a else "关"}': v[0] for (k, a), v in res.items()})
    raise SystemExit(0)

if job == 'paint':
    res = {}
    for tag, ring, which in (('北门地库坡道_涂装', E.RAMP_N, 'N'), ('西地库坡道_涂装', E.RAMP_W, 'W')):
        o = bpy.data.objects[C.PRE+tag]
        v, f = baked(o)
        out_ = [tuple(round(c, 2) for c in p) for p in v if len(E.inside([(p.x-.001, p.y-.001), (p.x+.001, p.y-.001), (p.x, p.y+.001)], ring, .02)) < 3]
        d = [p.z-z(p.x, p.y) for p in v]
        need(not out_, f'{tag} 不出坡道 {out_[:3]}')
        need(0 < min(d) and max(d) < .02, f'{tag} 贴着坡面，高 {min(d)*1000:.1f} 至 {max(d)*1000:.1f} mm')
        t = BVHTree.FromPolygons(v, f)
        mats, tot, seen = [m.name for m in o.data.materials], 0, {}
        xs, ys = [p[0] for p in ring], [p[1] for p in ring]
        for x in np.arange(min(xs)+.1, max(xs)-.05, .1):
            for y in np.arange(min(ys)+.1, max(ys)-.05, .1):
                h = t.ray_cast(Vector((x, y, 20)), Vector((0, 0, -1)))
                if h[0] is not None:
                    m = mats[o.data.polygons[h[2]].material_index]
                    seen[m] = seen.get(m, 0)+1
                    tot += 1
        res[tag] = {k: round(n/tot, 3) for k, n in seen.items()}
        print('  ', tag, res[tag])
        need(C.GREEN in seen and C.YELLOW in seen, f'{tag} 从上面看得到绿底和黄线')
    o = bpy.data.objects[C.PRE+'北门_截水沟']
    d = [p.z-z(p.x, p.y) for p in baked(o)[0]]
    need(0 < min(d) and max(d) < .02, f'截水沟贴地，高 {min(d)*1000:.1f} 至 {max(d)*1000:.1f} mm')
    save('paint', 面积比=res)
