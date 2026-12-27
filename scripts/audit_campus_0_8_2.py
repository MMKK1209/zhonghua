"""全校 0.8.2 验收。各任务互不依赖，可两个进程并行。食堂另用 audit_canteen_0_2_0.py，教学楼另用 audit_teaching_0_2_4.py，对全校文件再跑一遍。

blender -b models/blender/Zhonghua_Yuhua_0_8_2.blend --factory-startup --disable-autoexec --python-exit-code 1 -P scripts/audit_campus_0_8_2.py -- 任务
  keep     与 0.8.1 逐项比：只改坡道、涂装、坡地、立面四个对象，坡道范围以外的面一个不变，只新增 CC_坡道_ 和 CC_围墙_西地库坡道_
  solid    新零件都封闭、朝外、没有零面积面；每个零件都接到别的零件或地面，没有悬空
  wall     坡道三面都有矮墙挡着，只有坡口开着；矮墙盖住原来的立面，墙脚埋进坡面和地面；地面、坡面、立面之间没有缝
  way      从停车场能走到洞口，净宽净高够；环路口两根柱之间空着
  link     围墙每跨两头都接到柱子；基座埋进地面；与别的对象只在计划的几处相接
  parts open pass ring paint fence_shape fence_sit fence_clash ground stream admin walk diff seam teaching mesh field   沿用 audit_campus_0_8_1.py
           paint 里西坡道按新尺寸查；diff 与 0.8.1 比，只允许坡道往北延长的那一块变化
"""
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'scripts'))
job = sys.argv[-1]
OWN = 'keep', 'solid', 'wall', 'way', 'link'
f81 = ROOT/'scripts/audit_campus_0_8_1.py'

if job not in OWN:
    t = f81.read_text(encoding='utf-8')
    subs = [('Campus_0_8_1', 'Campus_0_8_2', 4), ("\"'Zhonghua_Yuhua_0_8_0.blend'\"", "\"'Zhonghua_Yuhua_0_8_1.blend'\"", 1), ("\"'CC_西大门_', 'CC_围墙_', 'CC_入口_')\"", "\"'CC_西大门_', 'CC_围墙_', 'CC_入口_', 'CC_坡道_')\"", 1),
            ("ZONE = 'x > 1e9'", "ZONE = '-92.75 <= x <= -85.75 and -12.05 <= y <= -8.05'", 1), ("'audit_campus_0_8_1:'", "'audit_campus_0_8_2:'", 2),
            ("import entrance_plan_0_8_1 as E\n", "import entrance_plan_0_8_1 as E\nimport ramp_plan_0_8_2 as R2\nE.RAMP_W = R2.RING\n", 1),
            ("            if {o.name, q.name} in (", "            if {o.name, q.name} in ({'CC_围墙_南线_112_标准柱', 'CC_围墙_西地库坡道_东_00_普通跨'}, {'CC_围墙_北线_西_003_普通跨', 'CC_围墙_西地库坡道_路口_01_矮基座'}, ", 1),
            ("        if job == 'clash':", """        if job == 'clash':                                    # 坡道西侧的柱贴着矮墙，嵌进去 5 cm，在 link 里查
            q = "            if tree_of(P[i][0]).overlap(t):"
            assert t.count(q) == 1
            t = t.replace(q, "            if {o.name, P[i][0].name} != {'CC_坡道_西地库_矮墙', 'CC_围墙_西地库坡道_西_01_标准柱'} and tree_of(P[i][0]).overlap(t):")""", 1)]
    for x, y, n in subs:
        assert t.count(x) == n, (x, t.count(x))
        t = t.replace(x, y)
    if job == 'ground':                                       # 车库洞口是开的：只放行 y = -8.1 这一道洞口的边，由“车库洞口”接着，在 wall、way 里查
        import ramp_plan_0_8_2 as R2
        read, line = Path.read_text, "    vert = [e for e in one if (Vector(P[e[0]][:2])-Vector(P[e[1]][:2])).length < .002]\n"

        def patched(self, *a, **k):
            s = read(self, *a, **k)
            if self.name == 'audit_campus_0_1_0.py':
                assert s.count(line) == 1
                s = s.replace(line, f"    door = [e for e in one if all(abs(P[i][1]-{R2.END}) < .002 and {R2.X[0]-.01} < P[i][0] < {R2.X[1]+.01} and P[i][2] < {R2.SOFFIT+.05} for i in e)]\n"
                              "    print('  车库洞口的边', len(door)); wide = sum(abs(P[a][0]-P[b][0]) for a, b in door); need(abs(wide-13.8) < .01, '只有西地库坡道的车库洞口是开的，上下两道各 6.9 m'); one = [e for e in one if e not in door]\n"+line)
            return s
        Path.read_text = patched
    exec(compile(t, 'audit_campus_0_8_2:'+job, 'exec'), {**globals(), '__file__': str(f81)})
    raise SystemExit(0)

