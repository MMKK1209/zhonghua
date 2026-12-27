"""全校 0.8.2：从 0.8.1 增量，修正西地库坡道四周的围墙（用户 2026-12-27 指出并标红）。

blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P scripts/campus_0_8_2.py [-- 输出.blend]

补坡道三面的矮墙、东西两侧的围墙、内部环路口的一对柱和坡道北头的小屋；坡道按照片往北延长 3.9 m，坡底留车库洞口；标线按照片重描。
原有对象只改四个：坡道、它的涂装、坡道周围的坡地和立面。尺寸和依据在 ramp_plan_0_8_2.py。
"""
from math import hypot
from pathlib import Path
import csv, json, sys, time

import bpy
from mathutils import Matrix, Vector
from mathutils.geometry import delaunay_2d_cdt

sys.path.insert(0, str(Path(__file__).resolve().parent))
import campus_0_8_0 as FENCE
import campus_0_8_1 as OLD
import fence_plan_0_8_0 as F
import fence_set as K
import ramp_plan_0_8_2 as R
from laolao_parts_0_6_0 import Shape

I, M, MODEL, ROOT = OLD.I, OLD.M, OLD.MODEL, OLD.ROOT
BASE, OUT = MODEL/'Zhonghua_Yuhua_0_8_1.blend', MODEL/'Zhonghua_Yuhua_0_8_2.blend'
PREV = ROOT/'previews/Campus_0_8_2'
VERSION, REVIEW = '0.8.2', '全校 0.8.2 复核'
COL, PRE, RING = '场地_西地库坡道', 'CC_坡道_西地库_', 'CC_围墙_西地库坡道_'
RAMP, PAINT, SLOPE, RISER = '场地_西区_西地库坡道', 'CC_入口_西地库坡道_涂装', '场地_西区_坡地', '场地_挡墙_西区_坡地'
CHANGED = RAMP, PAINT, SLOPE, RISER
is_ground, ground_tree, block = OLD.is_ground, OLD.ground_tree, OLD.block
PHOTO = 'references/微信图片_20261224174537_90_16.jpg（航拍，约 2022）'
MORE = PHOTO+'；抖音雨核南京 2022-04 航拍（rk04）；ref_17'
SAID = '用户 2026-12-27 标注，见 references/校门入口/标注_校门入口_图5_西地库坡道.jpg'
GREY, DARK = 'CC_涂料_坡道矮墙灰', 'CC_涂料_洞口黑'
COLORS = {GREY: ('B2B4B6', .88), DARK: ('0B0C0D', .95)}


def materials():
    lin = lambda h: tuple((c/12.92 if c <= .04045 else ((c+.055)/1.055)**2.4) for c in (int(h[i:i+2], 16)/255 for i in (0, 2, 4)))
    for n, (h, r) in COLORS.items():
        assert n not in bpy.data.materials, n
        m = bpy.data.materials.new(n)
        m.use_nodes = True
        p = next(q for q in m.node_tree.nodes if q.type == 'BSDF_PRINCIPLED')
        p.inputs['Base Color'].default_value, p.inputs['Roughness'].default_value = (*lin(h), 1), r
        m.diffuse_color, m.roughness = (*lin(h), 1), r
        m['依据'], m['未核实'] = PHOTO, '颜色由照片目测，没有引擎贴图'


def note(o, basis, sure, todo, what='新建'):
    o['全校版本'], o['依据'], o['可信度'], o['未核实'], o[REVIEW] = VERSION, basis, sure, todo, what


def put(col, name, me, at, basis, sure, todo, angle=0.):
    o = bpy.data.objects.new(name, me)
    o.matrix_world = M@Matrix.Translation(at)@Matrix.Rotation(angle, 4, 'Z')
    col.objects.link(o)
    note(o, basis, sure, todo)
    return o


