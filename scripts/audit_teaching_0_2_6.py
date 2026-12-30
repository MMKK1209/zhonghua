"""教学楼 0.2.6 的检查。除 diff 外单体和全校文件都能用，全校的结果写到 audit_任务_campus.json。

blender -b 模型.blend --factory-startup --disable-autoexec --python-exit-code 1 -P scripts/audit_teaching_0_2_6.py -- 任务
  toilet swing reach mesh walk rail doors faces spec board steps sight floor wet room1 room2 copies heads yard props
         沿用 audit_teaching_0_2_5.py，断言不变，只改输出目录
         walk、wet、steps 查原有楼面，先在内存里连饮水机一起拿掉，房间里另由 water 查；faces 的饮水机网格与洁具同样用严格判据
  water  六台的位置、朝向和共用网格，不碰墙、柱、门、砖和楼面，落地贴墙，门开得到底，从走廊走得到机器前
  diff   与 0.2.5 逐个对象比：原有的全部不变，只多出计划内的 48 个
"""
import json
from pathlib import Path
import sys

import bpy

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'scripts'))
job = sys.argv[sys.argv.index('--')+1]
HERE = 'previews/Teaching_0_2_6'
WATER = lambda n: n.startswith('JX_') and '_饮水_' in n
(ROOT/HERE).mkdir(parents=True, exist_ok=True)
if job not in ('water', 'diff'):
    if job in ('walk', 'wet', 'steps'):
        for o in [o for o in bpy.data.objects if WATER(o.name)]:
            bpy.data.objects.remove(o, do_unlink=True)
    f = ROOT/'scripts/audit_teaching_0_2_5.py'
    t = f.read_text(encoding='utf-8')
    swap = [("HERE = 'previews/Teaching_0_2_5'", f"HERE = '{HERE}'"), ('import teaching_0_2_5 as A\n', f"import teaching_0_2_5 as A\nA.PREV = ROOT/'{HERE}'\n")]
    if job in ('walk', 'wet', 'doors', 'faces'):
        swap += [("MINE = lambda n: n.startswith('JX_') and '_厕所_' in n", "MINE = lambda n: n.startswith('JX_') and ('_厕所_' in n or '_饮水_' in n)")]
    if job in ('doors', 'faces'):                             # 南楼的一台在一层，也要留下
        swap += [("and o.name[3] != '2' and not", "and o.name[3] != '2' and '_南饮_' not in o.name and not")]
    for a, b in swap:
        assert t.count(a) == 1, a
        t = t.replace(a, b)
    exec(compile(t, str(f), 'exec'))
    raise SystemExit(0)

import bmesh
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree
import teaching_0_2_6 as A
import teaching_plan_0_1_2 as D

CAMP = '_campus' if any(o.name.startswith('ST_') and o.type == 'MESH' for o in bpy.data.objects) else ''
F, L, I = A.F, A.L, A.W.WORLD.inverted()
fails = []
DOWN, UP = Vector((0, 0, -1)), Vector((0, 0, 1))


def need(ok, t):
    print(('通过 ' if ok else '失败 ')+t, flush=True)
    if not ok:
        fails.append(t)


def done(**k):
    (A.PREV/f'audit_{job}{CAMP}.json').write_text(json.dumps(dict(k, 失败=fails), ensure_ascii=False, indent=1, default=str)+'\n', encoding='utf-8')
    print('结果', '全部通过' if not fails else f'{len(fails)} 项失败', flush=True)
    raise SystemExit(1 if fails else 0)


def soup(objs, grow=0., turn=None):
    V, P, own = [], [], []
    for o in objs:
        M, k = I@(turn or o.matrix_world), len(V)
        b = bmesh.new()
        b.from_mesh(o.data)
        b.normal_update()
        V += [M@(v.co+v.normal*grow) for v in b.verts]
        b.free()
        for q in o.data.polygons:
            P.append([k+i for i in q.vertices])
            own.append(o.name)
    return BVHTree.FromPolygons(V, P), own


def box(o):
    c = [I@o.matrix_world@Vector(q) for q in o.bound_box]
    return [(min(q[i] for q in c), max(q[i] for q in c)) for i in range(3)]


mine = [o for o in bpy.data.objects if o.type == 'MESH' and WATER(o.name)]
# 数字写在这里，不读布置数据：房间内墙面 x0 x1 y0 y1、室内地面、机器中线到墙的点、正面朝向、门、门轴处开到底的角度、走廊起点
ROOM = {'廊饮': dict(r=(-15.936, -13.812, 53.625, 55.723), rise=.004, at=(-13.822, 54.674), out=(-1, 0), door=('长廊', (-16.152, -15.936, 54.65, 55.615)), start=(-17.0, 55.1)),
        '南饮': dict(r=(-35.588, -33.407, 10.02, 13.292), rise=.35, at=(-34.4975, 13.2817), out=(0, -1), door=('南楼', (-35.351, -34.293, 9.768, 10.02)), start=(-34.8, 8.2))}
SPOT = [('廊饮', k) for k in range(5)]+[('南饮', 0)]

