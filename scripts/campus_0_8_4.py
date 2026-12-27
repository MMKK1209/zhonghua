"""全校 0.8.4：从 0.8.3 增量，换入食堂体育馆 0.2.1，把二层入口广场下面的实体挖空成走道（用户 2026-12-27 批准，图 15）。

blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P scripts/campus_0_8_4.py [-- 输出.blend]

走道从食堂西北角进来，往东通到入口广场下面，地面微降 0.25 m，南边由食堂单体里的三级台阶上到一层门前平台。
地面仍是一张没有缝的面：广场楼板、尽头的墙都做成有厚度的面，不另加封闭体。
"""
from pathlib import Path
import csv, json, sys, time

import bpy
import numpy as np
from mathutils import Matrix, Vector
from mathutils.geometry import delaunay_2d_cdt

sys.path.insert(0, str(Path(__file__).resolve().parent))
import campus_0_5_1 as C5
import campus_0_8_3 as OLD
import canteen_0_2_1 as N

I, M, MODEL, ROOT, block, Shape = OLD.I, OLD.M, OLD.MODEL, OLD.ROOT, OLD.OLD.block, OLD.Shape
BASE, OUT = MODEL/'Zhonghua_Yuhua_0_8_3.blend', MODEL/'Zhonghua_Yuhua_0_8_4.blend'
CANTEEN = MODEL/'Canteen_0_2_1.blend'
PREV = ROOT/'previews/Campus_0_8_4'
VERSION, REVIEW = '0.8.4', '全校 0.8.4 复核'
COL, PRE = '场地_食堂北走道', 'CC_食堂北走道_'
FLOOR, UNDER, PLAZA, NORTH, POSTS = '场地_西区_食堂前底层', '场地_西区_食堂楼下地面', '场地_挡墙_西区_食堂主入口前', '场地_挡墙_西区_STREAM前广场', '场地_食堂前走道_柱'
CHANGED = {FLOOR, UNDER, PLAZA, NORTH, POSTS}
# ---------------------------------------------------------------- 尺寸，局部坐标
X0, XW, XE = 22.72, 46.90, 64.05                              # 开始降的地方（现有网格线），入口广场西、东两边
YN, YS, YB = -53.35, -60.90, -62.20                           # 走道北边、广场南边、台阶下面地面挖到的地方
LOW, SLAB, END = N.WALK, 3.67, XE-.20                         # 走道面、广场楼板底、尽头墙的西面
BEAM = dict(x=(46.92, 47.22), y=(-60.49, -53.36), low=(2.44, 2.82))
LAMPS = [(x, y) for x in (49.0, 52.8, 58.2, 62.0) for y in (-55.9, -58.9)]      # 走道吸顶灯
SAID = '用户 2026-12-27（图 15）'
NW = 'references/食堂体育馆/ex08（约 2022）'
STONE, SIDE = '场地_石板', '场地_立面'
slope = lambda x: LOW*min(1., max(0., (x-X0)/(XW-X0)))
r3 = lambda c: tuple(round(float(x), 3)+0. for x in c)


def note(o, basis, sure, todo, what):
    o['全校版本'], o['依据'], o['可信度'], o['未核实'], o[REVIEW] = VERSION, basis, sure, todo, what


def local(o):
    T = I@o.matrix_world
    return [T@v.co for v in o.data.vertices]


def faces(o):
    """[(顶点, 材质, uv)]，局部坐标。"""
    c, me = local(o), o.data
    uv = me.uv_layers[0].data if me.uv_layers else None
    return [([tuple(c[i]) for i in p.vertices], me.materials[p.material_index].name, [tuple(uv[i].uv) for i in p.loop_indices] if uv else None) for p in me.polygons]