t2 = (ROOT/'scripts/audit_campus_0_2_0.py').read_text(encoding='utf-8').split("if job in ('ground', 'stream'):")[0]
exec(compile(t2.replace('Campus_0_2_0', 'Campus_0_8_2'), 'audit_campus_0_2_0.py', 'exec'))
from math import hypot
import campus_0_8_2 as C
import ramp_plan_0_8_2 as R
ours = [o for o in bpy.data.objects if o.type == 'MESH' and o.name.startswith((C.PRE, C.RING))]
INV = I


def baked(o):
    T = INV@o.matrix_world
    return [T@v.co for v in o.data.vertices], [list(p.vertices) for p in o.data.polygons]


if job == 'keep':
    def faces(name):
        """对象的面，写成取整后的顶点环，方便比哪些面变了。"""
        v, f = baked(bpy.data.objects[name])
        out = {}
        for p in f:
            q = [tuple(round(c, 3)+0. for c in v[i]) for i in p]
            k = q.index(min(q))
            q = tuple(q[k:]+q[:k])
            out[q] = out.get(q, 0)+1
        return out
    grab = lambda: {o.name: mesh_sig(o) for o in bpy.data.objects if o.type == 'MESH'}
    other = lambda: {o.name: (o.type, [round(c, 4) for r in o.matrix_world for c in r]) for o in bpy.data.objects if o.type != 'MESH'}
    lost = [i.name for i in bpy.data.images if i.source == 'FILE' and not i.packed_file]
    linked = [d.name for q in (bpy.data.objects, bpy.data.meshes, bpy.data.materials, bpy.data.images) for d in q if d.library]
    need(not lost and not linked, f'贴图都已内嵌，没有外部链接 {lost[:4]} {linked[:4]}')
    edited = {o.name for o in bpy.data.objects if C.REVIEW in o.keys()}
    blank = [n for n in edited if not all(bpy.data.objects[n].get(k) for k in ('依据', '可信度', '未核实', C.REVIEW))]
    need(ours and not blank, f'改动和新增的 {len(edited)} 个对象都写了依据、可信度、未核实和复核属性 {blank[:4]}')
    G = C.RAMP, C.SLOPE, C.RISER
    new, rest, now = grab(), other(), {n: faces(n) for n in G}
    bpy.ops.wm.open_mainfile(filepath=str(C.BASE))
    old, rest0, was = grab(), other(), {n: faces(n) for n in G}
    ch = sorted(k for k in old if new.get(k) != old[k])
    add = sorted(new.keys()-old.keys())
    need(ch == sorted(C.CHANGED) and rest == rest0, f'原有 {len(old)} 个网格里只改了 {ch}，{len(rest0)} 个其他对象不变')
    need(add and all(n.startswith((C.PRE, C.RING)) for n in add), f'只新增 {len(add)} 个对象')
    need(edited == set(ch) | set(add), '复核属性与实际改动一致')
    far, count = [], {}
    x0, x1, y0, y1 = R.HOLE
    for n in G:
        d = [q for q in set(was[n]) | set(now[n]) if was[n].get(q) != now[n].get(q)]
        count[n] = len(d)
        for q in d:                                           # 变了的面都挨着新开口
            if max(p[0] for p in q) < x0-.4 or min(p[0] for p in q) > x1+1.6 or max(p[1] for p in q) < y0-.01 or min(p[1] for p in q) > -7.99:
                far.append((n, q[:2]))
    need(not far, f'坡道、坡地、立面只有开口处的面变了 {count} {far[:2]}')
    save('keep', 原有=len(old), 改动=ch, 新增=add, 变化面数=count)
    raise SystemExit(0)

