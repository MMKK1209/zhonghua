"""植被 0.3.7：去掉两个院子普通草坪的 1 米方格线。用户 2026-12-31 批准，只改 Blender，不同步 UE5。

    blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P scripts/campus_vegetation_0_3_7.py [-- 底本.blend 输出.blend]

原因：资产「草坪_1m」的草叶脚根只撒到离中心 0.46 m，1 m 草块之间露出一道浅色地面。
做法：整块的换成四款草叶铺满到 0.5 m 的草块，随机挑款和转向；边上合并成网格的草叶按各自草块的中心往外挪同样的比例。
脚根会落到草坪地面以外的，边上的草叶不挪，整块的换款或转向，都不行就用原来的草块。每平方米的草叶数、颜色、高矮不变。资产文件和地面网格不改。
"""
import math
from pathlib import Path
import sys

import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

ROOT = Path(__file__).resolve().parents[1]
ARGS = sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
SRC = Path(ARGS[0]).resolve() if ARGS else ROOT/'models/vegetation/Campus_Vegetation_0_3_6.blend'
OUT = Path(ARGS[1]).resolve() if len(ARGS) > 1 else ROOT/'models/vegetation/Campus_Vegetation_0_3_7.blend'
VERSION = '0.3.7'
YARDS = ('南院', '北院')
OLD, NEW = 'ZB_草坪_1m_草叶', 'ZB_草坪_1m_草叶铺满'
FULL = .5/.46
KINDS = 4
CHANGED = [f'ZB_{y}_草坪_草坪{k}{t}' for y in YARDS for k in ('', '_边') for t in ('', '_推定')]


def coords(me):
    v = np.empty(len(me.vertices)*3, 'f4')
    me.vertices.foreach_get('co', v)
    return v.reshape(-1, 3)


def ground(yard):
    """这个院子全部草坪地面（普通、落叶、稀疏）合成一个 BVH。"""
    v, f = [], []
    for o in bpy.data.objects:
        if o.library is None and o.name.startswith(f'ZB_{yard}_草坪_') and '_地面' in o.name:
            k = len(v)
            v += [tuple(c) for c in coords(o.data).tolist()]
            f += [[k+i for i in p.vertices] for p in o.data.polygons]
    return BVHTree.FromPolygons(v, f)


def height(g, x, y, z):
    return g.ray_cast(Vector((float(x), float(y), float(z)+.3)), Vector((0, 0, -1)), .6)[0]


