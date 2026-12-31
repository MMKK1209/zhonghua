"""全校 0.8.11：从 0.8.10 增量。换入行政楼 0.2.2（北面按照片改），北面东边那条小路按照片重做，对准新门。用户 2026-12-31 批准。其余对象不动。

blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P scripts/campus_0_8_11.py [-- 输出.blend]

地面只重剖小路两侧几米内的花坛土面和铺地，外圈的点保持原来的坐标和高度。平面在 road_plan_0_8_11.py。
"""
from math import hypot
from pathlib import Path
import csv, json, sys, time

import bpy
import numpy as np
from mathutils import Vector
from mathutils.geometry import delaunay_2d_cdt

sys.path.insert(0, str(Path(__file__).resolve().parent))
import campus_0_2_0 as N
import campus_0_8_3 as D
import campus_0_8_10 as OLD
import road_plan_0_8_11 as W

I, MODEL, ROOT, R = D.I, OLD.MODEL, OLD.ROOT, W.R
BASE, OUT = OLD.OUT, MODEL/'Zhonghua_Yuhua_0_8_11.blend'
ADMIN, ADMIN_VERSION = MODEL/'Admin_0_2_2.blend', '0.2.2'
PREV = ROOT/'previews/Campus_0_8_11'
VERSION, REVIEW = '0.8.11', '全校 0.8.11 复核'
SOIL, PAVING = W.GROUND
RISER = D.RISER
PHOTO = '北面正面照片 references/行政楼/xz01（抖音号 MR373，拍摄日期未核实）'
k3 = lambda c: tuple(round(float(x), 3)+0. for x in c)


def admin(log):
    top = bpy.data.collections['行政楼']
    old = list(top.all_objects)
    assert old and all(o.name.startswith('XZ_') for o in old)
    for o in old:
        me = o.data
        bpy.data.objects.remove(o, do_unlink=True)
        if me and me.users == 0:
            bpy.data.meshes.remove(me)
    for c in [*top.children_recursive, top]:
        bpy.data.collections.remove(c)
    N.ADMIN = ADMIN
    count, merged = N.bring()
    assert count == len(old), (count, len(old))
    log['行政楼'] = dict(换掉=len(old), 对象=count, 并回材质=merged)


# ---------------------------------------------------------------- 地面
class Mesh:
    """一个地面对象：全校局部坐标的顶点、面、材质号和 UV。"""

    def __init__(self, name):
        self.o = bpy.data.objects[name]
        self.T = I@self.o.matrix_world
        me = self.o.data
        self.co = [self.T@v.co for v in me.vertices]
        self.raw = [tuple(v.co) for v in me.vertices]
        uv = me.uv_layers[0].data if me.uv_layers else None
        self.uvname = me.uv_layers[0].name if uv else None
        self.F = [dict(c=[self.co[i] for i in p.vertices], raw=[self.raw[i] for i in p.vertices], m=p.material_index, uv=[tuple(uv[i].uv) for i in p.loop_indices] if uv else None) for p in me.polygons]

    def add(self, c, m, uv=None):
        self.F.append(dict(c=[Vector(q) for q in c], raw=None, m=m, uv=uv))

    def store(self):
        old, inv = self.o.data, self.T.inverted()
        same = {k3(c): r for c, r in zip(self.co, self.raw)}
        V, F, key = [], [], {}
        for f in self.F:
            ids = []
            for i, c in enumerate(f['c']):
                r = f['raw'][i] if f['raw'] else same.get(k3(c)) or tuple(inv@c)
                if r not in key:
                    key[r] = len(V)
                    V.append(r)
                ids.append(key[r])
            F.append(ids)
        me = bpy.data.meshes.new(old.name.rsplit('_0_', 1)[0]+'_0_8_11')
        me.from_pydata(V, [], F)
        for m in old.materials:
            me.materials.append(m)
        me.polygons.foreach_set('material_index', [f['m'] for f in self.F])
        if self.uvname:
            me.uv_layers.new(name=self.uvname).data.foreach_set('uv', [x for f in self.F for p in f['uv'] for x in p])
        me.update()
        self.o.data = me
        bpy.data.meshes.remove(old)


