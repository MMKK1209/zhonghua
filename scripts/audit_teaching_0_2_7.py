"""教学楼 0.2.7 的检查。除 diff 外单体和全校文件都能用，全校的结果写到 audit_任务_campus.json。

blender -b 模型.blend --factory-startup --disable-autoexec --python-exit-code 1 -P scripts/audit_teaching_0_2_7.py -- 任务
  water toilet swing reach mesh walk rail doors faces spec board steps sight floor wet room1 room2 copies heads yard props
         沿用 audit_teaching_0_2_6.py，只改输出目录；按平面数据找门的检查，去掉已拆的 12 樘；spec 的楼梯间北侧门由 15 樘改为 3 樘
  open   30 间储物间和 12 处楼梯通道：拆除的范围里没有任何残留，人走得通，地面、顶面和两侧墙面连续没有缝
  lining 储物间内饰 210 个对象：尺寸和位置与实景量值相符，五层相同，不碰原有构件，灯和空调贴着顶和墙，门开得到底
  diff   与 0.2.6 逐个对象比：只删 36 个门的对象，只改 42 个对象，改动都在拆除处，只新增 210 个储物间内饰
"""
import json
from pathlib import Path
import sys

import bpy

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'scripts'))
job = sys.argv[sys.argv.index('--')+1]
HERE = 'previews/Teaching_0_2_7'
(ROOT/HERE).mkdir(parents=True, exist_ok=True)
if job not in ('open', 'lining', 'diff'):
    import teaching_open_0_2_7 as L7
    L7.D.doors = L7.left(L7.D.doors)
    if job == 'spec':                                         # 门的总数写死在 0.1.2 的检查里，楼梯间北侧门由 15 樘改为 3 樘，只剩一层
        read = Path.read_text

        def read_text(self, *a, **k):
            u = read(self, *a, **k)
            if self.name == 'audit_teaching_0_1_2.py':
                assert u.count("'楼梯间北侧门': 15") == 1
                u = u.replace("'楼梯间北侧门': 15", "'楼梯间北侧门': 3")
            return u
        Path.read_text = read_text
    f = ROOT/'scripts/audit_teaching_0_2_6.py'
    t = f.read_text(encoding='utf-8')
    for a, b in (("HERE = 'previews/Teaching_0_2_6'", f"HERE = '{HERE}'"), ('import teaching_0_2_6 as A\n', f"import teaching_0_2_6 as A\nA.PREV = ROOT/'{HERE}'\n")):
        assert t.count(a) == 1, a
        t = t.replace(a, b)
    exec(compile(t, str(f), 'exec'))
    raise SystemExit(0)

import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
import teaching_0_2_7 as A

CAMP = '_campus' if any(o.name.startswith('ST_') and o.type == 'MESH' for o in bpy.data.objects) else ''
F, I = A.F, A.W.WORLD.inverted()
fails = []
# 数字写在这里，不读改动数据：拆除处的净宽 x0 x1、原隔墙或门墙的 y0 y1（含墙砖），走通的起止 y
STORE = {'北楼 1': (-73.053, -70.612, 94.584, 94.838, 90.6, 98.8), '北楼 2': (-47.303, -44.834, 94.584, 94.838, 90.6, 98.8), '中楼 1': (-76.053, -73.612, 57.384, 57.638, 53.4, 61.6),
         '中楼 2': (-50.303, -47.834, 57.384, 57.638, 53.4, 61.6), '南楼 1': (-83.237, -80.790, 13.299, 13.551, 9.4, 17.5), '南楼 2': (-56.321, -53.830, 13.299, 13.551, 9.4, 17.5)}
PASS = {'北楼': (-61.354, -59.505, 98.068, 98.343, 89.2, 100.6), '中楼': (-64.354, -62.505, 60.868, 61.143, 51.9, 63.3), '南楼': (-71.560, -69.704, 16.750, 17.025, 7.8, 19.2)}


def need(ok, t):
    print(('通过 ' if ok else '失败 ')+t, flush=True)
    if not ok:
        fails.append(t)


def done(**k):
    (ROOT/HERE/f'audit_{job}{CAMP}.json').write_text(json.dumps(dict(k, 失败=fails), ensure_ascii=False, indent=1, default=str)+'\n', encoding='utf-8')
    print('结果', '全部通过' if not fails else f'{len(fails)} 项失败', flush=True)
    raise SystemExit(1 if fails else 0)


def verts(o):
    a = np.empty(len(o.data.vertices)*3, 'f')
    o.data.vertices.foreach_get('co', a)
    M = np.array(I@o.matrix_world)
    return a.reshape(-1, 3)@M[:3, :3].T+M[:3, 3]


