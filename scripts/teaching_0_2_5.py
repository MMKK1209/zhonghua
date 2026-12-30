"""教学楼单体 0.2.5：从 0.2.4 增量，五层厕所的洁具、隔间、墙砖、吊顶和灯，三间清洁间的墙砖和拖把池。

blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P scripts/teaching_0_2_5.py [-- 输出.blend]

用户 2026-12-30 同意的计划。布置在 teaching_restroom_0_2_5.py，洁具用厕所资产包 restroom_set.py 的同一套构造按每间的宽度生成。
墙、柱、门、高窗、饮水间、饮水机间不动；原有对象只有 20 块灰色地砖里厕所的部分换成深灰色。
"""
import json
from math import radians
from pathlib import Path
import sys

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
import restroom_set as K
import teaching_0_2_4 as A
import teaching_restroom_0_2_5 as L

W, N, B, T = A.W, A.N, A.B, A.B.T
F, Build = B.F, A.Build
ROOT = Path(__file__).resolve().parents[1]
BASE, OUT = A.OUT, ROOT/'models/blender/Teaching_0_2_5.blend'
PREV = ROOT/'previews/Teaching_0_2_5'
VERSION, REVIEW = '0.2.5', '教学楼 0.2.5 复核'
TAG = '教学楼 '+VERSION
N.REVIEW, W.REVIEW, A.Z.REVIEW, A.REVIEW, B.TAG, W.TAG, A.Z.TAG, A.TAG = REVIEW, REVIEW, REVIEW, REVIEW, TAG, TAG, TAG, TAG
SAID = '用户 2026-12-30 同意布置'
PLAN = '教学楼一层平面 references/ref_bd.jpg'
NAME = {k: 'JX_厕所_'+v[0].replace(' · ', '_').replace('(可换色)', '').replace('(备用)', '').replace(' × ', 'x').replace(' ', '') for k, v in {**K.PALETTE, **K.TILE}.items()}
WALL, FLOOR = NAME['wall'], NAME['floor']
TURN = {L.S: 0, L.N: 180, L.E: 90, L.W: -90}                   # 资产朝 -Y
B_WET = .004                                                   # 地砖面，洁具都从这里算高度
made, first = [], {}


def materials():
    mats = K.materials()
    for k, m in mats.items():
        m.name = NAME[k]
        assert m.name == NAME[k], m.name
        m['依据'], m['未核实'] = '厕所资产包 models/restroom', '颜色目测；没有引擎贴图'
    mats['glow'], mats['plaster'] = bpy.data.materials['ST_专项_线灯扩散面'], bpy.data.materials[W.PLASTER]
    return mats


def mesh(mats, key, fn, note):
    """用资产包的构造生成一份共用网格。"""
    if key not in first:
        b = K.Build()
        fn(b)
        o = b.object('TMP', mats, bpy.context.scene.collection, note)
        me = o.data
        me.name = 'ME_厕所_'+key
        first[key] = me, note
        bpy.data.objects.remove(o, do_unlink=True)
    return first[key]


def put(me, k, room, what, x, y, z=0., turn=0., parent=None, extra=''):
    me, note = me
    n = sum(1 for q in made if q.startswith(f'JX_{k+1}F_厕所_{room}_{what}_'))+1
    o = bpy.data.objects.new(f'JX_{k+1}F_厕所_{room}_{what}_{n:02d}', me)
    B.COLL['厕所'].objects.link(o)
    m = Matrix.Translation(Vector((x, y, F[k]+B_WET+z)))@Matrix.Rotation(radians(turn), 4, 'Z')
    if parent:
        o.parent = parent
        o.matrix_local = Matrix.Translation(Vector((x, y, z)))@Matrix.Rotation(radians(turn), 4, 'Z')
    else:
        o.matrix_world = W.WORLD@m
    src, sure = K.SRC[note]
    where = '北楼没有平面，布置为推定' if room[0] == '北' else '位置按一层平面，误差约 0.05 m' if k == 0 else '位置照搬一层平面'
    tell(o, f'{SAID}；{PLAN}；{src}', f'{where}。{sure}', '厂家、型号、实测尺寸；没有近照'+extra)
    return o


def tell(o, src, sure, unknown, why='新增，厕所'):
    o['依据'], o['可信度'], o['未核实'], o['版本'], o[REVIEW] = src, sure, unknown, TAG, why
    made.append(o.name)