def ground(log):
    S, P, K = Mesh(SOIL), Mesh(PAVING), Mesh(RISER)
    box = lambda f: (min(c.x for c in f['c']), max(c.x for c in f['c']), min(c.y for c in f['c']), max(c.y for c in f['c']))
    near = lambda f: (lambda a, b, c, d: b > -51.5 and a < -44.2 and d > -15.65 and c < -8.8 and c > -15.7)(*box(f))
    take = [f for m in (S, P) for f in m.F if near(f)]
    gone = [f for f in K.F if (lambda a, b, c, d: a > -51.3 and b < -48.3 and c > -10.3 and d < -8.8)(*box(f))]
    assert len(gone) == 5, len(gone)
    E = {}
    for f in take:                                            # 外圈：只有一个取出的面用到的边，只看平面
        q = [k3((c.x, c.y, 0))[:2] for c in f['c']]
        for a, b in zip(q, q[1:]+q[:1]):
            E.setdefault((min(a, b), max(a, b)), []).append(f)
    rim = [e for e, w in E.items() if len(w) == 1]
    level = {}
    for f in take:
        for c in f['c']:
            level.setdefault(k3((c.x, c.y, 0))[:2], []).append(c)
    S.F, P.F, K.F = ([f for f in m.F if not any(f is g for g in bad)] for m, bad in ((S, take), (P, take), (K, gone)))
    # 新边线。每条：花坛外边线、收边条宽
    w, e = R.EDGE_W, R.KERB['w']
    foot2, foot3 = [(-48.70, W.FOOT), (-64.4, W.FOOT)], [(-31.3, W.FOOT), (W.EAST_X[1], W.FOOT)]
    side = [(W.EAST_X[1], W.FOOT), W.GATE]
    strips = [(W.WEST+foot2[1:], w), (foot3+side[1:], w), (R.CH['17南3']['pts'], e), (R.CH['17南5']['pts'], e)]
    pts, seen, cons = [], {}, set()

    def vid(p):
        k = round(float(p[0]), 3), round(float(p[1]), 3)
        if k not in seen:
            seen[k] = len(pts)
            pts.append(Vector(k))
        return seen[k]

    def line(a, b):
        i, j = vid(a), vid(b)
        if i != j:
            cons.add((min(i, j), max(i, j)))
    for a, b in rim:
        line(a, b)
    ring = np.array(rim, float)
    lo, hi = ring.reshape(-1, 2).min(0), ring.reshape(-1, 2).max(0)

    def within(p):
        """在外圈里。"""
        x, y = p
        a, b = ring[:, 0], ring[:, 1]
        m = (a[:, 1] > y) != (b[:, 1] > y)
        return int((x < (b[m, 0]-a[m, 0])*(y-a[m, 1])/(b[m, 1]-a[m, 1])+a[m, 0]).sum()) % 2 == 1

    def clip(a, b):
        """只留外圈里的一段；端点落在外圈上的照样留。"""
        a, b = np.array(a, float), np.array(b, float)
        r, s, q = b-a, ring[:, 1]-ring[:, 0], ring[:, 0]-a
        k = D.cross2(r, s)
        with np.errstate(all='ignore'):
            t, u = D.cross2(q, s)/k, D.cross2(q, r)/k
        t = np.unique(np.r_[0, t[(abs(k) > 1e-9) & (t > 1e-4) & (t < 1-1e-4) & (u > -1e-6) & (u < 1+1e-6)], 1].round(6))
        for t0, t1 in zip(t, t[1:]):
            if within(a+r*(t0+t1)/2+1e-7):
                line(a+r*t0, a+r*t1)
    for l, d in strips:
        o = R.offset(l, d)
        for q in (l, o):
            for a, b in zip(q, q[1:]):
                clip(a, b)
    x0, x1 = W.GATE[0], W.EAST_X[1]                           # 东边路口的转角：两条收边的内线相交处
    inner = np.array(R.offset(foot3+side[1:], w)[-2:]), np.array(R.offset(R.CH['17南5']['pts'], e)[:2])
    m = np.linalg.solve(np.c_[inner[0][1]-inner[0][0], inner[1][0]-inner[1][1]], inner[1][0]-inner[0][0])
    clip(W.GATE, inner[0][0]+(inner[0][1]-inner[0][0])*m[0])
    path = [tuple(q) for q in R.PAVE['北面小路2']]
    for x in np.arange(-57.4, -40, 2.):                       # 与原来的 2 m 网格同位
        for y in (-14.6, -12.6, -10.6):
            if within((x, y)) and not R.inside(x, y, path) and min(R.dist((x, y), l) for l, _ in strips) > .3:
                vid((x, y))
    vo, _, fa, *_ = delaunay_2d_cdt(pts, sorted(cons), [], 0, 1e-5)
    V = np.array([tuple(p) for p in vo])

    def height(x, y):
        """收边条从 0 抬到 0.10，里面平。"""
        return R.SOIL*min(1., min(R.dist((x, y), l)/d for l, d in strips))
    n, split = [0, 0], []
    for t in fa:
        t = list(t)
        a, b, c = V[t]
        s = D.cross2(b-a, c-a)
        if abs(s) < 2e-6:
            continue
        if s < 0:
            t.reverse()
        x, y = V[t].mean(0)
        if not within((x, y)):
            continue
        if R.inside(x, y, path):
            q = [Vector((*V[i].round(3), 0.)) for i in t]
            P.add(q, 0, [(c.x/1.6, c.y/1.6) for c in q])
            n[1] += 1
        else:
            q = []
            for i in t:
                p, z = V[i].round(3), height(*V[i])
                was = [c for c in level.get(k3((*p, 0))[:2], ()) if abs(c.z-z) < .012]
                q.append(was[0].copy() if was else Vector((*p, round(z, 3))))
            S.add(q, 1)
            n[0] += 1
    old = set(level)
    new = [Vector((*q, 0.)) for q in (k3((*v, 0))[:2] for v in V) if q not in old and min(abs(D.cross2(np.array(b)-a, np.array(q)-a))/hypot(*(np.array(b)-a)) + (0 if -1e-4 <= (np.array(q)-a)@(np.array(b)-a)/hypot(*(np.array(b)-a))**2 <= 1+1e-4 else 9) for a, b in ring) < 2e-3]
    # 外圈上新添的点补进相邻的面，免得留细缝
    stitched = {}
    for o in [o for o in bpy.data.objects if D.is_ground(o) and o.name not in (SOIL, PAVING, RISER)]+[S.o, P.o]:
        m = S if o is S.o else P if o is P.o else Mesh(o.name)
        hit = 0
        for f in m.F:
            for q in new:
                c = f['c']
                for i in range(len(c)):
                    a, b = c[i], c[(i+1) % len(c)]
                    L = (b-a).length
                    if L < 1e-4 or abs(a.z) > .002 or abs(b.z) > .002:
                        continue
                    t = (q-a).dot(b-a)/L**2
                    if .001/L < t < 1-.001/L and (q-a-(b-a)*t).length < 2e-3:
                        raw = f['raw'] or [tuple(m.T.inverted()@v) for v in c]
                        f['c'] = c[:i+1]+[q.copy()]+c[i+1:]
                        f['raw'] = list(raw[:i+1])+[tuple(m.T.inverted()@q)]+list(raw[i+1:])
                        if f['uv']:
                            u, v = np.array(f['uv'][i]), np.array(f['uv'][(i+1) % len(c)])
                            f['uv'] = f['uv'][:i+1]+[tuple(u+(v-u)*t)]+f['uv'][i+1:]
                        hit += 1
                        break
        if hit and m not in (S, P):
            stitched[o.name] = hit
            m.store()
    for m in (S, P, K):
        m.store()
    for o, basis, sure, todo in ((S.o, PHOTO, '行政楼北面东边小路两侧按照片，误差约 0.2 m；其余沿用', '照片里花坛一直种到行政楼墙根，模型在墙边留了约 2.3 m 的地面，没有改'),
                                 (P.o, PHOTO, '行政楼北面东边小路按照片，误差约 0.2 m；西边一条仍由卫星影像量，约 1 m', 'y = -14.7 以南被树挡住，照直推定；石材分缝')):
        D.note(o, f"{o['依据']}；{basis}", sure, todo+'；'+o['未核实'], '东边小路按照片改')
        o['全校版本'] = VERSION
        o[REVIEW] = o.pop(D.REVIEW)
        o[D.REVIEW] = '新建'
    log['地面'] = dict(取出=len(take), 土面=n[0], 铺地=n[1], 新边点=[tuple(q)[:2] for q in new], 相邻补点=stitched)