def refill(o, F, scale):
    """换网格，顶点并到毫米。scale：没有给 UV 的面按 xy/scale 铺。"""
    me, inv = o.data, (I@o.matrix_world).inverted()
    key, V, G = {}, [], []
    for q, _, _ in F:
        ids = []
        for c in q:
            if r3(c) not in key:
                key[r3(c)] = len(V)
                V.append(tuple(inv@Vector(c)))
            ids.append(key[r3(c)])
        G.append(ids)
    mats = list(dict.fromkeys(m for _, m, _ in F))
    nm = bpy.data.meshes.new(me.name.split('_0_')[0]+'_0_8_4')
    nm.from_pydata(V, [], G)
    for m in mats:
        nm.materials.append(bpy.data.materials[m])
    nm.polygons.foreach_set('material_index', [mats.index(m) for _, m, _ in F])
    if me.uv_layers:
        nm.uv_layers.new(name=me.uv_layers[0].name).data.foreach_set('uv', [v for q, _, uv in F for p in (uv or [(c[0]/scale, c[1]/scale) for c in q]) for v in p])
    nm.update()
    o.data = nm
    if me.users == 0:
        bpy.data.meshes.remove(me)


# ---------------------------------------------------------------- 地面
def ground(log):
    obs = {n: bpy.data.objects[n] for n in (FLOOR, UNDER, PLAZA, NORTH)}
    top = bpy.data.objects['场地_西区_食堂主入口前']
    line = lambda y0, y1, x0, x1, pts: sorted({r3(p)[:2] for p in pts if min(y0, y1)-.002 < p[1] < max(y0, y1)+.002 and min(x0, x1)-.002 < p[0] < max(x0, x1)+.002})
    T = local(top)
    snap = lambda v, z: next((k for k in (XW, XE, YN, YS) if abs(v-k) < .002), v)
    fix = lambda L: [(snap(x, 0), snap(y, 0)) for x, y in L]
    north, south = fix(line(YN, YN, XW, XE, T)), fix(line(YS, YS, XW, XE, T))
    west = sorted(fix(line(YN, YS, XW, XW, T)), key=lambda p: p[1])
    # 走道面：西段按坡度压低，广场下面补一块平的
    F = [([(x, y, z+slope(x)) if x < XW+.002 else (x, y, z) for x, y, z in q], m, uv) for q, m, uv in faces(obs[FLOOR])]
    ring = [(XW, YB), (XE, YB), (XE, YS), (END, YS), (END, YN), *[p for p in north[::-1] if XW < p[0] < END-.002], *west[::-1]]
    F.append(([(*p, LOW) for p in ring], STONE, None))
    refill(obs[FLOOR], F, 1.6)
    # 食堂楼下地面：台阶脚下挖掉一条
    F, keep, cut = faces(obs[UNDER]), [], []
    for f in F:
        a = np.array(f[0])
        flat = np.ptp(a[:, 2]) < .001 and abs(a[0, 2]) < .001
        hit = flat and OLD.touches(a[:, :2], [(XW, YB), (XE, YB), (XE, YS), (XW, YS)])
        (cut if hit else keep).append(f)
    pts, seen, cons = [], {}, set()

    def vid(p):
        k = r3(p)[:2]
        if k not in seen:
            seen[k] = len(pts)
            pts.append(Vector(k))
        return seen[k]
    side = {}                                                 # 只留取出部分的外边，里面的旧边不要，免得在挖的边上多出点来
    for f in cut:
        for a, b in zip(f[0], f[0][1:]+f[0][:1]):
            side.setdefault(tuple(sorted((r3(a)[:2], r3(b)[:2]))), []).append((a, b))
    hole = [(XW, YB), (XE, YB), (XE, YS), (XW, YS)]
    for a, b in [e[0] for e in side.values() if len(e) == 1]+list(zip(hole, hole[1:]))+[(hole[3], hole[0])]:
        cons.add((vid(a), vid(b)))
    vo, _, fa, *_ = delaunay_2d_cdt(pts, sorted(cons), [], 0, 1e-5)
    inside = lambda c: any(OLD.R.inside(np.array([c[0]]), np.array([c[1]]), [p[:2] for p in f[0]])[0] for f in cut)
    n = 0
    for t in fa:
        q = [tuple(vo[i]) for i in t]
        s = (q[1][0]-q[0][0])*(q[2][1]-q[0][1])-(q[1][1]-q[0][1])*(q[2][0]-q[0][0])
        c = (sum(p[0] for p in q)/3, sum(p[1] for p in q)/3)
        if abs(s) < 1e-7 or XW < c[0] < XE and YB < c[1] < YS or not inside(c):
            continue
        keep.append(([(*p, 0.) for p in (q if s > 0 else q[::-1])], STONE, None))
        n += 1
    under = [p for f in keep for p in f[0]]
    refill(obs[UNDER], keep, 1.)
    # 走道北墙的下边跟着坡度走
    refill(obs[NORTH], [([(x, y, slope(x)) if abs(z) < .002 and abs(y-YN) < .002 and X0 < x < XW+.002 else (x, y, z) for x, y, z in q], m, uv) for q, m, uv in faces(obs[NORTH])], 1.)
    # 广场的立面：东面留着，其余换成楼板边、楼板底、走道的北墙和尽头墙
    old = faces(obs[PLAZA])
    F = [f for f in old if all(abs(p[0]-XE) < .002 for p in f[0])]
    log['留下的立面'] = len(F)

    def wall(line, z0, z1):
        """沿折线的立面，走向右手边是空的一侧。z0、z1 可以是函数。"""
        for a, b in zip(line, line[1:]):
            lo, hi = [[z(*p) if callable(z) else z for p in (a, b)] for z in (z0, z1)]
            q = [(*a, lo[0]), (*b, lo[1]), (*b, hi[1]), (*a, hi[0])]
            q = [c for i, c in enumerate(q) if max(abs(u-v) for u, v in zip(c, q[i-1])) > 1e-4]
            if len(q) > 2:
                F.append((q, SIDE, None))
    lip = sorted({*south, (END, YS)})
    wall(west[::-1], SLAB, 4.)                                # 楼板西边，面朝西
    for a, b in zip(south, south[1:]):                        # 楼板南边，面朝南；下边在尽头墙处多一个点
        F.append(([(*a, SLAB), *[(*p, SLAB) for p in lip if a[0] < p[0] < b[0]], (*b, SLAB), (*b, 4.), (*a, 4.)], SIDE, None))
    wall([*[p for p in north if p[0] < END-.002], (END, YN)], LOW, SLAB)      # 北墙，面朝南
    wall([(END, YN), (END, YS)], LOW, SLAB)              # 尽头墙，面朝西
    wall([(END, YS), (XE, YS)], LOW, SLAB)                    # 尽头墙的南端
    F.append(([(*p, SLAB) for p in [*west, *[q for q in north if XW < q[0] < END-.002], (END, YN), *[q for q in lip[::-1] if XW < q[0] <= END]]], SIDE, None))
    # 高差处的立面：走道和食堂楼下地面之间
    edge = [(snap(x, 0), snap(y, 0)) for x, y in line(YS, YS, X0-9, XW, under)]
    wall(edge[::-1], lambda x, y: slope(x), 0.)               # 食堂北墙脚，面朝北
    wall([(XW, YS), (XW, YB)], LOW, 0.)
    wall([(XW, YB), (XE, YB)], LOW, 0.)
    wall([(XE, YB), (XE, YS)], LOW, 0.)
    refill(obs[PLAZA], orient(F), 1.)
    log['地面'] = dict(楼下重剖=n, 立面=len(F))
    note(obs[FLOOR], f'食堂体育馆二层平面；{SAID}；{NW}', f'走道通到入口广场下面是用户说明；x = {X0} 至 {XW} 降 {-LOW:.2f} m 由照片反算，误差约 0.1 m', '入口广场下面做平；地面铺装照西段', '往东微降，延长到入口广场下面')
    note(obs[UNDER], f'25.60 按西侧地面；{SAID}', '标高误差约 0.1 m', '无', '台阶脚下挖低 0.25 m，被台阶和平台盖住')
    note(obs[PLAZA], f'食堂体育馆二层平面 3.850；{SAID}；{NW}', '下面是走道，是用户说明；尽头浅灰墙和楼板底 3.67 由照片反算，误差约 0.1 m', '墙厚 0.20 m 和楼板底面做平为推定；梁格没有照片', '实体挖空成走道')
    note(obs[NORTH], obs[NORTH].get('依据') or '沿用上一版', obs[NORTH].get('可信度') or '沿用上一版', obs[NORTH].get('未核实') or '无', '走道北墙的下边跟着地面降低')