def shared(o, k0, k):
    """各层相同的整体构件，共用一份网格。"""
    q = o.copy()
    q.name = o.name.replace(f'_{k0+1}F_', f'_{k+1}F_')
    q.matrix_world = Matrix.Translation(Vector((0, 0, F[k]-F[k0])))@o.matrix_world
    B.COLL['厕所'].objects.link(q)
    made.append(q.name)
    return q


# ---------------------------------------------------------------- 房间：墙砖、吊顶、灯、地砖
def flood(g, at):
    m = np.zeros_like(g.room)
    m[g.cell(*at)] = True
    assert (m & g.room).any(), at
    while True:
        q = m.copy()
        q[1:] |= m[:-1]
        q[:-1] |= m[1:]
        q[:, 1:] |= m[:, :-1]
        q[:, :-1] |= m[:, 1:]
        q &= g.room
        if (q == m).all():
            return m
        m = q


def skin(k):
    """按墙砖厚度重分格。"""
    g0 = B.Grid(k)
    body = g0.walls+g0.cols+g0.ext
    grow = lambda r: B.Grid.grow(r, L.TILE)
    return B.Grid(k, [grow(r) for r in body+g0.open]), body, grow


def shell(mats, k, log):
    g, body, grow = skin(k)
    tiled = g.mask([grow(r) for r in body])
    where = {o[3]: o[1] for o in B.here(k)}
    for name, at in {**L.ROOMS, **L.CLEAN}.items():
        m = flood(g, at)
        ring, top = m & tiled, L.ceiling(name, k)
        P = Build()
        for r in g.rects(ring):
            P.box(WALL, *r, F[k]+B_WET, F[k]+top)              # 从地砖面起铺
        used = {}
        for r, kind in where.items():
            q = np.zeros_like(m)
            a = g.at(grow(r))
            q[a] = m[a]
            q &= ~ring
            if not q.any():
                continue
            used[kind] = used.get(kind, 0)+1
            for c in g.rects(q):
                if kind in ('high', 'vent'):
                    lo, hi = B.sill(kind, k)
                    assert hi < top, (name, k, hi)
                    P.box(WALL, *c, F[k]+B_WET, F[k]+lo)
                    P.box(WALL, *c, F[k]+hi, F[k]+top)
                else:
                    assert kind == 'wc', kind
                    P.box(WALL, *c, F[k]+L.DOOR_TOP, F[k]+top)
        assert used.get('wc') == 1, (name, used)
        N.WHY['now'] = '新增，厕所'
        o = B.make(P, f'JX_{k+1}F_厕所_{name}_墙砖', '厕所', (*at, F[k]), '白墙砖和 0.60 × 0.30 m 的砖格按 2025-07 改造照片', '照片是哪栋楼不明；贴到吊顶为推定', f'{SAID}；references/厕所 wc01、wc03')
        tile(o, .6*2, .3*2, F[k])
        made.append(o.name)
        if name in L.ROOMS:
            P = Build()
            for r in g.rects(m):
                P.box(W.PLASTER, *r, F[k]+top, F[k]+top+.03)
            o = B.make(P, f'JX_{k+1}F_厕所_{name}_吊顶', '厕所', (*at, F[k]), '白色平顶加筒灯按 2025-07 改造照片', '高度为推定，2.70 m，长廊一层因高窗较高取 3.00 m；检修口、风口没有做', f'{SAID}；references/厕所 wc01、wc02')
            made.append(o.name)
            b = K.Build()
            for x, y in L.LAMPS[name]:
                assert m[g.cell(x, y)] and not ring[g.cell(x, y)], (name, x, y)
                b.lathe('white', (x-at[0], y-at[1], top), -K.Z, [(.080, 0), (.080, .005), (.074, .008), (.062, .008), (.060, .003)])
                b.disc('glow', (x-at[0], y-at[1], top-.0025), -K.Z, .0585, .0015, .0003)
            o = b.object(f'JX_{k+1}F_厕所_{name}_筒灯', mats, B.COLL['厕所'], '示范')
            o.data.name = f'ME_厕所_{name}_筒灯'
            o.matrix_world = W.WORLD@Matrix.Translation(Vector((*at, F[k])))
            tell(o, f'{SAID}；references/厕所 wc01', '圆形筒灯按改造照片', '数量、位置和直径为推定')
        log.setdefault('墙砖面积', {})[name] = round(sum(f.area for f in bpy.data.objects[f'JX_{k+1}F_厕所_{name}_墙砖'].data.polygons if abs(f.normal.z) < .5)/2, 1)