# ---------------------------------------------------------------- 地面：往北开口，坡道接着往下
def swap(o, verts, faces, mats):
    """换网格。verts 是局部坐标系的点；没用到的点去掉。"""
    me, inv = o.data, (I@o.matrix_world).inverted()
    used = sorted({i for f in faces for i in f})
    rn = {i: j for j, i in enumerate(used)}
    nm = bpy.data.meshes.new(me.name.split('_0_')[0]+'_0_8_2')
    nm.from_pydata([inv@verts[i] if isinstance(verts[i], Vector) else verts[i][1] for i in used], [], [[rn[i] for i in f] for f in faces])
    for m in me.materials:
        nm.materials.append(m)
    nm.polygons.foreach_set('material_index', mats)
    nm.update()
    assert not me.uv_layers and not me.color_attributes
    o.data = nm
    bpy.data.meshes.remove(me)


def grab(name):
    o = bpy.data.objects[name]
    T = I@o.matrix_world
    return o, [(T@v.co, tuple(v.co)) for v in o.data.vertices], [list(p.vertices) for p in o.data.polygons], [p.material_index for p in o.data.polygons]


def dig(log):
    x0, x1, y0, y1 = R.HOLE
    rect = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
    # 坡地
    o, V, P, mat = grab(SLOPE)
    hit = [k for k, p in enumerate(P) if o.data.polygons[k].normal.z > .1 and (lambda q: len(q) > 2 and abs(FENCE.L.G_area(q)) > 1e-6)(clip_rect([V[i][0].to_2d()[:] for i in p]))]
    assert hit and all(len(P[k]) == 3 for k in hit), hit
    pts, seen, back = [], {}, {}

    def point(x, y, i=None):
        k = round(x, 4), round(y, 4)
        if k not in seen:
            seen[k] = len(pts)
            pts.append(Vector((x, y)))
        if i is not None:
            back[seen[k]] = i
        return seen[k]
    cons = set()
    for k in hit:
        q = [point(V[i][0].x, V[i][0].y, i) for i in P[k]]
        cons |= {tuple(sorted(e)) for e in zip(q, q[1:]+q[:1])}
    q = [point(*p) for p in rect]
    cons |= {tuple(sorted(e)) for e in zip(q, q[1:]+q[:1])}
    vo, _, fa, ov, _, _ = delaunay_2d_cdt(pts, sorted(cons), [], 0, 1e-5)

    def inside(p, t):
        a = [V[i][0] for i in t]
        return min(((c-b).to_2d().normalized()).cross(p-b.to_2d()) for b, c in zip(a, a[1:]+a[:1]))

    def height(p):
        a, b, c = (V[i][0] for i in P[max(hit, key=lambda k: inside(p, P[k]))])
        n = (b-a).cross(c-a)
        return a.z-((p.x-a.x)*n.x+(p.y-a.y)*n.y)/n.z
    ids = []
    for k, p in enumerate(vo):
        i = next((back[j] for j in ov[k] if j in back), None)
        if i is None:
            i = len(V)
            v = Vector((p.x, p.y, height(p)))
            V.append((v, tuple((I@o.matrix_world).inverted()@v)))
        ids.append(i)
    keep = [k for k in range(len(P)) if k not in set(hit)]
    F2, M2 = [P[k] for k in keep], [mat[k] for k in keep]
    n0 = len(F2)
    for t in fa:
        c = sum((vo[i] for i in t), Vector((0, 0)))/3
        if x0 < c.x < x1 and y0 < c.y < y1 or max(inside(c, P[k]) for k in hit) < -1e-6:
            continue
        a, b, d = (vo[i] for i in t)
        if abs((b-a).cross(d-a)) < 1e-5:                      # 沿 y = -8 共线的三点，没有面积
            continue
        F2.append([ids[i] for i in (t if (b-a).cross(d-a) > 0 else t[::-1])])
        M2.append(mat[hit[0]])
    edge = {}                                                 # 开口边上的点，立面和坡道都用同一批，免得有缝
    for k, p in enumerate(vo):
        for s, on in (('W', abs(p.x-x0) < 1e-4), ('E', abs(p.x-x1) < 1e-4), ('N', abs(p.y-y1) < 1e-4)):
            if on and x0-1e-4 <= p.x <= x1+1e-4 and y0-1e-4 <= p.y <= y1+1e-4:
                edge.setdefault(s, []).append(V[ids[k]][0].copy())
    swap(o, V, F2, M2)
    log['坡地'] = dict(重做=len(hit), 新面=len(F2)-n0)
    note(o, PHOTO, '坡道北头位置由照片反算，误差约 0.3 m', '绿化坡面的实际起伏', '坡道北头开口从 y = -12 移到 -8.1，其余没有动')
    # 立面
    o, V, P, mat = grab(RISER)
    end = [k for k, p in enumerate(P) if all(abs(V[i][0].y-y0) < 1e-4 and x0-1e-4 < V[i][0].x < x1+1e-4 for i in p)]
    assert len(end) == 2, end
    F2, M2 = [p for k, p in enumerate(P) if k not in end], [m for k, m in enumerate(mat) if k not in end]
    inv = (I@o.matrix_world).inverted()

    def quad(*q):
        n = len(V)
        for v in q:
            V.append((v, tuple(inv@v)))
        F2.append(list(range(n, n+len(q))))
        M2.append(0)
    low = lambda p: Vector((p.x, p.y, R.slope(p.x, p.y)))
    W, E, N = (sorted(edge[s], key=k) for s, k in (('W', lambda p: p.y), ('E', lambda p: p.y), ('N', lambda p: p.x)))
    for a, b in zip(W, W[1:]):
        quad(low(a), low(b), b, a)                            # 法线朝东
    for a, b in zip(E, E[1:]):
        quad(low(b), low(a), a, b)
    under = lambda p: Vector((p.x, p.y, R.SOFFIT+.04))        # 北边只到洞口上沿，藏在北墙里面
    for a, b in zip(N, N[1:]):
        quad(under(a), under(b), b, a)
    swap(o, V, F2, M2)
    note(o, PHOTO, '由相邻地面定', '原来的立面仍在，被新做的矮墙盖住', '坡道北头的立面从 y = -12 移到 -8.1，两侧接上')
    # 坡道
    o, V, P, mat = grab(RAMP)
    old = sorted({round(v[0].x, 4): i for i, v in enumerate(V) if abs(v[0].y-y0) < 1e-4}.items())
    inv = (I@o.matrix_world).inverted()

    def new(p):
        v = low(p)
        V.append((v, tuple(inv@v)))
        return len(V)-1
    ring = [i for _, i in old]+[new(p) for p in E[1:]]+[new(p) for p in N[::-1][1:]]+[new(p) for p in W[::-1][1:-1]]
    swap(o, V, P+[ring], mat+[0])
    note(o, MORE, '净宽 6.9 m 照片与总平面一致；北头由照片反算，误差约 0.3 m；坡度按 15% 推定', '地库坡度和洞口尺寸', '北头从 y = -12 延到 -8.1，坡度不变')
    o['绝对标高'] = f'{25.6+R.slope(0, R.END):.3f} 至 25.100'
    log['坡道'] = dict(坡底=round(R.slope(0, R.END), 3), 洞口净高=round(R.SOFFIT-R.slope(0, R.END), 2))