if job == 'open':
    items = []
    for o in bpy.data.objects:
        if o.type == 'MESH' and o.name.startswith('JX_') and len(o.data.vertices) and not ('_储物间_' in o.name and any(q in o.name for q in ('空调', '长条灯'))):     # 挂件由 lining 查
            v = verts(o)
            items.append((o, v, v.min(0), v.max(0)))

    def scene(x0, x1, y0, y1, z0, z1):
        V, P, own = [], [], []
        for o, v, lo, hi in items:
            if lo[0] < x1 and hi[0] > x0 and lo[1] < y1 and hi[1] > y0 and lo[2] < z1 and hi[2] > z0:
                n = len(V)
                V += v.tolist()
                for q in o.data.polygons:
                    P.append([n+i for i in q.vertices])
                    own.append(o.name)
        return BVHTree.FromPolygons(V, P), own
    X_, Y_, Z_ = Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1))
    tall = {}
    for kind, places, floors in (('储物间', STORE, range(5)), ('楼梯通道', PASS, range(1, 5))):
        for k in floors:
            for name, (x0, x1, y0, y1, ya, yb) in places.items():
                tag, z = f'{k+1} 层{name} {kind}', F[k]
                skin = .015 if kind == '储物间' else 0.
                t, own = scene(x0-.4, x1+.4, ya, yb, z-.3, z+4.4)
                hit = lambda p, d, m: t.ray_cast(p, d, m)
                top = hit(Vector(((x0+x1)/2, y0-.6, z+1.5)), Z_, 5)[0].z-z
                tall.setdefault((kind, k), set()).add(round(top, 2))
                # 1 残留：拆除范围各边收 4 mm，里面没有面
                e = .004
                c = [(x, y, h) for x in (x0+skin+e, x1-skin-e) for y in (y0-e, y1+e) for h in (z+.02, z+top-e)]
                block = BVHTree.FromPolygons(c, [(0, 1, 3, 2), (4, 5, 7, 6), (0, 1, 5, 4), (2, 3, 7, 6), (0, 2, 6, 4), (1, 3, 7, 5)])
                left = {own[j] for _, j in block.overlap(t)}
                inner = [hit(Vector((x, y0-.05, h)), Y_, y1-y0+.1) for x in np.linspace(x0+skin+.02, x1-skin-.02, 15) for h in np.linspace(z+.03, z+top-.02, 20)]
                left |= {own[q[2]] for q in inner if q[0] is not None}
                # 2 走通：宽 0.60、高 2.00 m
                m = (x0+x1)/2
                stop = {own[q[2]] for q in (hit(Vector((m+a, ya, z+h)), Y_, yb-ya) for a in (-.30, -.15, 0, .15, .30) for h in (.05, .5, 1., 1.5, 2.)) if q[0] is not None}
                # 3 连续：跨过拆除处每 1.5 cm 量一次地面、顶面和两侧墙面
                ys = np.arange(y0-.20, y1+.20, .015)+.0037          # 再往北 0.22 m 是原有凸出的柱
                sheets = dict(地面=[(Vector((x, 0, z+1.2)), -Z_) for x in np.linspace(x0+.03, x1-.03, 7)], 顶面=[(Vector((x, 0, z+1.2)), Z_) for x in np.linspace(x0+.03, x1-.03, 7)],
                              西墙=[(Vector((m, 0, z+h)), -X_) for h in (.1, .6, 1.1, 1.3, 2.0, 2.5)], 东墙=[(Vector((m, 0, z+h)), X_) for h in (.1, .6, 1.1, 1.3, 2.0, 2.5)])
                rough, mats = [], []
                for s, rays in sheets.items():
                    for p, d in rays:
                        q = [hit(Vector((p.x, y, p.z)), d, 5) for y in ys]
                        if any(v[0] is None or v[1].dot(d) > -.999 for v in q) or max(v[3] for v in q)-min(v[3] for v in q) > .0015:
                            rough.append((s, round(p.x, 2), round(p.z-z, 2)))
                        look = {bpy.data.objects[own[v[2]]].name for v in q if v[0] is not None}
                        if len(look) > 1:
                            mats.append((s, sorted(look)))
                need(not left and not stop and not rough and not mats, f'{tag}：没有残留 {sorted(left)[:3]}，走得通 {sorted(stop)[:3]}，地面、顶面、两侧墙面连续 {rough[:3]} {mats[:2]}')
    print('净高', {f'{a} {k+1} 层': sorted(v) for (a, k), v in tall.items()})
    done(储物间=30, 楼梯通道=12, 净高={f'{a} {k+1} 层': sorted(v) for (a, k), v in tall.items()})

