"""Read-only model audit. Report source topology separately from repeated instances."""
from collections import Counter
from pathlib import Path
from hashlib import sha256
import json
import sys
import bpy
import bmesh
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stream_v6_8_1 import FILES, KIT, OLD, NEW, UV, PITCH, path, read, data, signature
from surfaces_v6_8_1 import bsdf, family, ALIASES

OUT = Path(__file__).resolve().parents[1]/'previews/V6_8_1'


def materials():
    result = {}
    for m in bpy.data.materials:
        bs = bsdf(m)
        nodes = m.node_tree.nodes
        result[m.name] = dict(
            category=m.get('V681 类别', family(m.name)), slots=m.users, asset=bool(m.asset_data),
            mapping=m.get('映射说明', [n.uv_map for n in nodes if n.type == 'UVMAP'] or '原图或节点'),
            images=[n.image.name for n in nodes if n.type == 'TEX_IMAGE'],
            normal=bs.inputs['Normal'].is_linked,
            procedural=[n.type for n in nodes if n.type in ('TEX_NOISE','TEX_BRICK')],
            **{k:round(bs.inputs[k].default_value, 5) for k in
               ('Roughness','Metallic','Transmission Weight','IOR','Emission Strength')})
    return result


def images():
    result = {}
    for im in bpy.data.images:
        assert im.packed_file and min(im.size)>0, im.name
        result[im.name] = dict(size=im.size[:], space=im.colorspace_settings.name,
                               bytes=im.packed_file.size, sha256=sha256(im.packed_file.data).hexdigest())
    return result


def metrics(mesh, stats, notes):
    bm = bmesh.new()
    bm.from_mesh(mesh)
    defects = dict(loose=sum(e.is_wire for e in bm.edges), boundary=sum(e.is_boundary for e in bm.edges),
                   multiple=sum(len(e.link_faces)>2 for e in bm.edges),
                   winding=sum(e.is_manifold and not e.is_contiguous for e in bm.edges),
                   zero=sum(f.calc_area()<1e-12 for f in bm.faces))
    if not defects['boundary'] and not defects['multiple']:
        defects['negative_volume'] = int(bm.calc_volume(signed=True)<-1e-10)
    bm.free()
    # Canonical local-space vertex sets catch duplicate faces with different indices.
    pos = data(mesh.vertices,'co',3,np.float32)
    assert np.isfinite(pos).all()
    verts = [tuple(p) for p in pos.tolist()]
    faces = {}
    same = []
    for p in mesh.polygons:
        key = tuple(sorted(verts[i] for i in p.vertices))
        if key in faces:
            other = faces[key]
            if p.normal.dot(other.normal) > -.9999:
                same.append((other.index,p.index))
        faces[key] = p
    defects['non_opposed'] = len(same)
    defects['coincident'] = len(mesh.polygons)-len(faces)
    if any(defects.values()):
        notes[mesh.name] = {k:v for k,v in defects.items() if v}
    if same:
        notes[mesh.name]['review_faces'] = same
    stats.update(defects)
    if UV not in mesh.uv_layers:
        stats['missing_UV'] += 1
        return
    uv = data(mesh.uv_layers[UV].data, 'uv', 2, np.float32).astype(float)*PITCH
    assert np.isfinite(uv).all()
    ids = data(mesh.loops,'vertex_index').ravel()
    points = pos[ids].astype(float)
    start = data(mesh.polygons, 'loop_start').ravel()
    nxt = np.arange(len(ids))+1
    nxt[np.roll(start,-1)-1] = start
    length = np.linalg.norm(points-points[nxt], axis=1)
    delta = abs(np.linalg.norm(uv-uv[nxt], axis=1)-length)
    bad = np.count_nonzero(delta>np.maximum(.000025, length*.004))
    stats['UV_edges'] += len(ids)
    if bad:
        notes.setdefault(mesh.name,{})['UV_outliers'] = int(bad)
        stats['UV_outliers'] += int(bad)


def transform(o):
    return tuple(round(float(x),6) for row in o.matrix_world for x in row)


