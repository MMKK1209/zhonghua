"""全校 0.2.3 与行政楼 0.2.0 验收。各任务互不依赖，可两个进程并行。

blender -b models/blender/Zhonghua_Yuhua_0_2_3.blend --factory-startup --disable-autoexec --python-exit-code 1 -P scripts/audit_campus_0_2_3.py -- 任务
  ground stream admin walk faces diff   沿用 audit_campus_0_2_0.py，断言不变；diff 与 0.2.2 比较，地面不允许有任何变化
  keep    行政楼只有计划内的两个对象变化，其余是新增；场地对象与 0.2.2 逐项相同；成品贴图齐全
  indoor  一层从各入口能走到各房间，两部楼梯逐级走查、净高、栏杆，门的开合
"""
import sys
from pathlib import Path

import bpy

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'scripts'))
job = sys.argv[-1]
f = ROOT/'scripts/audit_campus_0_2_0.py'
t = f.read_text(encoding='utf-8')
subs = [('Campus_0_2_0', 'Campus_0_2_3', 2), ('Admin_0_1_0.blend', 'Admin_0_2_0.blend', 1), ("'Zhonghua_Yuhua_0_1_1.blend'", "'Zhonghua_Yuhua_0_2_2.blend'", 1),
        ('zone = lambda x, y: -42 <= x', 'zone = lambda x, y: False and -42 <= x', 1), ('or -75.2 <= x <= -29.5 and', 'or False and -75.2 <= x <= -29.5 and', 1), ('and worst < .05', 'and not out', 1),
        ('（坡地重新剖分，允许 0.05 m）', '（应为 0）', 1)]
for a, b, n in subs:
    assert t.count(a) == n, (a, t.count(a))
    t = t.replace(a, b)
if job not in ('keep', 'indoor'):
    exec(compile(t, str(f), 'exec'))
    raise SystemExit(0)

exec(compile(t.split("if job in ('ground', 'stream'):")[0], str(f), 'exec'))
import admin_0_2_0 as A

if job == 'keep':
    lost = [i.name for i in bpy.data.images if i.source == 'FILE' and not i.packed_file]
    need(not lost and not bpy.data.libraries, f'贴图都已内嵌，没有外部链接 {lost[:4]}')
    sig = lambda pick: {o.name: mesh_sig(o) for o in bpy.data.objects if o.type == 'MESH' and pick(o.name)}
    admin, site = (lambda n: n.startswith('XZ_')), (lambda n: not n.startswith(('XZ_', 'ST_')))
    new, here = sig(admin), sig(site)
    review = {o.name for o in bpy.data.objects if A.REVIEW in o.keys()}
    bpy.ops.wm.open_mainfile(filepath=str(MODEL/'Zhonghua_Yuhua_0_2_2.blend'))
    old, there = sig(admin), sig(site)
    changed = sorted(k for k in old if k in new and old[k] != new[k])
    added = sorted(new.keys()-old.keys())
    need(changed == sorted(A.REPLACED), f'行政楼变化的 {len(changed)} 个对象都在计划内 {changed}')
    need(not old.keys()-new.keys() and all(n.startswith('XZ_一层_') or n == 'XZ_室内_楼梯栏杆扶手' for n in added), f'没有移除对象，新增 {len(added)} 个，都是一层室内和楼梯栏杆')
    need(review == set(A.REPLACED) | set(added), '变化和新增的对象都写了复核属性')
    d = sorted(k for k in here.keys() | there.keys() if here.get(k) != there.get(k))
    need(not d, f'STREAM 和行政楼以外的 {len(there)} 个对象与 0.2.2 逐项相同 {d[:4]}')
    save('keep', 变化=changed, 新增=added, 移除=[], 未变=len(old)-len(changed), 场地对象=len(there))
    raise SystemExit(0)

# ---------------------------------------------------------------- 室内走查
V, F, own = soup(lambda o: o.name.startswith('XZ_') and '门扇' not in o.name)                 # 室内门按打开算
tree = BVHTree.FromPolygons(V, F)
down, up = Vector((0, 0, -1)), Vector((0, 0, 1))
Z = A.FL1


def drop(x, y, z):
    r = tree.ray_cast(Vector((x, y, z)), down)
    return r[0].z if r[0] else None


