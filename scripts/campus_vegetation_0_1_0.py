"""植被 0.1.0：把资产包里的植物摆进教学楼两个院子和劳劳亭花园。只写新文件，不改全校模型和资产。

    blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P scripts/campus_vegetation_0_1_0.py [-- 输出.blend]

点位和分区在 vegetation_layout_0_1_0.json / .npz（由仓库外 references/植被/反算脚本 导出）。坐标是全校局部坐标，米。
全校 0.8.4 和植物都是相对路径链接。单株是集合实例；地被和草叶是撒点（几何节点，点上带转角和缩放）；草坪地面从全校土面的三角面裁出来，边线和路缘一致。
"""
import json
import math
from pathlib import Path
import random
import sys

import bpy
from mathutils import Euler, Matrix, Vector
from mathutils.bvhtree import BVHTree
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
CAMPUS = ROOT/'models/blender/Zhonghua_Yuhua_0_8_4.blend'
PLANTS = ROOT/'models/vegetation/plants'
ARGS = sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
OUT = Path(ARGS[0]).resolve() if ARGS else ROOT/'models/vegetation/Campus_Vegetation_0_1_0.blend'
DATA = json.loads((ROOT/'scripts/vegetation_layout_0_1_0.json').read_text(encoding='utf-8'))
GRID = np.load(ROOT/'scripts/vegetation_layout_0_1_0.npz')
INDEX = {r['name']: r for r in json.loads((ROOT/'models/vegetation/index.json').read_text(encoding='utf-8'))}
SHORT = {n.split('_', 1)[1]: n for n in INDEX}
YARD = {'A': '南院', 'B': '北院', 'C': '花园'}
OWN = {'A': 'JX_南院_地面与水池', 'B': 'JX_北院_地面与水池', 'C': '场地_西区_劳劳亭花园'}
SOIL = ('种植土', '草坪', '坡地')
# 11 月下旬：藏掉的花和叶。低分枝树在 2024-12、2026-12 的照片里都已落光叶
HIDE = {'粉花树': '叶', '紫薇': '叶', '低分枝树': '叶', '桃': '叶花', '紫荆': '叶花', '白花拱枝': '叶花', '连翘': '叶花', '紫花丛': '花'}
LEAF = {'操场绿荫树': 3.5, '操场绿荫树秋色': 3.5, '低分枝树': 2.7, '羽叶树': 3.0, '粉花树': 2.1, '红枫': 1.9, '紫薇': 1.1, '桃': 1.5, '紫荆': 2.0, '水杉': 2.5}
CLEAR = {'圆球绿': .5, '圆球金边': .45, '圆冠多干': .5, '造型松': .5, '蒲苇': .6, '紫花丛': .45, '棕榈丛': .5, '八角金盘': .5, '白花拱枝': .6, '连翘': .4, '一叶兰': .35, '风车草': .5, '芦竹': .5, '芭蕉': .4}
COVER = {'绿地被': '地被_绿1m', '黄绿地被': '地被_黄绿1m', '金叶地被': '地被_金叶1m', '红叶地被': '地被_红叶1m', '窄叶地被': '地被_窄叶常绿1m', '大吴风草': '地被_大吴风草1m'}
TUFT = {'条叶草': ('地被_条叶草', 11, .2), '芒草': ('观赏草_芒草', 2.6, .5), '狼尾草': ('观赏草_狼尾草', 4, .4), '粉黛': ('观赏草_粉黛乱子草', 8, .25)}      # 资产、每平方米几丛、离硬质边多远
LAWN = {'草坪': '草坪_1m', '落叶': '草坪_落叶1m', '长草': '草坪_长草1m', '稀疏': '草坪_稀疏1m', '厚落叶': '草坪_厚落叶1m'}
HEDGE = {('A', 14): [(-62.15, 39.55), (-61.75, 38.65), (-60.9, 38.2), (-59.75, 37.98)], ('A', 26): [(-65.9, 29.1), (-62.9, 29.08), (-60.9, 28.2), (-59.2, 27.6)]}
RNG = np.random.default_rng(20261228)
random.seed(20261228)
rot2 = lambda a: np.array(((math.cos(a), -math.sin(a)), (math.sin(a), math.cos(a))))


# ---------------------------------------------------------------- 文件和链接
def child(name, parent):
    c = bpy.data.collections.new(name)
    parent.children.link(c)
    return c


def link(path, pick):
    with bpy.data.libraries.load(str(path), link=True, relative=True) as (src, dst):
        dst.collections = [c for c in src.collections if pick(c)]
    return list(dst.collections)


bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.context.preferences.filepaths.save_version = 0
SC = bpy.context.scene
SC.name, SC.unit_settings.system = '植被 0.1.0', 'METRIC'
OUT.parent.mkdir(parents=True, exist_ok=True)
bpy.ops.wm.save_as_mainfile(filepath=str(OUT))      # 先存一次，链接才能写成相对路径
base = child('底图_全校_0_8_4（链接）', SC.collection)
TOP = ('ST_学习中心', '场地', '行政楼', '教学楼', '操场', '食堂体育馆')
for c in link(CAMPUS, lambda c: c in TOP):
    base.children.link(c)