def tile(o, w, h, z0):
    """墙砖贴图按楼的坐标铺，一张图是 2 × 2 块，从楼面往上排。"""
    me, M = o.data, W.WORLD.inverted()@o.matrix_world
    uv, R = me.uv_layers[B.V.UV].data, M.to_3x3()
    for f in me.polygons:
        n = R@f.normal
        for l in f.loop_indices:
            q = M@me.vertices[me.loops[l].vertex_index].co
            uv[l].uv = (q.x if abs(n.y) > .5 or abs(n.z) > .5 else q.y)/w, (q.y if abs(n.z) > .5 else q.z-z0)/h


def ground(log):
    """20 块灰色地砖里，厕所的面换成深灰色；清洁间和饮水机间不动。"""
    M = bpy.data.materials[FLOOR]
    for k in range(5):
        g = B.Grid(k)
        rooms = {b: [flood(g, at) for n, at in L.ROOMS.items() if L.FLOOR_OF[n[0]] == b] for b in L.FLOOR_OF.values()}
        for b, ms in rooms.items():
            o = bpy.data.objects[f'JX_{k+1}F_{b}_卫生间等_灰色地砖']
            me, A_ = o.data, W.WORLD.inverted()@o.matrix_world
            assert me.users == 1 and len(me.materials) == 1
            me.materials.append(M)
            uv, area = me.uv_layers[B.V.UV].data, 0.
            for f in me.polygons:
                c = A_@f.center
                i, j = g.cell(c.x, c.y)
                near = [m for m in ms if m[max(i-1, 0):i+2, max(j-1, 0):j+2].any()]
                if not near:
                    continue
                f.material_index = 1
                if f.normal.z > .9:
                    area += f.area
                    for l in f.loop_indices:
                        q = A_@me.vertices[me.loops[l].vertex_index].co
                        uv[l].uv = q.x/.6, q.y/.6
            o['可信度'] = o['可信度']+'；厕所改成深灰色，与改造照片和示范间一致，用户 2026-12-30 同意'
            o['未核实'] = '砖 0.30 × 0.30 m 和深浅为推定；没有找坡；面层厚 4 mm 是为了盖在原楼板上'
            o['版本'], o[REVIEW] = TAG, '厕所的地砖换成深灰色，清洁间和饮水机间不变'
            log.setdefault('深灰地砖面积', {})[f'{k+1}F {b}'] = round(area, 2)


