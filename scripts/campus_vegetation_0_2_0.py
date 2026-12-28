"""植被 0.2.0：在 0.1.0 上增量加第二批（前广场、花槽、食堂西北、操场、道路花坛、西大门、训练馆西南）。

    blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P scripts/campus_vegetation_0_2_0.py [-- 底本.blend 输出.blend]

第一批的对象一个不动，手工改过的位置也会保留。底本默认 Campus_Vegetation_0_1_0.blend；以后要在改过的文件上接着加，把它当底本传进来。
点位和分区在 vegetation_layout_0_2_0.json / .npz。大面积草坪用 0.25 m 和 0.125 m 的草叶小块撒点，草叶减半、加宽，单独放在各区的「草叶」集合里，嫌卡可以整个关掉。
"""
import ast
import math
from pathlib import Path
import random
import sys

import bpy
from mathutils import Matrix, Vector
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
ARGS = sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
# 函数沿用 0.1.0 的脚本，只取定义，不执行它的建模部分
_src = ast.parse((ROOT/'scripts/campus_vegetation_0_1_0.py').read_text(encoding='utf-8'))
_keep = {'PLANTS', 'INDEX', 'SHORT', 'HIDE', 'COVER', 'LAWN', 'LEAF', 'CLEAR', 'RNG', 'rot2', 'NEAR', 'LOG', 'PARTS', '_lib', 'SOIL'}
_src.body = [n for n in _src.body if isinstance(n, (ast.Import, ast.ImportFrom, ast.FunctionDef, ast.ClassDef)) or isinstance(n, ast.Assign) and getattr(n.targets[0], 'id', '') in _keep]
exec(compile(_src, 'campus_vegetation_0_1_0.py', 'exec'))
SRC = Path(ARGS[0]).resolve() if ARGS else ROOT/'models/vegetation/Campus_Vegetation_0_1_0.blend'
OUT = Path(ARGS[1]).resolve() if len(ARGS) > 1 else ROOT/'models/vegetation/Campus_Vegetation_0_2_0.blend'
assert SRC != OUT
DATA = json.loads((ROOT/'scripts/vegetation_layout_0_2_0.json').read_text(encoding='utf-8'))
G = np.load(ROOT/'scripts/vegetation_layout_0_2_0.npz')
ZONE = {'D': '前广场', 'E': '花槽', 'F': '食堂西北', 'G': '操场', 'H': '道路花坛', 'J': '西大门', 'K': '训练馆西南'}
COVER = {**COVER, '宽叶地被': '地被_宽叶1m'}
LAWN = {'草坪': '草坪_1m', '半黄': '草坪_半黄1m', '厚落叶': '草坪_厚落叶1m'}
RNG = np.random.default_rng(20261229)
random.seed(20261229)
bpy.ops.wm.open_mainfile(filepath=str(SRC))
bpy.context.preferences.filepaths.save_version = 0
SC = bpy.context.scene
base = next(c for c in bpy.data.collections if c.name.startswith('底图_全校_0_8_4'))
SITE = {o.name: o for o in base.all_objects}
M = SITE['场地_西区_劳劳亭花园'].matrix_world.copy()
INV = M.inverted()
TREE = bpy.data.node_groups['ZB_撒点']
OLD = {o.name for o in bpy.data.objects if o.library is None}
SETS = {z: {k: child(f'植被_{n}_{k}', p) for k in (('单株', '地被', '推定') if z in 'EFJ' else ('单株', '地被', '草坪', '草叶', '推定'))} for z, n in ZONE.items() for p in [child(f'植被_{n}', SC.collection)]}
bpy.ops.wm.save_as_mainfile(filepath=str(OUT), compress=True)      # 换到新文件名，后面的链接按它写相对路径