assert len(base.children) == len(TOP)
bpy.context.view_layer.update()
SITE = {o.name: o for o in base.all_objects}
M = SITE[OWN['C']].matrix_world.copy()
INV = M.inverted()
SETS = {z: {k: child(f'植被_{n}_{k}', p) for k in ('单株', '地被', '草坪', '推定')} for z, n in YARD.items() for p in [child(f'植被_{n}', SC.collection)]}
_lib = {}


def plant(name):
    """LOD0 集合。深秋要藏花藏叶的，在本文件里另建集合，只收要用的那几个链接对象。"""
    if name not in _lib:
        c, = link(PLANTS/f"{INDEX[name]['file']}.blend", lambda c: c == f'ZB_{name}_LOD0')
        off = HIDE.get(name.split('_', 1)[1])
        if off:
            d = bpy.data.collections.new(f'ZB_{name}_LOD0_深秋')
            for o in c.objects:
                if o.name.rsplit('_', 1)[1] not in off:
                    d.objects.link(o)
            assert 0 < len(d.objects) < len(c.objects), name
            c = d
        if name == '水生_睡莲':
            c = no_flower(c)
        _lib[name] = c
    return _lib[name]


def no_flower(c):
    """睡莲的花和叶在一个对象里。11 月下旬不开花：复制网格，去掉高出水面的花，材质仍链接。"""
    src, = c.objects
    import bmesh
    me = src.data.copy()
    bm = bmesh.new()
    bm.from_mesh(me)
    todo, gone = set(bm.verts), []
    while todo:
        q = [todo.pop()]
        for v in q:
            for e in v.link_edges:
                w = e.other_vert(v)
                if w in todo:
                    todo.remove(w)
                    q.append(w)
        if max(v.co.z for v in q) > .05:
            gone += q
    assert 0 < len(gone) < len(bm.verts)
    bmesh.ops.delete(bm, geom=gone, context='VERTS')
    bm.to_mesh(me)
    bm.free()
    d = bpy.data.collections.new(c.name+'_深秋')
    o = bpy.data.objects.new(d.name, me)
    o['说明'] = '睡莲资产去掉花，叶子原样'
    d.objects.link(o)
    return d


def note(o, name, grade, basis, **more):
    r = INDEX[name]
    o['资产'], o['依据'], o['等级'] = name, basis, {'照': '照片看得到', '影': '卫星影像只见树冠，植物种类推定', '推': '推定'}[grade]
    o['可信度'], o['未核实'] = r['confidence'], r['unverified']
    for k, v in more.items():
        o[k] = v