def room_above(x, y, z):
    r = tree.ray_cast(Vector((x, y, z+.05)), up)
    if r[0] and r[1].z > 0:                                   # 先碰到朝上的面，说明起点在实体里
        return 0
    return r[0].z-z if r[0] else 99


def buried(x, y, z):
    """水平射线先碰到的面背对自己，说明这一点在墙或柱的实体里。墙顶与楼板同高，不能只看竖直方向。"""
    for v in ((.9063, .4226, 0), (-.4226, .9063, 0), (-.9063, -.4226, 0), (.4226, -.9063, 0)):  # 两个实体贴合处同距，换方向再试
        r = tree.ray_cast(Vector((x, y, z)), Vector(v))
        if r[0] is not None and r[1].dot(Vector(v)) > 0:
            return True
    return False


def blocked(a, b, z):
    """从 a 走到 b，膝、腰、头三个高度有没有东西挡着。"""
    v = Vector((b[0]-a[0], b[1]-a[1], 0))
    return any(tree.ray_cast(Vector((*a, z+h)), v.normalized(), v.length)[0] for h in (.4, .8, 1.0, 1.7))


# 一层：0.1 m 格点，从 1.95 m 高往下量得到地面，且上方净高够，再扣掉 0.22 m 的身体半径
step, R = .1, .22
xs, ys = np.arange(A.IN[0]+.05, A.IN[1], step), np.arange(A.IN[2]+.05, A.IN[3], step)
ok, head = np.zeros((len(xs), len(ys)), bool), np.full((len(xs), len(ys)), 99.)
for i, x in enumerate(xs):
    for j, y in enumerate(ys):
        q = drop(x, y, Z+1.95)
        if q is not None and abs(q-Z) < .006:
            head[i, j] = room_above(x, y, Z)
            ok[i, j] = head[i, j] >= 2.04 and not buried(x, y, Z+.5) and not buried(x, y, Z+1.3)
for axis, plane, out, s0, s1 in A.G.edges(np.any(list(A.MASK.values()), 0), 1):      # 反证：隔墙里的点都应判为站不住
    p = ((s0+s1)/2, plane-out*.03) if axis == 'x' else (plane-out*.03, (s0+s1)/2)
    assert buried(*p, Z+1.3), ('墙内的点没有查出来', p)
n = int(np.ceil(R/step))
free = ok.copy()
for dx in range(-n, n+1):
    for dy in range(-n, n+1):
        if dx*dx+dy*dy <= (R/step)**2:
            s = np.roll(np.roll(ok, dx, 0), dy, 1)
            if dx > 0: s[:dx] = False
            if dx < 0: s[dx:] = False
            if dy > 0: s[:, :dy] = False
            if dy < 0: s[:, dy:] = False
            free &= s


def reach(p):
    m = np.zeros_like(free)
    k = lambda q: (int(round((q[0]-xs[0])/step)), int(round((q[1]-ys[0])/step)))
    i, j = k(p)
    assert free[i, j], ('起点站不住', p)
    m[i, j] = True
    while True:
        q = m.copy()
        q[1:] |= m[:-1]; q[:-1] |= m[1:]; q[:, 1:] |= m[:, :-1]; q[:, :-1] |= m[:, 1:]
        q &= free
        if (q == m).all():
            return m, k
        m = q


main_, k = reach((-63.7, -19.0))
halls = {'会议室北', '会议室南'}
miss = [n for n, p, _ in A.ROOMS if n not in halls and not main_[k(p)]]
need(not miss, f'从北门进来能走到走廊、两部楼梯和 {len(A.ROOMS)-len(halls)-3} 个房间 {miss}')
gate = {'北门厅': (-63.7, -18.8), '西北楼梯外门': (-67.1, -18.8), '南面中门': (-47.2, -43.1), '南面西门': (-66.1, -43.1), '南面东门': (-40.9, -43.1), '西门': (-74.2, -34.1)}
need(all(main_[k(p)] for p in gate.values()), f'{len(gate)} 樘直通外面的门都连着走廊 {[n for n, p in gate.items() if not main_[k(p)]]}')
for name, p, gates in (('会议室北', (-32, -22), ((-23.4, -19.6), (-23.4, -29.7))), ('会议室南', (-32, -40), ((-23.4, -32.2), (-23.4, -42.2)))):
    m, _ = reach(p)
    need(all(m[k(q)] for q in gates) and not m[k((-63.7, -19.0))], f'{name} 两樘东门都能到，与走廊不通（平面如此）')
