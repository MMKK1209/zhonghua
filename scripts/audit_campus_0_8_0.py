"""全校 0.8.0 验收。各任务互不依赖，可两个进程并行。食堂另用 audit_canteen_0_2_0.py，教学楼另用 audit_teaching_0_2_4.py，对全校文件再跑一遍。

blender -b models/blender/Zhonghua_Yuhua_0_8_0.blend --factory-startup --disable-autoexec --python-exit-code 1 -P scripts/audit_campus_0_8_0.py -- 任务
  ground stream admin walk diff seam teaching mesh field   沿用 audit_campus_0_7_0.py。diff 与 0.7.0 比，只允许操场西侧红线到围墙之间变化
  keep     与 0.7.0 逐项比：五栋楼、操场、花园、大门不变，场地只改两个坡地对象
  shape    四种零件与 Fence_Set 相同，非标准跨封闭、朝外；每跨两头都插进柱子，没有悬空
  sit      基座埋进地面、压顶不被埋；操场一侧墙底与人行道齐平，墙外削平；立面藏在基座里
  clash    围墙与建筑、花园、大门、灯杆等没有穿插
  route    三个开口、西大门走得通，围墙连续没有能钻的空档
"""
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'scripts'))
job = sys.argv[-1]
OWN = 'keep', 'shape', 'sit', 'clash', 'route'

if job in OWN:
    t2 = (ROOT/'scripts/audit_campus_0_2_0.py').read_text(encoding='utf-8').split("if job in ('ground', 'stream'):")[0]
    exec(compile(t2.replace('Campus_0_2_0', 'Campus_0_8_0'), 'audit_campus_0_2_0.py', 'exec'))
    from math import atan2, cos, hypot, sin
    import campus_0_8_0 as C
    import fence_plan_0_8_0 as F
    import fence_set as K
    mine = [o for o in bpy.data.objects if o.type == 'MESH' and o.name.startswith(C.PRE)]

if job == 'keep':
    KINDS = 'ST_', 'XZ_', 'JX_', 'CC_', 'SG_'
    pick = [(lambda n, p=p: n.startswith(p)) for p in KINDS]+[lambda n: not n.startswith(KINDS)]
    grab = lambda: [{o.name: mesh_sig(o) for o in bpy.data.objects if o.type == 'MESH' and k(o.name)} for k in pick]
    other = lambda: {o.name: (o.type, [round(c, 4) for r in o.matrix_world for c in r]) for o in bpy.data.objects if o.type != 'MESH'}
    lost = [i.name for i in bpy.data.images if i.source == 'FILE' and not i.packed_file]
    linked = [d.name for q in (bpy.data.objects, bpy.data.meshes, bpy.data.materials, bpy.data.images) for d in q if d.library]
    need(not lost and not linked, f'贴图都已内嵌，没有外部链接 {lost[:4]} {linked[:4]}')
    blank = [o.name for o in mine if not all(o.get(k) for k in ('依据', '可信度', '未核实', '段'))]
    need(not blank, f'围墙 {len(mine)} 个对象都写了依据、可信度和未核实 {blank[:4]}')
    new, rest = grab(), other()
    edited = {o.name for o in bpy.data.objects if C.REVIEW in o.keys()}
    bpy.ops.wm.open_mainfile(filepath=str(C.BASE))
    old, rest0 = grab(), other()
    for i, n in ((0, 'STREAM'), (1, '行政楼'), (2, '教学楼'), (4, '食堂体育馆')):
        need(old[i] and new[i] == old[i], f'{n} {len(old[i])} 个网格与 0.7.0 逐项相同')
    need(rest == rest0, f'{len(rest0)} 个非网格对象不变')
    cc = sorted(k for k in old[3] if new[3].get(k) != old[3][k])
    add = sorted(new[3].keys()-old[3].keys())
    need(not cc and add and all(n.startswith(C.PRE) for n in add), f'操场、电梯、花园、大门原有 {len(old[3])} 个构件不变，新增围墙 {len(add)} 个')
    ch = sorted(k for k in old[5] if new[5].get(k) != old[5][k])
    need(ch == sorted(C.SLOPES) and new[5].keys() == old[5].keys(), f'场地原有 {len(old[5])} 个对象里只改 {ch}')
    need(edited == set(ch) | set(add), f'改动和新增的 {len(edited)} 个对象都有复核属性')
    save('keep', 场地变化=ch, 围墙=len(add))
    raise SystemExit(0)


