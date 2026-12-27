"""One .blend per plant in models/vegetation/plants: writing, reading and fingerprints.

Split the old single file (done once, 2026-12-27) and compare every plant with it:
    blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P scripts/vegetation_files.py -- split <Vegetation_Assets.blend>
"""
import hashlib
import json
from pathlib import Path
import sys

import bpy
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
PACK = ROOT/'models/vegetation'
PLANTS = PACK/'plants'


def names(name):
    return [f'ZB_{name}_LOD{i}' for i in (0, 1)]


def load(path, cols):
    """Append collections. Their asset marks and catalogs come along."""
    with bpy.data.libraries.load(str(path), link=False, clear_asset_data=False) as (src, dst):
        missing = set(cols)-set(src.collections)
        if missing:
            raise KeyError(f'{path}: {missing}')
        dst.collections = list(cols)
    for lib in list(bpy.data.libraries):
        bpy.data.libraries.remove(lib)
    return [bpy.data.collections[c] for c in cols]


def fresh():
    bpy.ops.wm.read_factory_settings(use_empty=True); bpy.context.preferences.filepaths.save_version = 0
    sc = bpy.context.scene; sc.name = '植物'; sc.unit_settings.system = 'METRIC'; return sc


def save(name, source, target):
    """Move one plant from source into its own file: LOD0 in view, LOD1 switched off in this file's view layer only."""
    sc = fresh(); cols = load(source, names(name))
    for c in cols:
        sc.collection.children.link(c)
    bpy.context.view_layer.layer_collection.children[cols[1].name].exclude = True
    bpy.data.orphans_purge(do_recursive=True); target.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(target), compress=True)


def digest(col):
    """Everything that makes the plant what it is: geometry, colours, normals, materials, texture bytes, notes and asset data."""
    h = hashlib.sha256(); add = lambda *a: [h.update(repr(x).encode()) for x in a]
    d = col.asset_data; add(col.name, d.description, d.author, d.catalog_id, sorted(t.name for t in d.tags))
    for o in sorted(col.objects, key=lambda o: o.name):
        me = o.data; add(o.name, me.name, [tuple(r) for r in o.matrix_world], sorted((k, str(v)) for k, v in o.items()))
        for seq, attr, n, t in ((me.vertices, 'co', 3, 'f'), (me.loops, 'vertex_index', 1, 'i'), (me.polygons, 'material_index', 1, 'i'), (me.polygons, 'loop_start', 1, 'i'),
                                (me.corner_normals, 'vector', 3, 'f'), (me.uv_layers.active.data, 'uv', 2, 'f'), (me.color_attributes['Color'].data, 'color', 4, 'f')):
            a = np.empty(n*len(seq), np.float32 if t == 'f' else np.int32); seq.foreach_get(attr, a); h.update(a.tobytes())
        for m in me.materials:
            add(m.name, m.use_backface_culling)
            for x in sorted(m.node_tree.nodes, key=lambda x: x.name):
                add(x.name, x.type, [(s.name, tuple(s.default_value) if hasattr(s.default_value, '__len__') else s.default_value) for s in x.inputs if hasattr(s, 'default_value')])
                if x.type == 'TEX_IMAGE':
                    add(x.image.name, x.image.colorspace_settings.name, x.image.alpha_mode, tuple(x.image.size)); h.update(x.image.packed_file.data)
            add(sorted((l.from_node.name, l.from_socket.name, l.to_node.name, l.to_socket.identifier) for l in m.node_tree.links))
    return h.hexdigest()


def split(big, write=True):
    index = json.loads((PACK/'index.json').read_text(encoding='utf-8')); bpy.ops.wm.open_mainfile(filepath=str(big)); index = [r for r in index if names(r['name'])[0] in bpy.data.collections]; want = {c: digest(bpy.data.collections[c]) for r in index for c in names(r['name'])}
    bad = []
    for r in index if write else ():
        save(r['name'], big, PLANTS/f"{r['file']}.blend")
    for r in index:
        p = PLANTS/f"{r['file']}.blend"; bpy.ops.wm.open_mainfile(filepath=str(p))
        cols = sorted(c.name for c in bpy.data.collections); same = cols == names(r['name']) and all(digest(bpy.data.collections[c]) == want[c] for c in cols)
        clean = not bpy.data.libraries and all(im.packed_file for im in bpy.data.images if im.source != 'VIEWER')
        if not (same and clean):
            bad.append(r['name'])
        print(f"{'一致' if same and clean else '不一致'} {r['file']} {p.stat().st_size/1e6:.2f} MB", flush=True)
    print('文件', len(index), '不一致', len(bad), bad, f"合计 {sum(p.stat().st_size for p in PLANTS.glob('*.blend'))/1e6:.1f} MB")
    if bad:
        raise SystemExit(1)


if __name__ == '__main__':
    args = sys.argv[sys.argv.index('--')+1:]
    split(Path(args[1]).resolve(), args[0] == 'split')      # "compare" only compares
