"""检查楼顶农场，只读。

    blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P scripts/check_roof_farm.py -- teaching|campus|veg 报告.txt [旧文件 新文件]

teaching  教学楼只换了屋面一个对象；土面、砖面和压边不碰栏板、楼梯间和风口
campus    全校只换了教学楼、加了温室；温室不碰栏板和土面，门能开
veg       植被只去掉四个佛甲草对象，66 垄都落在土面上，不伸出垄、不进设备占地和走道；其余植被不变
"""
from pathlib import Path
import sys

import bpy
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

ROOT = Path(__file__).resolve().parents[1]
A = sys.argv[sys.argv.index('--')+1:]
sys.argv = sys.argv[:sys.argv.index('--')]
sys.path.insert(0, str(ROOT/'scripts'))
import roof_farm_plan as R

job, report = A[0], Path(A[1]).resolve()
rep, bad = [], []
BLD, VEG = ROOT/'models/blender', ROOT/'models/vegetation'


def need(ok, t):
    rep.append(('通过 ' if ok else '失败 ')+t)
    print('REP', rep[-1], flush=True)
    bad.extend([] if ok else [t])


def co(me):
    v = np.empty(len(me.vertices)*3, 'f4')
    me.vertices.foreach_get('co', v)
    return v.reshape(-1, 3)


def sig(o, deep=True):
    d, g = o.data, ()
    if o.type == 'MESH':
        g = (len(d.vertices), len(d.polygons), hash(co(d).tobytes()) if deep else 0, tuple(m.name.rsplit('.', 1)[0] if m and m.name[-3:].isdigit() else m and m.name for m in d.materials))
    return (o.type, tuple(round(x, 4) for r in o.matrix_world for x in r), o.instance_collection.name if o.instance_collection else '', g)


def frame(o):
    """教学楼平面坐标到世界坐标。"""
    return o.matrix_world@Matrix.Translation((50, -50, -R.Z))


def pts(o, inv, own=False):
    M = np.array(inv@(o.matrix_basis if own else o.matrix_world))      # 关着的集合不更新 matrix_world
    return co(o.data)@M[:3, :3].T+M[:3, 3]


def tree(objs, inv, keep=None):
    V, F = [], []
    for o in objs:
        v = pts(o, inv)
        k = len(V)
        f = [tuple(p.vertices) for p in o.data.polygons]
        if keep:
            f = [p for p in f if keep(v[list(p)])]
        V += v.tolist()
        F += [tuple(k+i for i in p) for p in f]
    return BVHTree.FromPolygons(V, F)


def compare(old, new, gone, add):
    a, b = set(old)-set(new), set(new)-set(old)
    need(a == set(gone), f'去掉的对象 {len(a)} 个，和计划一致 {sorted(a-set(gone))[:3]}')
    need(add(b), f'新增的对象 {len(b)} 个，都在计划内')
    ch = [k for k in old.keys() & new.keys() if old[k] != new[k]]
    need(not ch, f'其余 {len(old)-len(a)} 个对象逐项不变 {ch[:4]}')


NEW = ('JX_屋面_地面与压边', 'JX_屋面_红砖走道', 'JX_屋面_菜地土面')