if job == 'water':
    names = {o.name for o in mine}
    want = {f'JX_{k+1}F_饮水_{r}_{q}' for r, k in SPOT for q in ('墙砖', '吊顶', '筒灯', '地漏_01', '饮水机_01', '前置滤芯_01', '进水软管_01', '排水管_01')}
    need(names == want, f'{len(names)} 个对象与计划相同：六台饮水机，六间房 {sorted(names ^ want)[:4]}')
    get = lambda r, k, q: bpy.data.objects[f'JX_{k+1}F_饮水_{r}_{q}']
    PARTS = ('饮水机_01', '前置滤芯_01', '进水软管_01', '排水管_01')
    share = {q: {get(r, k, q).data for r, k in SPOT} for q in PARTS}
    need(all(len(v) == 1 for v in share.values()), '六台共用四份网格')
    for r, k in SPOT:
        R, tag = ROOM[r], f'{k+1} 层{L.WHAT[r]}'
        near = [d for d in D.doors(k) if d[1] == R['door'][0] and max(abs(a-b) for a, b in zip(d[4], R['door'][1])) < .02]    # 各层编号不同，按门洞位置找
        assert len(near) == 1, (r, k, near)
        z0 = F[k]+R['rise']
        body = get(r, k, '饮水机_01')
        M = I@body.matrix_world
        face = M.to_3x3()@Vector((0, -1, 0))
        off = (M.translation-Vector((*R['at'], z0))).length
        need(off < .002 and (face-Vector((*R['out'], 0))).length < 1e-4, f'{tag}：靠墙居中，差 {off*1000:.1f} mm，正面朝{"西" if R["out"][0] else "南"}对着门')
        zone = (R['r'][0]-1.2, R['r'][1]+1.2, R['r'][2]-1.5, R['r'][3]+1.2)
        old = []
        for o in bpy.data.objects:
            if o.type == 'MESH' and o.name.startswith('JX_') and not WATER(o.name):
                b = box(o)
                if b[0][0] < zone[1] and b[0][1] > zone[0] and b[1][0] < zone[3] and b[1][1] > zone[2] and b[2][0] < z0+3 and b[2][1] > F[k]-.2:
                    old.append(o)
        base = [o for o in old if '地砖' in o.name or '楼板' in o.name or '台阶与地面' in o.name]
        door = [o for o in old if o.name == f'JX_{k+1}F_{near[0][0]}_门扇']
        assert len(door) == 1 and base, (r, k)
        solid, own = soup([o for o in old if o not in base and o not in door])
        lining, slab = soup([get(r, k, '墙砖')], -.0010)[0], soup(base, -.0010)[0]
        things = [get(r, k, q) for q in (*PARTS, '地漏_01')]
        hit = []
        for o in things:
            t = soup([o])[0]
            hit += [(o.name, own[j]) for _, j in t.overlap(solid)]+[(o.name, '墙砖')]*bool(t.overlap(lining))
            hit += [(o.name, '地面')]*bool('地漏' not in o.name and t.overlap(slab))
        need(not hit, f'{tag}：机器、滤芯、水管不碰 {len(old)-len(base)} 个原有构件，没有插进墙砖和地面 {sorted(set(hit))[:4]}')
        low = {q: min(v.z for v in (I@get(r, k, q).matrix_world@p.co for p in get(r, k, q).data.vertices))-z0 for q in ('饮水机_01', '排水管_01')}
        need(all(-.0005 < v < .0010 for v in low.values()), f'{tag}：脚轮和排水管落在地面上，差 {max(abs(v) for v in low.values())*1000:.1f} mm')
        tiles = soup([get(r, k, '墙砖')])[0]
        n = -Vector((*R['out'], 0))
        gap = []
        for q in ('前置滤芯_01', '进水软管_01'):
            o = get(r, k, q)
            V = [I@o.matrix_world@v.co for v in o.data.vertices]
            p = max(V, key=lambda v: v.dot(n))
            h = tiles.ray_cast(p-n*.01, n, .03)
            gap.append(9 if h[0] is None else h[3]-.01)
        need(max(gap) < .001, f'{tag}：滤芯和角阀贴在墙砖上，缝 {max(gap)*1000:.1f} mm')
        lid = soup([get(r, k, '吊顶'), get(r, k, '筒灯')])[0]
        c = Vector(((R['r'][0]+R['r'][1])/2, (R['r'][2]+R['r'][3])/2, z0+.5))
        p = lid.ray_cast(c, UP, 5)
        need(p[0] is not None and abs(p[0].z-z0-2.70) < .02, f'{tag}：吊顶离地 {p[0].z-z0:.2f} m')
        # 门：从现在的关闭状态转到 90 度
        no, _, _, axis, rc, how = near[0]
        o = door[0]
        fixed = soup([q for q in things if '地漏' not in q.name]+[get(r, k, '墙砖'), get(r, k, '吊顶')])[0]
        b = box(o)
        ends = b[1] if axis == 'y' else b[0]
        pivot = ends[1] if how['hinge'] > 0 else ends[0]
        P = Vector((sum(b[0])/2, pivot, 0)) if axis == 'y' else Vector((pivot, sum(b[1])/2, 0))
        sign = how['hinge']*how['swing']*(1 if axis == 'y' else -1)
        top = 0
        for a in range(0, 91, 5):
            T = A.W.WORLD@Matrix.Translation(P)@Matrix.Rotation(np.radians(sign*a), 4, 'Z')@Matrix.Translation(-P)@I@o.matrix_world
            if soup([o], turn=T)[0].overlap(fixed):
                break
            top = a
        side = np.mean([(I@T@v.co)[0 if axis == 'y' else 1] for v in o.data.vertices])-(P.x if axis == 'y' else P.y)
        need(top >= 85 and side*how['swing'] > .3, f'{tag}：门从关着往{"里" if r == "廊饮" else "外"}开到 {top}°，不碰机器和墙砖')
        # 走：人宽 0.40、高 1.90 m，门扇不算，台阶每级不超过 0.16 m
        t, _ = soup([q for q in old if q not in door]+things[:4]+[get(r, k, '墙砖'), get(r, k, '吊顶')])
        S, X, Y = .07, np.arange(zone[0]-.3, zone[1], .07), np.arange(zone[2]-.8, zone[3], .07)
        H = np.full((len(X), len(Y)), np.nan)
        dirs = [Vector((np.cos(a), np.sin(a), 0)) for a in np.arange(0, 2*np.pi, np.pi/4)]
        for i, x in enumerate(X):
            for j, y in enumerate(Y):
                p = t.ray_cast(Vector((x, y, F[k]+1.4)), DOWN, 1.8)[0]
                if p is not None and p.z < F[k]+.45 and t.ray_cast(p+Vector((0, 0, .02)), UP, 1.88)[0] is None and all(t.ray_cast(p+Vector((0, 0, h)), d, .20)[0] is None for h in (.35, 1., 1.6) for d in dirs):
                    H[i, j] = p.z
        i, j = (int(round((R['start'][n_]-A_[0])/S)) for n_, A_ in ((0, X), (1, Y)))
        assert not np.isnan(H[i, j]), (r, k)
        seen, todo = {(i, j)}, [(i, j)]
        while todo:
            i, j = todo.pop()
            for a, b_ in ((i+1, j), (i-1, j), (i, j+1), (i, j-1)):
                if 0 <= a < len(X) and 0 <= b_ < len(Y) and (a, b_) not in seen and not np.isnan(H[a, b_]) and abs(H[a, b_]-H[i, j]) < .16+.01:
                    seen.add((a, b_))
                    todo.append((a, b_))
        p = M@Vector((0, -.545-.25, 0))
        d = min(np.hypot(X[i]-p.x, Y[j]-p.y) for i, j in seen)
        need(d < .12, f'{tag}：从走廊走得到机器正前方 0.25 m 处，差 {d:.2f} m')
    done(对象=len(mine), 台=len(SPOT))

