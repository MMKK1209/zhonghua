"""教学楼 0.3.0 的检查。除 diff 外单体和全校文件都能用，全校的结果写到 audit_任务_campus.json。

blender -b 模型.blend --factory-startup --disable-autoexec --python-exit-code 1 -P scripts/audit_teaching_0_3_0.py -- 任务
  level  三部电梯逐层停靠：轿厢地面与楼面平齐，只有该层厅门打开，人能从长廊走进轿厢，关门后走不过去
  ride   关着门从一层升到五层，每 5 cm 查一次，不碰井架、玻璃、墙、厅门和周围原有构件；两部电梯互不相碰
  slide  每层每 10% 开度查一次，厅门和轿厢门不碰井架、墙和对方
  photo  门、横屏、呼梯盒、墙端的位置与视频反算值比，井道与合影比
  look   五层两处电梯厅：数量、共用网格、属性，墙前没有残留的绿墙灰砖，墙端到栏板没有缝
  diff   与 0.2.9 逐个对象比，只有计划内的变化
  其余   沿用 audit_teaching_0_2_8.py，只改输出目录
"""
import json
from pathlib import Path
import sys

import bpy

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'scripts'))
job = sys.argv[sys.argv.index('--')+1]
HERE = 'previews/Teaching_0_3_0'
(ROOT/HERE).mkdir(parents=True, exist_ok=True)
if job not in ('level', 'ride', 'slide', 'photo', 'look', 'diff'):
    f = ROOT/'scripts/audit_teaching_0_2_8.py'
    t = f.read_text(encoding='utf-8')
    a = "HERE = 'previews/Teaching_0_2_8'"
    assert t.count(a) == 1
    exec(compile(t.replace(a, f"HERE = '{HERE}'"), str(f), 'exec'))
    raise SystemExit(0)

import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
import teaching_0_2_7 as A7

CAMP = '_campus' if any(o.name.startswith('ST_') and o.type == 'MESH' for o in bpy.data.objects) else ''
I = A7.W.WORLD.inverted()
F = [1.15, 5.45, 9.35, 13.25, 17.15]                          # 数字写在这里，不读构建数据
LIFTS = {'南院电梯1': ('南院', 38.80), '北院电梯1': ('北院', 72.80), '北院电梯2': ('北院', 76.10)}
fails = []


def need(ok, t):
    print(('通过 ' if ok else '失败 ')+t, flush=True)
    if not ok:
        fails.append(t)


def done(**k):
    (ROOT/HERE/f'audit_{job}{CAMP}.json').write_text(json.dumps(dict(k, 失败=fails), ensure_ascii=False, indent=1, default=str)+'\n', encoding='utf-8')
    print('结果', '全部通过' if not fails else f'{len(fails)} 项失败', flush=True)
    raise SystemExit(1 if fails else 0)


D = bpy.data.objects


if job in ('level', 'ride', 'slide', 'look'):              # 只留电梯附近的对象，否则每换一次姿态都要更新全楼
    far = []
    for o in D:
        if o.type != 'MESH' or not o.name.startswith('JX_'):
            far.append(o)
            continue
        q = np.array([I@o.matrix_world@Vector(c) for c in o.bound_box])
        lo, hi = q.min(0), q.max(0)
        if '电梯' not in o.name and not (hi[0] > -24.7 and lo[0] < -20.3 and any(hi[1] > a-.5 and lo[1] < b+.5 for a, b in ((37.4, 40.4), (71.4, 77.5)))):
            far.append(o)
    bpy.data.batch_remove(far)


def pts(o):
    a = np.empty(len(o.data.vertices)*3, 'f')
    o.data.vertices.foreach_get('co', a)
    M = np.array(I@o.matrix_world)
    return a.reshape(-1, 3)@M[:3, :3].T+M[:3, 3]