z = C.ground_tree()
tree = lambda v, f: BVHTree.FromPolygons(v, f)

if job == 'solid':
    bad_, nodes, seen = [], [], set()
    for o in ours+[bpy.data.objects[C.PAINT]]:
        v, f = baked(o)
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
    link = {i: set() for i in range(len(nodes))}
    for i, n in enumerate(nodes):
        for j in np.nonzero(((LO <= n[3]+1e-4) & (HI >= n[2]-1e-4)).all(1))[0]:
            if j > i and n[1].overlap(nodes[j][1]):
                link[i].add(int(j))
                link[int(j)].add(i)
    done = {i for i, n in enumerate(nodes) if min(p.z-z(p.x, p.y) for p in n[4] if p.z < n[2][2]+.05) < .006}
    n0, todo = len(done), list(done)
    while todo:
        for j in link[todo.pop()]:
            if j not in done:
                done.add(j)
                todo.append(j)
    hang = sorted({nodes[i][0] for i in range(len(nodes)) if i not in done})
    need(not hang, f'{n0} 个零件落地，其余都一个接一个连到落地的零件，没有悬空 {hang[:6]}')
    save('solid', 网格=len(seen), 零件=len(nodes), 对象=len(ours), 三角面=sum(len(p.vertices)-2 for o in ours for p in o.data.polygons))
    raise SystemExit(0)

if job == 'wall':
    W = tree(*baked(bpy.data.objects[C.PRE+'矮墙']))
    x0, x1, t = *R.X, R.THICK
    loop, gap, n, high = [(x0-t/2, R.MOUTH+.02), (x0-t/2, R.END+t/2), (x1+t/2, R.END+t/2), (x1+t/2, R.MOUTH+.02)], [], 0, []
    for a, b in zip(loop, loop[1:]):
        L = hypot(b[0]-a[0], b[1]-a[1])
        u = (b[0]-a[0])/L, (b[1]-a[1])/L
        for s in np.arange(0, L, .05):
            x, y = a[0]+u[0]*s, a[1]+u[1]*s
            out = x-u[1]*.5, y+u[0]*.5                        # 顺时针走，外面在左手
            g = z(*out)
            n += 1
            if any(W.ray_cast(Vector((*out, g+h)), Vector((u[1], -u[0], 0)), .75)[0] is None for h in (.1, .5, .9, 1.2)):
                gap.append((round(x, 1), round(y, 1)))
            high.append(R.TOP-g)
    need(not gap, f'西、北、东三面 {n} 处都有墙挡着，比外面地面高 {min(high):.2f} 至 {max(high):.2f} m {gap[:4]}')
    need(all(W.ray_cast(Vector((x, R.MOUTH-1, -.5+h)), Vector((0, 1, 0)), 2)[0] is None for x in np.arange(x0+.05, x1, .1) for h in (.1, 1.)), '坡口全宽开着')
    r = baked(bpy.data.objects[C.RISER])
    show = []                                                 # 从坡道中间往两边看，先碰到矮墙，不会看到原来的立面
    T = tree(*r)
    for y in np.arange(R.MOUTH+.05, R.END-.05, .1):
        for d, x in ((-1, x0), (1, x1)):
            for h in np.arange(.02, .1-R.slope(0, y), .15):
                p = Vector((R.MID, y, R.slope(0, y)+h))
                a, b = W.ray_cast(p, Vector((d, 0, 0)), 9), T.ray_cast(p, Vector((d, 0, 0)), 9)
                if a[0] is None or b[0] is not None and b[3] < a[3]+.005:
                    show.append((round(y, 1), d, round(h, 2)))
    need(not show, f'坡道里看到的都是矮墙，原来的立面在后面 2 cm {show[:3]}')
    v, _ = baked(bpy.data.objects[C.PRE+'矮墙'])
    foot = [p for p in v if p.z < R.SOFFIT-.01]
    need(foot and all(p.z < R.slope(p.x, p.y)-.1 for p in foot), '两侧墙脚都伸到坡面以下')
    big, n = [], 0                                            # 地面连续：坡道范围内外往下打，不漏；坡面与设计标高一致
    for x in np.arange(x0-.6, x1+.6, .07):
        for y in np.arange(-13, -7.2, .07):
            n += 1
            g = z(x, y)
            want = R.slope(x, y) if x0 < x < x1 and y < R.END else None
            if want is not None and abs(g-want) > .003 or want is None and not -.2 < g < .02:
                big.append((round(x, 2), round(y, 2), round(g, 2)))
    need(not big, f'坡道北头内外 {n} 处往下打都有地面，坡面标高与设计差不到 3 mm {big[:4]}')
    e = {}                                                    # 开口边上的点，坡地、立面、坡道三家逐点重合
    for name in (C.SLOPE, C.RISER, C.RAMP):
        v, f = baked(bpy.data.objects[name])
        e[name] = {(round(p.x, 3), round(p.y, 3), round(p.z, 3)) for p in v if R.OLD_END-.01 <= p.y <= R.END+.01 and (min(abs(p.x-x0), abs(p.x-x1)) < .002 or abs(p.y-R.END) < .002) and x0-.01 < p.x < x1+.01}
    top = {p for p in e[C.SLOPE]}
    low = {p for p in e[C.RAMP] if p[1] > R.OLD_END+.01}
    side = lambda p: min(abs(p[0]-x0), abs(p[0]-x1)) < .002
    need(top <= e[C.RISER], f'坡地开口边上 {len(top)} 个点都与立面共用位置')
    need({p for p in low if side(p)} <= e[C.RISER], '坡道两边的点都与立面共用位置')
    save('wall', 外侧高=[round(min(high), 2), round(max(high), 2)])
    raise SystemExit(0)