region = np.zeros_like(free)
for q in A.ROOMS:
    if q[2]:
        i, j = np.searchsorted(A.G.xs, xs)-1, np.searchsorted(A.G.ys, ys)-1
        region |= A.MASK[q[0]][i][:, j]
for a, b, c, d in A.G.holes:                                  # 门套凸出墙面 15 mm，门洞边不算房间净高
    region &= ~((xs[:, None] > a-.05) & (xs[:, None] < b+.05) & (ys[None] > c-.05) & (ys[None] < d+.05))
low = head[region & ok]
need(abs(low.min()-3.67) < .3, f'有吊顶的房间净高最低 {low.min():.2f} m（灯下），吊顶 {A.CEIL-Z:.2f} m')

# 楼梯
A.make = lambda P, *a, **kw: P.bm.free()
S, T = A.stairs({})
worst, bodies, count = [], [], 0
for name, st in (('西北楼梯', S), ('中部楼梯', T)):
    P3 = (lambda s, r: (s, r)) if st.axis == 'x' else (lambda s, r: (r, s))
    prev = None
    for idx, (kk, s0, s1, mid, z0, z1, n, (p, q)) in enumerate(st.path):
        way = 1 if s1 > s0 else -1
        for r in (mid, p+.25, q-.25):
            z, zz, hh, was = z0, [], 9, None
            for s in np.arange(s0-way*.25, s1+way*.25, way*.02):
                x, y = P3(s, r)
                g = drop(x, y, z+.6)
                if g is None:
                    need(False, f'{name} 第 {idx+1} 跑在 {s:.2f} 踏空')
                    break
                z = g
                zz.append(g)
                if was and blocked(was[0], (x, y), max(g, was[1])):
                    bodies.append((name, idx+1, '挡路', round(float(s), 2), round(r, 2)))
                was = (x, y), g
                hh = min(hh, room_above(x, y, g))
            d = np.diff(zz)
            c = int((np.abs(d) > .06).sum())
            if c != n or d.max() > .181 or d.min() < -.001 or abs(zz[0]-z0) > .004 or abs(zz[-1]-z1) > .004 or hh < 2.0:
                bodies.append((name, idx+1, round(r, 2), c, n, round(float(d.max()), 3), round(zz[0], 2), round(zz[-1], 2), round(hh, 2)))
            worst.append((hh, name, idx+1))
            count += 1
        # 两侧：每 0.2 m 看扶手高度处有没有墙或扶手
        rise, run = (z1-z0)/n, abs(s1-s0)/(n-1)
        for s in np.arange(s0+way*.15, s1-way*.1, way*.2):
            line = z0+abs(s-s0)/run*rise
            for sg, width in ((1, q-mid), (-1, mid-p)):
                x, y = P3(s, mid)
                v = Vector(P3(0, sg)+(0,))
                if not any(tree.ray_cast(Vector((x, y, line+h)), v, width+.15)[0] for h in (.93, .95, .965)):
                    bodies.append((name, idx+1, '缺扶手', round(float(s), 2), sg))
        # 平台：横过去、三面有遮挡
        e = s1+way*.55
        if idx+1 < len(st.path) and abs(st.path[idx+1][1]-s1) < .4 and st.path[idx+1][4] == z1:
            r2 = st.path[idx+1][3]
            for r in np.arange(min(mid, r2), max(mid, r2), .05):
                x, y = P3(e, r)
                g = drop(x, y, z1+.6)
                if g is None or abs(g-z1) > .004 or room_above(x, y, z1) < 2.0:
                    bodies.append((name, idx+1, '平台', round(float(r), 2), g, round(room_above(x, y, z1), 2)))
            floor_ = min(abs(z1-v) for v in (A.FL2, A.FL3, A.FL4)) < .01      # 楼层平台外侧是门，不查
            for r in () if floor_ else np.arange(p+.05, q, .1):
                x, y = P3(s1+way*.2, r)
                v = Vector(P3(way, 0)+(0,))
                if not any(tree.ray_cast(Vector((x, y, z1+h)), v, 2.6)[0] for h in (.93, 1.03, 1.05, 1.07)):
                    bodies.append((name, idx+1, '平台边', round(float(r), 2)))