def clip_rect(q):
    x0, x1, y0, y1 = R.HOLE
    for a, b, c in ((-1, 0, -x0), (1, 0, x1), (0, -1, -y0), (0, 1, y1)):
        q = R.clip(q, a, b, c) if len(q) > 2 else q
    return q


# ---------------------------------------------------------------- 矮墙、洞口、小屋、标线
def walls(col):
    S, (x0, x1), t, p = Shape(), R.X, R.THICK, R.PROUD
    foot = lambda x, y: R.slope(x, y)-.12
    y1 = R.END-p+t
    for a, b in ((x0-t+p, x0+p), (x1-p, x1+t-p)):
        block(S, GREY, (a, b), (R.MOUTH, y1), (foot, R.TOP))
    block(S, GREY, (x0+p-.01, x1-p+.01), (R.END-p, y1-.001), (R.SOFFIT, R.TOP-.001))       # 北墙，下沿就是洞口顶
    at = (x0, R.MOUTH, 0.)
    put(col, PRE+'矮墙', S.mesh('ME_坡道_西地库_矮墙', at), at, f'{SAID}；{MORE}', '平面位置由照片反算，误差约 0.3 m；墙顶高出北头地面 1.4 m，照片推得 1.2 至 1.9 m 之间', '墙厚 0.4 和墙顶水平为推定；东墙和北墙上的红色牌子没有做')