if job == 'way':
    V, Q, own = [], [], []
    for o in bpy.data.objects:
        if o.type != 'MESH' or not o.name.startswith(('CC_', '场地_', 'XZ_', 'JX_')):
            continue
        q = [INV@o.matrix_world@Vector(c) for c in o.bound_box]
        if min(p.x for p in q) < -80 and max(p.x for p in q) > -108 and min(p.y for p in q) < 3 and max(p.y for p in q) > -42:
            v, f = baked(o)
            k = len(V)
            V += v
            Q += [[k+i for i in p] for p in f]
            own += [o.name]*len(f)
    T = tree(V, Q)
    bad_, step, last = [], 0., None
    for x in (R.X[0]+.4, R.MID, R.X[1]-.4):
        last = None
        for y in np.arange(-36, R.END+.35, .1):
            g = T.ray_cast(Vector((x, y, (R.slope(x, y) if y > R.MOUTH else R.Z0)+.6)), Vector((0, 0, -1)), 3)[0]
            if g is None or last is not None and abs(g.z-last) > .1 or T.ray_cast(Vector((x, y, g.z+.1)), Vector((0, 0, 1)), 2.2)[0] is not None:
                bad_.append((round(x, 1), round(y, 1)))
            step, last = max(step, abs(g.z-last)) if g and last is not None else step, g.z if g else None
    need(not bad_, f'从停车场三条线都走得到洞口里面，每 10 cm 高差不超过 {step*100:.1f} cm，头顶 2.2 m 没有东西 {bad_[:4]}')
    y = R.END-.5
    p = Vector((R.MID, y, R.slope(0, y)+1))
    wide = sum(T.ray_cast(p, Vector((d, 0, 0)), 9)[3] for d in (-1, 1))
    y = R.END+.2
    h = T.ray_cast(Vector((R.MID, y, R.slope(0, y)+.5)), Vector((0, 0, 1)), 9)[3]+.5
    need(wide > 6.8 and h > 2.8, f'坡道净宽 {wide:.2f} m，洞口净高 {h:.2f} m')
    back = [own[T.ray_cast(Vector((x, R.END+.5, R.slope(0, R.END)+hh)), Vector((0, 1, 0)), 9)[2]] for x in np.arange(R.X[0]+.1, R.X[1], .3) for hh in (.1, 1.2, 2.2)]
    need(set(back) == {C.PRE+'车库洞口'}, '洞口里往北看，尽头都封住')
    a, b = R.GATE, R.WEST[0]
    run = []
    for s in np.arange(-12.2, -9.9, .1):
        g = z(-101.3, s)
        r = [T.ray_cast(Vector((-101.3, s, g+hh)), Vector((d, 0, 0)), 9)[3] for hh in (.3, 1., 1.8) for d in (-1, 1)]
        run.append(min(c for c in r[::2] if c)+min(c for c in r[1::2] if c))
    need(min(run) > 3.8, f'内部环路口两根柱之间净宽 {min(run):.2f} m，没有东西挡着')
    save('way', 净宽=round(wide, 2), 洞口净高=round(h, 2), 环路口=round(min(run), 2))
    raise SystemExit(0)