def stones(log):
    """用原来的代码重做路缘石、平石和收边石，只取改到的两个对象，其余逐点核对没有变。"""
    col = bpy.data.collections.new('临时')
    bpy.context.scene.collection.children.link(col)
    before = set(bpy.data.objects)
    D.kerbs(col, {})
    made = {o.name.rsplit('.', 1)[0]: o for o in bpy.data.objects if o not in before}
    pick = lambda o: np.array([v.co[:] for v in o.data.vertices])
    done = {}
    for name, o in made.items():
        was = bpy.data.objects[name]
        same = len(o.data.vertices) == len(was.data.vertices) and np.abs(pick(o)-pick(was)).max() < 2e-4
        assert same != (name in W.STONES), (name, same)
        if name in W.STONES:
            assert np.abs(np.array(o.matrix_world)-np.array(was.matrix_world)).max() < 1e-5, name
            me, was.data = was.data, o.data
            done[name] = [len(me.polygons), len(o.data.polygons)]
            bpy.data.objects.remove(o)
            nm = me.name
            bpy.data.meshes.remove(me)
            was.data.name = nm
            was['依据'], was['全校版本'], was[REVIEW] = f"{was['依据']}；{PHOTO}", VERSION, '东边小路口按照片改'
        else:
            me = o.data
            bpy.data.objects.remove(o)
            bpy.data.meshes.remove(me)
    bpy.data.collections.remove(col)
    log['石块'] = done