# ---------------------------------------------------------------- 隔间
def terrace(g, body, row):
    """一排两级地台连成一块，留出蹲便器的洞，避开柱子。"""
    room, way, y, x, widths, bare, end = row
    cs, last = L.cells(row)
    a, b = sorted((x, last))
    lo = lambda d: y+way*d                                     # 离墙 d 处
    ds = [L.TILE, -K.PAN_Y-K.PAN_L/2+L.TILE, -K.PAN_Y+K.PAN_L/2+L.TILE, -K.STEP_MID+L.TILE, -K.STEP_FRONT+L.TILE]
    a, b = a-(L.GAP-L.TILE)*(bare if way < 0 else not end), b+(L.GAP-L.TILE)*(bare if way > 0 else not end)        # 靠墙一端贴到墙砖
    pans = [tuple(sorted((c-way*p-K.PAN_W/2, c-way*p+K.PAN_W/2))) for c, w, p in cs]
    cols = [(r[0]-L.TILE, r[1]+L.TILE, r[2]-L.TILE, r[3]+L.TILE) for r in g.cols if r[1]+L.TILE > a and r[0]-L.TILE < b and r[3]+L.TILE > min(lo(ds[0]), lo(ds[-1])) and r[2]-L.TILE < max(lo(ds[0]), lo(ds[-1]))]
    xs = sorted({round(v, 5) for v in [a, b, *[q for p in pans for q in p], *[min(max(q, a), b) for c in cols for q in c[:2]]]})
    ys = sorted({round(v, 5) for v in [*map(lo, ds), *[q for c in cols for q in c[2:] if min(lo(ds[0]), lo(ds[-1])) < q < max(lo(ds[0]), lo(ds[-1]))]]})
    zs = [0., K.STEP[0], K.STEP[1]-.082, K.STEP[1]]
    full = np.zeros((len(xs)+1, len(ys)+1, len(zs)+1), bool)   # 外圈留空
    for i, (p, q) in enumerate(zip(xs, xs[1:])):
        for j, (r, s) in enumerate(zip(ys, ys[1:])):
            u, v = (p+q)/2, (r+s)/2
            if any(c[0] < u < c[1] and c[2] < v < c[3] for c in cols):
                continue
            d = (v-y)*way
            top = K.STEP[0] if d > ds[3] else zs[2] if ds[1] < d < ds[2] and any(e < u < f for e, f in pans) else K.STEP[1]
            for n in range(3):
                full[i+1, j+1, n+1] = zs[n+1] <= top+1e-6
    bm, at = bmesh.new(), {}

    def vert(i, j, n):
        if (i, j, n) not in at:
            at[i, j, n] = bm.verts.new((xs[i], ys[j], zs[n]))
        return at[i, j, n]
    for i, j, n in zip(*np.nonzero(full)):
        c = (i-1, j-1, n-1)
        for ax in range(3):
            for s in (0, 1):
                e = [i, j, n]
                e[ax] += 1 if s else -1
                if full[tuple(e)]:
                    continue
                u, v = [q for q in range(3) if q != ax]
                ring = []
                for du, dv in ((0, 0), (1, 0), (1, 1), (0, 1)):
                    p = list(c)
                    p[ax] += s
                    p[u] += du
                    p[v] += dv
                    ring.append(vert(*p))
                bm.faces.new(ring)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    assert all(e.is_manifold for e in bm.edges) and bm.calc_volume(signed=True) > 0, row[0]
    uv = bm.loops.layers.uv.new(B.V.UV)
    for f in bm.faces:
        for l in f.loops:
            q = l.vert.co
            l[uv].uv = ((q.x, q.y) if abs(f.normal.z) > .5 else (q.x, q.z-K.STEP[1]) if abs(f.normal.y) > .5 else (q.y, q.z-K.STEP[1]))
            l[uv].uv = l[uv].uv[0]/.6, l[uv].uv[1]/.6
    return bm


def cubicles(mats, log):
    g = B.Grid(1)
    keep = K.side_panel, K.W

    def frame(w, bare):
        def fn(b):
            K.W, K.side_panel = w, (lambda *a: None) if bare else keep[0]
            K.stall(b)
            K.side_panel, K.W = keep
        return mesh(mats, f'隔间框_{round(w*1000)}{"_靠墙" if bare else ""}', fn, '隔间')
    leaf = mesh(mats, '隔间门', K.door, '隔间')
    tail = mesh(mats, '隔间收尾板', K.end_panel, '隔间')
    pan = mesh(mats, '蹲便器', lambda b: K.pan(b), '蹲便器')
    valve = mesh(mats, '脚踏冲水阀', K.valve, '脚踏阀')
    roll = mesh(mats, '大卷纸盒', K.paper, '配件')
    opened = []
    for r, row in enumerate(L.ROWS):
        room, way, y, x, widths, bare, end = row
        cs, last = L.cells(row)
        turn, wall = (0 if way < 0 else 180), y+way*L.TILE
        bm = terrace(g, None, row)
        o0 = Vector(((x+last)/2, y, 0))
        bmesh.ops.translate(bm, verts=bm.verts, vec=-o0)
        me = bpy.data.meshes.new(f'ME_厕所_地台_{r+1:02d}')
        bm.to_mesh(me)
        bm.free()
        me.materials.append(mats['floor'])
        for k in range(5):
            put((me, '地台'), k, room, '地台', *o0)
            for i, (c, w, p) in enumerate(cs):
                s = put(frame(w, bare and i == 0), k, room, '隔间', c, wall, K.STEP[0], turn)
                half = L.ajar(i, len(cs), r, k)
                d = put(leaf, k, room, '隔间门', K.HX, K.HY, 0., -L.AJAR if half else 0., parent=s, extra='；绕自身 Z 轴转负角为外开，最多约 -175°')
                if half:
                    opened.append(d.name)
                q = c-way*p
                put(pan, k, room, '蹲便器', q, wall, K.STEP[1], turn)
                put(valve, k, room, '脚踏冲水阀', q, wall, K.STEP[1], turn)
                left = -(L.GAP-L.TILE) if bare and i == 0 else K.PT/2      # 纸盒贴在左手隔板或墙砖上
                put(roll, k, room, '纸盒', c-way*left, wall+way*.62, K.STEP[1]-.10, turn+90)
            if end:
                put(tail, k, room, '收尾板', last, wall, K.STEP[0], turn)
    log['半开的门'] = len(opened)