def plant(name):
    """LOD0 集合；底本里已经有的直接用，包括去掉花叶的深秋版。"""
    if name not in _lib:
        n = f'ZB_{name}_LOD0'
        c = next((q for q in bpy.data.collections if q.name == n+'_深秋'), None) or next((q for q in bpy.data.collections if q.name == n and q.library), None)
        if not c:
            c, = link(PLANTS/f"{INDEX[name]['file']}.blend", lambda q: q == n)
            off = HIDE.get(name.split('_', 1)[1])
            if off:
                d = bpy.data.collections.new(n+'_深秋')
                for o in c.objects:
                    if o.name.rsplit('_', 1)[1] not in off:
                        d.objects.link(o)
                assert 0 < len(d.objects) < len(c.objects), name
                c = d
        _lib[name] = c
    return _lib[name]


class Land:
    """全部土面的格子。接口和 0.1.0 的 Yard 一样，供 lay、tiles 用。"""
    def __init__(s):
        s.x0, s.y0, s.s = (float(v) for v in G['box'])
        s.lab, s.h, s.soil, s.tree = G['lab'], G['z'], G['soil'], G['tree']
        s.ny, s.nx = s.lab.shape

    def ground(s, x, y):
        """双线性取高，边上缺格就取最近的。返回高度和法线。"""
        u, v = (x-s.x0)/s.s-.5, (y-s.y0)/s.s-.5
        i, j = int(math.floor(u)), int(math.floor(v))
        if not (0 <= i < s.nx-1 and 0 <= j < s.ny-1):
            return None, None
        q = s.h[j:j+2, i:i+2]
        if not np.isfinite(q).any():
            return None, None
        w = np.array(((1-(u-i))*(1-(v-j)), (u-i)*(1-(v-j)), (1-(u-i))*(v-j), (u-i)*(v-j))).reshape(2, 2)*np.isfinite(q)
        z = float((np.nan_to_num(q)*w).sum()/w.sum()) if w.sum() > 1e-6 else float(np.nanmean(q))
        a = s.h[max(j-1, 0):j+3, max(i-1, 0):i+3]
        dx, dy = np.diff(a, axis=1), np.diff(a, axis=0)
        f = lambda d: float(np.median(d[np.isfinite(d)]))/s.s if np.isfinite(d).any() else 0.
        n = Vector((-f(dx), -f(dy), 1)).normalized()
        return z, (n if n.z > .7 else Vector((0, 0, 1)))


# ---------------------------------------------------------------- 单株
# 操场西侧最窄处墙内的 8 棵：用户原以为在墙外，2026-12-28 看照片后定为种在墙内，单独放一个集合方便关掉
NARROW = [f'V{i}' for i in range(128, 136)]
SETS['G']['窄段'] = child('植被_操场_西侧窄段树', SETS['G']['单株'])


def drop(x, y, z):
    ok, p, _, _, o, _ = SC.ray_cast(bpy.context.evaluated_depsgraph_get(), M@Vector((x, y, z)), M.to_3x3()@Vector((0, 0, -1)))
    return (INV@p).z if ok else -99.