def teaching():
    p0, p1 = (Path(q) for q in (A[2:4] or (BLD/'Teaching_0_3_0.blend', BLD/'Teaching_0_3_1.blend')))
    bpy.ops.wm.open_mainfile(filepath=str(p0))
    old = {o.name: sig(o) for o in bpy.data.objects}
    bpy.ops.wm.open_mainfile(filepath=str(p1))
    new = {o.name: sig(o) for o in bpy.data.objects}
    compare(old, new, ['JX_屋面_草皮与走道'], lambda b: b == set(NEW))
    D = bpy.data.objects
    inv = frame(D[NEW[2]]).inverted()
    up = [o for o in bpy.data.collections['JX_屋面'].objects if o.name not in NEW and o.type == 'MESH']
    T = tree(up, inv, lambda v: v[:, 2].max() > R.Z+.05)
    for n in NEW[1:]:
        v = pts(D[n], inv)
        q = BVHTree.FromPolygons((v+[0, 0, 0]).tolist(), [tuple(p.vertices) for p in D[n].data.polygons])
        need(not T.overlap(q), f'{n} 不碰栏板和楼梯间，{len(D[n].data.polygons)} 面')
    v = pts(D[NEW[2]], inv)
    area = sum(p.area for p in D[NEW[2]].data.polygons if p.normal.z > .9)
    want = sum((r[2]-r[1])*(r[4]-r[3]) for r in R.ZONES.values())
    need(abs(area-want) < .1 and abs(v[:, 2].max()-R.Z-R.SOIL) < 1e-3, f'土面 {area:.0f} m²，高出屋面 {v[:, 2].max()-R.Z:.2f} m')
    bad_m = [m.name for o in D if o.type == 'MESH' for m in o.data.materials if not m]
    ims = [i.name for i in bpy.data.images if i.source != 'VIEWER' and i.users and not i.packed_file]
    need(not bad_m and not ims and not bpy.data.libraries, f'没有丢材质，贴图都内嵌，没有外部链接 {ims[:3]}')


def campus():
    p0, p1 = (Path(q) for q in (A[2:4] or (BLD/'Zhonghua_Yuhua_0_8_12.blend', BLD/'Zhonghua_Yuhua_0_8_13.blend')))
    rest = lambda: {o.name: sig(o, False) for o in bpy.data.objects if not o.name.startswith('WS_')}
    bpy.ops.wm.open_mainfile(filepath=str(p0))
    old = rest()
    bpy.ops.wm.open_mainfile(filepath=str(p1))
    house = bpy.data.collections['屋顶农场_温室']
    inner = {o.name for c in bpy.data.collections if c.name.startswith('NZ_') for o in c.objects}
    new = {k: v for k, v in rest().items() if k not in inner}
    compare(old, new, ['JX_屋面_草皮与走道'], lambda b: b == set(NEW))
    D = bpy.data.objects
    inv = frame(D[NEW[2]]).inverted()
    mine = [o for c in house.children if '近景' not in c.name for o in c.objects if o.type == 'MESH']      # 关着的集合不更新坐标
    T = tree([o for o in D if o.type == 'MESH' and o.name.startswith('JX_屋面') and o.name != NEW[0]], inv)
    v = np.concatenate([pts(o, inv) for o in mine])
    hit = sum(len(T.overlap(BVHTree.FromPolygons(pts(o, inv).tolist(), [tuple(p.vertices) for p in o.data.polygons]))) for o in mine)
    need(hit == 0, f'温室不碰栏板、土面和砖面（{hit}），范围 X {v[:, 0].min():.2f} 至 {v[:, 0].max():.2f}，Y {v[:, 1].min():.2f} 至 {v[:, 1].max():.2f}')
    base = v[:, 2].min()-R.Z
    need(abs(base-.04) < .003, f'温室底面贴着屋面铺装，差 {(base-.04)*1000:.0f} mm')
    near = next(c for c in house.children if '近景' in c.name)
    racks = [o for c in house.children if '远景' in c.name for o in c.objects if o.type == 'EMPTY']
    need(near.hide_viewport and near.hide_render and len(racks) == 51, f'近景草莓架关着，远景 {len(racks)} 段')
    ctl, leaf = D['WS_门_控制'], [D['WS_门_南扇'], D['WS_门_北扇']]
    at = []
    for k in (0., 1.):
        ctl['开度'] = k
        ctl.update_tag()
        bpy.context.view_layer.update()
        dg = bpy.context.evaluated_depsgraph_get()
        at.append([(inv@o.evaluated_get(dg).matrix_world).translation.copy() for o in leaf])
    d = [b-a for a, b in zip(*at)]
    need(abs(d[0].x) < 1e-3 and abs(d[1].x) < 1e-3 and abs(d[0].y+.77) < .01 and abs(d[1].y-.77) < .01, f'温室门沿墙滑开 {d[0].y:.2f}、{d[1].y:.2f} m')