def snapshot(stem, ver, names):
    s = read(stem, ver)
    current = ver == NEW
    objects = [o for o in bpy.data.objects if o.type == 'MESH']
    active = [o for o in objects if (names is None or o.name in names) and not o.name.startswith('GEO-摄影台')]
    active_meshes = {o.data for o in active}
    available = set(bpy.data.materials.keys())
    stats = Counter()
    notes, detail, shape, original = {}, {}, {}, {}
    for m in bpy.data.meshes:
        shape[m] = signature(m, True)
        detail[m] = signature(m)
        slots = [x.name if x else '' for x in m.materials]
        assigned = data(m.polygons, 'material_index').ravel()
        original[m] = tuple((int(i), slots[i].removeprefix('MAT_STREAM_') if current else
                            ALIASES.get(slots[i],slots[i]) if ALIASES.get(slots[i]) in available else slots[i])
                            for i in np.unique(assigned) if i<len(slots))
        if m in active_meshes:
            stats['unused_slots'] += len(slots)-len(original[m])
            metrics(m, stats, notes)
            if current:
                assert UV in m.uv_layers, m.name
                for x in m.materials:
                    for node in x.node_tree.nodes:
                        if node.type == 'UVMAP':
                            assert node.uv_map in m.uv_layers, (m.name, x.name)
    if current:
        for key in ('UV_outliers', 'missing_UV', 'loose', 'multiple', 'winding', 'zero', 'negative_volume'):
            stats.setdefault(key,0)
            assert not stats[key], (stem,key,stats[key],list(notes.items())[:4])
        assert all(np.allclose(tuple(o.matrix_world.to_scale()), 1, atol=1e-5) for o in active)
    stats['duplicates'] = len(active_meshes)-len({detail[m] for m in active_meshes})
    stats['hidden_render'] = sum(o.hide_render for o in active)
    stats['duplicate_placements'] = len(active)-len({(shape[o.data], transform(o)) for o in active})
    counts = dict(objects=len(objects), meshes=len(detail), materials=len(bpy.data.materials),
                  assets=sum(bool(m.asset_data) for m in bpy.data.materials),
                  collections=sum(bool(g.asset_data) for g in bpy.data.collections),
                  stored_faces=sum(len(m.polygons) for m in detail),
                  faces=sum(len(o.data.polygons) for o in objects),
                  triangles=sum(len(o.data.loops)-2*len(o.data.polygons) for o in objects),
                  bytes=path(stem,ver).stat().st_size)
    print(stem,ver,counts,stats,list(notes.items())[:10],flush=True)
    assignments = {m:sha256(data(m.polygons, 'material_index')).hexdigest() for m in detail}
    state = {o.name:(shape[o.data],assignments[o.data], transform(o), original[o.data], o.parent.name if o.parent else None,
                     tuple(mod.type for mod in o.modifiers), o.hide_render) for o in objects}
    pair = {o.name:(detail[o.data],transform(o)) for o in active}
    assert not bpy.data.libraries
    if current and stem != KIT:
        assert all(o.hide_render for o in s.objects if o.type=='LIGHT' and o.data.type!='SUN')
    return dict(counts=counts, scope=stats, findings=notes, materials=materials(), images=images()),state,pair


def main():
    OUT.mkdir(exist_ok=True, parents=True)
    report = {}
    ref = None
    for stem in FILES:
        scope = ref if stem=='Zhonghua_Yuhua' else None
        before,a,_ = snapshot(stem,OLD,scope)
        after,b,pair = snapshot(stem,NEW,scope)
        assert a==b, [(k,a[k],b.get(k)) for k in a if a[k]!=b.get(k)][:3]
        assert before['images']==after['images']
        assert before['counts']['faces']==after['counts']['faces']
        assert after['scope']['duplicates']==0
        if stem=='STREAM':
            ref = pair
        if scope:
            assert ref==pair, [k for k in ref if pair.get(k)!=ref[k]][:10]
            for name, values in report['STREAM'][NEW]['materials'].items():
                if name in after['materials'] and '摄影台' not in name:
                    other = after['materials'][name]
                    assert all(v==other[k] for k,v in values.items() if k!='slots'), name
        report[stem] = {OLD:before, NEW:after}
    (OUT/'audit.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    print('PASS: shape, placement, materials, image bytes and matching STREAM data',flush=True)


if __name__ == '__main__':
    main()
