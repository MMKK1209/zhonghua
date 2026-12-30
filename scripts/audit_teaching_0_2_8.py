"""教学楼 0.2.8 的检查。除 diff 外单体和全校文件都能用，全校的结果写到 audit_任务_campus.json。

blender -b 模型.blend --factory-startup --disable-autoexec --python-exit-code 1 -P scripts/audit_teaching_0_2_8.py -- 任务
  water toilet swing reach mesh walk rail doors faces spec board steps sight floor wet room1 room2 copies heads yard props open lining
          沿用 audit_teaching_0_2_7.py，只改输出目录
          walk、wet、steps、open 查原有楼面和墙面，先在内存里拿掉储物柜，储物间里能不能走另由 lockers 查
          mesh 要求网格封闭；关闭款储物柜删掉了看不见的面，本来就不封闭，这两份单独查属性、UV、零面积面，其余照旧
          faces、doors 的储物柜只带二层南楼两间（可打开的和关闭的各一间），各间摆法相同由 lockers 查
  lockers 720 个对象：数量、蓝白排列、30 间摆法相同、落地、贴墙垛、不碰原有构件、不穿插，房门开得到底，过道走得通
  hinge   可打开的一间，120 扇柜门逐扇从 0 转到 110°，不碰墙、柜体和关着的门
  shut    关闭款与资产原件比：从外面各个方向看（底面以下除外），先碰到的面位置和材质都一样；钥匙孔按计划多凸出 0.25 mm，黑色零件不比这个距离
  diff    与 0.2.7 逐个对象比：原有的全部不变，只新增 720 个储物柜
"""
import json
from pathlib import Path
import sys

import bpy

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'scripts'))
job = sys.argv[sys.argv.index('--')+1]
HERE = 'previews/Teaching_0_2_8'
(ROOT/HERE).mkdir(parents=True, exist_ok=True)
BOX = lambda n: n.startswith('JX_') and '_储物柜_' in n
if job not in ('lockers', 'hinge', 'shut', 'diff'):
    drop = lambda test: [bpy.data.objects.remove(o, do_unlink=True) for o in [o for o in bpy.data.objects if BOX(o.name) and test(o)]]
    if job in ('walk', 'wet', 'steps', 'open'):
        drop(lambda o: True)
    if job in ('faces', 'doors'):
        drop(lambda o: not o.name.startswith(('JX_2F_储物柜_南1_', 'JX_2F_储物柜_南2_')))
    if job == 'mesh':
        import bmesh
        shut = [o for o in bpy.data.objects if BOX(o.name) and o.data.name.endswith('_关闭')]
        bad = [o.name for o in shut if any(not o.get(k) for k in ('依据', '可信度', '未核实', '版本'))]
        for m in {o.data for o in shut}:
            b = bmesh.new()
            b.from_mesh(m)
            if any(f.calc_area() < 1e-8 for f in b.faces) or any(not v.link_faces for v in b.verts) or not m.uv_layers or any(q is None for q in m.materials):
                bad.append(m.name)
            b.free()
        print('通过' if not bad else '失败', f'关闭款储物柜 {len(shut)} 个对象、{len({o.data for o in shut})} 份网格：属性、UV、材质齐全，无零面积面，无孤立点；按计划不封闭 {bad[:4]}')
        assert len(shut) == 580 and not bad
        drop(lambda o: o.data.name.endswith('_关闭'))
    f = ROOT/'scripts/audit_teaching_0_2_7.py'
    t = f.read_text(encoding='utf-8')
    subs = [("HERE = 'previews/Teaching_0_2_7'", f"HERE = '{HERE}'")]
    if job in ('faces', 'doors'):                             # 逐层沿用时把储物柜归到洁具一类，用同样的严格判据
        a = "    for a, b in ((\"HERE = 'previews/Teaching_0_2_6'\""
        subs.append((a, "    t = t.replace(\"or '_饮水_' in n)\\\")]\", \"or '_饮水_' in n or '_储物柜_' in n)\\\")]\")\n    assert \"'_储物柜_' in n\" in t\n"+a))
    for a, b in subs:
        assert t.count(a) == 1, a
        t = t.replace(a, b)
    exec(compile(t, str(f), 'exec'))
    raise SystemExit(0)