def veg():
    import campus_vegetation_farm as G
    p0, p1 = (Path(q) for q in (A[2:4] or (G.SRC, G.OUT)))
    local = lambda: {o.name: (o.type, tuple(round(x, 4) for r in o.matrix_basis for x in r), o.instance_collection.name if o.instance_collection else '', (len(o.data.vertices), hash(co(o.data).tobytes())) if o.type == 'MESH' else (), o.data.library is None if o.data else 0) for o in bpy.data.objects if o.library is None}
    bpy.ops.wm.open_mainfile(filepath=str(p0))
    old = local()
    bpy.ops.wm.open_mainfile(filepath=str(p1))
    new = local()
    compare(old, new, [f'ZB_屋面_{a}_佛甲草_{b}' for a in ('教学楼', '南楼温室位置') for b in ('地面', '草叶')], lambda b: all(n.startswith('NC_屋顶_') for n in b))
    libs = [l for l in bpy.data.libraries]
    need(all(l.filepath.startswith('//') and Path(bpy.path.abspath(l.filepath)).exists() for l in libs), f'{len(libs)} 个链接都是相对路径，都找得到')
    base = next(c for c in bpy.data.collections if c.library is None and c.name.startswith('底图_全校_'))
    B = {o.name: o for o in base.all_objects}
    need('JX_屋面_菜地土面' in B and any(n.startswith('WS_') for n in B), '底图里有新屋面和温室')
    soil = B['JX_屋面_菜地土面']
    inv = frame(soil).inverted()
    S = tree([soil], inv)
    plan = {b: (crop, r) for b, _, crop, _, r in R.beds()}
    out, off, n, seen = [], 0, 0, set()
    for o in bpy.data.objects:
        if o.library or not o.name.startswith('NC_屋顶_'):
            continue
        bed = o['垄号']
        crop, r = plan[bed]
        v = pts(o, inv, True)
        plant = '土垄' not in o.name
        if plant:
            need(crop in o.name, f'{o.name} 种错') if crop not in o.name else None
            seen.add(bed)
            m = .2
            if not ((v[:, 0] > r[0]+m) & (v[:, 0] < r[1]-m) & (v[:, 1] > r[2]+m) & (v[:, 1] < r[3]-m)).all():
                out.append(o.name)
            for _, a, b, c, d in R.GEAR:
                if ((v[:, 0] > a) & (v[:, 0] < b) & (v[:, 1] > c) & (v[:, 1] < d)).any():
                    out.append(o.name+' 进了设备占地')
        h = R.SOIL+(R.RIDGE if plant else 0)
        for x, y, z in v[::1 if len(v) < 60 else len(v)//60]:
            n += 1
            q = S.ray_cast(Vector((x, y, R.Z+3)), Vector((0, 0, -1)))[0]
            off += q is None or abs(z-q.z-(R.RIDGE if plant else 0)) > .002
    need(not out, f'株位都在自己那一垄里，离边 0.2 m 以上，不进设备占地 {out[:3]}')
    need(off == 0, f'抽查 {n} 点，都落在土面上（{off}）')
    need(seen == {b for b, (c, _) in plan.items() if c != '空'}, f'{len(plan)} 垄，其中 {len(seen)} 垄有作物，和图 2 一致')
    near = bpy.data.collections['植被_屋顶农场_近景']
    need(near.hide_viewport and near.hide_render and len(near.objects) == sum(o.library is None and o.name.startswith('NC_屋顶_') for o in bpy.data.objects)/2, f'近景版 {len(near.objects)} 个对象，关着')
    keep = [o.name for o in bpy.data.objects if o.library is None and o.name.startswith('ZB_屋面_行政楼')]
    need(len(keep) == 2, '行政楼屋面的佛甲草还在')


{'teaching': teaching, 'campus': campus, 'veg': veg}[job]()
report.parent.mkdir(parents=True, exist_ok=True)
report.write_text('\n'.join(rep)+'\n', encoding='utf-8')
assert not bad, bad
print('OK')