def singles():
    turn = 0
    for p in DATA['points']:
        z, x, y = p['zone'][0], p['x'], p['y']
        k = p['plant']
        if k == '广场树 A/B':
            turn += 1
            name = '乔木_广场树'+'AB'[turn % 2]
        else:
            name = SHORT[{'月季': '月季红花', '大叶灌木': '大叶丛', '爬藤': '墙面', '圆盆盆栽': '圆盆'}.get(k, k)]
        src, col = plant(name), SETS[z]['推定' if p['grade'] == '推' else '单株']
        if p['id'] in NARROW:
            col = SETS['G']['窄段']
        if k == '爬藤':      # 照片里是从二楼往下垂的一小片：资产倒过来，藤根在上
            o = bpy.data.objects.new(f"ZB_{p['id']}_爬藤", None)
            o.instance_type, o.instance_collection, o.empty_display_size = 'COLLECTION', src, .3
            o.matrix_world = M@Matrix.Translation((-73.4, -44.0, 5.95))@Matrix.Rotation(math.pi, 4, 'Y')
            col.objects.link(o)
            note(o, name, p['grade'], p['basis']+'；倒挂，按 dy02 反算在墙面 3.3 至 5.95 m 高', 编号=p['id'], 区=ZONE[z])
            continue
        sunk = 0. if k == '圆盆盆栽' else .02
        at = (x, y, p['z']-sunk)
        yaw, scale = random.uniform(0, 2*math.pi), random.uniform(.92, 1.08)
        big = name.startswith('乔木')
        skip = lambda n: n in DATA['sources'] or n.startswith('场地_') and '花槽' not in n or '路缘' in n or '收边' in n
        hit = {}
        if k != '圆盆盆栽':
            obs = obstacles(x, y, 5.5 if big else 2., skip)
            low = 1.0 if z in 'DF' and big else .25 if big else .45 if z in 'DEF' else .12      # 树池、花槽里挨着挡板和坐凳
            hit = touching(src, at, yaw, scale, obs, low)
            if hit:
                best = (sum(hit.values()), scale, yaw, hit)
                for s in (scale, .9, .82, .75, .68):
                    for q in range(12):
                        h2 = touching(src, at, yaw+q*math.pi/6, s, obs, low)
                        if sum(h2.values()) < best[0]:
                            best = (sum(h2.values()), s, yaw+q*math.pi/6, h2)
                        if not best[0]:
                            break
                    if not best[0]:
                        break
                n0, scale, yaw, h2 = best
                LOG.append(f"{p['id']} {k}：原来碰到 {sorted(hit)[:3]}，改为缩放 {scale:.2f}，剩 {n0} 处 {h2 or ''}")
        o = empty(f"ZB_{p['id']}_{k.replace(' A/B', name[-1])}", col, src, at, yaw, scale)
        note(o, name, p['grade'], p['basis'], 编号=p['id'], 区=ZONE[z])
        if k in ('香樟', '广场树 A/B') or p['id'] in ('V155', 'V156', 'V158', 'V159'):
            for q in ('配件_树撑四脚',)+(('配件_树干绑带',) if k == '香樟' else ()):
                e = empty(f"ZB_{p['id']}_{q.split('_')[1]}", col, plant(q), at, yaw if z != 'D' else math.pi/4, scale if '绑带' in q else 1.)
                if z == 'D':      # 树池只有 1.4 m 宽，树撑收窄，不踩到坐凳
                    e.scale = (.62, .62, 1.)
                note(e, q, p['grade'], '560B、jx14、dy05、西门背面近照里带树撑', 编号=p['id'])


# ---------------------------------------------------------------- 地被、绿篱
def region(r):
    m = LAND.lab == r['label']
    jj, ii = np.nonzero(m)
    return m, (slice(max(jj.min()-9, 0), jj.max()+10), slice(max(ii.min()-9, 0), ii.max()+10))


class Part:
    """从整片里切一块，省得每次都算全图。"""
    def __init__(s, w):
        s.x0, s.y0, s.s, s.ground = LAND.x0+w[1].start*LAND.s, LAND.y0+w[0].start*LAND.s, LAND.s, LAND.ground


def trim(y, m, hard):
    """大块铺完后，斜边上会剩锯齿，用 0.3 m 的小块转着角度补。"""
    left = m.copy()
    for j, i, w in tiles(y, m, hard):
        n = w/y.s/2
        left[int(round(j-n)):int(round(j+n)), int(round(i-n)):int(round(i+n))] = False
    out = []
    for j, i in zip(*np.nonzero(left)):
        if left[j, i] and not hard[max(j-1, 0):j+2, max(i-1, 0):i+2].all():
            left[max(j-1, 0):j+2, max(i-1, 0):i+2] = False
            x, yy = y.x0+(i+.5)*y.s, y.y0+(j+.5)*y.s
            h, n = y.ground(x, yy)
            if h is not None:
                k = random.uniform(.28, .34)
                out.append((x, yy, h-.02, lean(n, random.uniform(0, 6.28)), (k, k, random.uniform(.6, .75))))
    return out