import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree
import teaching_0_2_8 as A

CAMP = '_campus' if any(o.name.startswith('ST_') and o.type == 'MESH' for o in bpy.data.objects) else ''
F, I = A.F, A.W.WORLD.inverted()
fails = []
# 数字和排列写在这里，不读摆法脚本。储物间净宽 x0 x1、原隔墙 y0 y1，同 0.2.7 的检查
STORE = {'北1': (-73.053, -70.612, 94.584, 94.838), '北2': (-47.303, -44.834, 94.584, 94.838), '中1': (-76.053, -73.612, 57.384, 57.638),
         '中2': (-50.303, -47.834, 57.384, 57.638), '南1': (-83.237, -80.790, 13.299, 13.551), '南2': (-56.321, -53.830, 13.299, 13.551)}
OPEN = 'JX_2F_储物柜_南1_'
# 面对柜子从左到右，自上而下四排；/ 是空开处。照图 3 和照片
WANT = {'西': ('蓝白蓝白蓝白白蓝白蓝白蓝/白蓝白', '白蓝白蓝白蓝蓝白蓝白蓝白/蓝白蓝', '白蓝白白蓝白蓝白蓝蓝白蓝/白蓝白', '蓝白蓝蓝白蓝白蓝白白蓝白/蓝白蓝'),
        '东': ('蓝白蓝蓝白蓝白蓝白蓝白蓝/白蓝白', '白蓝白白蓝白蓝白蓝白蓝白/蓝白蓝', '白蓝白白蓝白蓝白蓝蓝白蓝/蓝白蓝', '蓝白蓝蓝白蓝白蓝白白蓝白/白蓝白')}


def need(ok, t):
    print(('通过 ' if ok else '失败 ')+t, flush=True)
    if not ok:
        fails.append(t)


def done(**k):
    (ROOT/HERE/f'audit_{job}{CAMP}.json').write_text(json.dumps(dict(k, 失败=fails), ensure_ascii=False, indent=1, default=str)+'\n', encoding='utf-8')
    print('结果', '全部通过' if not fails else f'{len(fails)} 项失败', flush=True)
    raise SystemExit(1 if fails else 0)


def pts(o, M=None):
    a = np.empty(len(o.data.vertices)*3, 'f')
    o.data.vertices.foreach_get('co', a)
    M = np.array(I@(M or o.matrix_world))
    return a.reshape(-1, 3)@M[:3, :3].T+M[:3, 3]


def tree(objs, M=None):
    V, P, own = [], [], []
    for o in objs:
        n = len(V)
        V += pts(o, M).tolist()
        for q in o.data.polygons:
            P.append([n+i for i in q.vertices])
            own.append(o.name)
    return BVHTree.FromPolygons(V, P), own


BOXES = [o for o in bpy.data.objects if o.type == 'MESH' and BOX(o.name)]
room = lambda k, r: [o for o in BOXES if o.name.startswith(f'JX_{k+1}F_储物柜_{r}_')]


def around(k, r):
    """这一间四周的原有构件。"""
    x0, x1, p0, p1 = STORE[r]
    ym, out = (p0+p1)/2, []
    for o in bpy.data.objects:
        if o.type == 'MESH' and o.name.startswith(f'JX_{k+1}F_') and not BOX(o.name) and ('_储物间_' in o.name or any(q in o.name for q in ('墙体与柱', '门框', '门扇'))):
            v = pts(o)
            if v[:, 0].min() < x1+.3 and v[:, 0].max() > x0-.3 and v[:, 1].min() < ym+5 and v[:, 1].max() > ym-5:
                out.append(o)
    return out