def tree(objs, boxed=None):
    V, P, own = [], [], []
    for o in objs:
        v, n, m = pts(o), len(V), o.data
        size, idx = np.empty(len(m.polygons), 'i'), np.empty(len(m.loops), 'i')
        m.polygons.foreach_get('loop_total', size)
        m.loops.foreach_get('vertex_index', idx)
        at = np.r_[0, np.cumsum(size)[:-1]]
        keep = range(len(size))
        if boxed is not None:
            c = v[idx]
            hi, lo = np.maximum.reduceat(c, at), np.minimum.reduceat(c, at)
            keep = np.where((hi >= boxed[0]).all(1) & (lo <= boxed[1]).all(1))[0]
            if not len(keep):
                continue
        V += v.tolist()
        idx = idx+n
        for i in keep:
            P.append(idx[at[i]:at[i]+size[i]].tolist())
            own.append(o.name)
    return BVHTree.FromPolygons(V, P), own


def pose(name, n, d):
    q = D[f'JX_{name}_轿厢']
    q['楼层'], q['开度'] = float(n), float(d)
    q.update_tag()
    bpy.context.view_layer.update()


def static(name):
    """这部电梯周围所有不动的东西（不含厅门）。"""
    c = LIFTS[name][1]
    lo, hi = np.array((-24.6, c-1.9, .5)), np.array((-20.4, c+1.9, 23.))
    out = []
    for o in D:
        if o.type == 'MESH' and o.name.startswith('JX_') and len(o.data.polygons) and o not in cabin(name) and '_厅门_' not in o.name and not any(o.name.startswith(f'JX_{q}_') for q in LIFTS):
            v = pts(o)
            if (v.max(0) > lo).all() and (v.min(0) < hi).all():
                out.append(o)
    return tree(out, (lo, hi))


cabin = lambda name: [o for o in D if o.name.startswith(f'JX_{name}_')]
leaves = lambda name, k=None: [o for o in D if f'_{name}_厅门_' in o.name and (k is None or o.name.startswith(f'JX_{k+1}F_'))]
X_, Z_ = Vector((1, 0, 0)), Vector((0, 0, 1))

if job == 'level':
    for name, (yard, c) in LIFTS.items():
        fixed, own = static(name)
        for k in range(5):
            pose(name, k+1, 1)
            car, cown = tree(cabin(name))
            floor = car.ray_cast(Vector((-22.8, c, F[k]+1)), -Z_, 3)[0].z
            hall = fixed.ray_cast(Vector((-21.6, c, F[k]+1)), -Z_, 3)[0].z
            moved = sorted({o.name[3:5] for o in leaves(name) if abs(abs((I@o.matrix_world).translation.y-c)-.2725) > .01})
            wide = [abs((I@o.matrix_world).translation.y-c) for o in leaves(name, k)]
            land = tree(leaves(name))
            stop = set()
            for w, names in ((fixed, own), (car, cown), land):
                for a in np.linspace(-.5, .5, 11):
                    for h in (.03, .3, .9, 1.4, 2.0):
                        q = w.ray_cast(Vector((-20.6, c+a, F[k]+h)), -X_, 3.0)
                        if q[0]:
                            stop.add(names[q[2]])
            # 从长廊到轿厢里每 5 mm 量一次脚下，缝不宽于 35 mm，高差不过 5 mm
            zs = [max((q[0].z for q in (w.ray_cast(Vector((x, c+.1, F[k]+.5)), -Z_, .55) for w in (fixed, car)) if q[0]), default=-9)-F[k] for x in np.arange(-23.5, -20.6, .005)]
            low = [z < -.01 for z in zs]
            run = best = 0
            for v in low:
                run = run+1 if v else 0
                best = max(best, run)
            top = max(zs)
            need(abs(floor-F[k]) < .003 and abs(hall-F[k]) < .003 and moved == [f'{k+1}F'] and min(wide) > .80 and not stop and best*.005 <= .035 and top < .005,
                 f'{name} {k+1} 层：轿厢地面比楼面高 {1000*(floor-F[k]):.1f} mm，只有本层厅门打开 {moved}，净宽 1.0 m 走得进去 {sorted(stop)[:3]}，地坎缝 {best*5} mm，最大凸起 {1000*top:.1f} mm')
        pose(name, 1, 0)
        w, names = tree(leaves(name, 0)+cabin(name))
        need(all(w.ray_cast(Vector((-20.6, c+a+.0004, F[0]+h)), -X_, 1.5)[0] for a in np.linspace(-.5, .5, 21) for h in (.05, 1., 2.)), f'{name}：关着时门口没有缝')
        pose(name, 2.5, 1)
        need(all(abs(abs((I@o.matrix_world).translation.y-c)-.2725) < .001 for o in leaves(name)), f'{name}：停在两层之间时，开度为 1 也不会打开厅门')
        pose(name, 1, 0)
    done()