def covers():
    free = np.ones(LAND.lab.shape, bool)
    for p in DATA['points']:
        j, i = int((p['y']-LAND.y0)/LAND.s), int((p['x']-LAND.x0)/LAND.s)
        q = CLEAR.get(p['plant'], .45 if p['plant'] in ('红叶丛', '大叶灌木', '月季', '丝兰') else .16)
        n = int(q/LAND.s)+1
        J, I = np.ogrid[-n:n+1, -n:n+1]
        free[j-n:j+n+1, i-n:i+n+1] &= np.hypot(J, I)*LAND.s > q
    for r in DATA['regions']:
        if r['kind'] in COVER:
            z = r['zone'][0]
            m, w = region(r)
            a = COVER[r['kind']]
            y, hard = Part(w), ~LAND.soil[w]
            items = lay(y, (m & free)[w], hard)+trim(y, (m & free)[w], hard)
            scatter(f"ZB_{ZONE[z]}_{r['no']:02d}_{r['kind']}", SETS[z]['推定' if r['grade'] == '推' else '地被'], items, plant(a), dict(name=a, grade=r['grade'], basis=r['basis'], 区=ZONE[z], 分区编号=r['no'], 面积=r['area']))


def row(tag, col, path, asset, step, info, wide=1., ends=None):
    """沿折线一段一段接。只放在土面上，碰到石头、墙和路就断开。"""
    items, stop, run = [], [], []
    for a, b in zip(path, path[1:]):
        d = math.hypot(b[0]-a[0], b[1]-a[1])
        n = max(round(d/step), 1)
        yaw = math.atan2(b[1]-a[1], b[0]-a[0])
        for k in range(n):
            t = (k+.5)/n
            x, y = a[0]+(b[0]-a[0])*t, a[1]+(b[1]-a[1])*t
            ok = True
            for u in (-.45, 0, .45):
                for v in (-.3*wide, 0, .3*wide):
                    i, j = int((x+u*math.cos(yaw)-v*math.sin(yaw)-LAND.x0)/LAND.s), int((y+u*math.sin(yaw)+v*math.cos(yaw)-LAND.y0)/LAND.s)
                    ok &= bool(LAND.soil[j, i])
            for p in DATA['points']:
                if math.hypot(p['x']-x, p['y']-y) < .55:
                    ok = False
            if ok:
                h, nn = LAND.ground(x, y)
                items.append((x, y, h-.03, lean(nn, yaw+(math.pi if k % 2 else 0)), (d/n/1.*1.25, wide, random.uniform(.95, 1.05))))
                run.append((x, y, yaw, d/n))
            elif run:
                stop.append(run)
                run = []
    if run:
        stop.append(run)
    scatter(tag, col, items, plant(asset), info)
    if ends:
        q = []
        for s in stop:
            for (x, y, yaw, d), f in ((s[0], -1), (s[-1], 1)):
                x, y = x+f*math.cos(yaw)*d*.55, y+f*math.sin(yaw)*d*.55
                h, _ = LAND.ground(x, y)
                if h is not None:
                    q.append((x, y, h-.03, (0, 0, yaw+(0 if f > 0 else math.pi)), (.9, wide, 1.)))
        scatter(tag+'_端头', col, q, plant(ends), info)
    return len(items)


