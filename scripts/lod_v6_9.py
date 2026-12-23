"""Light meshes for repeated parts, made part by part from the detailed ones.

blender -b ... -P scripts/lod_v6_9.py -- light [V6_9_1] out.blend     copy of STREAM (V6_9 unless named) for distant views, every heavy repeat on LOD2

reduce() drops details below a size limit, turns nearly rectangular parts (cylinders are not) into plain boxes and thins the rest.
Flat picture faces (screens, plates) are kept as they are. Curved ones (perforated shell) are thinned with their own UV,
and single key caps count as details.
"""
from collections import Counter
from pathlib import Path
import sys

import bmesh
import bpy
from mathutils import Vector
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from buried_v6_9 import parts
from stream_v6_8_1 import data, project, read, unfold

LEVEL = {1: dict(drop=.012, box=.80, keep=.45, least=24), 2: dict(drop=.045, box=.82, keep=.14, least=22)}


def triangles(m):
    m.calc_loop_triangles()
    return len(m.loop_triangles)


def reduce(src, level, name):
    k = dict(LEVEL[level])
    pieces = parts(src)
    if len(src.loops)-2*len(src.polygons) < 1100 and len(pieces) < 12:  # a few round shells need relatively more to keep their outline
        k.update(least=44, rod=.2)
    pos = data(src.vertices, 'co', 3, np.float32).astype(float)
    pictured = {i for i, m in enumerate(src.materials) if m and any(n.type == 'TEX_IMAGE' for n in m.node_tree.nodes)
                and not any(n.type == 'UVMAP' and n.uv_map == 'V64_Surface' for n in m.node_tree.nodes)}
    bm = bmesh.new()
    bm.from_mesh(src)
    bm.faces.ensure_lookup_table()
    whole = np.ptp(pos, 0).max()
    doomed, boxes, thin, kept = [], [], [], []
    for faces in pieces:
        fs = [bm.faces[i] for i in faces]
        vs = {v for f in fs for v in f.verts}
        p = np.array([v.co for v in vs])
        lo, hi = p.min(0), p.max(0)
        size = np.sort(hi-lo)[::-1]
        slot = Counter(f.material_index for f in fs).most_common(1)[0][0]
        if any(f.material_index in pictured for f in fs) and size[0] >= k['drop'] and len(fs) < 100:
            kept += fs
        elif size[0] < k['drop'] or size[1] < k['drop']*.35 and size[0] < whole*k.get('rod', .4):
            doomed += vs
        else:
            vol = 0.
            for f in fs:
                a = f.verts[0].co
                for i in range(1, len(f.verts)-1):
                    vol += a.dot(f.verts[i].co.cross(f.verts[i+1].co))/6
            full = float(np.prod(np.maximum(hi-lo, 1e-5)))
            if abs(vol)/full > k['box']:
                boxes.append((lo, hi, slot))
                doomed += vs
            else:
                thin.append((fs, sum(len(f.verts)-2 for f in fs)))
    # The thinned parts go through Decimate on their own, joined again afterwards.
    rest = {v for fs, _ in thin for f in fs for v in f.verts}
    still = {v for f in kept for v in f.verts}
    def cut(vertices):
        b = bm.copy()
        b.verts.ensure_lookup_table()
        ids = {v.index for v in vertices}
        bmesh.ops.delete(b, geom=[v for v in b.verts if v.index not in ids], context='VERTS')
        return b
    bm.verts.index_update()
    out = cut(still)
    if rest:
        m = bpy.data.meshes.new('tmp')
        b = cut(rest)
        b.to_mesh(m)
        b.free()
        o = bpy.data.objects.new('tmp', m)
        bpy.context.scene.collection.objects.link(o)
        d = o.modifiers.new('d', 'DECIMATE')
        d.ratio = max(k['keep'], min(1, k['least']*len(thin)/max(1, sum(n for _, n in thin))))
        bpy.context.view_layer.update()
        t = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get()))
        out.from_mesh(t)
        bpy.data.objects.remove(o)
        bpy.data.meshes.remove(m)
        bpy.data.meshes.remove(t)
    for lo, hi, slot in boxes:
        v = [out.verts.new((x, y, z)) for z in (lo[2], hi[2]) for x, y in ((lo[0], lo[1]), (hi[0], lo[1]), (hi[0], hi[1]), (lo[0], hi[1]))]
        for q in ((3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)):
            out.faces.new([v[i] for i in q]).material_index = slot
    bm.free()
    bmesh.ops.dissolve_degenerate(out, edges=out.edges, dist=1e-6)
    seen, twice = set(), []
    for f in out.faces:                                       # thinning can fold a thin part onto itself
        key = frozenset(f.verts)
        twice += [f] if key in seen else []
        seen.add(key)
    bmesh.ops.delete(out, geom=twice, context='FACES')
    bmesh.ops.split_edges(out, edges=[e for e in out.edges if len(e.link_faces) > 2 or len(e.link_faces) == 2 and not e.is_contiguous])
    bmesh.ops.delete(out, geom=[v for v in out.verts if not v.link_faces], context='VERTS')
    bmesh.ops.triangulate(out, faces=[f for f in out.faces if len(f.verts) > 3])
    m = bpy.data.meshes.new(name)
    out.to_mesh(m)
    out.free()
    m.validate()
    for q in src.materials:
        m.materials.append(q)
    keep = m.uv_layers.get('V64_Surface')
    if keep:
        m.uv_layers.remove(keep)
    project(m)
    m.calc_loop_triangles()
    unfold(m)
    m.update()
    m['精度'], m['来源网格'] = f'LOD{level}', src.name
    return m


def lighten(s, limit=200, heavy=4000):
    """Swap every repeated mesh over `limit` triangles whose copies add up to more than `heavy`."""
    use = Counter(o.data for o in s.objects if o.type == 'MESH')
    n = 0
    for m, c in list(use.items()):
        t = triangles(m)
        if t < limit or t*c < heavy or c < 2:
            continue
        q = reduce(m, 2, m.name.removesuffix('_LOD0').removesuffix('_LOD1')+'_LOD2')
        if triangles(q) < t*.8:
            for o in s.objects:
                if o.type == 'MESH' and o.data == m:
                    o.data = q
            n += 1
        else:
            bpy.data.meshes.remove(q)
    return n


if __name__ == '__main__':
    from stream_v6_9 import NEW
    args = sys.argv[sys.argv.index('light')+1:]
    s = read('STREAM', args[0] if len(args) > 1 else NEW)
    total = lambda: sum(triangles(o.data) for o in s.objects if o.type == 'MESH')
    a = total()
    n = lighten(s)
    bpy.context.view_layer.update()
    b = total()
    bpy.ops.wm.save_as_mainfile(filepath=sys.argv[-1], compress=True)
    print('LIGHT', n, 'meshes;', a, '->', b, 'triangles', flush=True)