if job == 'lining':
    # 数字写在这里，不读构建数据：实景量值，见 references/教学楼 图 22
    G = [o for o in bpy.data.objects if o.type == 'MESH' and '_储物间_' in o.name and o.name.startswith('JX_')]
    KIND = ('墙面', '地面', '平顶', '长条灯_1', '长条灯_2', '空调_南', '空调_北')
    want = {f'JX_{k}F_储物间_{b[0]}{b[3]}_{q}' for k in range(1, 6) for b in STORE for q in KIND}
    need({o.name for o in G} == want and len(want) == 210, f'{len(G)} 个对象与计划相同：30 间，每间 7 个')
    need(all(o.get(k) for o in G for k in ('依据', '可信度', '未核实', '版本', A.REVIEW)), '都写了依据、可信度、未核实和复核属性')
    get = lambda k, b, q: bpy.data.objects[f'JX_{k+1}F_储物间_{b[0]}{b[3]}_{q}']
    same = all(get(k, b, q).data == get(1, b, q).data and (get(k, b, q).matrix_world.translation-get(1, b, q).matrix_world.translation-Vector((0, 0, F[k]-F[1]))).length < 1e-4 for b in STORE for q in KIND for k in range(2, 5))
    need(same and len({get(k, b, '长条灯_1').data for b in STORE for k in range(5)}) == 1, '三至五层与二层逐件相同，灯和空调共用网格')

    def tree(objs, grow=0.):
        V, P, own = [], [], []
        for o in objs:
            n, M = len(V), I@o.matrix_world
            N = o.data.vertex_normals if grow else None
            V += [M@(v.co+N[i].vector*grow) if grow else M@v.co for i, v in enumerate(o.data.vertices)]
            for q in o.data.polygons:
                P.append([n+i for i in q.vertices])
                own.append((o, q.index))
        return BVHTree.FromPolygons(V, P), own
    mat = lambda h: h[0].data.materials[h[0].data.polygons[h[1]].material_index].name
    X_, Y_, Z_ = Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1))
    size = {}
    for k in range(5):
        for b, (x0, x1, p0, p1, *_) in STORE.items():
            z, xc, ym, tag = F[k], (x0+x1)/2, (p0+p1)/2, f'{k+1} 层{b}'
            t, own = tree([get(k, b, q) for q in KIND])
            at = lambda p, d, m=9.: (lambda h: (None, None) if h[0] is None else (h[3], mat(own[h[2]])))(t.ray_cast(Vector(p), d, m))
            # 地面：沿房间中线偏 0.4 m 从南到北
            seq = []
            for y in np.arange(ym-4.6, ym+4.6, .005):
                h, m = at((xc+.4, y, z+1.), -Z_, 1.2)
                if m and abs(1.-h-.004) < 1e-3:
                    if seq and seq[-1][0] == m:
                        seq[-1][2] = y
                    else:
                        seq.append([m, y, y])
            names, wide = [q[0].split('_')[-1] for q in seq], [round(float(q[2]-q[1]+.005), 2) for q in seq]
            ok = names == ['深色边带', '教室浅灰', '深色边带', '拆墙补地', '深色边带', '教室浅灰', '深色边带'] and abs(wide[3]-.34) < .011 and all(abs(wide[i]-.20) < .021 for i in (0, 2, 4, 6)) and abs((seq[3][1]+seq[3][2])/2-ym) < .01
            joint = at((xc, ym+1.5, z+1.), -Z_, 1.2)[1]
            ok &= joint == 'JX_涂料_水磨石分格缝'
            # 墙面和顶：高度、材质
            low, high = at((xc, ym+.1, z+1.28), X_)[1], at((xc, ym+.1, z+1.32), X_)[1]
            wall = [at((xc, ym+v, z+h), d)[0] for v in (-.1, .1) for h in (.5, 1.9) for d in (X_, -X_)]
            top = at((xc, ym, z+1.), Z_)[0]+1.
            ok2 = low == 'JX_瓷砖_教室深灰墙砖' and high == 'ST_涂料_石膏_暖白' and all(abs(v-(x1-x0)/2+.015) < .003 for v in wall) and abs(top-3.03) < .002
            # 灯和空调
            box = lambda q: (lambda v: (v.min(0), v.max(0)))(verts(get(k, b, q)))
            a, c = [box(f'长条灯_{n}') for n in (1, 2)], [box(f'空调_{n}') for n in ('南', '北')]
            ok3 = all(abs(q[1][2]-z-3.03) < .001 and abs(q[0][2]-z-2.75) < .001 and abs((q[0][0]+q[1][0])/2-xc) < .001 and abs(q[1][0]-q[0][0]-1.2) < .001 for q in a)
            ok3 &= all(abs(q[0][0]-x0-.015) < .001 and abs(q[1][2]-z-3.03) < .001 for q in c) and abs(c[0][1][1]+c[1][0][1]-2*ym) < .002 and .2 < c[1][0][1]-c[0][1][1] < .9
            size.setdefault('空调之间', set()).add(round(float(c[1][0][1]-c[0][1][1]), 2))
            size.setdefault('灯到门墙', set()).add(round(float((a[0][0][1]+a[0][1][1])/2-seq[0][1]), 2))
            # 不碰原有构件；墙面和平顶可以贴着墙，只查挂件，也查门开到 90 度
            around = [o for o in bpy.data.objects if o.type == 'MESH' and o.name.startswith(f'JX_{k+1}F_') and '_储物间_' not in o.name and any(q in o.name for q in ('墙体与柱', '门框', '门扇', '平顶', '楼板'))]
            near = []
            for o in around:
                v = verts(o)
                if v[:, 0].min() < x1+.3 and v[:, 0].max() > x0-.3 and v[:, 1].min() < ym+5 and v[:, 1].max() > ym-5:
                    near.append(o)
            hang = tree([get(k, b, q) for q in KIND[3:]], -.001)[0]
            shell = tree([get(k, b, q) for q in KIND[:3]])[0]
            clash = sorted({o.name for o in near if tree([o])[0].overlap(hang)})
            leaf = [o for o in near if '门扇' in o.name and x0 < verts(o)[:, 0].mean() < x1]
            assert len(leaf) == 4, (tag, [o.name for o in leaf])
            poke = sorted({o.name for o in leaf if tree([o], -.001)[0].overlap(shell)})
            swing = 99
            inner = tree([get(k, b, q) for q in KIND])[0]
            for o in leaf:
                v = verts(o)
                north = v[:, 1].mean() > ym
                # 合页在靠墙的一侧，两扇都往里开
                left = v[:, 0].mean() < xc
                px, py, _ = I@o.matrix_world.translation       # 门扇的原点在合页轴上
                assert abs(px-(v[:, 0].min() if left else v[:, 0].max())) < .03, (o.name, px)
                turn = (1 if left else -1)*(-1 if north else 1)
                for g in range(0, 91, 10):
                    r = np.radians(turn*g)
                    w = v-(px, py, 0)
                    w = np.c_[w[:, 0]*np.cos(r)-w[:, 1]*np.sin(r)+px, w[:, 0]*np.sin(r)+w[:, 1]*np.cos(r)+py, w[:, 2]]
                    if g and BVHTree.FromPolygons(w.tolist(), [tuple(f.vertices) for f in o.data.polygons]).overlap(inner):
                        swing = min(swing, g-10)
                        break
            need(ok and ok2 and ok3 and not clash and not poke and swing >= 80, f'{tag}：地面分带 {wide}，墙砖 1.30 m、顶 {top:.2f} m，灯和空调就位；挂件不碰原有构件 {clash[:2]}，关着的门不碰面层 {poke[:2]}，门开到 {min(swing, 90)}°')
    print({q: sorted(v) for q, v in size.items()})
    done(对象=len(G), 尺寸={q: sorted(v) for q, v in size.items()})