def hedges():
    i = lambda a, w: dict(name=a, grade='照', basis=w, 区='操场')
    w = 'cc06 器械区后面、dy01、dy04 围墙边'
    n = row('ZB_操场_高绿篱_器械区后', SETS['G']['地被'], [(-97.6, -44.0), (-101.8, -46.0), (-104.6, -49.0), (-106.0, -53.0), (-106.3, -60.0), (-106.5, -64.4), (-108.0, -69.0), (-110.0, -73.0), (-110.9, -77.5)], '绿篱_高篱1m', .9, i('绿篱_高篱1m', w), .9)
    f = lambda y: float(np.interp(y, [-223., -202.9, -162.5, -121.8, -70.9], [-130.7, -128.1, -123., -118.3, -112.5]))
    n += row('ZB_操场_高绿篱_围墙边', SETS['G']['地被'], [(f(y)+.85, y) for y in range(-80, -200, -4)], '绿篱_高篱1m', .9, i('绿篱_高篱1m', w), .65)
    a = dict(name='绿篱_直段1m', grade='照', basis='90_16、道路图4 教学楼南墙根', 区='道路花坛')
    m = row('ZB_道路花坛_南墙根绿篱', SETS['H']['地被'], [(-88.3, 4.75), (-31.8, 4.75)], '绿篱_直段1m', .95, a, .95, '绿篱_圆头')
    print('高绿篱', n, '段，南墙根绿篱', m, '段', flush=True)


# ---------------------------------------------------------------- 花槽
def planters():
    names = ('SG_走道_花槽内沿与土面', 'SG_走道_西北台阶_花槽', 'ST_外立面_南平台_挡板与花槽', 'XZ_平台_花槽内沿与土面', '场地_食堂前走道_南侧接食堂', '场地_食堂前走道_花槽内沿与土面', 'ST_外立面_南立面11_西侧大阶梯_石材踏步', '场地_侧台阶_斜花槽')
    where = {'SG': ('食堂西侧走道', 'cc12、ex01、ex02（2026-05）'), 'ST': ('STREAM 南平台', 'xd06（2025-06）、560B'), 'XZ': ('31.05 平台', '90_16、560B、cc04'), '场地': ('食堂前走道和侧台阶', 'ref_00、xd06、stream_39')}
    hang, fill, total = {}, {}, 0.
    spots = [(p['x'], p['y']) for p in DATA['points'] if p['zone'][0] == 'E']
    for n in names:
        o, key = SITE[n], n.split('_')[0]
        T = INV@o.matrix_world
        for p in o.data.polygons:
            if '花槽种植土' not in o.data.materials[p.material_index].name:
                continue
            v = [T@o.data.vertices[i].co for i in p.vertices]
            if (v[1]-v[0]).cross(v[2]-v[0]).z < 1e-6:
                continue
            x0, x1, y0, y1 = min(q.x for q in v), max(q.x for q in v), min(q.y for q in v), max(q.y for q in v)
            if min(x1-x0, y1-y0) < .4:
                continue
            slope = max(q.z for q in v)-min(q.z for q in v) > .05
            h_x = x1-x0 >= y1-y0
            if slope:                                          # 斜段沿坡走，坡向不一定是长边
                a = max(v, key=lambda q: q.z)
                h_x = abs(sum(q.z*(1 if q.x > (x0+x1)/2 else -1) for q in v)) > abs(sum(q.z*(1 if q.y > (y0+y1)/2 else -1) for q in v))
            L, wd = (x1-x0, y1-y0) if h_x else (y1-y0, x1-x0)
            f = Vector((v[1]-v[0]).cross(v[2]-v[0])).normalized()
            zz = lambda x, y: v[0].z-(f.x*(x-v[0].x)+f.y*(y-v[0].y))/f.z
            at = lambda t, s: (x0+L*t, (y0+y1)/2+s) if h_x else ((x0+x1)/2+s, y0+L*t)
            k = max(round(L/.5), 1)
            for q in range(k):                                 # 槽里的矮灌木
                x, y = at((q+.5)/k, 0)
                if any(math.hypot(x-a, y-b) < .4 for a, b in spots):
                    continue
                e = min(wd, L/k*1.25)
                fill.setdefault(key, []).append((x, y, zz(x, y)-.02, lean(f, random.choice((0, 1, 2, 3))*math.pi/2), (e*.92, e*.92, .7*random.uniform(.9, 1.1))))
            if n == '场地_侧台阶_斜花槽' or L < .5:
                continue
            k = max(round(L), 1)
            for q in range(k):                                 # 外沿往下垂的
                x, y = at((q+.5)/k, 0)
                z = zz(x, y)
                for sg in (1, -1):
                    u = [drop(*(at((q+.5)/k, sg*(wd/2+d))), z+1.3) for d in (.12, .32, .5)]
                    if .05 < u[0]-z < .9 and max(u[1:]) < z-1.1:
                        x2, y2 = at((q+.5)/k, sg*(wd/2+.2))
                        out = (math.pi if sg > 0 else 0.) if h_x else (math.pi/2 if sg > 0 else -math.pi/2)
                        tilt = 0.
                        r = Matrix.Rotation(out, 3, 'Z')
                        if slope:                              # 顺着压顶斜过来
                            g = Vector((1, 0, -f.x/f.z)) if h_x else Vector((0, 1, -f.y/f.z))
                            r = Vector((g.x, g.y, 0)).rotation_difference(g).to_matrix()@r
                        hang.setdefault(key, []).append((x2, y2, u[0], tuple(r.to_euler()), (L/k*random.uniform(1., 1.08), 1., random.uniform(.8, 1.1))))
                        total += L/k
                        break
    for key, items in hang.items():
        scatter(f'ZB_花槽_{where[key][0]}_垂枝', SETS['E']['地被'], items, plant('垂枝_花槽1m'), dict(name='垂枝_花槽1m', grade='照', basis=where[key][1], 区='花槽'))
    for key, items in fill.items():
        scatter(f'ZB_花槽_{where[key][0]}_矮灌木', SETS['E']['地被'], items, plant('地被_绿1m'), dict(name='地被_绿1m', grade='照', basis=where[key][1], 区='花槽'))
    print('花槽 垂枝', round(total), 'm，矮灌木', sum(map(len, fill.values())), '块', flush=True)