hmin = min(worst)
need(not bodies, f'两部楼梯 {len(S.path)+len(T.path)} 跑 {count} 条线逐级走查，级数、级高、踏面连续；净高最低 {hmin[0]:.2f} m（{hmin[1]}第 {hmin[2]} 跑）；临空侧有扶手 {bodies[:8]}')

exits = []
for name, pts, zs in (('西北楼梯', ((-65.7, -19.2), (-64.4, -19.2)), (A.FL2, A.FL3, A.FL4)), ('中部楼梯', ((-51.75, -33.75), (-50.6, -33.75)), (A.FL2, A.FL3, A.FL4)),
                      ('机房', ((-51.8, -33.0), (-51.8, -31.3), (-55.4, -30.65)), (A.RF,))):
    for z in zs:
        for a, b in zip(pts, pts[1:]):
            L = max(abs(b[0]-a[0]), abs(b[1]-a[1]))
            if blocked(a, b, z):
                exits.append((name, z, a, b, '挡路'))
            for u in np.arange(0, 1.001, .05/L):
                x, y = a[0]+(b[0]-a[0])*u, a[1]+(b[1]-a[1])*u
                g = drop(x, y, z+1.0)
                if g is None or abs(g-z) > .035 or room_above(x, y, z) < 2.0:
                    exits.append((name, z, round(float(x), 2), round(float(y), 2), g, round(room_above(x, y, z), 2)))
need(not exits, f'楼梯在二、三、四层能走进楼层，中部楼梯能走到机房西门前 {exits[:6]}')

# 门
swing, narrow = [], []
base = {}
for no, axis, (s0, s1), wall, head_, leaves, hinge, sw in A.DOORS:
    fr = bpy.data.objects[f'XZ_一层_{no}_门套']
    wide = s1-s0-.10-(.045 if leaves == 1 else .09)
    narrow.append((round(wide, 2), no))
    L = [o for o in bpy.data.objects if o.name.startswith(f'XZ_一层_{no}_门扇')]
    assert len(L) == leaves
    for o in L:
        base[o.name] = o.matrix_world.to_euler().z
        assert o.animation_data and len(o.animation_data.drivers) == 1 and o.animation_data.drivers[0].is_valid
for a in (.5, 1.):
    for o in bpy.data.objects:
        if o.name.startswith('XZ_一层_') and '开度' in o.keys():
            o['开度'] = a
            o.update_tag()
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    for name, z0 in base.items():
        o = bpy.data.objects[name].evaluated_get(dg)
        turn_ = abs(o.matrix_world.to_euler().z-z0)
        if abs(turn_-a*1.5708) > .01:
            swing.append((name, a, round(turn_, 3)))
        T_ = I@o.matrix_world
        for v in o.data.vertices:                             # 门扇各角不碰墙和柱
            q = T_@v.co
            i, j = int(np.searchsorted(A.G.xs, q.x))-1, int(np.searchsorted(A.G.ys, q.y))-1
            if A.G.own[i, j] not in (0, 4):
                r = tree.find_nearest(q)
                if r[3] > .006:
                    swing.append((name, a, '碰', round(q.x, 2), round(q.y, 2), round(r[3], 3)))
                    break
need(not swing, f'{len(A.DOORS)} 樘门 {len(base)} 扇，用“开度”转到半开和全开，角度对，不碰墙柱 {swing[:8]}')
narrow.sort()
print('  开门后净宽最小', narrow[:6])
need(all(w >= .5 for w, _ in narrow) and all(w >= .8 for w, n in narrow if n not in ('M03', 'M11', 'M12', 'M14')), '房间门开门后净宽都在 0.80 m 以上（四樘管井和小间门除外）')
save('indoor', 楼梯跑数=len(S.path)+len(T.path), 净高最低=round(float(hmin[0]), 2), 门=len(A.DOORS), 门净宽=narrow, 一层可站格点=int(free.sum()))