def tree_of(o, T=None):
    T = T or I@o.matrix_world
    return BVHTree.FromPolygons([T@v.co for v in o.data.vertices], [list(p.vertices) for p in o.data.polygons])


if job == 'shape':
    use = {}
    for o in mine:
        use.setdefault(o.data.name, []).append(o)
    bad_ = []
    for n, obs in use.items():
        me = obs[0].data
        e, vol = {}, {}
        up = list(range(len(me.vertices)))

        def root(i):
            while up[i] != i:
                up[i] = up[up[i]]
                i = up[i]
            return i
        for p in me.polygons:
            v = list(p.vertices)
            for a, b in zip(v, v[1:]+v[:1]):
                e[(a, b)] = e.get((a, b), 0)+1
                up[root(a)] = root(b)
        if any(k != e.get((b, a), 0) for (a, b), k in e.items()):
            bad_.append((n, '不封闭'))
        if min(p.area for p in me.polygons) < 1e-9:
            bad_.append((n, '零面积面'))
        for p in me.polygons:
            v = [me.vertices[i].co for i in p.vertices]
            r = root(p.vertices[0])
            vol[r] = vol.get(r, 0)+sum(v[0].dot(v[i].cross(v[i+1])) for i in range(1, len(v)-1))/6
        if min(vol.values()) <= 0:
            bad_.append((n, '朝里'))
    need(not bad_, f'{len(use)} 种网格（{len(mine)} 个对象共用）都封闭、朝外、没有零面积面 {bad_[:4]}')
    raw = lambda me: (len(me.vertices), len(me.polygons), round(sum(abs(c) for v in me.vertices for c in v.co), 3))
    kit = {k: next(raw(o.data) for o in mine if o.name.endswith('_'+k) and not o.data.name[-1].isdigit()) for k in K.LENGTH}
    miss, n, turn = [], 0, []
    for line, cols, *_ in F.lines():
        pre = C.PRE+line+'_'
        got = {}
        for o in mine:
            if o.name.startswith(pre):
                s, k = o.name[len(pre):].split('_')
                got[('跨' if '跨' in k else '柱', int(s))] = o
        need(len(got) == 2*len(cols)-1, f'{line} {len(cols)} 根柱、{len(cols)-1} 跨都在')
        post = {i: tree_of(got[('柱', i)]) for i in range(len(cols))}
        for i in range(len(cols)-1):
            o = got[('跨', i)]
            T = I@o.matrix_world
            v = [T@q.co for q in o.data.vertices]
            m = o.data.materials
            for name in (K.STONE, K.CAP, K.RAIL):             # 基座、压顶、栏杆分别碰到两头的柱子
                k = [q.name for q in m].index(name)
                b = BVHTree.FromPolygons(v, [list(p.vertices) for p in o.data.polygons if p.material_index == k])
                for j in (i, i+1):
                    n += 1
                    if not b.overlap(post[j]):
                        miss.append((line, i, j, name))
    need(not miss, f'每跨的基座、压顶、栏杆两头都接到柱子（查 {n} 处），没有悬空 {len(miss)} {miss[:5]}')
    with bpy.data.libraries.load(str(K.BLEND), link=False) as (src, dst):
        dst.meshes = ['ME_围墙_'+k for k in K.LENGTH]
    need(all(raw(me) == kit[k] for k, me in zip(K.LENGTH, dst.meshes)), '四种零件与 Fence_Set 相同')
    save('shape', 网格=len(use), 对象=len(mine), 三角面=sum(len(p.vertices)-2 for q in use.values() for p in q[0].data.polygons), 展开三角面=sum(len(p.vertices)-2 for o in mine for p in o.data.polygons))
    raise SystemExit(0)