def orient(F):
    """每个立面按两侧哪边是空的定朝向：走道里和室外为空。"""
    def empty(x, y, z):
        if z > 4 or not YB < y < YN or not X0-10 < x < XE+3:
            return z > 4 or x > XE and y < YN or x < XW and y < YN
        if y < YS:                                            # 食堂楼下：0 以上是空的，挖低的一条到 LOW
            return z > (LOW if XW < x < XE else 0.)
        if x < XW:
            return z > slope(x)
        if x > XE:
            return z > 0
        return x < END and LOW < z < SLAB
    out = []
    for q, m, uv in F:
        a = np.array(q)
        nor = sum((np.cross(a[i]-a[0], a[i+1]-a[0]) for i in range(1, len(a)-1)), np.zeros(3))
        nor /= np.linalg.norm(nor)
        c = a.mean(0)
        u, v = empty(*(c+nor*.01)), empty(*(c-nor*.01))
        assert u != v, (q, u, v)
        out.append((q, m, uv) if u else (q[::-1], m, uv[::-1] if uv else None))
    return out


# ---------------------------------------------------------------- 柱子、低梁、管子
def posts(log):
    """北排三根柱子跟着地面往下接。"""
    o = bpy.data.objects[POSTS]
    me, T = o.data, I@o.matrix_world
    inv, c = T.inverted(), [T@v.co for v in o.data.vertices]
    par = list(range(len(c)))

    def root(a):
        while par[a] != a:
            par[a] = par[par[a]]
            a = par[a]
        return a
    for p in me.polygons:
        for a in p.vertices:
            par[root(a)] = root(p.vertices[0])
    part = {}
    for i in range(len(c)):
        part.setdefault(root(i), []).append(i)
    n = 0
    for q in part.values():
        lo, hi = [np.array([f(c[i][k] for i in q) for k in range(3)]) for f in (min, max)]
        if lo[2] > .01 or lo[0] < X0+.5 or hi[0] > XW or lo[1] < YS or hi[1] > YN:
            continue
        d = slope((lo[0]+hi[0])/2)
        for i in q:
            if hi[2] < 1 or c[i].z < .01:                     # 柱脚整圈下移；柱身只接长下端
                me.vertices[i].co = inv@(c[i]+Vector((0, 0, d)))
                n += 1
    log['接长柱子顶点'] = n
    note(o, o.get('依据') or '沿用上一版', o.get('可信度') or '沿用上一版', o.get('未核实') or '无', '走道降低处的三根柱子往下接到地面')