def fittings(mats):
    ur, sc = mesh(mats, '小便器', K.urinal, '小便器'), mesh(mats, '小便器隔板', K.screen, '挡板')
    soap, mop = mesh(mats, '皂液器', K.soap, '配件'), mesh(mats, '拖把池', K.mop_sink, '拖把池')
    can, sink = mesh(mats, '垃圾桶', K.bin_, '配件'), mesh(mats, '地漏', K.drain, '地漏')
    sign = {q: mesh(mats, '标识牌_'+q, lambda b, q=q: K.sign(b, q), '标识') for q in '男女'}
    off = lambda p, d: (p[0]+d[0]*L.TILE, p[1]+d[1]*L.TILE)
    for k in range(5):
        for what, me, rows in (('小便器', ur, L.URINALS), ('小便器隔板', sc, L.SCREENS), ('皂液器', soap, L.SOAPS), ('拖把池', mop, L.MOPS)):
            for room, p, d in rows:
                put(me, k, room, what, *off(p, d), 0., TURN[d])
        for room, x0, x1, y, d, n, cell in L.COUNTERS:
            w = round(x1-x0-2*L.TILE-.004, 3)
            at = (x0+x1)/2, y+d[1]*L.TILE
            put(mesh(mats, f'洗手台_{n}盆_{round(w*1000)}', lambda b: K.counter(b, n, '方', cell, w), '洗手台'), k, room, '洗手台', *at, 0., TURN[d])
            put(mesh(mats, f'镜子_{round(w*1000)}', lambda b: K.mirror(b, w-.10), '镜子'), k, room, '镜子', *at, 0., TURN[d])
        for room, p in L.BINS:
            put(can, k, room, '垃圾桶', *p)
        for room, p in L.DRAINS:
            put(sink, k, room, '地漏', *p)
        for room, p, d in L.SIGNS:
            put(sign[room[1]], k, room, '标识牌', *p, 0., TURN[d], extra='；'+L.GENDER)


def main():
    args = sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
    out = Path(args[0]).resolve() if args else OUT
    bpy.ops.wm.open_mainfile(filepath=str(BASE))
    top = bpy.data.collections['教学楼']
    for c in top.children:
        B.COLL[c.name[3:]] = c
    c = bpy.data.collections.new('JX_厕所')
    top.children.link(c)
    B.COLL['厕所'] = c
    before = {o.name for o in bpy.data.objects if o.type == 'MESH'}
    log = {}
    mats = materials()
    for k in range(5):
        shell(mats, k, log)
    ground(log)
    cubicles(mats, log)
    fittings(mats)
    bpy.context.view_layer.update()
    now = {o.name for o in bpy.data.objects if o.type == 'MESH'}
    assert before <= now and now-before == set(made) and len(made) == len(set(made)), (len(now-before), len(made))
    kinds = {}
    for n in made:
        q = n.split('_')[4]
        kinds[q] = kinds.get(q, 0)+1
    log['新增'] = kinds
    s = bpy.context.scene
    s.name = f'教学楼 {VERSION}'
    assert '0.2.4 |' in s['版本']
    s['版本'] = s['版本'].replace('0.2.4 |', VERSION+' |')+'；五层厕所的隔间、洁具、墙砖、吊顶和灯，清洁间的墙砖和拖把池'
    if '未建' in s.keys():
        log['未建原文'] = s['未建']
    print('LOG', json.dumps(log, ensure_ascii=False), flush=True)
    if out == OUT:
        PREV.mkdir(parents=True, exist_ok=True)
        (PREV/'changes.json').write_text(json.dumps(log, ensure_ascii=False, indent=1)+'\n', encoding='utf-8')
    bpy.data.orphans_purge(do_recursive=True)
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(out), compress=True)
    print('SAVED', out, out.stat().st_size, flush=True)


if __name__ == '__main__':
    main()