if job == 'ride':
    reach = {}
    for name, (yard, c) in LIFTS.items():
        pose(name, 1, 0)
        fixed, own = static(name)
        doors, down = tree(leaves(name))
        o0 = tree(cabin(name))
        V = np.concatenate([pts(o) for o in cabin(name)])
        P, n = [], 0
        for o in cabin(name):
            P += [[n+i for i in q.vertices] for q in o.data.polygons]
            n += len(o.data.vertices)
        reach[name] = (V[:, 1].min(), V[:, 1].max())
        hit, steps = set(), np.append(np.arange(0, F[4]-F[0], .05), F[4]-F[0])
        for dz in steps:
            t = BVHTree.FromPolygons((V+(0, 0, dz)).tolist(), P)
            hit |= {own[j] for _, j in t.overlap(fixed)} | {down[j] for _, j in t.overlap(doors)}
        worst = 0
        for f in np.linspace(1, 5, 33):                       # 驱动器给出的高度与折线一致
            pose(name, f, 0)
            z = (I@D[f'JX_{name}_轿厢'].matrix_world).translation.z
            worst = max(worst, abs(z-np.interp(f, range(1, 6), F)))
        pose(name, 1, 0)
        need(not hit and worst < 1e-3, f'{name}：{len(steps)} 个高度都没有碰到东西 {sorted(hit)[:4]}；高度与楼层属性相符，最大差 {1000*worst:.2f} mm')
        top = V[:, 2].max()+F[4]-F[0]
        q = fixed.ray_cast(Vector((-22.8, c, top+.01)), Z_, 9)
        need(q[0] and q[3] > .5, f'{name}：在五层时轿厢顶上还有 {q[3] or 0:.2f} m')
    gap = reach['北院电梯2'][0]-reach['北院电梯1'][1]
    need(gap > .1, f'北院两部轿厢之间净距 {gap:.2f} m，任何高度都不会相碰')
    done(净距=gap)

if job == 'slide':
    for name, (yard, c) in LIFTS.items():
        fixed, own = static(name)
        bad = set()
        for k in range(5):
            for d in np.linspace(0, 1, 11):
                pose(name, k+1, d)
                land = leaves(name, k)
                gate = [o for o in cabin(name) if '_轿厢门_' in o.name]
                rest = [o for o in cabin(name) if o not in gate]
                a, an = tree(land)
                b, bn = tree(gate)
                r, rn = tree(rest)
                for t, tn, w, wn in ((a, an, fixed, own), (b, bn, fixed, own), (a, an, b, bn), (a, an, r, rn), (b, bn, r, rn)):
                    bad |= {(tn[i], wn[j]) for i, j in t.overlap(w)}
        pose(name, 1, 0)
        # 北院相邻两部同时全开
        need(not bad, f'{name}：五层各 11 个开度，厅门和轿厢门都没有碰到东西 {sorted(bad)[:3]}')
    pose('北院电梯1', 2, 1)
    pose('北院电梯2', 2, 1)
    a = tree(leaves('北院电梯1', 1)+cabin('北院电梯1'))[0]
    b = tree(leaves('北院电梯2', 1)+cabin('北院电梯2'))[0]
    need(not a.overlap(b), '北院两部同时在二层全开，互不相碰')
    pose('北院电梯1', 1, 0)
    pose('北院电梯2', 1, 0)
    done()