X_, Y_, Z_ = Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1))

if job == 'lockers':
    opened = [o for o in BOXES if o.name.startswith(OPEN)]
    need(len(BOXES) == 720 and len(opened) == 140 and len({o.data for o in BOXES}) == 5, f'{len(BOXES)} 个对象，可打开的一间 {len(opened)} 个（20 组，每组柜体加 6 扇门），共用 {len({o.data for o in BOXES})} 份网格')
    need(all(o.get(q) for o in BOXES for q in ('依据', '可信度', '未核实', '版本', '说明', A.REVIEW)), '都写了依据、可信度、未核实和复核属性')
    aisle, back = set(), set()
    plan = {}
    for k in range(5):
        for r, (x0, x1, p0, p1) in STORE.items():
            tag, z, xc, ym = f'{k+1} 层{r}', F[k], (x0+x1)/2, (p0+p1)/2
            here, near = room(k, r), around(k, r)
            units = [o for o in here if o.parent is None]
            t, own = tree(here)
            u, uown = tree(near)
            # 蓝白排列：从过道朝墙，每扇门打一条射线到门的右下部
            look = {}
            face = {}
            for s, d in (('西', -1), ('东', 1)):
                rows = []
                for h in (1.21, .84, .46, .09):
                    line = ''
                    starts = [-1.80+.96*n for n in range(4)]+[2.60] if d < 0 else [1.04-.96*n for n in range(4)]+[-3.56]
                    for n, y in enumerate(starts):
                        line += '/' if n == 4 else ''
                        for c in range(3):
                            q = ym+y+(.32*c+.26 if d < 0 else .96-.32*c-.26)      # 面朝西时右手是北，面朝东时右手是南
                            hit = t.ray_cast(Vector((xc, q, z+h)), X_*d, 2)
                            o = bpy.data.objects[own[hit[2]]] if hit[0] else None
                            base = 0 if not o else hit[2]-own.index(o.name)
                            m = o.data.materials[o.data.polygons[base].material_index].name if o else ''
                            line += '蓝' if '柜门_蓝' in m else '白' if '柜门_白' in m else '?'
                            if o:
                                face.setdefault(s, set()).add(round(hit[3], 3))
                    rows.append(line)
                look[s] = tuple(rows)
            good = look == WANT and all(max(v)-min(v) < .002 for v in face.values())
            aisle.add(round(sum(max(v) for v in face.values()), 2))
            # 落地、总高、柜背到墙垛
            v = np.concatenate([pts(o) for o in here])
            sit = abs(v[:, 2].min()-z-.004) < .0006 and abs(v[:, 2].max()-z-1.503) < .002
            gaps = []
            for d in (-1, 1):
                q = v[(v[:, 0]-xc)*d > 0]
                edge = (q[:, 0]*d).max()
                wall = u.ray_cast(Vector((xc, ym+1.93, z+.8)), X_*d, 2)[3]   # 北侧墙垛
                gaps.append(round(float(xc*d+wall-edge), 4))
            back |= set(gaps)
            lean = all(.006 < g < .012 for g in gaps)
            # 柜底与地面面层正好贴合（上面 sit 已查高度），地面用抬高 0.5 mm 的柜子查，其余原位查
            ground = [o for o in near if o.name.endswith('_地面')]
            g, _ = tree(ground)
            up = BVHTree.FromPolygons([(a, b, c+.0005) for a, b, c in np.concatenate([pts(o) for o in here]).tolist()], [[m+i for i in q.vertices] for o, m in zip(here, np.cumsum([0]+[len(o.data.vertices) for o in here])) for q in o.data.polygons])
            assert len(ground) == 1
            clash = sorted({uown[j] for _, j in t.overlap(u)}-{ground[0].name})+[ground[0].name]*bool(up.overlap(g))
            # 房门往里开到 90 度
            swing = 90
            leaves = [o for o in near if '门扇' in o.name and x0 < pts(o)[:, 0].mean() < x1]
            assert len(leaves) == 4, tag
            for o in leaves:
                w = pts(o)
                px, py, _ = I@o.matrix_world.translation
                turn = (1 if w[:, 0].mean() < xc else -1)*(-1 if w[:, 1].mean() > ym else 1)
                for g in range(0, 91, 10):
                    a = np.radians(turn*g)
                    e = w-(px, py, 0)
                    e = np.c_[e[:, 0]*np.cos(a)-e[:, 1]*np.sin(a)+px, e[:, 0]*np.sin(a)+e[:, 1]*np.cos(a)+py, e[:, 2]]
                    if BVHTree.FromPolygons(e.tolist(), [tuple(f.vertices) for f in o.data.polygons]).overlap(t):
                        swing = min(swing, g-10)
                        break
            # 过道：两头的门之间，宽 1.2、高 2.0 m 没有东西
            stop = {(own if w is t else uown)[q[2]] for w in (t, u) for a in np.linspace(-.6, .6, 13) for h in (.05, .3, .6, 1., 1.4, 1.7, 2.) for q in [w.ray_cast(Vector((xc+a, ym-4.0, z+h)), Y_, 8.0)] if q[0]}
            key = sorted((o.name.split('_', 4)[-1], tuple(round(q, 3) for q in (I@o.matrix_world).translation-Vector((xc, ym, z)))[1:]) for o in units)
            key = [(n.replace('_柜体', ''), p) for n, p in key]
            plan[k, r] = str(sorted(key))
            need(len(units) == 20 and good and sit and lean and not clash and swing == 90 and not stop, f'{tag}：20 组，蓝白排列与图相同 {"" if good else look}，落地、高 1.50 m，柜背离墙垛 {gaps} m，不碰原有构件 {clash[:2]}，房门开到 {swing}°，过道走得通 {sorted(stop)[:2]}')
    need(len(set(plan.values())) == 1, '30 间的摆法相同')
    # 柜子之间不穿插：排法相同，查两间
    for r in ('南1', '南2'):
        g = {}
        for o in room(1, r):
            g.setdefault((o.parent or o).name, []).append(o)
        ts = {n: tree(v)[0] for n, v in g.items()}
        ns = sorted(ts)
        hit = [(a, b) for i, a in enumerate(ns) for b in ns[i+1:] if ts[a].overlap(ts[b])]
        need(len(ns) == 20 and not hit, f'2 层{r}：20 组之间不相碰 {hit[:2]}')
    print('过道净宽', sorted(aisle), '柜背离墙垛', sorted(back))
    done(对象=len(BOXES), 过道净宽=sorted(aisle), 柜背离墙垛=sorted(back))