def tiles(rng):
    """四款草块。每根草叶是前后两张四点的面；第一款保持原来的排布往外撑，其余三款重新撒位置和朝向。"""
    src = bpy.data.collections[OLD].objects[0]
    c = bpy.data.collections.new(NEW)
    a = coords(src.data).reshape(-1, 4, 3).astype(float)
    n = len(a)//2
    foot = a[:, :2, :2].mean(1)
    assert n == 300 and np.abs(foot[:n]-foot[n:]).max() < .003, '两张面没有对上'
    mid = (foot[:n]+foot[n:])/2
    out = []
    for k in range(KINDS):
        b = a.copy()
        cell = np.stack(np.meshgrid(np.arange(20), np.arange(15)), -1).reshape(-1, 2)      # 20×15 格，一格一根，格内随机，边上不会碰巧变稀
        to = mid*FULL if k == 0 else rng.permutation((cell+rng.random((n, 2)))/(20, 15)-.5)
        ang = np.zeros(n) if k == 0 else rng.uniform(0, 2*math.pi, n)
        cs, sn = np.cos(ang), np.sin(ang)
        for s in (0, 1):
            q = b[s*n:s*n+n]
            d = q[:, :, :2]-mid[:, None]
            q[:, :, 0] = d[..., 0]*cs[:, None]-d[..., 1]*sn[:, None]+to[:, None, 0]
            q[:, :, 1] = d[..., 0]*sn[:, None]+d[..., 1]*cs[:, None]+to[:, None, 1]
        me = src.data.copy()
        me.name = f'ME_{NEW}_{k+1}'
        nor = np.empty(len(me.loops)*3, 'f4')
        me.corner_normals.foreach_get('vector', nor)
        nor = nor.reshape(-1, 3)
        lv = np.empty(len(me.loops), 'i4')
        me.loops.foreach_get('vertex_index', lv)
        t = ang[(lv//4) % n]
        nor = np.column_stack((nor[:, 0]*np.cos(t)-nor[:, 1]*np.sin(t), nor[:, 0]*np.sin(t)+nor[:, 1]*np.cos(t), nor[:, 2]))
        me.vertices.foreach_set('co', b.astype('f4').ravel())
        me.update()
        me.normals_split_custom_set(nor.tolist())
        o = bpy.data.objects.new(f'{NEW}_{k+1}', me)
        o['说明'] = '草坪_1m 的草叶铺满整块 1 m，免得拼缝露出方格线；材质仍链接资产文件'
        c.objects.link(o)
        out.append(b)
    keep = bpy.data.objects.new(f'{NEW}_{KINDS+1}_原样', src.data)
    keep['说明'] = '原来的草块，只用在铺满会伸出草坪边线的地方'
    c.objects.link(keep)
    return c, out


def whole(o, g, col, kinds, rng):
    me = o.data
    p = coords(me)
    n = len(p)
    rot = np.empty(n*3, 'f4')
    me.attributes['rot'].data.foreach_get('vector', rot)
    rot = rot.reshape(-1, 3)
    assert np.abs(rot[:, :2]).max() < 1e-4, '有斜放的草块'
    pick, done = np.zeros(n, 'i4'), {}
    for i, (x, y, z) in enumerate(p):
        near = {done.get((round(x*2)+a, round(y*2)+b)) for a, b in ((2, 0), (-2, 0), (0, 2), (0, -2))}
        combos = [(k, r) for k in range(KINDS) for r in range(4)]
        combos = [combos[j] for j in rng.permutation(len(combos))]
        combos.sort(key=lambda c: c[0] in near)                # 先试和邻块不同款的
        got = (KINDS, None)
        for k, r in combos:
            q = kinds[k][:, :2].reshape(-1, 3)
            q = q[np.abs(q[:, :2]).max(1) > .44]                # 里面的一定在草坪上
            c, s = math.cos(r*math.pi/2), math.sin(r*math.pi/2)
            if all(height(g, x+u*c-v*s, y+u*s+v*c, z) for u, v, _ in q):
                got = (k, r)
                break
        pick[i] = got[0]
        if got[1] is not None:
            rot[i] = (0, 0, got[1]*math.pi/2)
            done[round(x*2), round(y*2)] = got[0]
    me.attributes['rot'].data.foreach_set('vector', rot.ravel())
    me.attributes.new('idx', 'INT', 'POINT').data.foreach_set('value', pick)
    me.attributes.remove(me.attributes['scl'])                 # 全是 1，挑块的节点组不用
    md = next(m for m in o.modifiers if m.type == 'NODES')
    tree = bpy.data.node_groups['ZB_撒点_挑块']
    md.node_group = tree
    getattr(md.properties.inputs, next(i.identifier for i in tree.interface.items_tree if i.name == '植物')).value = col
    return np.bincount(pick, minlength=KINDS+1)


def edge(o, g, half):
    """half 是草块中心坐标的小数部分。"""
    v = coords(o.data).reshape(-1, 4, 3)
    f = v[:, :2, :2].mean(1)
    c = np.floor(f-half+.5)+half
    d = (f-c)*(FULL-1)
    stay = 0
    for i in range(len(v)):
        z = v[i, 0, 2]
        old = height(g, *f[i], z)
        new = height(g, *(f[i]+d[i]), z)
        if old is None or new is None or not all(height(g, *(v[i, k, :2]+d[i]), z) for k in (0, 1)):
            stay += 1
            continue
        v[i, :, :2] += d[i]
        v[i, :, 2] += new.z-old.z
    o.data.vertices.foreach_set('co', v.ravel())
    o.data.update()
    return len(v), stay


def main():
    assert SRC != OUT
    bpy.ops.wm.open_mainfile(filepath=str(SRC))
    bpy.context.preferences.filepaths.save_version = 0
    s = bpy.context.scene
    local = {o.name for o in bpy.data.objects if o.library is None}
    bpy.ops.wm.save_as_mainfile(filepath=str(OUT), compress=True)
    rng = np.random.default_rng(20261231)
    col, kinds = tiles(rng)
    for y in YARDS:
        g = ground(y)
        for t in ('', '_推定'):
            o, e = bpy.data.objects[f'ZB_{y}_草坪_草坪{t}'], bpy.data.objects[f'ZB_{y}_草坪_草坪_边{t}']
            half = coords(o.data)[0, :2].astype(float) % 1
            assert np.abs((coords(o.data)[:, :2]-half+.5) % 1-.5).max() < 1e-3
            print('整块', o.name, '各款', whole(o, g, col, kinds, rng), flush=True)
            print('边上', e.name, '面片、没挪的', edge(e, g, half), flush=True)
            for q in (o, e):
                q['复核'] = f'{VERSION}：草叶铺满到草块边，去掉 1 m 方格线'
    old = bpy.data.collections[OLD]
    gone = {o.name for o in old.objects}
    for o in list(old.objects):
        bpy.data.objects.remove(o)
    bpy.data.collections.remove(old)
    assert {o.name for o in bpy.data.objects if o.library is None} == (local-gone) | {o.name for o in col.objects}
    s.name, s['版本'], s['底本'] = f'植被 {VERSION}', f'植被 {VERSION}', SRC.name
    for l in bpy.data.libraries:
        l.filepath = bpy.path.relpath(bpy.path.abspath(l.filepath), start=str(OUT.parent)).replace('\\', '/')
    bpy.ops.wm.save_as_mainfile(filepath=str(OUT), compress=True)
    print('SAVED', OUT, round(OUT.stat().st_size/1e6, 1), 'MB')


if __name__ == '__main__':
    main()