# ---------------------------------------------------------------- 草坪
def pick_tree():
    """在一组小块里按编号挑一块。"""
    t = bpy.data.node_groups.new('ZB_撒点_挑块', 'GeometryNodeTree')
    t.is_modifier = True
    t.interface.new_socket('几何', in_out='INPUT', socket_type='NodeSocketGeometry')
    t.interface.new_socket('植物', in_out='INPUT', socket_type='NodeSocketCollection')
    t.interface.new_socket('几何', in_out='OUTPUT', socket_type='NodeSocketGeometry')
    n = t.nodes
    a, b, inst, info = n.new('NodeGroupInput'), n.new('NodeGroupOutput'), n.new('GeometryNodeInstanceOnPoints'), n.new('GeometryNodeCollectionInfo')
    info.inputs['Separate Children'].default_value = True
    info.inputs['Reset Children'].default_value = True
    inst.inputs['Pick Instance'].default_value = True
    t.links.new(a.outputs[0], inst.inputs['Points'])
    t.links.new(a.outputs[1], info.inputs['Collection'])
    t.links.new(info.outputs[0], inst.inputs['Instance'])
    for key, sock, kind in (('rot', 'Rotation', 'FLOAT_VECTOR'), ('idx', 'Instance Index', 'INT')):
        q = n.new('GeometryNodeInputNamedAttribute')
        q.data_type = kind
        q.inputs['Name'].default_value = key
        t.links.new(next(o for o in q.outputs if o.enabled and o.name == 'Attribute'), inst.inputs[sock])
    t.links.new(inst.outputs[0], b.inputs[0])
    return t