# ---------------------------------------------------------------- 土面
class Yard:
    def __init__(s, z):
        s.z = z
        s.lab, s.h, s.soil, s.own = (GRID[f'{z}_{k}'] for k in ('lab', 'z', 'soil', 'own'))
        s.x0, s.y0, s.s = GRID[z+'_box']
        s.ny, s.nx = s.lab.shape
        o = SITE[OWN[z]]
        T = INV@o.matrix_world
        me = o.data
        V = [T@v.co for v in me.vertices]
        me.calc_loop_triangles()
        mat = [any(k in (m.name if m else '') for k in SOIL) for m in me.materials]
        s.tris = [tuple(V[i] for i in t.vertices) for t in me.loop_triangles if mat[t.material_index] and (V[t.vertices[1]]-V[t.vertices[0]]).cross(V[t.vertices[2]]-V[t.vertices[0]]).z > 1e-7]
        s.bvh = BVHTree.FromPolygons([v for t in s.tris for v in t], [(3*i, 3*i+1, 3*i+2) for i in range(len(s.tris))])
        s.X, s.Y = np.meshgrid(s.x0+(np.arange(s.nx)+.5)*s.s, s.y0+(np.arange(s.ny)+.5)*s.s)

    def ground(s, x, y):
        p, n, _, _ = s.bvh.ray_cast(Vector((x, y, 30)), Vector((0, 0, -1)))
        return p and p.z, n

    def cell(s, x, y):
        return int((y-s.y0)//s.s), int((x-s.x0)//s.s)


def grow(m, n=1):
    for _ in range(n):
        p = np.pad(m, 1)
        m = p[1:-1, 1:-1] | p[:-2, 1:-1] | p[2:, 1:-1] | p[1:-1, :-2] | p[1:-1, 2:]
    return m


def shrink(m, n):
    return ~grow(~m, n) if n else m


# ---------------------------------------------------------------- 撒点节点
def scatter_tree():
    t = bpy.data.node_groups.new('ZB_撒点', 'GeometryNodeTree')
    t.is_modifier = True
    t.interface.new_socket('几何', in_out='INPUT', socket_type='NodeSocketGeometry')
    t.interface.new_socket('植物', in_out='INPUT', socket_type='NodeSocketCollection')
    t.interface.new_socket('几何', in_out='OUTPUT', socket_type='NodeSocketGeometry')
    n = t.nodes
    a, b, inst, info = n.new('NodeGroupInput'), n.new('NodeGroupOutput'), n.new('GeometryNodeInstanceOnPoints'), n.new('GeometryNodeCollectionInfo')
    t.links.new(a.outputs[0], inst.inputs['Points'])
    t.links.new(a.outputs[1], info.inputs['Collection'])
    t.links.new(info.outputs[0], inst.inputs['Instance'])
    for key, sock in (('rot', 'Rotation'), ('scl', 'Scale')):
        q = n.new('GeometryNodeInputNamedAttribute')
        q.data_type = 'FLOAT_VECTOR'
        q.inputs['Name'].default_value = key
        t.links.new(next(o for o in q.outputs if o.enabled and o.type == 'VECTOR'), inst.inputs[sock])
    t.links.new(inst.outputs[0], b.inputs[0])
    for i, k in enumerate((a, info, inst, b)):
        k.location = (i*220, 0)
    return t


TREE = scatter_tree()


def scatter(name, col, items, source, info):
    """items：[(x, y, z, 欧拉角, 缩放)]，局部坐标。"""
    if not items:
        return None
    me = bpy.data.meshes.new('ME_'+name)
    me.from_pydata([i[:3] for i in items], [], [])
    for key, k in (('rot', 3), ('scl', 4)):
        me.attributes.new(key, 'FLOAT_VECTOR', 'POINT').data.foreach_set('vector', np.array([i[k] for i in items], np.float32).ravel())
    o = bpy.data.objects.new(name, me)
    o.matrix_world = M
    col.objects.link(o)
    md = o.modifiers.new('撒点', 'NODES')
    md.node_group = TREE
    getattr(md.properties.inputs, next(i.identifier for i in TREE.interface.items_tree if i.name == '植物')).value = source
    o['株数'] = len(items)
    note(o, **info)
    return o


def lean(n, yaw):
    """贴着坡面，绕法线转 yaw。"""
    return tuple((Vector((0, 0, 1)).rotation_difference(n).to_matrix()@Matrix.Rotation(yaw, 3, 'Z')).to_euler())


# ---------------------------------------------------------------- 单株
NEAR = {}


def obstacles(x, y, r, skip):
    """x、y 周围 r 米内的全校构件，局部坐标的 BVH。"""
    if not NEAR:
        for o in SITE.values():
            if o.type == 'MESH' and o.data.polygons and not o.hide_render:
                q = [INV@o.matrix_world@Vector(c) for c in o.bound_box]
                NEAR[o.name] = (min(v.x for v in q), max(v.x for v in q), min(v.y for v in q), max(v.y for v in q))
    out = []
    for n, (a, b, c, d) in NEAR.items():
        if a < x+r and b > x-r and c < y+r and d > y-r and not skip(n):
            o = SITE[n]
            T = np.array(INV@o.matrix_world)
            v = np.empty(3*len(o.data.vertices), np.float32)
            o.data.vertices.foreach_get('co', v)
            v = v.reshape(-1, 3)@T[:3, :3].T+T[:3, 3]
            keep = []
            for p in o.data.polygons:                          # 按整个面的外框筛，大面的角点可能很远
                q = v[list(p.vertices)][:, :2]
                if (q.min(0) < (x+r, y+r)).all() and (q.max(0) > (x-r, y-r)).all():
                    keep.append(tuple(p.vertices))
            if keep:
                out.append((n, BVHTree.FromPolygons(v.tolist(), keep)))
    return out


def shape(col):
    vs, fs, n = [], [], 0
    for o in col.objects:
        v = np.empty(3*len(o.data.vertices), np.float32)
        o.data.vertices.foreach_get('co', v)
        vs.append(v.reshape(-1, 3))
        fs += [tuple(i+n for i in p.vertices) for p in o.data.polygons]
        n += len(vs[-1])
    return np.vstack(vs), fs


def touching(col, at, yaw, scale, obs, low):
    v, f = shape(col)
    w = (v*scale)@np.array(Matrix.Rotation(yaw, 3, 'Z')).T+np.array(at)
    f = [p for p in f if w[p[0]][2] > at[2]+low]
    t = BVHTree.FromPolygons(w.tolist(), f)
    return {n: k for n, b in obs if (k := len(t.overlap(b)))}


def empty(name, col, source, at, yaw, scale):
    o = bpy.data.objects.new(name, None)
    o.instance_type, o.instance_collection, o.empty_display_size = 'COLLECTION', source, .3
    o.matrix_world = M@Matrix.Translation(at)@Matrix.Rotation(yaw, 4, 'Z')@Matrix.Diagonal((scale, scale, scale, 1))
    col.objects.link(o)
    return o


WET = SITE['CC_劳劳亭_跌水池水面']
LOG = []


def singles(yards):
    for p in DATA['points']:
        z, y = p['zone'][0], yards[p['zone'][0]]
        name = SHORT[p['plant']]
        src = plant(name)
        x, yy = p['x'], p['y']
        if p['plant'] == '睡莲':
            T = INV@WET.matrix_world
            at = (x, yy, max((T@Vector(c)).z for c in WET.bound_box))
        else:
            h, _ = y.ground(x, yy)
            assert h is not None, p
            at = (x, yy, h-.02)
        yaw, scale = random.uniform(0, 2*math.pi), random.uniform(.92, 1.08)
        if p['plant'] in ('桃', '白花拱枝', '紫荆'):
            scale = random.uniform(.95, 1.05)
        hit = {}
        if p['plant'] != '睡莲':
            rocky = lambda n: n == OWN[z] or '石_' in n or '卵石' in n or '景石' in n or '踏步石' in n or '水面' in n or n.startswith('场地_西区_坡地')
            obs = obstacles(x, yy, 5.5 if name.startswith('乔木') else 2., rocky)
            low = .25 if name.startswith('乔木') else .12
            hit = touching(src, at, yaw, scale, obs, low)
            if hit:                                            # 先转向，再缩小，找碰得最少的
                best = (sum(hit.values()), scale, yaw, hit)
                for s in (scale, .9, .82, .75, .68):
                    for k in range(12):
                        h2 = touching(src, at, yaw+k*math.pi/6, s, obs, low)
                        if sum(h2.values()) < best[0]:
                            best = (sum(h2.values()), s, yaw+k*math.pi/6, h2)
                        if not best[0]:
                            break
                    if not best[0]:
                        break
                n0, scale, yaw, h2 = best
                LOG.append(f"{p['id']} {p['plant']}：原来碰到 {sorted(hit)[:3]}，改为缩放 {scale:.2f}，剩 {n0} 处 {h2 or ''}")
                hit = h2
        col = SETS[z]['推定' if p['grade'] == '推' else '单株']
        o = empty(f"ZB_{p['id']}_{p['plant']}", col, src, at, yaw, scale)
        note(o, name, p['grade'], p['basis'], 编号=p['id'], 区=YARD[z])
        if p['plant'] == '羽叶树' or p['id'] == 'V018':
            e = empty(f"ZB_{p['id']}_树撑", col, plant('配件_树撑三脚'), at, random.uniform(0, 6.28), 1.)
            note(e, '配件_树撑三脚', p['grade'], 'jx02、jx20；雪景视频', 编号=p['id'])
        if p['plant'] == '香樟':
            for k in ('配件_树撑四脚', '配件_树干绑带'):
                e = empty(f"ZB_{p['id']}_{k.split('_')[1]}", col, plant(k), at, yaw, scale)
                note(e, k, '推', '照路边香樟（560B）的样子', 编号=p['id'])


# ---------------------------------------------------------------- 地被
def tiles(y, m, hard, big=8):
    """用 1 m、0.75 m、0.5 m、0.375 m 的方块铺满 m（格子图），不压 hard。返回 [(行, 列, 边长)]，行列是中心的格点坐标。"""
    left, out = m.copy(), []
    jj, ii = np.nonzero(m)
    if not len(jj):
        return out
    j0, j1, i0, i1 = jj.min(), jj.max()+1, ii.min(), ii.max()+1
    left, sub, bad = left[j0:j1, i0:i1], m[j0:j1, i0:i1], hard[j0:j1, i0:i1]
    I = lambda a: np.pad(a.astype(np.int32), ((1, 0), (1, 0))).cumsum(0).cumsum(1)
    B, G = I(bad), I(sub)
    win = lambda S, k: S[k:, k:]-S[:-k, k:]-S[k:, :-k]+S[:-k, :-k]
    for k, need, fill in (q for q in ((8, .92, .88), (6, .72, .82), (4, .55, .75), (3, .5, .6)) if q[0] <= big):
        if min(sub.shape) < k:
            continue
        ok = (win(B, k) == 0) & (win(G, k) >= fill*k*k)
        while True:
            new = np.where(ok, win(I(left), k), 0)
            a = int(new.argmax())
            j, i = divmod(a, new.shape[1])
            if new[j, i] < need*k*k:
                break
            # 一次收一批互不重叠的满分位置，省得逐个找
            good = np.argwhere(new >= max(new[j, i]-.02*k*k, need*k*k))
            for j, i in good:
                if left[j:j+k, i:i+k].sum() >= need*k*k:
                    left[j:j+k, i:i+k] = False
                    out.append((j0+j+k/2, i0+i+k/2, k*y.s))
    return out


def lay(y, m, hard, squash=.8, loose=False):
    items = []
    for j, i, w in tiles(y, m, hard, 6 if loose else 8):
        x, yy = y.x0+i*y.s, y.y0+j*y.s
        h, n = y.ground(x, yy)
        if h is None:
            continue
        yaw = random.uniform(0, 2*math.pi) if loose else random.choice((0, 1, 2, 3))*math.pi/2+random.uniform(-.09, .09)
        k = w*(random.uniform(.92, 1.) if loose else random.uniform(1.07, 1.13))      # 放大一点，让相邻两块咬住，看不出缝
        items.append((x, yy, h-.02, lean(n, yaw), (k, k, max(w, squash)*random.uniform(.9, 1.08))))
    return items


def noise(y, size, seed):
    r = np.random.default_rng(seed)
    a = r.random((int(y.ny*y.s/size)+3, int(y.nx*y.s/size)+3))
    u, v = (y.X-y.x0)/size, (y.Y-y.y0)/size
    i, j = u.astype(int), v.astype(int)
    f, g = u-i, v-j
    f, g = f*f*(3-2*f), g*g*(3-2*g)
    return (a[j, i]*(1-f)+a[j, i+1]*f)*(1-g)+(a[j+1, i]*(1-f)+a[j+1, i+1]*f)*g


def covers(y):
    z, hard = y.z, ~y.soil
    free = y.soil.copy()
    for p in DATA['points']:
        if p['zone'][0] == z:
            free &= np.hypot(y.X-p['x'], y.Y-p['y']) > CLEAR.get(p['plant'], .16)
    litter = np.zeros_like(free)
    for r in (r for r in DATA['regions'] if r['zone'] == z):
        m = (y.lab == r['label']) & free
        col = SETS[z]['推定' if r['grade'] == '推' else '地被']
        tag = f"ZB_{YARD[z]}_{r['no']:02d}_{r['kind']}"
        more = dict(区=YARD[z], 分区编号=r['no'], 面积=r['area'])
        info = lambda a: dict(name=a, grade=r['grade'], basis=r['basis'], **more)
        if r['kind'] in COVER:
            a = COVER[r['kind']]
            scatter(tag, col, lay(y, m, hard), plant(a), info(a))
        elif r['kind'] == '混合灌木':
            a, b = noise(y, 1.7, 5)+.35*noise(y, .6, 6), noise(y, 2.6, 7)
            cut = np.quantile(a[m], .60)
            lo, hi = np.quantile(b[m], (1/3, 2/3))
            full = m & (a <= cut)
            for k, q in (('绿', b < lo), ('黄绿', (b >= lo) & (b < hi)), ('窄叶常绿', b >= hi)):
                n = f'地被_{k}1m'
                scatter(f'{tag}_{k}', col, lay(y, full & q, hard, .75, True), plant(n), info(n))
            litter |= m & ~full
        elif r['kind'] in TUFT:
            a, per, off = TUFT[r['kind']]
            c = m & shrink(y.soil, round(off/y.s))
            jj, ii = np.nonzero(c if c.sum()*y.s**2 > 1 else m)
            want, gap, got = round(m.sum()*y.s**2*per), .72/math.sqrt(per), []
            for q in RNG.permutation(len(jj)):
                x, yy = (float(v) for v in (y.x0+(ii[q]+RNG.random())*y.s, y.y0+(jj[q]+RNG.random())*y.s))
                if len(got) < want and all(math.hypot(x-g[0], yy-g[1]) > gap for g in got):
                    h, n = y.ground(x, yy)
                    if h is not None:
                        k = random.uniform(.82, 1.08)
                        got.append((x, yy, h-.02, (0, 0, random.uniform(0, 6.28)), (k, k, k*random.uniform(.92, 1.08))))
            scatter(tag, col, got, plant(a), info(a))
        elif r['kind'] == '绿篱':
            hedge(y, tag, col, HEDGE[z, r['no']], info)
    return litter


def hedge(y, tag, col, path, info):
    P = [Vector(p) for p in path]
    pts = []
    for i in range(len(P)-1):                                  # Catmull-Rom
        a, b, c, d = P[max(i-1, 0)], P[i], P[i+1], P[min(i+2, len(P)-1)]
        pts += [.5*(2*b+(c-a)*t+(2*a-5*b+4*c-d)*t*t+(3*b-a-3*c+d)*t**3) for t in (k/20 for k in range(20))]
    pts.append(P[-1])
    L = [0.]
    for a, b in zip(pts, pts[1:]):
        L.append(L[-1]+(b-a).length)
    n = round(L[-1]/.5)
    at = lambda s: next((pts[i]+(pts[i+1]-pts[i])*((s-L[i])/(L[i+1]-L[i])) for i in range(len(pts)-1) if s <= L[i+1]), pts[-1])
    step, body = L[-1]/n, []
    for k in range(n):
        a, b = at(k*step), at((k+1)*step)
        c, d = (a+b)/2, b-a
        body.append((c.x, c.y, y.ground(c.x, c.y)[0]-.02, (0, 0, math.atan2(d.y, d.x)+(math.pi if k % 2 else 0)), (d.length*1.45, .92, random.uniform(.96, 1.03))))
    scatter(tag, col, body, plant('绿篱_直段1m'), info('绿篱_直段1m'))
    ends = []
    for a, b in ((at(step), at(0)), (at(L[-1]-step), at(L[-1]))):
        d = b-a
        ends.append((b.x, b.y, y.ground(b.x, b.y)[0]-.02, (0, 0, math.atan2(d.y, d.x)), (.9, .92, 1.)))
    scatter(tag+'_端头', col, ends, plant('绿篱_圆头'), info('绿篱_圆头'))


# ---------------------------------------------------------------- 草坪
def lawn_parts(kind):
    """草坪资产拆成地面材质和草叶（每根草叶、每片落叶是一个连通块）。草叶网格在本文件里存一份去掉地面的，材质仍是链接的。"""
    o, = plant(LAWN[kind]).objects
    me = o.data
    n, lp = len(me.vertices), len(me.loops)
    get = lambda s, a, k, t=np.float32: (lambda v: (s.foreach_get(a, v), v.reshape(-1, k) if k > 1 else v)[1])(np.empty(len(s)*k, t))
    co, uv = get(me.vertices, 'co', 3), get(me.uv_layers.active.data, 'uv', 2)
    colr = get(me.color_attributes['Color'].data, 'color', 4)
    nor = get(me.corner_normals, 'vector', 3)
    lv = get(me.loops, 'vertex_index', 1, np.int32)
    polys = [(tuple(p.loop_indices), p.material_index) for p in me.polygons]
    flat = {i for i, p in enumerate(me.polygons) if '_地面' in me.materials[p.material_index].name}
    assert len(flat) == 2, kind
    root = np.arange(n)
    e = np.empty(2*len(me.edges), np.int32)
    me.edges.foreach_get('vertices', e)
    e = e.reshape(-1, 2)
    while True:
        new = root.copy()
        np.minimum.at(new, e[:, 0], root[e[:, 1]])
        np.minimum.at(new, e[:, 1], root[e[:, 0]])
        new = new[new]
        if (new == root).all():
            break
        root = new
    blades = {}
    for i, (ls, mi) in enumerate(polys):
        if i not in flat:
            blades.setdefault(int(root[lv[ls[0]]]), []).append((ls, mi))
    pack = []
    for fs in blades.values():
        vs = sorted({int(lv[l]) for ls, _ in fs for l in ls})
        k = {v: a for a, v in enumerate(vs)}
        low = co[vs][:, 2].argmin()
        pack.append(dict(co=co[vs], foot=co[vs][low][:2], col=colr[vs], f=[([k[int(lv[l])] for l in ls], [uv[l] for l in ls], [nor[l] for l in ls], mi) for ls, mi in fs]))
    ground = next(m for m in me.materials if '_地面' in m.name)
    return dict(mats=list(me.materials), ground=ground, blades=pack)


class Bag:
    """攒网格。"""
    def __init__(s):
        s.v, s.c, s.f, s.uv, s.n, s.m = [], [], [], [], [], []

    def blade(s, b, R, at, dz):
        k = len(s.v)
        w = b['co'][:, :2]@R.T
        s.v += [(float(p[0]+at[0]), float(p[1]+at[1]), float(q+dz)) for p, q in zip(w, b['co'][:, 2])]
        s.c.append(b['col'])
        for vs, uv, nn, mi in b['f']:
            s.f.append([k+i for i in vs])
            s.uv += uv
            s.n += [(*(R@a[:2]), a[2]) for a in nn]
            s.m.append(mi)

    def mesh(s, name, mats):
        me = bpy.data.meshes.new(name)
        me.from_pydata(s.v, [], s.f)
        for m in mats:
            me.materials.append(m)
        me.polygons.foreach_set('material_index', s.m)
        me.uv_layers.new(name='UVMap').data.foreach_set('uv', np.array(s.uv, np.float32).ravel())
        me.color_attributes.new('Color', 'FLOAT_COLOR', 'POINT').data.foreach_set('color', np.vstack(s.c).astype(np.float32).ravel())
        me.polygons.foreach_set('use_smooth', [True]*len(s.f))
        me.normals_split_custom_set([tuple(map(float, a)) for a in s.n])
        return me


def clip(poly, axis, value, side):
    out = []
    for a, b in zip(poly, poly[1:]+poly[:1]):
        da, db = (a[axis]-value)*side, (b[axis]-value)*side
        if da >= 0:
            out.append(a)
        if da*db < 0:
            t = da/(da-db)
            out.append(tuple(p+(q-p)*t for p, q in zip(a, b)))
    return out


PARTS = {}


def lawns(y, litter):
    z = y.z
    KIND = list(LAWN)
    ref = {r['label']: r for r in DATA['regions'] if r['zone'] == z}
    d = np.full(y.X.shape, 9.)                                 # 离最近的落叶树多远，按树冠半径算
    for p in DATA['points']:
        if p['zone'][0] == z and p['plant'] in LEAF:
            d = np.minimum(d, np.hypot(y.X-p['x'], y.Y-p['y'])/LEAF[p['plant']])
    chance = np.clip((1.3-d)/.45, 0, 1)
    n = round(1/y.s)
    TJ, TI = np.ogrid[:y.ny, :y.nx]
    r1 = RNG.random((y.ny//n+1, y.nx//n+1))[TJ//n, TI//n]
    kind = np.full(y.lab.shape, -1)
    fall = np.zeros(y.lab.shape, bool)                         # 长草上面另撒落叶
    for l, r in ref.items():
        m = y.lab == l
        if r['kind'] in ('草坪', '落叶草坪'):
            kind[m] = np.where(r1[m] < .72*chance[m], KIND.index('落叶'), KIND.index('草坪'))
        elif r['kind'] in ('长草', '长草落叶'):
            kind[m] = KIND.index('长草')
            fall |= m & (d < 1.3)
        elif r['kind'] == '稀疏':
            kind[m] = KIND.index('稀疏')
    kind[litter & (d < 1.25)] = KIND.index('厚落叶')
    # 图上每格取中心，边上会差半格：往外扩一格，但只扩到自己这块地面上，不扩进石头和灯柱；真正的边界由土面三角面决定
    wide = kind.copy()
    for _ in range(1):
        for ax, st in ((0, 1), (0, -1), (1, 1), (1, -1)):
            sh = np.roll(wide, st, ax)
            q = (wide < 0) & (sh >= 0) & y.own
            wide[q & ((y.lab < 0) | (kind < 0))] = sh[q & ((y.lab < 0) | (kind < 0))]
    turn = RNG.integers(0, 4, (y.ny//n+1, y.nx//n+1))
    grade = {}                                                 # 每一大块按多数定等级
    inst, edge = {}, {}
    for tj in range(y.ny//n):
        for ti in range(y.nx//n):
            cell = wide[tj*n:tj*n+n, ti*n:ti*n+n]
            if (cell < 0).all():
                continue
            lab = y.lab[tj*n:tj*n+n, ti*n:ti*n+n]
            l = lab[lab >= 0]
            g = '推' if len(l) and np.mean([ref[int(v)]['grade'] == '推' for v in l]) > .5 else '照'
            grade[tj, ti] = g
            cx, cy = y.x0+(ti+.5), y.y0+(tj+.5)
            R = rot2(turn[tj, ti]*math.pi/2)
            for k in set(cell[cell >= 0].tolist()):
                K = KIND[k]
                PARTS.setdefault(K, None)
                PARTS[K] = PARTS[K] or lawn_parts(K)
                if (kind[tj*n:tj*n+n, ti*n:ti*n+n] == k).all():      # 整块：看平不平
                    s = [(u, v, y.ground(cx+u, cy+v)[0]) for u in (-.48, 0, .48) for v in (-.48, 0, .48)]
                    if all(q[2] is not None for q in s):
                        A = np.array([(u, v, 1) for u, v, _ in s])
                        q, *_ = np.linalg.lstsq(A, np.array([v[2] for v in s]), rcond=None)
                        if np.abs(A@q-[v[2] for v in s]).max() < (.004 if K in ('草坪', '稀疏') else .02):
                            nn = Vector((-q[0], -q[1], 1)).normalized()
                            inst.setdefault((K, g), []).append((cx, cy, float(q[2])-(0 if abs(nn.z) > .99999 else .008), lean(nn, float(turn[tj, ti])*math.pi/2), (1, 1, 1)))
                            continue
                bag = edge.setdefault((K, g), Bag())
                for b in PARTS[K]['blades']:
                    fx, fy = R@b['foot']+(cx, cy)
                    j, i = y.cell(fx, fy)
                    if 0 <= j < y.ny and 0 <= i < y.nx and wide[j, i] == k:
                        h, _ = y.ground(float(fx), float(fy))
                        if h is not None:
                            bag.blade(b, R, (cx, cy), h-.002)
    if fall.any():
        sc = []
        for j, i in zip(*np.nonzero(fall[1::4, 1::4])):
            j, i = j*4+1, i*4+1
            if RNG.random() < .9*chance[j, i]:
                x, yy = float(y.X[j, i]+RNG.uniform(-.2, .2)), float(y.Y[j, i]+RNG.uniform(-.2, .2))
                a, b = y.cell(x, yy)
                if 0 <= a < y.ny and 0 <= b < y.nx and fall[a, b]:
                    h, nn = y.ground(x, yy)
                    if h is not None:
                        k = float(RNG.uniform(.42, .55))
                        sc.append((x, yy, h+.035, lean(nn, float(RNG.uniform(0, 6.28))), (k*1.0, k*1.0, 1.)))
        scatter(f'ZB_{YARD[z]}_草坪_长草上的落叶_推定', SETS[z]['推定'], sc, blades_only('落叶', True), dict(name=LAWN['落叶'], grade='推', basis='落叶树冠底下，疏密推定', 区=YARD[z]))
    # 地面：全校土面的三角面按 0.25 m 方格裁开，抬高 6 毫米
    q = n//4
    want = {}
    for j in range(y.ny//q):
        for i in range(y.nx//q):
            c = wide[j*q:j*q+q, i*q:i*q+q]
            if (c >= 0).any():
                v = np.bincount(c[c >= 0])
                want[j, i] = int(v.argmax())
    G, w = {}, q*y.s
    for t in y.tris:
        xs, ys = [p.x for p in t], [p.y for p in t]
        for j in range(max(int((min(ys)-y.y0)//w), 0), int((max(ys)-y.y0)//w)+1):
            for i in range(max(int((min(xs)-y.x0)//w), 0), int((max(xs)-y.x0)//w)+1):
                k = want.get((j, i))
                if k is None:
                    continue
                poly = [tuple(p) for p in t]
                X, Y0 = y.x0+i*w, y.y0+j*w
                for ax, v, sd in ((0, X, 1), (0, X+w, -1), (1, Y0, 1), (1, Y0+w, -1)):
                    poly = clip(poly, ax, v, sd) if poly else poly
                if len(poly) < 3:
                    continue
                tj, ti = min(j*q//n, y.ny//n-1), min(i*q//n, y.nx//n-1)
                a = turn[tj, ti]*math.pi/2
                g = grade.get((tj, ti), '照')
                b = G.setdefault((KIND[k], g), Bag())
                m = len(b.v)
                b.v += [(p[0], p[1], p[2]+.006) for p in poly]
                b.c.append(np.ones((len(poly), 4)))
                b.f.append(list(range(m, m+len(poly))))
                b.uv += [tuple(rot2(-a)@(p[0]-(y.x0+ti+.5), p[1]-(y.y0+tj+.5))+.5) for p in poly]
                b.m.append(0)
    for (K, g), items in inst.items():
        src = bpy.data.collections.get(f'ZB_{LAWN[K]}_草叶') or blades_only(K)
        scatter(f'ZB_{YARD[z]}_草坪_{K}'+('_推定' if g == '推' else ''), SETS[z]['推定' if g == '推' else '草坪'], items, src, dict(name=LAWN[K], grade=g, basis='见 references/植被 图19 至图21', 区=YARD[z]))
    for part, bags in (('边', edge), ('地面', G)):
        for (K, g), b in bags.items():
            if not b.f:
                continue
            nm = f'ZB_{YARD[z]}_草坪_{K}_{part}'+('_推定' if g == '推' else '')
            if part == '边':
                me = b.mesh('ME_'+nm, PARTS[K]['mats'])
            else:
                me = bpy.data.meshes.new('ME_'+nm)
                me.from_pydata(b.v, [], b.f)
                me.materials.append(PARTS[K]['ground'])
                me.uv_layers.new(name='UVMap').data.foreach_set('uv', np.array(b.uv, np.float32).ravel())
                me.color_attributes.new('Color', 'FLOAT_COLOR', 'POINT').data.foreach_set('color', np.vstack(b.c).astype(np.float32).ravel())
                import bmesh
                bm = bmesh.new()
                bm.from_mesh(me)
                bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=.0015)
                for f in bm.faces:
                    f.smooth = True
                bm.to_mesh(me)
                bm.free()
            o = bpy.data.objects.new(nm, me)
            o.matrix_world = M
            SETS[z]['推定' if g == '推' else '草坪'].objects.link(o)
            note(o, LAWN[K], g, '见 references/植被 图19 至图21', 区=YARD[z])
    print('草坪', z, {k: len(v) for k, v in inst.items()}, '边上草叶面', sum(len(b.f) for b in edge.values()), '地面', sum(len(b.f) for b in G.values()), flush=True)


def blades_only(K, fallen=False):
    PARTS[K] = PARTS.get(K) or lawn_parts(K)
    b, mats = Bag(), PARTS[K]['mats']
    for q in PARTS[K]['blades']:
        if not fallen or '落叶_叶' in mats[q['f'][0][3]].name:
            if fallen:                                         # 单撒的落叶会按 0.5 倍缩放位置，叶子先放大一倍，大小不变
                c = q['co'].mean(0)
                q = dict(q, co=np.column_stack(((q['co'][:, :2]-c[:2])*2+c[:2], (q['co'][:, 2]-c[2])*1.3+.02)))
            b.blade(q, np.eye(2), (0, 0), 0)
    c = bpy.data.collections.new(f'ZB_{LAWN[K]}_'+('只有落叶' if fallen else '草叶'))
    o = bpy.data.objects.new(c.name, b.mesh('ME_'+c.name, mats))
    o['说明'] = '草坪资产里的落叶，单独撒在长草上' if fallen else '草坪资产去掉地面那两片，草叶原样；材质仍链接资产文件'
    c.objects.link(o)
    return c


def main():
    yards = {z: Yard(z) for z in YARD}
    singles(yards)
    print('单株完成', len(DATA['points']), flush=True)
    for z, y in yards.items():
        lit = covers(y)
        print('地被完成', z, flush=True)
        lawns(y, lit)
    for t in LOG:
        print('碰撞', t)
    w = bpy.data.worlds.new('天空')
    SC.world = w
    w.use_nodes = True
    bg = next(n for n in w.node_tree.nodes if n.type == 'BACKGROUND')
    bg.inputs[0].default_value, bg.inputs[1].default_value = (.42, .62, 1, 1), .62
    d = bpy.data.lights.new('太阳', 'SUN')
    d.energy, d.angle = 3.2, .01
    s = bpy.data.objects.new('太阳', d)
    s.rotation_euler = (math.radians(48), 0, math.radians(-28))
    SC.collection.objects.link(s)
    SC['版本'], SC['底图'], SC['季节'] = '植被 0.1.0', '全校 0.8.4', '11 月下旬'
    for lib in bpy.data.libraries:
        lib.filepath = bpy.path.relpath(bpy.path.abspath(lib.filepath), start=str(OUT.parent)).replace('\\', '/')
    bpy.data.orphans_purge(do_recursive=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(OUT), compress=True)
    print('SAVED', OUT, round(OUT.stat().st_size/1e6, 1), 'MB')


main()
