"""教学楼 0.3.2 的检查。

blender -b 模型.blend --factory-startup --disable-autoexec --python-exit-code 1 -P scripts/audit_teaching_0_3_2.py -- 任务
  items  书和包不穿课桌、课椅、房间，彼此不穿插；都有支撑；挂包后过道剩余宽度
  diff   与 0.3.1 比，原有对象一个不变，新增数与摆法一致
  其余   沿用 audit_teaching_0_3_0.py 的回归任务
"""
from pathlib import Path
import sys

import bpy

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'scripts'))
job = sys.argv[sys.argv.index('--')+1]
HERE = ROOT/'previews/Teaching_0_3_2'
if job not in ('items', 'diff'):
    if job in ('mesh', 'faces'):                            # 书和书包是资产网格，内部有薄层和贴面，和储物柜一样不算进楼的检查，由 items 任务和各自的资产检查把关
        for o in [o for o in bpy.data.objects if '教学楼 0.3.2 复核' in o.keys()]:
            bpy.data.objects.remove(o, do_unlink=True)
    f = ROOT/'scripts/audit_teaching_0_3_0.py'
    t = f.read_text(encoding='utf-8')
    a = "HERE = 'previews/Teaching_0_3_0'"
    assert t.count(a) == 1
    exec(compile(t.replace(a, "HERE = 'previews/Teaching_0_3_2'"), str(f), 'exec'), {**globals(), '__file__': str(f)})
    raise SystemExit(0)

import json
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree
import teaching_room_0_3_2 as R

ROOM, REVIEW = 'JX_2F_高三4班_', '教学楼 0.3.2 复核'
fails = []


def need(ok, t):
    print(('通过 ' if ok else '失败 ')+t, flush=True)
    if not ok:
        fails.append(t)


def done(**k):
    HERE.mkdir(parents=True, exist_ok=True)
    (HERE/f'audit_{job}.json').write_text(json.dumps(dict(k, 失败=fails), ensure_ascii=False, indent=1, default=str)+'\n', encoding='utf-8')
    print('结果', '全部通过' if not fails else f'{len(fails)} 项失败', flush=True)
    raise SystemExit(1 if fails else 0)


D = bpy.data.objects
new = [o for o in D if REVIEW in o.keys()]

if job == 'items':
    bpy.context.view_layer.update()
    cache = {}

    def pts(o, lift=0.):
        a = np.empty(len(o.data.vertices)*3, 'f')
        o.data.vertices.foreach_get('co', a)
        M = np.array(o.matrix_world)
        return a.reshape(-1, 3).astype('d')@M[:3, :3].T+M[:3, 3]+(0, 0, lift)

    def box(o):
        if o.name not in cache:
            p = pts(o)
            cache[o.name] = p.min(0), p.max(0)
        return cache[o.name]

    def tree(o, lift=0.):
        v = pts(o, lift)
        return BVHTree.FromPolygons(v.tolist(), [list(p.vertices) for p in o.data.polygons])

    others = [o for o in D if o.type == 'MESH' and len(o.data.polygons) and o.name.startswith('JX_') and not o.hide_render]
    trees, hits = {}, []
    hung = lambda o: '书包侧钩' in o.name or '书包椅背' in o.name
    for o in new:
        lo, hi = box(o)
        t = tree(o, 0 if hung(o) else .0004)                  # 放着的东西抬 0.4 mm 再查，贴面接触不算穿插
        for q in others:
            if q == o or (q in new and q.name < o.name):
                continue
            a, b = box(q)
            if (a > hi+.001).any() or (b < lo-.001).any():
                continue
            key = q.name, .0004 if q in new and not hung(q) else 0
            if key not in trees:
                trees[key] = tree(q, 0)
            n = len(t.overlap(trees[key]))
            if n:
                hits.append((o.name, q.name, n))
    # 书摞在书上的也会被抬起后分开，这里剩下的都是真穿插；挂着的包与挂钩、椅背贴住，单独列出
    real = [h for h in hits if not (('书包侧钩' in h[0] and h[1].startswith(ROOM+'课桌_')) or ('书包椅背' in h[0] and h[1].startswith(ROOM+'课椅_')))]
    touch = [h for h in hits if h not in real]
    need(not real, f'{len(new)} 个新对象没有穿插 {len(real)} 处 {real[:12]}')
    print('挂件与挂钩、椅背接触', len(touch), touch[:6])

    # 支撑
    floor = D[ROOM+'课桌_111'].matrix_world.translation.z
    bad = []
    tops = {}
    for o in sorted(new, key=lambda o: o.name):
        z = box(o)[0][2]-floor
        key = o.name[len(ROOM):].split('_')[0]
        if key == '单本书':                                      # 落在桌面上，或压在同一桌下面那本上
            seat = o.name.split('_')[-2]
            under = [box(q)[1][2]-floor for q in new if q.name.startswith(f'{ROOM}单本书_{seat}_') and q != o and box(q)[0][2] < box(o)[0][2]-.001]
            if min(abs(z-v) for v in [.730]+under) > .0015:
                bad.append((o.name, round(z, 4)))
        elif key in ('桌角书堆', '竖放书', '摊开书', '散卷'):
            if abs(z-.730) > .0012:
                bad.append((o.name, round(z, 4)))
        elif key == '讲桌书':
            L = D[ROOM+'讲桌_围板与柜体'].matrix_world@Vector((0, 0, R.LECTERN_Z))
            if min(abs(z-v) for v in [L.z-floor]+list(tops.values())) > .0012:
                bad.append((o.name, round(z, 4)))
            tops[o.name] = box(o)[1][2]-floor
        elif key == '桌斗书':
            desk = D[ROOM+'课桌_'+o.name.rsplit('_', 1)[1]]
            t = BVHTree.FromPolygons(pts(desk).tolist(), [list(p.vertices) for p in desk.data.polygons])
            p = pts(o)
            low = p[p[:, 2] < p[:, 2].min()+.003]
            gap = [t.ray_cast(Vector(v)+Vector((0, 0, .002)), Vector((0, 0, -1)), .02)[3] for v in low[::7]]
            g = min((q for q in gap if q is not None), default=None)
            if g is None or g > .004:
                bad.append((o.name, g))
    need(not bad, f'书都落在支撑面上 {bad[:8]}')

    # 过道：挂侧钩的包伸出桌面的宽度
    out = {}
    for o in new:
        if '书包侧钩' not in o.name:
            continue
        k = o.name.rsplit('_', 1)[1]
        M = np.array(D[ROOM+'课桌_'+k].matrix_world.inverted())
        p = pts(o)@M[:3, :3].T+M[:3, 3]
        out[k] = float(p[:, 0].max()-.30)
    left = {k: round(.80-v, 3) for k, v in out.items()}
    need(len(out) == 15 and min(left.values()) >= .55 and all(k[2] == '2' and k[0] in '123' for k in out),
         f'15 个侧钩包都在第 1 至 3 组靠南一列，一条过道只挂一侧；过道最窄剩 {min(left.values()):.2f} m')
    # 网格与资产文件一致
    import teaching_0_3_2 as A
    got = {}
    for o in new:
        kind = 'bags' if '书包' in o.name[len(ROOM):] else 'books'
        n = o['说明']
        file = A.BAGS[n.split('_')[0]] if kind == 'bags' else A.BOOKS[n]
        got.setdefault((kind, file), {})[f'SM_{"书包_" if kind == "bags" else ""}{n}_LOD0'] = o.data
    odd, zero = [], {}
    for (kind, file), names in got.items():
        with bpy.data.libraries.load(str(ROOT/f'models/{kind}/assets/{file}.blend'), link=False) as (src, dst):
            dst.objects = sorted(names)
        for name, src in zip(sorted(names), dst.objects):
            me = names[name]
            a, b = (np.empty(len(m.vertices)*3, 'f') for m in (src.data, me))
            src.data.vertices.foreach_get('co', a)
            me.vertices.foreach_get('co', b)
            if a.shape != b.shape or (a != b).any() or len(src.data.polygons) != len(me.polygons):
                odd.append(name)
            k = sum(f.area < 1e-8 for f in me.polygons)
            if k:
                zero[me.name] = k
    need(not odd, f'{sum(map(len, got.values()))} 种网格与资产文件逐顶点相同 {odd[:4]}')
    print('资产自带的极小面（小于 1e-8 m²）', len(zero), '份网格', sum(zero.values()), '个')
    done(对象=len(new), 过道剩余=left, 接触=touch, 资产极小面=zero)