def niche(col):
    S, (x0, x1), p, y0 = Shape(), R.X, R.PROUD, R.END-.05              # 地面搭在坡道下面 5 cm，低 3 mm
    y1 = R.END+R.NICHE
    z = lambda d: (lambda x, y: R.slope(x, y)+d)
    block(S, '场地_坡道', (x0-.15, x1+.15), (y0, y1), (z(-.15), z(-.003)))
    for a, b in ((x0-.15, x0+p), (x1-p, x1+.15)):
        block(S, GREY, (a, b), (R.END-p+R.THICK-.02, y1), (z(-.10), R.SOFFIT+.10))
    block(S, GREY, (x0-.15, x1+.15), (R.END-p+R.THICK-.02, y1), (R.SOFFIT+.005, R.SOFFIT+.16))
    block(S, DARK, (x0-.15, x1+.15), (y1-.02, y1+.10), (z(-.15), R.SOFFIT+.16))
    at = (x0, R.END, R.slope(0, R.END))
    put(col, PRE+'车库洞口', S.mesh('ME_坡道_西地库_车库洞口', at), at, PHOTO, '洞口上沿由照片反算，误差约 0.4 m', f'里面看不到，只做 {R.NICHE} m 深，尽头封黑，不做地库；净高由推定的坡度算出')


def house(col, z):
    S, H = Shape(), R.HOUSE
    (x0, x1), (y0, y1), w = H['x'], H['y'], H['wall']
    (hx0, hx1), (hz0, hz1) = H['hole']
    full, e = (-.35, H['top']), .004                          # 侧墙和北墙整块到顶，南面分块让出洞口
    for q in ((x0, x0+w), (x1-w, x1)):
        block(S, GREY, q, (y0, y1), full)
    block(S, GREY, (x0+w-e, x1-w+e), (y1-w, y1-.001), full)
    for q, h in (((x0+w-e, x1-w+e), (-.35, hz0)), ((x0+w-e, hx0), (hz0, hz1)), ((hx1, x1-w+e), (hz0, hz1)), ((x0+w-e, x1-w+e), (hz1, H['top']))):
        block(S, GREY, q, (y0+.001, y0+w), h)
    block(S, DARK, (x0+w-e, x1-w+e), (y0+w-.02, y1-w+e), (hz0-.02, hz0+.01))
    block(S, GREY, *H['roof'])
    at = (x0, y0, 0.)
    put(col, PRE+'小屋', S.mesh('ME_坡道_西地库_小屋', at), at, MORE, '平面和高度由照片反算，误差约 0.3 m', '用途没有核实，像地库的通风井；北面、东面没有拍到，按实墙做；洞口里没有做百叶')