def patches(kind):
    """把 1 m 的草叶按根部位置切成 16 块 0.25 m 和 16 块 0.125 m。隔一根取一根，加宽 1.4 倍。"""
    PARTS[kind] = PARTS.get(kind) or lawn_parts(kind)
    b = PARTS[kind]['blades']
    c = bpy.data.collections.new(f'ZB_{LAWN[kind]}_草叶小块')
    for g, (w, pos) in enumerate(((.25, [(i, j) for j in range(4) for i in range(4)]), (.125, [(i, j) for j in range(0, 8, 2) for i in range(1, 8, 2)]))):
        for k, (i, j) in enumerate(pos):
            cx, cy = -.5+(i+.5)*w, -.5+(j+.5)*w
            bag = Bag()
            sel = [q for q in b if abs(q['foot'][0]-cx) <= w/2 and abs(q['foot'][1]-cy) <= w/2]
            for q in sel[::2] or b[k:k+1]:
                f = q['foot']
                q = dict(q, co=np.column_stack(((q['co'][:, :2]-f)*1.4+(f if len(sel) else (cx, cy)), q['co'][:, 2])))
                bag.blade(q, np.eye(2), (-cx, -cy), 0)
            o = bpy.data.objects.new(f'{c.name}_{g*16+k:02d}', bag.mesh(f'ME_{c.name}_{g*16+k:02d}', PARTS[kind]['mats']))
            o['说明'] = '从草坪资产切出的草叶，隔一根取一根；材质仍链接资产文件'
            c.objects.link(o)
    return c


