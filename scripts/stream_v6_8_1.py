"""Build only new V6.8.1 files, always from V6.8. Run from Blender in background."""
from hashlib import sha256
from pathlib import Path
import sys

import bpy
import numpy as np
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stream_v6_8 import MODELS
from surfaces_v6_8_1 import ALIASES, SPLIT, UV, PITCH, finish

KIT = 'STREAM_Modules'
FILES = ('STREAM', 'Zhonghua_Yuhua', KIT)
OLD, NEW = 'V6_8', 'V6_8_1'


def path(stem, version):
    return MODELS/f'{stem}_{version}.blend'


def read(stem, version):
    bpy.ops.wm.open_mainfile(filepath=str(path(stem, version)), use_scripts=False)
    s = bpy.context.scene
    if stem != KIT:
        bpy.context.window.view_layer = s.view_layers['整楼']
        s.frame_set(1)
    bpy.context.view_layer.update()
    return s


def data(seq, key, n=1, dtype=np.int32):
    a = np.empty(len(seq)*n, dtype)
    seq.foreach_get(key, a)
    return a.reshape(-1, n)


def signature(mesh, geometry_only=False):
    # Exact match, including face boundaries, winding, sharp edges and all UV sets.
    h = sha256()
    for seq, key, n, dtype in [(mesh.vertices, 'co', 3, np.float32), (mesh.edges, 'vertices', 2, np.int32),
                               (mesh.loops, 'vertex_index', 1, np.int32), (mesh.loops, 'edge_index', 1, np.int32),
                               (mesh.polygons, 'loop_start', 1, np.int32), (mesh.polygons, 'use_smooth', 1, bool),
                               (mesh.edges, 'use_edge_sharp', 1, bool), (mesh.edges, 'use_seam', 1, bool)]:
        h.update(data(seq, key, n, dtype))
    if not geometry_only:
        h.update(data(mesh.polygons, 'material_index'))
        h.update(str([m.name if m else None for m in mesh.materials]).encode())
        h.update(str(mesh.uv_layers.active_index).encode())
        for layer in mesh.uv_layers:
            h.update(repr((layer.name, layer.active_render)).encode())
            h.update(data(layer.data, 'uv', 2, np.float32))
    return h.hexdigest()


def project(mesh):
    # A repeating layer, independent of decals, screen art and the old source UVs.
    if UV in mesh.uv_layers:
        return
    layer = mesh.uv_layers.new(name=UV, do_init=False)
    coords = np.empty((len(mesh.loops), 2), np.float32)
    for face in mesh.polygons:
        n = face.normal.normalized()
        u = Vector((-n.y, n.x, 0))
        if u.length < .00001:
            u = Vector((1, 0, 0))
        u.normalize()
        v = n.cross(u).normalized()
        for i in face.loop_indices:
            p = mesh.vertices[mesh.loops[i].vertex_index].co
            coords[i] = p.dot(u)/PITCH, p.dot(v)/PITCH
    layer.data.foreach_set('uv', coords.ravel())
    mesh.update()


def unfold(mesh):
    """For warped quads preserve both triangle metrics across Blender's actual diagonal."""
    layer = mesh.uv_layers[UV]
    coords = data(layer.data, 'uv', 2, np.float32).astype(float)*PITCH
    loops = data(mesh.loops, 'vertex_index').ravel()
    pts = data(mesh.vertices,'co',3,np.float32)[loops].astype(float)
    start = data(mesh.polygons,'loop_start').ravel()
    nxt = np.arange(len(loops))+1
    nxt[np.roll(start,-1)-1] = start
    length = np.linalg.norm(pts-pts[nxt],axis=1)
    errors = abs(np.linalg.norm(coords-coords[nxt],axis=1)-length)
    bad = np.flatnonzero(errors>np.maximum(.000025,length*.004))
    if not bad.size:
        return
    ids = set(np.searchsorted(start,bad,side='right')-1)
    triangles = {k:[] for k in ids}
    for t in mesh.loop_triangles:
        if t.polygon_index in ids:
            triangles[t.polygon_index].append(set(t.loops))
    for k,(a,b) in triangles.items():
        i,j = sorted(a & b)
        delta = pts[j]-pts[i]
        size = np.linalg.norm(delta)
        tangent = delta/size
        u = coords[j]-coords[i]
        u /= np.linalg.norm(u)
        v = np.array([-u[1],u[0]])
        coords[j] = coords[i]+size*u
        for q in a ^ b:
            sign = 1 if (coords[q]-coords[i])@v>=0 else -1
            d = pts[q]-pts[i]
            along = d@tangent
            coords[q] = coords[i]+along*u+sign*np.linalg.norm(d-along*tangent)*v
        for q in a | b:
            layer.data[q].uv = coords[q]/PITCH
    print('Unfolded',mesh.name,len(ids),flush=True)
    mesh.update()