def parts(col, log):
    def put(name, S, at, basis, sure, todo):
        o = bpy.data.objects.new(PRE+name, S.mesh('ME_'+PRE+name, at))
        o.matrix_world = M@Matrix.Translation(at)
        col.objects.link(o)
        note(o, basis, sure, todo, '新建')
    S = Shape()
    (x0, x1), (y0, y1), (z0, z1) = BEAM['x'], BEAM['y'], BEAM['low']
    block(S, 'ST_涂料_学习中心_窗框', (x0, x1), (y0, y1), (z0, z1))      # 深色低梁
    block(S, N.PLASTER, (x0+.03, x1-.03), (y0+.001, y1-.001), (z1-.002, SLAB+.03))      # 上面的浅灰板
    x, z, r = x0-.052, 2.56, .045
    ring = [(np.cos(t)*r, np.sin(t)*r) for t in np.linspace(0, 2*np.pi, 13)[:-1]]
    S.rings('ST_涂料_学习中心_窗框', [[(x+a, y, z+b) for a, b in ring] for y in (y0+.02, y1-.02)])
    for y in np.arange(y0+.8, y1, 1.6):                       # 吊卡
        block(S, 'ST_金属_南立面_拉丝不锈钢', (x-r-.006, x0+.004), (y-.015, y+.015), (z+r-.012, z+r+.02))
    put('低梁和管子', S, (x0, y1, z0), NW, '梁底 2.44、深色部分顶 2.82 和一根横管由照片反算，误差约 0.1 m', '梁厚、管径、吊卡为推定；照片里北端还有一块深色竖板，看不清是什么，没有做')
    S = Shape()
    x, y = 55.50, -54.44                                      # 入口广场下面的一根柱，样子照西边
    block(S, 'ST_石材_南立面_浅灰花岗岩', (x-.285, x+.285), (y-.28, y+.28), (LOW-.05, SLAB+.02))
    dark = 'ST_涂料_学习中心_窗框'
    block(S, dark, (x-.30, x+.30), (y-.30, y+.30), (LOW-.02, LOW+.17))
    for h in (1.18, 2.42):
        block(S, dark, (x-.29, x+.29), (y-.29, y+.29), (h, h+.02))
    put('柱', S, (x, y, LOW), '食堂体育馆二层平面', '柱位有图', '样子照西边同一排，下面有没有外包石材为推定')

    S = Shape()
    ring = lambda x, y, r, z: [(x+r*np.cos(a), y+r*np.sin(a), z) for a in np.linspace(0, 2*np.pi, 25)[:-1]]
    for x, y in LAMPS:
        S.rings(N.K2.WHITEP, [ring(x, y, .20, SLAB-.0005), ring(x, y, .20, SLAB-.03)])
        S.rings(N.K2.LAMP, [ring(x, y, .17, SLAB-.0305), ring(x, y, .17, SLAB-.06)])
    put('灯', S, (55.5, -57.4, SLAB), '用户 2026-12-27（看草图后要求补）', '这里要装灯是用户说明', '没有照片；样式照东北楼梯的吸顶灯，数量和间距为推定')