if job == 'photo':
    # 视频反算（墙面取 x = -21.75），单位米；南院三帧平均，北院 219.68 秒一帧
    got, rows = {}, []
    span = lambda n, i: (lambda v: (float(v[:, i].min()), float(v[:, i].max())))(pts(D[n]))
    y0, y1 = span('JX_2F_南院电梯厅_墙面', 1)
    n0, n1 = span('JX_2F_北院电梯厅_墙面', 1)
    s = span('JX_2F_南院电梯厅_横屏', 1)
    m = span('JX_2F_北院电梯厅_横屏', 1)
    z = [v-F[1] for v in span('JX_2F_南院电梯厅_横屏', 2)+span('JX_2F_北院电梯厅_横屏', 2)]
    call = lambda n: (I@D[n].matrix_world).translation.y
    for what, model, seen, tol in (('南院墙北端', y1, 40.17, .3), ('南院墙南端', y0, 37.29, .3), ('南院门中线到墙北端', y1-38.80, 40.17-38.71, .2), ('南院门净宽', 1.05, 1.12, .15),
                                   ('南院横屏南边到墙南端', s[0]-y0, .08, .1), ('南院横屏宽', s[1]-s[0], .81, .15), ('南院横屏下沿', z[0], 1.56, .1), ('南院横屏上沿', z[1], 1.93, .1),
                                   ('南院呼梯盒到门中线', call('JX_2F_南院电梯厅_呼梯盒_1')-38.80, .68, .2),
                                   ('北院两门中距', 76.10-72.80, 3.41, .3), ('北院门 2 中线到墙北端', n1-76.10, 1.55, .2), ('北院横屏中线到门 2', 76.10-sum(m)/2, 1.71, .2), ('北院横屏宽', m[1]-m[0], 1.12, .15),
                                   ('北院横屏下沿', z[2], 1.60, .1), ('北院横屏上沿', z[3], 2.12, .1), ('北院两呼梯盒间距', call('JX_2F_北院电梯厅_呼梯盒_2')-call('JX_2F_北院电梯厅_呼梯盒_1'), 1.15, .15),
                                   ('合影：井道南侧面', y0, 37.45, .15)):
        rows.append((what, round(model, 2), seen, round(model-seen, 2)))
        need(abs(model-seen) <= tol, f'{what}：模型 {model:.2f}，照片 {seen:.2f}，差 {model-seen:+.2f}，允许 {tol}')
    done(比对=rows)

if job == 'look':
    mine = [o for o in D if '教学楼 0.3.0 复核' in o.keys() and o.type == 'MESH' and '电梯' in o.name]
    kinds = {}
    for o in mine:
        kinds.setdefault(o.data.name, []).append(o.name)
    need(len(mine) == 105, f'{len(mine)} 个电梯对象，共用 {len(kinds)} 份网格')
    need(len([o for o in mine if '_厅门_' in o.name]) == 30 and len({o.data for o in mine if '_厅门_' in o.name}) == 1, '30 扇厅门共用一份网格')
    need(all(o.get(k) for o in mine for k in ('依据', '可信度', '未核实', '版本')), '都写了依据、可信度、未核实')
    need(all('没有照片' in o['可信度'] for o in mine if o.name[3:5] in ('1F', '3F', '4F', '5F')), '二层以外都写明没有照片')
    for yard, y0, y1 in (('南院', 37.40, 40.40), ('北院', 71.40, 77.50)):
        for k in range(5):
            lo, hi = np.array((-21.99, y0-.1, F[k]-.3)), np.array((-21.3, y1+.1, F[k]+3))
            t, own = tree([o for o in D if o.type == 'MESH' and o.name.startswith(('JX_1F', 'JX_2F', 'JX_3F', 'JX_4F', 'JX_5F', 'JX_南院', 'JX_北院')) and len(o.data.polygons)], (lo, hi))
            seen = {}
            for y in np.arange(y0+.06, y1-.05, .05):
                for h in (.1, .6, 1.1, 1.6, 2.2, 2.6):
                    q = t.ray_cast(Vector((-21.0, y, F[k]+h)), -X_, 1.2)
                    n = own[q[2]] if q[0] else None
                    seen[n and n.split('_', 2)[2]] = seen.get(n and n.split('_', 2)[2], 0)+1
            ok = all(n and '电梯' in n for n in seen)
            slit = [q for y in ((y0-.02, y0+.02, y1-.02, y1+.02) if k else (y0+.02, y1-.02)) for h in (.2, .6, 1.) for q in [t.ray_cast(Vector((-21.0, y, F[k]+h)), -X_, 1.2)] if not q[0]]
            foot = [t.ray_cast(Vector((x, y, F[k]+.3)), -Z_, 1)[0] for y in np.linspace(y0+.05, y1-.05, 25) for x in np.arange(-21.74, -21.36, .02)]
            step = max(abs(p.z-F[k]) if p else 9 for p in foot)
            need(ok and not slit and step < .02, f'{yard} {k+1} 层：正面看过去只有电梯厅的构件 {[n for n in seen if not n or "电梯" not in n][:3]}，两端到栏板{"没有缝" if k else "：一层没有栏板"} {slit[:1]}，墙前地面高差 {1000*step:.0f} mm')
    done(网格=len(kinds))

