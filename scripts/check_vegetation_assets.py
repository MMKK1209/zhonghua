"""Read the finished vegetation pack and its GLBs.

blender -b models/vegetation/Vegetation_Assets.blend --factory-startup --disable-autoexec --python-exit-code 1 -P scripts/check_vegetation_assets.py
"""
import json
import math
from pathlib import Path
import struct
import sys

import bpy
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import vegetation_assets as V

LIMIT = {'乔木': (35000, 6500), '灌木': (16000, 5000), '绿篱': (5000, 1600), '地被': (9000, 5500), '观赏草': (12000, 12), '草坪': (1300, 2),
         '垂枝': (3000, 300), '爬藤': (4000, 1200), '盆栽': (2500, 800), '屋顶': (1300, 2), '配件': (300, 150)}
index = json.loads((V.PACK/'index.json').read_text(encoding='utf-8'))
fail = []


def expect(ok, *what):
    if not ok:
        fail.append(' '.join(map(str, what))); print('FAIL', *what)


def arrays(me):
    co = np.empty(3*len(me.vertices), np.float32); me.vertices.foreach_get('co', co)
    vi = np.empty(len(me.loops), np.int32); me.loops.foreach_get('vertex_index', vi)
    nr = np.empty(3*len(me.loops), np.float32); me.corner_normals.foreach_get('vector', nr)
    uv = np.empty(2*len(me.loops), np.float32); me.uv_layers.active.data.foreach_get('uv', uv)
    return co.reshape(-1, 3), vi.reshape(-1, 3), nr.reshape(-1, 3, 3), uv


def glb(path):
    raw = path.read_bytes(); n = struct.unpack_from('<I', raw, 12)[0]; return json.loads(raw[20:20+n]), len(raw)


names = list(V.EVIDENCE)+list(V.OWN)
expect(sorted(r['name'] for r in index) == sorted(names) and len(set(names)) == len(names), 'index does not list the pack')
for row in index:
    kind = row['name'].split('_')[0]
    for i, lod in enumerate(row['lods']):
        tag = f"{row['name']}_LOD{i}"; col = bpy.data.collections.get('ZB_'+tag)
        expect(col and col.asset_data, tag, 'is not an asset')
        lo, hi, tris = [], [], 0
        for o in col.objects:
            me = o.data; expect(not me.validate(verbose=True), tag, 'invalid mesh')
            co, tri, nr, uv = arrays(me); tris += len(tri); lo.append(co.min(0)); hi.append(co.max(0))
            expect(len(co)*3 and np.isfinite(co).all() and np.isfinite(uv).all(), tag, 'bad numbers')
            face = np.cross(co[tri[:, 1]]-co[tri[:, 0]], co[tri[:, 2]]-co[tri[:, 0]]); area = np.linalg.norm(face, axis=1)/2
            expect(area.min() > 0, tag, 'zero-area face')
            against = ((face*nr.mean(1)).sum(1) < -1e-3*area).mean()
            expect(against < .02, tag, o.name, f'{against:.1%} of faces wound against their normals')
            expect(o.matrix_world.is_identity, tag, 'has a transform')
            expect(all(o.get(k) for k in ('依据', '可信度', '未核实', '来源')), tag, 'no evidence properties')
            expect('Color' in me.color_attributes and len(me.materials), tag, 'no colour or material')
        size = np.max(hi, 0)-np.min(lo, 0); base = float(np.min(lo, 0)[2])
        expect(base < 0 if kind == '垂枝' else -.12 < base < .06, tag, f'base at {base:.3f} m')
        expect(tris == lod['triangles'] and np.allclose(size, lod['size'], atol=.002), tag, 'differs from index.json', tris, size)
        expect(tris <= LIMIT[kind][i], tag, tris, 'triangles, limit', LIMIT[kind][i])
        want = V.RECIPES['plants'].get(row['name'], {}).get('fit')
        expect(not want or abs(hi[0][2]/want-1) < .1 or abs(np.max(hi, 0)[2]/want-1) < .1, tag, 'height', np.max(hi, 0)[2], 'wanted', want)
        doc, length = glb(V.PACK/lod['glb'])
        count = sum(doc['accessors'][p['indices']]['count']//3 for m in doc['meshes'] for p in m['primitives'])
        expect(count == tris, tag, 'GLB has', count, 'triangles, Blender', tris)
        expect(all('COLOR_0' in p['attributes'] and 'TEXCOORD_0' in p['attributes'] for m in doc['meshes'] for p in m['primitives']), tag, 'GLB attributes')
        expect(all('bufferView' in im for im in doc['images']), tag, 'GLB image is external')
        for m in doc['materials']:
            src = bpy.data.materials[m['name']]; leaf = not src.use_backface_culling
            expect(m.get('alphaMode', 'OPAQUE') == ('MASK' if leaf else 'OPAQUE') and bool(m.get('doubleSided')) == leaf, tag, m['name'], m.get('alphaMode'), m.get('doubleSided'))
        print(f'{tag}: {tris} tris, {size[0]:.2f} x {size[1]:.2f} x {np.max(hi, 0)[2]:.2f} m, GLB {length/1e6:.1f} MB')
# Straight hedges must meet: both ends of the shell share one outline.
for i in (0, 1):
    me = bpy.data.collections[f'ZB_绿篱_直段1m_LOD{i}'].objects[0].data; co, tri, _, _ = arrays(me)
    mi = np.empty(len(tri), np.int32); me.polygons.foreach_get('material_index', mi); s = np.unique(np.round(co[tri[mi == 1]].reshape(-1, 3), 4), axis=0)
    a, b = (s[np.abs(s[:, 0]-x) < .001][:, 1:] for x in (-.5, .5)); expect(len(a) > 5 and a.shape == b.shape and np.allclose(a, b, atol=.001), 'hedge ends differ', i)
expect(all(im.packed_file or im.source == 'VIEWER' for im in bpy.data.images), 'image not packed', [im.name for im in bpy.data.images if not im.packed_file])
expect(not bpy.data.libraries, 'linked library')
for name, r in V.RECIPES['plants'].items():
    for i in (0, 1) if 'white' in r else ():
        objs = {o.name.rsplit('_', 1)[1]: o for o in bpy.data.collections[f'ZB_{name}_LOD{i}'].objects}; co, _, _, _ = arrays(objs['刷白'].data)
        expect(abs(co[:, 2].max()-r['white']) < .01 and np.hypot(co[:, 0], co[:, 1]).max() < .6, name, i, 'whitewash', co.max(0))
print('images', len(bpy.data.images), 'materials', len(bpy.data.materials), 'assets', len(index))
if fail:
    raise SystemExit(f'{len(fail)} problems')
print('vegetation pack OK')