def pending():
    with (ROOT/'previews/Campus_0_8_10/pending.csv').open(encoding='utf-8-sig', newline='') as f:
        rows = list(csv.reader(f))
    r = next(r for r in rows if r[0] == 'G101')
    assert r[1] == '行政楼北面的花坛和小路'
    r[4:] = ['总平面画的是 11 个车位，影像和照片里是花坛和小路。0.8.11 东边小路按正面照片改，对着北面中间的门；西边小路被树挡住，仍按影像；照片里花坛种到墙根，模型在墙边留了约 2.3 m 的地面',
             '东边小路靠楼宽 4.2 m、路口宽 6.4 m，误差约 0.2 m，靠门 1 m 照直推定；西边小路误差约 1 m；墙边地面没有改', '小路正对门拍一张，西边两樘门前拍一张']
    n = max(int(r[0][1:]) for r in rows[1:])
    rows.append([f'G{n+1}', '行政楼北面的灯柱和白牌子', '-54 和 -48', '-12 和 -17.9', '照片里花坛中有一根深灰方灯柱，上半截镂空；一层墙前有一块白牌子，字看不清', '用户 2026-12-31 决定先不做，只记位置；灯柱以后和全校路灯一起做', '用户通知后做'])
    PREV.mkdir(parents=True, exist_ok=True)
    with (PREV/'pending.csv').open('w', encoding='utf-8-sig', newline='') as f:
        csv.writer(f).writerows(rows)
    return len(rows)-1


def main():
    args = sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
    path = Path(args[0]).resolve() if args else OUT
    bpy.ops.wm.open_mainfile(filepath=str(BASE))
    log, t0 = {}, time.time()
    W.apply()
    admin(log)
    ground(log)
    stones(log)
    dup = [m.name for m in bpy.data.materials if m.name[-4:-3] == '.' and m.name[-3:].isdigit()]
    assert not dup, dup
    s = bpy.context.scene
    s.name = f'南京市中华中学 · 雨花校区 {VERSION}'
    s['全校版本'], s['行政楼版本'] = VERSION, ADMIN_VERSION
    assert s['范围'].count('行政楼 0.2.1') == 1
    s['范围'] = s['范围'].replace('行政楼 0.2.1', f'行政楼 {ADMIN_VERSION}')
    log['待核'], log['秒'] = pending(), round(time.time()-t0, 1)
    print('LOG', json.dumps(log, ensure_ascii=False), flush=True)
    bpy.data.orphans_purge(do_local_ids=True, do_linked_ids=True, do_recursive=True)
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(path), compress=not args)
    print('SAVED', path, flush=True)


if __name__ == '__main__':
    main()