if job == 'diff':
    def look(o):
        m = o.data
        b, c = np.empty(len(m.loops), 'i'), np.empty(len(m.polygons), 'i')
        m.loops.foreach_get('vertex_index', b)
        m.polygons.foreach_get('material_index', c)
        a, uv = np.empty(len(m.vertices)*3, 'f'), np.empty(len(m.loops)*2, 'f')
        m.vertices.foreach_get('co', a)
        m.uv_layers[0].data.foreach_get('uv', uv)
        where = str([[round(q, 5) for q in r] for r in o.matrix_world])+str([q.name for q in o.users_collection])+str([s.name for s in m.materials])
        return hash((a.tobytes(), b.tobytes(), c.tobytes(), uv.tobytes(), where, str(sorted((k, str(v)) for k, v in o.items()))))

    def faces(o):
        """每个面：四角的平面坐标、材质和贴图坐标。"""
        v, m = verts(o), o.data
        uv = np.empty(len(m.loops)*2, 'f')
        m.uv_layers[0].data.foreach_get('uv', uv)
        uv = uv.reshape(-1, 2)
        out = {}
        for p in m.polygons:
            c = v[list(p.vertices)]
            key = (tuple(sorted(tuple(int(round(q*500)) for q in r) for r in c.tolist())), m.materials[p.material_index].name, tuple(sorted(tuple(int(round(q*200)) for q in uv[i].tolist()) for i in p.loop_indices)))
            out[key] = (c.min(0), c.max(0))
        return out
    meshes = lambda: {o.name: o for o in bpy.data.objects if o.type == 'MESH'}
    P = [f'JX_{k}F_{b}_' for k in range(1, 6) for b in ('南楼', '中楼', '北楼')]
    EDIT = {p+q for p in P for q in ('墙体与柱', '平顶')}|{p+'外廊墙砖与涂料' for p in P if p[3] != '1'}
    GONE = {p+{'南': 'M15', '中': 'M14', '北': 'M13'}[p[6]]+q for p in P if p[3] != '1' for q in ('_门框', '_门扇L', '_门扇R')}
    now = meshes()
    new, geo = {n: look(o) for n, o in now.items()}, {n: faces(now[n]) for n in EDIT}
    marked = {o.name for o in bpy.data.objects if A.REVIEW in o.keys()}
    short = [n for n in EDIT if any(not now[n].get(k) for k in ('依据', '可信度', '未核实', '版本'))]
    mats, others = {m.name for m in bpy.data.materials if m.users}, sorted((o.name, o.type) for o in bpy.data.objects if o.type != 'MESH')
    loose = [i.name for i in bpy.data.images if i.users and i.source == 'FILE' and not i.packed_file]
    bpy.ops.wm.open_mainfile(filepath=str(A.BASE))
    was = meshes()
    old, geo0 = {n: look(o) for n, o in was.items()}, {n: faces(was[n]) for n in EDIT}
    need(old.keys()-new.keys() == GONE and len(GONE) == 36, f'删掉 {len(old.keys()-new.keys())} 个对象，都是 12 樘门的门框和门扇')
    added = new.keys()-old.keys()
    need(len(added) == 210 and all('_储物间_' in n for n in added), f'新增 {len(added)} 个对象，都是储物间内饰')
    ch = {n for n in new if n in old and new[n] != old[n]}
    need(ch == EDIT and len(EDIT) == 42, f'改动 {len(ch)} 个对象，都在计划内 {sorted(ch ^ EDIT)[:4]}；其余 {len(new)-len(ch)-len(added)} 个不变')
    need(marked == EDIT | added and not short, f'改动和新增的对象都写了复核属性，改动的还写了依据、可信度、未核实 {sorted(marked ^ (EDIT | added))[:4]} {short[:4]}')
    zones = [(a-.75, b+.75, c-9., d+.3) for a, b, c, d, *_ in PASS.values()]+[(a-.75, b+.75, c-3., d+.3) for a, b, c, d, *_ in STORE.values()]
    far, n = [], 0
    for q in EDIT:
        for key in geo[q].keys() ^ geo0[q].keys():
            lo, hi = (geo[q].get(key) or geo0[q].get(key))
            n += 1
            if '墙体' in q and hi[0]-lo[0] > 2 and hi[1]-lo[1] < .3:
                lo, hi = np.maximum(lo, [hi[0]-2.6, -999, -999]), hi  # 墙垛与教室凹口的墙原是一整块，只看靠门的一端
            if not any(lo[0] > z[0]-2.2 and hi[0] < z[1]+.6 and lo[1] > z[2] and hi[1] < z[3] for z in zones):
                far.append((q, np.round(lo, 2).tolist(), np.round(hi, 2).tolist()))
    need(not far, f'{n} 个变动的面都在拆除处 {far[:3]}')
    fresh = mats-{m.name for m in bpy.data.materials if m.users}
    need(fresh == {'JX_水泥_拆墙补地', 'JX_水磨石_深色边带'} and {m.name for m in bpy.data.materials if m.users} <= mats and others == sorted((o.name, o.type) for o in bpy.data.objects if o.type != 'MESH'), '新材质两种：拆墙处水泥、深色边带；原有材质和非网格对象不变')
    need(not loose, f'贴图都已内嵌 {loose[:3]}')
    done(未变=len(new)-len(ch)-len(added), 新增=len(added), 改动=len(ch), 删除=len(GONE), 变动的面=n)
raise SystemExit('没有这个任务 '+job)