def share(meshes):
    known = {}
    for mesh in meshes:
        if mesh.shape_keys or mesh.has_custom_normals or mesh.keys() or mesh.animation_data:
            continue
        assert all(a.name.startswith('.') or a.name in {'position','sharp_edge','sharp_face','material_index'}
                   or a.name in mesh.uv_layers for a in mesh.attributes)
        key = signature(mesh)
        if key in known:
            mesh.user_remap(known[key])
            bpy.data.meshes.remove(mesh)
        else:
            known[key] = mesh


def index():
    idx = bpy.data.texts.new('V6.8.1 | 材质索引')
    idx.write('资产名 / 类别 / 基准粗糙度 / 金属度 / 映射（实际重复长度）\n')
    for m in bpy.data.materials:
        if m.asset_data:
            idx.write(f"{m.name} / {m['V681 类别']} / {m.roughness:.3f} / {m.metallic:.3f} / {m['映射说明']}\n")
    bpy.data.texts['使用说明'].write('\nV6.8.1 所有网格含 V64_Surface。每单位 1.6 米，图案贴图保留原 UV。旧索引仅供追溯。\n')


def build(stem, selected):
    s = read(stem, OLD)
    kit = stem == KIT
    objects = [o for o in bpy.data.objects if o.type == 'MESH' and
               (kit or not o.name.startswith('GEO-摄影台')) and (selected is None or o.name in selected)]
    meshes = list(dict.fromkeys(o.data for o in objects))
    names = {o.name for o in objects}
    assert not set(meshes).intersection(o.data for o in bpy.data.objects if o.type == 'MESH' and o.name not in names)
    print('BUILD', stem, len(meshes), flush=True)
    mats = bpy.data.materials
    mapping = {}
    for mesh in meshes:
        for i, m in enumerate(mesh.materials):
            if m.name in SPLIT:
                if m.name not in mapping:
                    copy = m.copy()
                    copy.name = 'MAT_STREAM_'+m.name
                    mapping[m.name] = copy
                mesh.materials[i] = mapping[m.name]
            elif m.name in ALIASES and ALIASES[m.name] in mats and not m.asset_data:
                mesh.materials[i] = mats[ALIASES[m.name]]
    for m in list(mats):
        if not m.users:
            mats.remove(m)
    targets = {m for mesh in meshes for m in mesh.materials}
    if kit:
        targets.update(mats)
    for m in sorted(targets, key=lambda x:x.name):
        finish(m)
    for mesh in meshes:
        project(mesh)
        unfold(mesh)
    share(meshes)
    if kit:
        index()
    else:
        for o in s.objects:
            if o.type == 'LIGHT' and o.data.type != 'SUN':
                o.hide_render = True
    s.name = stem+' V6.8.1'
    s['版本'] = 'V6.8.1 | STREAM 全楼材质与重复网格整理'
    bpy.data.texts.new('关于模型 | V6.8.1').write(
        '建筑表面 V64_Surface 每单位 1.6 m，墙砖节点换算为 1.2 m。图案贴图与原有 UV 保留。\n'
        '中庭参考 V6.4，教室与门凹口参考 V6.7。参数与基层做法为推定。材质自定义属性含类别与映射。\n'
        '相同网格共享数据。编辑单件前先将数据独立化。保留既有开合控制和视图层。')
    s.render.filepath = '//../../previews/V6_8_1/'+stem+'_custom.png'
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(path(stem, NEW)), compress=True)
    print('SAVED', stem, len(bpy.data.meshes), len(mats), flush=True)
    return {o.name for o in objects}


if __name__ == '__main__':
    assert bpy.app.background
    selection = build('STREAM', None)
    build('Zhonghua_Yuhua', selection)
    build(KIT, None)