def paint(log):
    o = bpy.data.objects[PAINT]
    old = o.data
    S, f = Shape(), lambda d: (lambda x, y: R.slope(x, y)+d)
    base = R.inside([(-200, -200), (200, -200), (200, 200), (-200, 200)], R.RING, R.EDGE)
    e = OLD.E
    S.slab(OLD.GREEN, base, f(.001), f(e.PAINT))
    todo = R.marks()
    for p, h in todo:
        S.slab(OLD.YELLOW, p, f(e.PAINT-.001), f(e.PAINT+e.LINE+h))
    at = tuple((I@o.matrix_world).translation)
    o.data = S.mesh(old.name+'_0_8_2', at)
    bpy.data.meshes.remove(old)
    note(o, MORE+'；用户 2026-12-27 说明是地面标线', '纹距、线位由按坡面拉正的照片量，误差约 0.1 m；y = -22 以南照片裁掉了，按同样间距排', '颜色按 2022 年照片，现在可能已经磨淡；0.8.1 的一道白线是地上的一根软管，看错了，已去掉',
         '斜纹改成横贯全宽的 W 形折线，随坡道往北延长')
    log['标线'] = dict(线条=len(todo))


# ---------------------------------------------------------------- 围墙
def fences(z, log):
    col = bpy.data.collections.new(FENCE.COL+'_西地库坡道')
    bpy.data.collections[FENCE.COL].children.link(col)
    kit = {k: next(o.data for o in bpy.data.objects if o.name.startswith(FENCE.PRE) and o.name.endswith('_'+k) and not o.data.name[-1].isdigit()) for k in ('标准柱', '普通跨')}
    step = FENCE.STEP
    done = []

    def add(name, me, x, y, zz, a, part, sure, todo):
        o = put(col, RING+name, me, (x, y, zz), f'{SAID}；{MORE}；零件见 Fence_Set', sure, todo, a)
        o['段'], o['墙底绝对标高'] = part, round(zz+25.6, 3)
    level = lambda a, b, n=5: round(sum(z(a[0]+(b[0]-a[0])*t/n, a[1]+(b[1]-a[1])*t/n) for t in range(n+1))/(n+1)/step)*step
    for part, tag, line, first in (('坡道东侧', '东', R.EAST, 1), ('坡道西侧', '西', R.WEST, 0)):
        cols = [(*p, F.S) for p in line]
        bays, ang = F.bays(cols)
        lev = [level(a, b) for a, b in zip(line, line[1:])]
        for i, (m, a, net, over) in enumerate(bays):
            me = kit['普通跨'] if net == F.BAY and not over else K.bay(False, net, over).mesh(f'ME_围墙_普通跨_西地库坡道_{tag}{i}_{round(net*100)}')
            add(f'{tag}_{i:02d}_普通跨', me, *m, lev[i], a, part, '照片看得到栏杆' if tag == '东' else '照片看得到基座，栏杆被树影挡住，为推定', '错台还是斜着走没有拍清，做成逐跨水平')
            done.append((tag, i, '跨', net, lev[i]))
        for i, c in enumerate(cols):
            if i >= first:
                add(f'{tag}_{i:02d}_标准柱', kit['标准柱'], c[0], c[1], max(lev[max(i-1, 0)], lev[min(i, len(lev)-1)]), ang[i], part, '柱位由照片反算，误差约 0.3 m',
                    '最北一根柱到小屋之间约 3.1 m，照片里没有栏杆，留空' if tag == '东' and i == len(cols)-1 else '柱身细部同校园围墙')
    x, y = R.GATE
    zz = round(z(x, y)/step)*step
    add('路口_00_标准柱', kit['标准柱'], x, y, zz, 0., '内部环路口', '柱位由照片反算，误差约 0.4 m', '和路东的柱之间有没有门看不清，留空（用户 2026-12-27 同意）')
    S = Shape()
    block(S, K.STONE, R.STUB, (-K.WALL[0]+.01, K.WALL[0]-.01), (K.DEEP+.02, K.WALL[1]))
    block(S, K.CAP, R.STUB, (-K.COPING[0]+.01, K.COPING[0]-.01), (K.COPING[1], K.COPING[2]-.01))
    c = sum(R.STUB)/2
    add('路口_01_矮基座', S.mesh('ME_围墙_西地库坡道_矮基座', (c, 0, 0)), c, y, zz, 0., '内部环路口', '照片看得到一小段矮墙', '上面有没有栏杆看不清')
    log['围墙'] = done


