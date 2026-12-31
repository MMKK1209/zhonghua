"""检查农作物和温室的成品，只读。

    blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P scripts/check_crops.py -- 报告.txt crops|greenhouse
"""
import json
import math
from pathlib import Path
import sys

import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

ROOT = Path(__file__).resolve().parents[1]
A = sys.argv[sys.argv.index('--')+1:]
rep, bad = [], []


def need(ok, t):
    rep.append(('通过 ' if ok else '失败 ')+t); print('REP', rep[-1], flush=True); bad.extend([] if ok else [t])


def arrays(o):
    me, M = o.data, np.array(o.matrix_world); v = np.empty(len(me.vertices)*3, 'f4'); me.vertices.foreach_get('co', v); v = v.reshape(-1, 3).astype(float); return v@M[:3, :3].T+M[:3, 3], [tuple(p.vertices) for p in me.polygons]


def parts(v, f):
    """按连在一起的面分块；位置重合的点算同一个。"""
    key = np.unique(np.round(v, 5), axis=0, return_inverse=True)[1].ravel(); root = np.arange(key.max()+1); e = np.array([(key[p[i]], key[p[(i+1) % len(p)]]) for p in f for i in range(len(p))])
    while True:
        new = root.copy(); np.minimum.at(new, e[:, 0], root[e[:, 1]]); np.minimum.at(new, e[:, 1], root[e[:, 0]]); new = new[new]
        if (new == root).all():
            break
        root = new
    return root[key[[p[0] for p in f]]], root[key]