if job == 'diff':
    def look(o):
        m = o.data
        b, c = np.empty(len(m.loops), 'i'), np.empty(len(m.polygons), 'i')
        m.loops.foreach_get('vertex_index', b)
        m.polygons.foreach_get('material_index', c)
        a = np.empty(len(m.vertices)*3, 'f')
        m.vertices.foreach_get('co', a)
        uv = np.empty(len(m.loops)*2, 'f')
        if m.uv_layers:
            m.uv_layers[0].data.foreach_get('uv', uv)
        else:
            uv[:] = 0
        where = str([[round(q, 5) for q in r] for r in o.matrix_world])+str([q.name for q in o.users_collection])+str([s.material.name if s.material else '' for s in o.material_slots])
        return hash((a.tobytes(), b.tobytes(), c.tobytes(), uv.tobytes(), where, str(sorted((k, str(v)) for k, v in o.items()))))
    grab = lambda: ({o.name: look(o) for o in bpy.data.objects if o.type == 'MESH'}, sorted((o.name, o.type) for o in bpy.data.objects if o.type != 'MESH'), {m.name for m in bpy.data.materials if m.users})
    marked = {o.name for o in new}
    now, other, mats = grab()
    loose = [i.name for i in bpy.data.images if i.users and i.source == 'FILE' and not i.packed_file]
    dup = [m for m in mats if m[-4:-3] == '.' and m[-3:].isdigit()]
    linked = [d.name for q in (bpy.data.objects, bpy.data.meshes, bpy.data.materials, bpy.data.images) for d in q if d.library]
    bpy.ops.wm.open_mainfile(filepath=str(ROOT/'models/blender/Teaching_0_3_1.blend'))
    old, other0, mats0 = grab()
    ch = [n for n in old if now.get(n) != old[n]]
    added = now.keys()-old.keys()
    need(not ch and other == other0, f'原有 {len(old)} 个网格对象和其他对象全部不变 {ch[:4]}')
    import teaching_room_0_3_2 as R2
    want = len(R2.books())+len(R2.LECTERN)+len(R2.HOOKS)+len(R2.CHAIRS)
    need(len(added) == want and marked == added and all(n.startswith(ROOM) for n in added), f'新增 {len(added)} 个，都在高三(4)班，都写了复核属性')
    need(mats0 <= mats and all(m.startswith(('JX_书本_', 'JX_书包_')) for m in mats-mats0) and not dup, f'新材质 {len(mats-mats0)} 种，都是书本和书包的；没有重复材质 {dup[:3]}')
    need(not loose and not linked, f'贴图都已内嵌，没有外部链接 {loose[:3]} {linked[:3]}')
    done(未变=len(old), 新增=len(added), 新材质=sorted(mats-mats0))