if job == 'diff':
    def sig(o):
        m = o.data
        a, b, c = np.empty(len(m.vertices)*3, 'f'), np.empty(len(m.loops), 'i'), np.empty(len(m.polygons), 'i')
        m.vertices.foreach_get('co', a)
        m.loops.foreach_get('vertex_index', b)
        m.polygons.foreach_get('material_index', c)
        uv = np.empty(len(m.loops)*2, 'f')
        m.uv_layers[0].data.foreach_get('uv', uv)
        return hash((a.tobytes(), b.tobytes(), c.tobytes(), uv.tobytes(), str([[round(q, 5) for q in r] for r in o.matrix_world]), str([q.name for q in o.users_collection]),
                     str([s.name for s in m.materials]), str(sorted((k, str(v)) for k, v in o.items()))))
    grab = lambda: {o.name: sig(o) for o in bpy.data.objects if o.type == 'MESH'}
    new, added = grab(), {o.name for o in mine}
    marked = {o.name for o in bpy.data.objects if A.REVIEW in o.keys()}
    short = [o.name for o in mine if any(not o.get(k) for k in ('依据', '可信度', '未核实', '版本'))]
    mats = {m.name for m in bpy.data.materials if m.users}
    loose = [i.name for i in bpy.data.images if i.users and i.source == 'FILE' and not i.packed_file]
    bpy.ops.wm.open_mainfile(filepath=str(A.BASE))
    old, had = grab(), {m.name for m in bpy.data.materials if m.users}
    ch = [k for k in old if new.get(k) != old[k]]
    need(not ch, f'原有 {len(old)} 个对象全部不变 {ch[:4]}')
    need(new.keys()-old.keys() == added and len(added) == 48, f'新增 {len(added)} 个，都是饮水机房间的')
    need(marked == added and not short, f'新增对象都写了复核属性、依据、可信度、未核实 {sorted(marked ^ added)[:4]} {short[:4]}')
    need(had <= mats and all(m.startswith('JX_饮水机_') for m in mats-had), f'新材质 {len(mats-had)} 种：{"、".join(sorted(mats-had))}')
    need(not loose, f'贴图都已内嵌 {loose[:3]}')
    done(未变=len(old), 新增=len(added), 新材质=sorted(mats-had))
raise SystemExit('没有这个任务 '+job)