def lawns():
    tree, small = pick_tree(), {}
    lab = np.pad(LAND.lab, ((0, 1), (0, 1)), constant_values=-1)
    rows = [r for r in DATA['regions'] if r['kind'] in LAWN]
    # 地面用的三角面
    tris = []
    for n in DATA['sources']:
        o = SITE.get(n)
        if not o or n.startswith(('SG_', 'ST_', 'XZ_', '场地_食堂前', '场地_侧台阶')):
            continue
        T = INV@o.matrix_world
        V = [T@v.co for v in o.data.vertices]
        o.data.calc_loop_triangles()
        ok = [any(k in (m.name if m else '') for k in SOIL) for m in o.data.materials]
        for t in o.data.loop_triangles:
            if ok[t.material_index]:
                p = [V[i] for i in t.vertices]
                if (p[1]-p[0]).cross(p[2]-p[0]).z > 1e-7:
                    tris.append([tuple(q) for q in p])
    q = 2
    own = {}
    for r in rows:
        for j, i in {(a//q, b//q) for a, b in zip(*np.nonzero(LAND.lab == r['label']))}:
            own.setdefault((j, i), r['label'])
    turn = RNG.integers(0, 4, (400, 300))
    bags, w = {}, q*LAND.s
    for t in tris:
        xs, ys = [p[0] for p in t], [p[1] for p in t]
        for j in range(int((min(ys)-LAND.y0)//w), int((max(ys)-LAND.y0)//w)+1):
            for i in range(int((min(xs)-LAND.x0)//w), int((max(xs)-LAND.x0)//w)+1):
                l = own.get((j, i))
                if l is None:
                    continue
                poly, X, Y = t, LAND.x0+i*w, LAND.y0+j*w
                c = LAND.h[j*q:j*q+q, i*q:i*q+q]
                if np.isfinite(c).any() and max(p[2] for p in t) < np.nanmin(c)-.3:      # 压在下面的另一层
                    continue
                for ax, v, sd in ((0, X, 1), (0, X+w, -1), (1, Y, 1), (1, Y+w, -1)):
                    poly = clip(poly, ax, v, sd) if poly else poly
                if len(poly) < 3:
                    continue
                b = bags.setdefault(l, Bag())
                m = len(b.v)
                a = turn[j//4, i//4]*math.pi/2
                b.v += [(p[0], p[1], p[2]+.006) for p in poly]
                b.f.append(list(range(m, m+len(poly))))
                b.uv += [tuple(rot2(-a)@(p[0]-(LAND.x0+(i//4)+.5), p[1]-(LAND.y0+(j//4)+.5))+.5) for p in poly]
    import bmesh
    cnt = 0
    for r in rows:
        z, K, l = r['zone'][0], r['kind'], r['label']
        if K not in small:
            small[K] = patches(K)
        name = f"ZB_{ZONE[z]}_{r['no']:02d}_{K}"
        col = SETS[z]['推定' if r['grade'] == '推' else '草坪']
        b = bags[l]
        me = bpy.data.meshes.new('ME_'+name+'_地面')
        me.from_pydata(b.v, [], b.f)
        me.materials.append(PARTS[K]['ground'])
        me.uv_layers.new(name='UVMap').data.foreach_set('uv', np.array(b.uv, np.float32).ravel())
        me.color_attributes.new('Color', 'FLOAT_COLOR', 'POINT').data.foreach_set('color', np.ones(4*len(b.v), np.float32))
        bm = bmesh.new()
        bm.from_mesh(me)
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=.0015)
        for f in bm.faces:
            f.smooth = True
        bm.to_mesh(me)
        bm.free()
        o = bpy.data.objects.new(name+'_地面', me)
        o.matrix_world = M
        col.objects.link(o)
        info = dict(name=LAWN[K], grade=r['grade'], basis=r['basis'], 区=ZONE[z], 分区编号=r['no'], 面积=r['area'])
        note(o, **info)
        # 草叶小块：四格都是这一片的用 0.25 m，其余用 0.125 m
        m = (LAND.lab == l) & LAND.soil
        J, I = (LAND.ny//2)*2, (LAND.nx//2)*2
        four = m[:J, :I].reshape(J//2, 2, I//2, 2).all((1, 3))
        zc = LAND.h[:J, :I].reshape(J//2, 2, I//2, 2)
        four &= (zc.max((1, 3))-zc.min((1, 3))) < .12
        rest = m.copy()
        rest[:J, :I] &= ~np.repeat(np.repeat(four, 2, 0), 2, 1)
        P, R, D = [], [], []
        for (jj, ii), wd, off in ((np.nonzero(four), 2, 0), (np.nonzero(rest), 1, 16)):
            for j, i in zip(jj, ii):
                x, y = LAND.x0+(i+.5)*LAND.s*wd, LAND.y0+(j+.5)*LAND.s*wd
                h, n = LAND.ground(x, y)
                P.append((x, y, h-.002))
                R.append(lean(n, int(RNG.integers(0, 4))*math.pi/2))
                D.append(off+int(RNG.integers(0, 16)))
        me = bpy.data.meshes.new('ME_'+name+'_草叶')
        me.from_pydata(P, [], [])
        me.attributes.new('rot', 'FLOAT_VECTOR', 'POINT').data.foreach_set('vector', np.array(R, np.float32).ravel())
        me.attributes.new('idx', 'INT', 'POINT').data.foreach_set('value', np.array(D, np.int32))
        o = bpy.data.objects.new(name+'_草叶', me)
        o.matrix_world = M
        SETS[z]['草叶'].objects.link(o)
        md = o.modifiers.new('撒点', 'NODES')
        md.node_group = tree
        getattr(md.properties.inputs, next(i.identifier for i in tree.interface.items_tree if i.name == '植物')).value = small[K]
        note(o, **info)
        o['块数'] = len(P)
        cnt += len(P)
    print('草坪', len(rows), '片，草叶小块', cnt, flush=True)


LAND = Land()
singles()
print('单株', len(DATA['points']), flush=True)
covers()
hedges()
planters()
lawns()
for t in LOG:
    print('碰撞', t)
SC.name, SC['版本'] = '植被 0.2.0', '植被 0.2.0'
SC['底本'] = SRC.name
for lib in bpy.data.libraries:
    lib.filepath = bpy.path.relpath(bpy.path.abspath(lib.filepath), start=str(OUT.parent)).replace('\\', '/')
assert OLD <= {o.name for o in bpy.data.objects}, '第一批的对象少了'
bpy.data.orphans_purge(do_recursive=True)
bpy.ops.wm.save_as_mainfile(filepath=str(OUT), compress=True)
print('SAVED', OUT, round(OUT.stat().st_size/1e6, 1), 'MB')