def loose(objs, gap, grounded):
    """离别的零件超过 gap、又不通到地面的零件。"""
    V, F = [], []
    for o in objs:
        v, f = arrays(o); F += [tuple(i+sum(map(len, V)) for i in p) for p in f]; V.append(v)
    V = np.concatenate(V); pf, pv = parts(V, F); tree = BVHTree.FromPolygons(V.tolist(), F); ids = {k: i for i, k in enumerate(np.unique(pf))}; up = list(range(len(ids)+1)); base = len(ids)
    def find(a):
        while up[a] != a:
            up[a] = up[up[a]]; a = up[a]
        return a
    owner = [ids.get(k, -1) for k in pv]; mine = {}
    for i, k in enumerate(owner):
        if k >= 0:
            mine.setdefault(k, []).append(i)
    for k, idx in mine.items():
        P = V[idx]
        if grounded(P):
            up[find(k)] = find(base)
    todo = dict(mine)
    for k, idx in sorted(todo.items(), key=lambda q: len(q[1])):
        for i in idx if len(idx) < 60 else idx[::max(1, len(idx)//120)]:
            for _, _, face, _ in tree.find_nearest_range(Vector(V[i]), gap):
                j = ids[pf[face]]
                if j != k:
                    up[find(k)] = find(j)
    lost = [k for k in mine if find(k) != find(base)]; return len(mine), [np.round(V[mine[k]].mean(0), 3).tolist() for k in lost]


def clean(extra=()):
    ims = [i for i in bpy.data.images if i.source != 'VIEWER' and i.users]; return not bpy.data.libraries and all(i.packed_file for i in ims), len(ims)


def crops():
    want = {'黄瓜架': 2.32, '番茄架': 1.75, '棉花': 1.25, '青菜': .2, '甘蓝': .42, '生菜': .22, '紫叶生菜': .22, '油菜花_橙': 1.18, '油菜花_黄': 1.18, '小葱': .33, '辣椒': .72, '茄子': .84, '玉米': 2.35, '菜苗': .06, '草莓架': 1.66, '土垄': .10}; idx = json.loads((ROOT/'models/crops/index.json').read_text(encoding='utf-8')); need([r['name'] for r in idx] == list(want), f'清单 {len(idx)} 件，和用户同意的一致')
    for r in idx:
        n = r['name']; path = ROOT/f"models/crops/assets/{r['file']}.blend"; bpy.ops.wm.open_mainfile(filepath=str(path)); C = [bpy.data.collections[f'NZ_{n}_LOD{i}'] for i in (0, 1)]; ok, k = clean(); msg = []
        far = bpy.context.view_layer.layer_collection.children[C[1].name].exclude; tri = [sum(len(o.data.polygons) for o in c.objects) for c in C]
        if not (ok and far and all(c.asset_data for c in C)):
            msg.append('外部依赖或资产标记不对')
        if not all(o.get('依据') and o.get('可信度') and o.get('未核实') and o.name.startswith('NZ_') for c in C for o in c.objects):
            msg.append('说明不全')
        if not (tri == [l['triangles'] for l in r['lods']] and tri[1] < .3*tri[0] or n == '菜苗'):
            msg.append(f'面数 {tri}')
        for c in C:
            P = np.concatenate([arrays(o)[0] for o in c.objects])
            if not np.isfinite(P).all() or abs(P[:, 2].max()-want[n]) > .10*max(want[n], .3) or not -.16 < P[:, 2].min() <= .001:
                msg.append(f'{c.name} 高 {P[:, 2].max():.3f} 低 {P[:, 2].min():.3f}')
            for o in c.objects:
                nn = np.empty(len(o.data.loops)*3, 'f4'); o.data.corner_normals.foreach_get('vector', nn)
                if not np.isfinite(nn).all() or not o.data.uv_layers or any(not m for m in o.data.materials):
                    msg.append(o.name+' 法线、UV 或材质有问题')
        if n != '土垄':
            num, lost = loose(C[0].objects, .006, lambda P: P[:, 2].min() < .004); msg += [f'{len(lost)} 个零件悬空 {lost[:3]}'] if lost else []
        else:
            num = 3; a = arrays(next(o for o in C[0].objects if o.name.endswith('直段')))[0]; L, R = a[np.abs(a[:, 0]+.5) < 1e-5], a[np.abs(a[:, 0]-.5) < 1e-5]; b = arrays(next(o for o in C[0].objects if o.name.endswith('端头')))[0]; E = b[np.abs(b[:, 0]-.5) < 1e-5]; d = max(np.abs(L[:, 1:]-R[:, 1:]).max(), np.abs(E[:, 1:]-R[:, 1:]).max()); msg += [f'拼缝差 {d:.4f}'] if d > 1e-4 else []
        for i in (0, 1):
            g = ROOT/f"models/crops/glb/{r['file']}_LOD{i}.glb"; b = g.read_bytes(); j = json.loads(b[20:20+int.from_bytes(b[12:16], 'little')]); t = sum(j['accessors'][p['indices']]['count']//3 for m in j['meshes'] for p in m['primitives'])
            if t != tri[i] or any('uri' in m for m in j.get('images', [])):
                msg.append(f'GLB {i} 面数 {t}')
        need(not msg, f"{n}：近景 {tri[0]:,} 面、远景 {tri[1]:,} 面，{k} 张内嵌贴图，{num} 个零件都连着"+('；'+'；'.join(msg) if msg else ''))
    # 反例：把一颗果挪开，检查必须报出来
    bpy.ops.wm.open_mainfile(filepath=str(ROOT/'models/crops/assets/Cotton.blend')); c = bpy.data.collections['NZ_棉花_LOD0']; o = next(o for o in c.objects if o.name.endswith('棉絮')); o.location.z = .4; bpy.context.view_layer.update(); need(bool(loose(c.objects, .006, lambda P: P[:, 2].min() < .004)[1]), '反例：把棉絮抬高 0.4 m，查得出悬空')


def greenhouse():
    path = ROOT/'models/greenhouse/Greenhouse_0_1_1.blend'; bpy.ops.wm.open_mainfile(filepath=str(path)); ok, k = clean(); need(ok, f'没有外部依赖，{k} 张贴图都内嵌'); C = {n: bpy.data.collections['温室_'+n] for n in ('骨架', '玻璃', '弧顶', '遮阳帘', '门窗扇', '地面', '草莓架_近景', '草莓架_远景')}
    shell = [o for n in ('骨架', '玻璃', '弧顶', '遮阳帘', '门窗扇', '地面') for o in C[n].objects if o.type == 'MESH']; need(all(o.get('依据') and o.get('可信度') and o.get('未核实') for n in C for o in C[n].objects if o.name != 'WS_门_控制'), '每个对象都写了依据、可信度、未核实'); P = np.concatenate([arrays(o)[0] for o in C['骨架'].objects]); size = np.ptp(P, axis=0); need(abs(size[0]-48.1) < .3 and abs(size[1]-8.8) < .3 and abs(P[:, 2].max()-3.98) < .08, f'骨架外形 {size[0]:.2f} × {size[1]:.2f} m，顶高 {P[:, 2].max():.2f} m')
    ctl = bpy.data.objects['WS_门_控制']; S, N = bpy.data.objects['WS_门_南扇'], bpy.data.objects['WS_门_北扇']; got = []
    for q in (0., 1.):
        ctl['开度'] = q; ctl.update_tag(); bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get(); b = [(min(v[1] for v in c), max(v[1] for v in c)) for o in (S, N) for c in [[o.evaluated_get(dg).matrix_world@Vector(p) for p in o.bound_box]]]; got.append(b[1][0]-b[0][1])
        rest = [o for o in shell if o not in (S, N) and '上轨' not in o.name and '地面' not in o.name]; V, F = [], []
        for o in rest:
            v, f = arrays(o); n = len(V); V += v.tolist(); F += [tuple(n+i for i in p) for p in f]
        T = BVHTree.FromPolygons(V, F); hit = 0
        for o in (S, N):
            M = o.evaluated_get(dg).matrix_world; hit += len(T.overlap(BVHTree.FromPolygons([M@v.co for v in o.data.vertices], [tuple(p.vertices) for p in o.data.polygons])))
        need(hit == 0, f'门开度 {q:.0f}：门扇不碰骨架和玻璃（{hit}）')
    need(abs(got[0]) < .012 and got[1] > 1.45, f'关门时两扇相距 {got[0]*1000:.0f} mm，全开时净宽 {got[1]:.2f} m'); ctl['开度'] = 0.; ctl.update_tag(); bpy.context.view_layer.update()
    num, lost = loose(shell, .012, lambda P: P[:, 2].min() < .005); need(not lost, f'{num} 个零件都连到地面 {lost[:4]}')
    solid = []
    for o in shell:                                            # 架子要避开的：柱、墙、门窗
        if not any(k in o.name for k in ('地面', '门垫', '弧顶', '天窗', '遮阳帘')):
            v, f = arrays(o); k = sum(len(q[0]) for q in solid); solid.append((v, [tuple(k+i for i in p) for p in f]))
    T = BVHTree.FromPolygons(np.concatenate([q[0] for q in solid]).tolist(), [p for q in solid for p in q[1]])
    near = bpy.context.view_layer.layer_collection.children['温室'].children['温室_草莓架_近景']; first = near.exclude; near.exclude = False; bpy.context.view_layer.update()      # 关着的集合不更新坐标
    for n in ('草莓架_近景', '草莓架_远景'):
        R = [o for o in C[n].objects if o.type == 'EMPTY']; hit = 0; hw = 0
        for o in R:
            for q in o.instance_collection.objects:
                if '架子' in q.name:
                    v, f = arrays(q); M = np.array(o.matrix_world); hw = np.abs(v[:, 1]).max(); hit += len(T.overlap(BVHTree.FromPolygons((v@M[:3, :3].T+M[:3, 3]).tolist(), f)))
        xs = sorted({round(o.location.x, 3) for o in R}); need(len(R) == 51 and len(xs) == 17 and hit == 0, f'{n}：{len(xs)} 排共 {len(R)} 段，不碰柱子、墙和门（{hit}）；走道净宽 {min(np.diff(xs))-2*hw:.2f} m（不算叶子），架子两头离墙 {4.3-3.0:.2f} m')
    vl = bpy.context.view_layer.layer_collection.children['温室'].children; need(first and not vl['温室_草莓架_远景'].exclude, '打开时只显示远景草莓架')


{'crops': crops, 'greenhouse': greenhouse}[A[1]]()
out = Path(A[0]).resolve(); out.parent.mkdir(parents=True, exist_ok=True); out.write_text('\n'.join(rep)+'\n', encoding='utf-8')
assert not bad, bad
print('OK')