def pending():
    with (ROOT/'previews/Campus_0_8_1/pending.csv').open(encoding='utf-8-sig', newline='') as f:
        rows = list(csv.reader(f))
    by = {r[0]: r for r in rows}
    n = max(int(r[0][1:]) for r in rows[1:])
    assert by['G87'][1] == '西地库坡道的宽度'
    rows.remove(by['G87'])                                    # 已解决：高清航拍量得净宽 6.9 m，与总平面一致
    by['G04'][5] += '；西边这条 0.8.2 按照片往北延长到 y = -8.1，坡度仍按 15%'
    add = [['西地库坡道矮墙的高度', '-89', '-8', '南面航拍按东墙接到小屋的位置推得约 1.2 m，与北面航拍交会得约 1.9 m，两者不一致', '取 1.4 m，墙顶水平做到坡口', '站在坡道边拍一张，带人或带门作比例'],
           ['西地库坡道洞口和红牌子', '-89', '-8.1', '洞口上沿由照片反算；北墙右上角和东墙上各有一块红色牌子，字看不清', f'洞口净高约 {R.SOFFIT-R.slope(0, R.END):.2f} m，里面封黑；牌子没有做', '站在坡口正对洞口拍一张'],
           ['西地库坡道北头的小屋', '-85', '-6.4', '照片只有南面、西面和屋顶', '按平顶小屋做，南面高处留洞口；像通风井，没有核实', '小屋近照'],
           ['围墙北头到小屋之间', '-85', '-9.3', '照片里最北一根柱到小屋约 3.1 m，没有看到栏杆', '留空；坡道边有矮墙挡着', '从行政楼西边的路往坡道拍'],
           ['内部环路口有没有门', '-101.3', '-11', '路两边各有一根柱，北面照片里柱边有一片深色的东西，像打开的门扇', '只立柱，中间约 4 m 留空（用户同意）', '站在环路上正对这两根柱拍一张'],
           ['坡道西侧围墙的栏杆', '-96.2', '-11', '看得到矮基座和两头的柱，栏杆被树影挡住', '按校园围墙同款做', '同上']]
    rows += [[f'G{n+1+i}', *r] for i, r in enumerate(add)]
    PREV.mkdir(parents=True, exist_ok=True)
    with (PREV/'pending.csv').open('w', encoding='utf-8-sig', newline='') as f:
        csv.writer(f).writerows(rows)
    return len(rows)-1


def main():
    args = sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
    out = Path(args[0]).resolve() if args else OUT
    bpy.ops.wm.open_mainfile(filepath=str(BASE))
    log, t0 = {}, time.time()
    materials()
    dig(log)
    z = ground_tree()
    parent = next(q for q in bpy.data.collections if FENCE.COL in q.children)
    col = bpy.data.collections.new(COL)
    parent.children.link(col)
    walls(col)
    niche(col)
    house(col, z)
    paint(log)
    fences(z, log)
    dup = [m.name for m in bpy.data.materials if m.name[-4:-3] == '.' and m.name[-3:].isdigit()]
    assert not dup, dup
    s = bpy.context.scene
    s.name = f'南京市中华中学 · 雨花校区 {VERSION}'
    s['全校版本'] = VERSION
    log['待核'], log['秒'] = pending(), round(time.time()-t0, 1)
    print('LOG', json.dumps(log, ensure_ascii=False), flush=True)
    bpy.data.orphans_purge(do_local_ids=True, do_linked_ids=True, do_recursive=True)
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(out), compress=not args)
    print('SAVED', out, flush=True)


if __name__ == '__main__':
    main()