if job == 'hinge':
    here = [o for o in BOXES if o.name.startswith(OPEN)]
    doors = [o for o in here if o.parent]
    need(len(doors) == 120 and all(o.parent.data.name.endswith('柜体_LOD0') and abs(o.matrix_basis.to_euler().z) < 1e-6 and list(o.lock_rotation) == [True, True, False] for o in doors), f'{len(doors)} 扇柜门，都关着，只能绕竖轴转')
    wall = tree(around(1, '南1'))[0]
    single = {o.name: tree([o])[0] for o in here}
    centre = {o.name: pts(o).mean(0) for o in here}
    low = {}
    for d in doors:
        others = [n for n in single if n != d.name and np.linalg.norm(centre[n]-centre[d.name]) < 1.3]
        best = 110
        for a in range(0, 111, 5):
            t = tree([d], d.matrix_world@Matrix.Rotation(np.radians(a), 4, 'Z'))[0]
            if t.overlap(wall) or any(t.overlap(single[n]) for n in others):
                best = a-5
                break
        low[d.name] = best
    need(min(low.values()) == 110, f'每扇都能开到 {min(low.values())}° {[n for n, v in low.items() if v < 110][:4]}')
    done(柜门=len(doors), 最小开角=min(low.values()))

if job == 'shut':
    me = {k: next(o.data for o in BOXES if o.data.name.endswith(f'蓝白{k}_关闭')) for k in 'AB'}
    cut = {k: ([tuple(v.co) for v in m.vertices], [tuple(p.vertices) for p in m.polygons], [m.materials[p.material_index].name for p in m.polygons]) for k, m in me.items()}
    with bpy.data.libraries.load(str(A.ASSET), link=False) as (src, dst):
        dst.objects = [n for n in src.objects if n.startswith('SM_储物柜_蓝白') and n.endswith('_LOD0')]
    rng = np.random.default_rng(28)
    norm = lambda n: n.replace('JX_', '').replace(' | ', '_').replace(' · ', '_').replace('(可换色)', '')[:9]
    for k in 'AB':
        V, P, mat = [], [], []
        for o in dst.objects:
            if f'蓝白{k}' in o.name:
                n, M = len(V), o.matrix_basis if o.parent else Matrix()
                V += [tuple(M@v.co) for v in o.data.vertices]
                P += [[n+i for i in p.vertices] for p in o.data.polygons]
                mat += [o.data.materials[p.material_index].name for p in o.data.polygons]
        full, less = BVHTree.FromPolygons(V, P), BVHTree.FromPolygons(*cut[k][:2])
        n, bad, holes = 0, 0, []
        for i in range(200000):
            d = rng.normal(size=3)
            d /= np.linalg.norm(d)
            if i % 4:                                         # 四分之三从正面来
                d[1] = -abs(d[1])
            aim = np.array((rng.uniform(-.48, .48), rng.uniform(-.38, 0), rng.uniform(0, .75)))
            p, q = Vector(aim+d*3), Vector(-d)
            a = full.ray_cast(p, q)
            if a[0] is None or min(p.z, a[0].z) < 0:          # 柜子立在地面或下面一组上，不会从底下往上看
                continue
            n += 1
            b = less.ray_cast(p, q)
            if b[0] is None or abs(a[3]-b[3]) > (1e-4 if '黑' not in mat[a[2]] else 6e-3) or norm(mat[a[2]]) != norm(cut[k][2][b[2]]):
                bad += 1
                holes.append((round((b[3] or 9)-a[3], 4), [round(c, 3) for c in a[0]]))
        need(bad <= n*2e-5, f'{k} 型：{n} 条外部射线，先碰到的面与原件不同的 {bad} 条 {holes[:4]}')
    done()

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
    grab = lambda: ({o.name: look(o) for o in bpy.data.objects if o.type == 'MESH'}, sorted((o.name, o.type) for o in bpy.data.objects if o.type != 'MESH'), {m.name for m in bpy.data.materials if m.users})
    marked = {o.name for o in bpy.data.objects if A.REVIEW in o.keys()}
    new, other, mats = grab()
    loose = [i.name for i in bpy.data.images if i.users and i.source == 'FILE' and not i.packed_file]
    dup = [m for m in mats if m[-4:-3] == '.' and m[-3:].isdigit()]
    bpy.ops.wm.open_mainfile(filepath=str(A.BASE))
    old, other0, mats0 = grab()
    ch = [n for n in old if new.get(n) != old[n]]
    added = new.keys()-old.keys()
    need(not ch and other == other0, f'原有 {len(old)} 个网格对象和其他对象全部不变 {ch[:4]}')
    need(len(added) == 720 and all(BOX(n) for n in added) and marked == added, f'新增 {len(added)} 个，都是储物柜，都写了复核属性')
    need(mats0 <= mats and all(m.startswith('JX_储物柜_') for m in mats-mats0) and not dup, f'新材质 {len(mats-mats0)} 种，都是储物柜的；没有重复材质 {dup[:3]}')
    need(not loose, f'贴图都已内嵌 {loose[:3]}')
    done(未变=len(old), 新增=len(added), 新材质=sorted(mats-mats0))
raise SystemExit('没有这个任务 '+job)