def pending():
    with (ROOT/'previews/Campus_0_8_3/pending.csv').open(encoding='utf-8-sig', newline='') as f:
        rows = list(csv.reader(f))
    by = {r[0]: r for r in rows}
    n = max(int(r[0][1:]) for r in rows[1:])
    by['G20'][1:] = ['食堂北走道和一层北入口', '20 至 64', '-60', '走道通到入口广场下面、几级台阶上到门前平台、入口在二层主入口正下方，都是用户说明；照片只有西北角一张，看得到低梁和尽头的墙', '地面往东降 0.25 m；三级台阶、沿整条边；四樘双开门照二层', '站在走道里往东拍一张，再正对入口拍一张']
    add = [['平台和走道的灯', '55.5', '-61', '用户要求装灯，照片里没拍到灯的样式', '吸顶圆灯，平台 10 盏、走道 8 盏，样式照东北楼梯', '抬头拍一张'],
           ['走道低梁北端的深色竖板', '47', '-54', '约 2022 年照片里低梁北端下面有一块深色竖板，看不清是门还是设备', '没有做', '走道口近照'],
           ['入口广场楼板底面', '55', '-57', '没有照片', '做成平底，没有梁格和管线', '抬头拍一张']]
    rows += [[f'G{n+1+i}', *r] for i, r in enumerate(add)]
    PREV.mkdir(parents=True, exist_ok=True)
    with (PREV/'pending.csv').open('w', encoding='utf-8-sig', newline='') as f:
        csv.writer(f).writerows(rows)
    return len(rows)-1


def main():
    args = sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
    path = Path(args[0]).resolve() if args else OUT
    bpy.ops.wm.open_mainfile(filepath=str(BASE))
    log, t0 = {}, time.time()
    C5.CANTEEN = CANTEEN
    C5.canteen(log)
    ground(log)
    posts(log)
    parent = next(q for q in bpy.data.collections if OLD.COL in q.children)
    col = bpy.data.collections.new(COL)
    parent.children.link(col)
    parts(col, log)
    dup = [m.name for m in bpy.data.materials if m.name[-4:-3] == '.' and m.name[-3:].isdigit()]
    assert not dup, dup
    s = bpy.context.scene
    s.name = f'南京市中华中学 · 雨花校区 {VERSION}'
    s['全校版本'], s['食堂体育馆版本'] = VERSION, N.VERSION
    s['范围'] = s['范围'].replace('食堂体育馆 0.2.0（', '食堂体育馆 0.2.1（')
    log['待核'], log['秒'] = pending(), round(time.time()-t0, 1)
    print('LOG', json.dumps(log, ensure_ascii=False), flush=True)
    bpy.data.orphans_purge(do_local_ids=True, do_linked_ids=True, do_recursive=True)
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(path), compress=not args)
    print('SAVED', path, flush=True)


if __name__ == '__main__':
    main()