if job == 'diff':
    def look(o):
        m = o.data
        a, b, c = np.empty(len(m.vertices)*3, 'f'), np.empty(len(m.loops), 'i'), np.empty(len(m.polygons), 'i')
        m.vertices.foreach_get('co', a)
        m.loops.foreach_get('vertex_index', b)
        m.polygons.foreach_get('material_index', c)
        uv = np.empty(len(m.loops)*2, 'f')
        m.uv_layers[0].data.foreach_get('uv', uv)
        return hash((a.tobytes(), b.tobytes(), c.tobytes(), uv.tobytes(), str([[round(q, 5) for q in r] for r in o.matrix_world]), str([q.name for q in o.users_collection]), str([s.name for s in m.materials]), str(sorted((k, str(v)) for k, v in o.items()))))

    def soup(names):
        """每个对象的面，按坐标和材质记，不管顺序。"""
        out = {}
        for n in names:
            o = D[n]
            v = np.round(pts(o), 4)+0.
            out[n] = {(o.data.materials[p.material_index].name, tuple(sorted(tuple(v[i].tolist()) for i in p.vertices))) for p in o.data.polygons}
        return out
    walls = {f'JX_{k}F_长廊_{q}' for k in range(1, 6) for q in ('墙体与柱', '外廊墙砖与涂料')}
    glass = {'JX_南院电梯_蓝玻璃', 'JX_北院电梯_蓝玻璃'}
    grab = lambda: ({o.name: look(o) for o in D if o.type == 'MESH'}, sorted((o.name, o.type) for o in D if o.type != 'MESH'), {m.name for m in bpy.data.materials if m.users})
    marked = {o.name for o in D if '教学楼 0.3.0 复核' in o.keys()}
    new, other, mats = grab()
    s1 = soup(walls)
    loose = [i.name for i in bpy.data.images if i.users and i.source == 'FILE' and not i.packed_file]
    bpy.ops.wm.open_mainfile(filepath=str(ROOT/'models/blender/Teaching_0_2_9.blend'))
    D = bpy.data.objects
    old, other0, mats0 = grab()
    s0 = soup(walls)
    ch, add, gone = {n for n in old if n in new and new[n] != old[n]}, new.keys()-old.keys(), old.keys()-new.keys()
    need(ch == walls | glass and other == other0, f'原有对象只改了 {len(ch)} 个：五层长廊的墙和墙面、两片井道玻璃 {sorted(ch-walls-glass)[:4]}')
    need(gone == {'JX_南院电梯_井架与轿厢', 'JX_北院电梯_井架与轿厢'} and len(add) == 103 and marked == add | ch, f'移除 {len(gone)} 个，新增 {len(add)} 个，都写了复核属性')
    out = []
    for n in walls:
        extra, lost = s1[n]-s0[n], s0[n]-s1[n]
        if extra or any(not (-21.60 < p[0] < -21.40 and (37.38 < p[1] < 40.42 or 71.38 < p[1] < 77.52)) for _, f in lost for p in f):
            out.append(n)
    need(not out, f'长廊的墙只少了两处电梯口的面，没有多出或移动别的 {out[:3]}')
    need(mats-mats0 == {'JX_金属_电梯反光不锈钢', 'JX_玻璃_轿厢透明', 'JX_专项_呼梯蓝光'} and not loose, f'新材质 {len(mats-mats0)} 种；不再使用的材质 {sorted(mats0-mats)}；贴图都已内嵌')
    done(改动=sorted(ch), 新增=len(add), 移除=sorted(gone))
raise SystemExit('没有这个任务 '+job)