if job == 'link':
    miss, bury, deep = [], [], []
    get = lambda n: bpy.data.objects[C.RING+n]
    pairs = [('东', i, bpy.data.objects[R.EAST_END] if i == 0 else get(f'东_{i:02d}_标准柱'), get(f'东_{i+1:02d}_标准柱')) for i in range(len(R.EAST)-1)]+[('西', 0, get('西_00_标准柱'), get('西_01_标准柱'))]
    c = (INV@bpy.data.objects[R.EAST_END].matrix_world).translation
    need(hypot(c.x-R.EAST[0][0], c.y-R.EAST[0][1]) < .01, '东侧从 0.8.0 原有的柱接起')
    for tag, i, a, b in pairs:
        o = get(f'{tag}_{i:02d}_普通跨')
        v, f = baked(o)
        for k, m in enumerate(o.data.materials):
            t = tree(v, [list(p.vertices) for p in o.data.polygons if p.material_index == k])
            miss += [(o.name, q.name, m.name) for q in (a, b) if not t.overlap(tree(*baked(q)))]
    need(not miss, f'{len(pairs)} 跨的基座、压顶、栏杆两头都接到柱子 {miss[:3]}')
    lev = [round(float((INV@o.matrix_world).translation.z), 2) for o in (get(f'东_{i:02d}_普通跨') for i in range(4))]
    prev = round(float((INV@bpy.data.objects['CC_围墙_南线_111_普通跨'].matrix_world).translation.z), 2)
    steps = [round(abs(p-q), 2) for p, q in zip([prev]+lev, lev)]
    need(max(steps) <= .25, f'相邻两跨错台 {steps}')
    for o in ours:
        if o.name.startswith(C.RING):
            zz = (INV@o.matrix_world).translation.z
            for p in baked(o)[0]:
                if p.z < zz-.5:
                    g = z(p.x, p.y)-zz
                    inramp = R.X[0]-.01 < p.x < R.X[1]+.01 and R.MOUTH < p.y < R.END
                    deep.append(g)
                    if inramp or g < -.45 or g > .5:
                        bury.append((o.name, round(g, 2)))
    need(not bury, f'基座和柱脚都埋进地面，也没有埋过压顶，不伸进坡道；地面相对墙底 {min(deep):.2f} 至 {max(deep):.2f} m {bury[:4]}')
    plan = [{C.PRE+'矮墙', C.RING+'西_01_标准柱'}, {C.PRE+'矮墙', C.PRE+'小屋'}, {C.PRE+'矮墙', C.PRE+'车库洞口'}, {R.EAST_END, C.RING+'东_00_普通跨'}, {C.RING+'路口_01_矮基座', C.RING+'路口_00_标准柱'}, {C.RING+'路口_01_矮基座', 'CC_围墙_北线_西_003_普通跨'}]
    plan += [{get(f'{t}_{i:02d}_普通跨').name, q.name} for t, i, a, b in pairs for q in (a, b)]
    hit, box = set(), {}
    for o in bpy.data.objects:
        if o.type == 'MESH' and not C.is_ground(o) and '图示' not in o.name:
            q = np.array([tuple(INV@o.matrix_world@Vector(c)) for c in o.bound_box])
            box[o.name] = q.min(0), q.max(0)
    cache = {}
    T = lambda n: cache.setdefault(n, tree(*baked(bpy.data.objects[n])))
    for o in ours:
        a, b = box[o.name]
        for n, (c, d) in box.items():
            if n != o.name and (a <= d).all() and (b >= c).all() and T(o.name).overlap(T(n)):
                hit.add(frozenset((o.name, n)))
    extra, lack = [sorted(h) for h in hit if set(h) not in plan], [sorted(p) for p in plan if frozenset(p) not in hit]
    need(not extra and not lack, f'新构件与别的对象只在计划的 {len(plan)} 处相接 多 {extra[:4]} 少 {lack[:4]}')
    save('link', 跨=len(pairs), 错台=steps, 相接=len(hit))