z = C.ground_tree() if job in OWN else None
if job == 'sit':
    deep, bury, hang, out_, res = [], [], [], [], {}
    for line, cols, shown, plain, *cut in F.lines():
        for o in mine:
            if not o.name.startswith(C.PRE+line+'_'):
                continue
            s, k = o.name[len(C.PRE+line)+1:].split('_')
            T = I@o.matrix_world
            zz, i = T.translation.z, int(s)
            x0 = max(v.co.x for v in o.data.vertices if v.co.z < .5)
            w = .30 if '柱' in k else .13
            near = [z(*(T@Vector((x0*u, w*v, 0))).xy) for u in (-.98, -.5, 0, .5, .98) for v in (-1.25, 1.25)]
            lo, hi = min(near)-zz, max(near)-zz
            res.setdefault(o['段'], []).append((lo, hi))
            if lo < K.DEEP+.08:
                deep.append((o.name, round(lo, 2)))
            if hi > K.COPING[1]:
                bury.append((o.name, round(hi, 2)))
            if line == '南线' and cut[0] <= i < cut[2] and '跨' in k:
                g = [z(*(T@Vector((x0*u, .17, 0))).xy)-zz for u in (-.9, -.5, 0, .5, .9)]      # 墙外侧贴墙的地面
                r = C.red_level(z, *T.translation.xy)-zz
                out_.append((o.name, round(max(abs(q) for q in g), 3), round(r, 3)))
    for k, v in res.items():
        print('  ', k, len(v), '件，两侧地面相对墙底', round(min(a for a, _ in v), 2), '至', round(max(b for _, b in v), 2))
    need(not deep, f'基座和柱脚都埋进地面，至少 8 cm {deep[:5]}')
    need(not bury, f'地面都没有埋过压顶 {bury[:5]}')
    far = [q for q in out_ if q[1] > .13 or abs(q[2]) > .02]
    need(out_ and not far, f'操场南侧、西侧 {len(out_)} 跨，墙底与人行道相差最大 {max(abs(q[2]) for q in out_):.3f} m，墙外贴墙地面相差最大 {max(q[1] for q in out_):.3f} m（含顺坡一跨内的高差）{far[:4]}')
    a, b, wall, red = C.field_strip(F.lines()[0][1])
    step, off = [], []
    for name in C.SLOPES:
        o = bpy.data.objects[name]
        T = I@o.matrix_world
        for p in o.data.polygons:
            if abs(p.normal.z) < .02:
                v = [T@o.data.vertices[i].co for i in p.vertices]
                if all(-255 < q.y < -44.9 and q.x < -100 for q in v):
                    d = max(hypot(q.x-n[0], q.y-n[1]) for q in v for n in [F.nearest(wall, q.xy)[1]])
                    step.append(max(q.z for q in v)-min(q.z for q in v))
                    if d > .05:
                        off.append((name, round(d, 3)))
    need(step and not off, f'墙下立面 {len(step)} 片都在基座厚度以内，最高 {max(step):.2f} m {off[:4]}')
    save('sit', 段={k: [round(min(a for a, _ in v), 3), round(max(b for _, b in v), 3)] for k, v in res.items()})
    raise SystemExit(0)

if job == 'clash':
    box = lambda o: (np.array([tuple(I@o.matrix_world@Vector(c)) for c in o.bound_box]).min(0), np.array([tuple(I@o.matrix_world@Vector(c)) for c in o.bound_box]).max(0))
    P = [(o, *box(o)) for o in mine]
    LO, HI = np.array([p[1] for p in P]), np.array([p[2] for p in P])
    hits, close, n = [], [], 0
    for o in bpy.data.objects:
        if o.type != 'MESH' or o.name.startswith(C.PRE) or C.is_ground(o) or '图示' in o.name:
            continue
        lo, hi = box(o)
        k = np.nonzero(((LO <= hi) & (HI >= lo)).all(1))[0]
        if not len(k):
            continue
        t = tree_of(o)
        for i in k:
            n += 1
            if tree_of(P[i][0]).overlap(t):
                hits.append((o.name, P[i][0].name))
    need(not hits, f'围墙与其他对象比了 {n} 对，没有穿插 {len(hits)} {hits[:8]}')
    pairs = []
    seen = {}
    for i, (o, lo, hi) in enumerate(P):                       # 不相邻的围墙零件之间
        for j in np.nonzero(((LO <= hi) & (HI >= lo)).all(1))[0]:
            q = P[j][0]
            if j <= i:
                continue
            a, b = o.name.rsplit('_', 2), q.name.rsplit('_', 2)
            if a[0] == b[0] and abs(int(a[1])-int(b[1])) <= 1:
                continue
            if tree_of(o).overlap(tree_of(q)):
                pairs.append((o.name, q.name))
    need(not pairs, f'不相邻的围墙零件互不相碰 {pairs[:5]}')
    save('clash', 比较=n)
    raise SystemExit(0)

if job == 'route':
    V, Q, own = soup(lambda o: o.name.startswith(('场地_', 'CC_')) and '叠石' not in o.name)
    tree = BVHTree.FromPolygons(V, Q)
    down = Vector((0, 0, -1))
    ways = {'甲 西门': [(-110.5, -36), (-90, -36)], '乙 北门': [(4, 110.5), (4, 104)], '丙 食堂东车行口': [(96, -88.9), (84, -88.9)], '西大门北侧铺地': [(96, -23.55), (84.6, -23.55), (79, -23.55)]}
    res = {}
    for name, line in ways.items():
        bad_, part = [], [30., 30.]
        for a, b in zip(line, line[1:]):
            a, b = Vector(a), Vector(b)
            u = (b-a).normalized()
            m = int((b-a).length/.1)
            for i in range(m+1):
                p = a+(b-a)*i/m
                h = tree.ray_cast(Vector((p.x+.003, p.y+.002, 5.6)), down)
                if h[0] is None:
                    bad_.append(('没有地面', round(p.x, 1), round(p.y, 1)))
                    continue
                if own[h[2]].startswith(C.PRE):
                    bad_.append(('踩在围墙上', round(p.x, 1), round(p.y, 1)))
                for dz in (.5, 1.5):
                    d = [tree.ray_cast(Vector((p.x, p.y, h[0].z+dz)), Vector((-u.y*s, u.x*s, 0)), 30) for s in (-1, 1)]
                    if any(q[0] is not None and q[3] < .3 for q in d):
                        bad_.append(('挡路', round(p.x, 1), round(p.y, 1)))
                    for k, q in enumerate(d):
                        if q[0] is not None and own[q[2]].startswith(C.PRE):
                            part[k] = min(part[k], q[3])
        wide = sum(part)
        res[name] = round(wide, 2)
        need(not bad_, f'{name}走得通，围墙之间宽 {wide:.2f} m {bad_[:3]}')
    gap, n = [], 0
    for line, cols, *_ in F.lines():                          # 沿每条线横着射线，看有没有漏空
        for a, b in zip(cols, cols[1:]):
            u = F.unit(a, b)
            for t in np.arange(0, hypot(b[0]-a[0], b[1]-a[1]), .1):
                x, y = a[0]+u[0]*t, a[1]+u[1]*t
                g = z(x-u[1]*.3, y+u[0]*.3)
                n += 1
                h = [tree.ray_cast(Vector((x-u[1]*.7, y+u[0]*.7, g+k)), Vector((u[1], -u[0], 0)), 1.4) for k in (.3, .45)]
                if all(q[0] is None or not own[q[2]].startswith(C.PRE) for q in h):
                    gap.append((line, round(x, 1), round(y, 1)))
    need(not gap, f'沿线 {n} 处都有基座挡着，没有断开 {len(gap)} {gap[:5]}')
    save('route', 开口宽=res)
    raise SystemExit(0)

f70 = ROOT/'scripts/audit_campus_0_7_0.py'
t = f70.read_text(encoding='utf-8')
ZONE = '-255.1 <= y <= -44.9 and -.65 <= x+136-.12326*(y+255) <= 1.9'
for x, y, n in (('"77.9 <= x <= 96.2 and -52.6 <= y <= -4.9"', '"'+ZONE+'"', 1), ("\"'Zhonghua_Yuhua_0_6_0.blend'\"", "\"'Zhonghua_Yuhua_0_7_0.blend'\"", 1), ("'CC_西大门_')\"", "'CC_西大门_', 'CC_围墙_')\"", 1), ("\"'Campus_0_7_0', 2)\"", "\"'Campus_0_8_0', 2)\"", 1), ("'Campus_0_7_0')\", 2)", "'Campus_0_8_0')\", 2)", 1), ("'audit_campus_0_7_0:'+job", "'audit_campus_0_8_0:'+job", 1)):
    assert t.count(x) == n, (x, t.count(x))
    t = t.replace(x, y)
if job == 'field':                                            # 操场范围的西缘有几处正好压在围墙中线上，那里的高差是墙下立面，单独在 sit 里查
    import builtins, fence_plan_0_8_0 as _F
    _w = [c[:2] for c in _F.lines()[0][1]]
    builtins.under_wall = lambda x, y: ((x-_F.nearest(_w, (x, y))[1][0])**2+(y-_F.nearest(_w, (x, y))[1][1])**2)**.5 < .12
    _open = builtins.compile

    def _patched(src, name, mode='exec', *r, **k):
        q = "for s in step), f'高差只出现在"
        if isinstance(src, str) and q in src:
            src = src.replace(q, "for s in step if not under_wall(s[0], s[1])), f'高差只出现在")
        return _open(src, name, mode, *r, **k)
    builtins.compile = _patched
exec(compile(t, 'audit_campus_0_8_0:'+job, 'exec'), {**globals(), '__file__': str(f70)})
