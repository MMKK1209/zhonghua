"""V6.9 asset library, light versions and exchange files.

blender -b ... -P scripts/kit_v6_9.py -- build     models/blender/STREAM_Modules_V6_9.blend from the V6.8.1 library and STREAM_V6_9
blender -b ... -P scripts/kit_v6_9.py -- export    models/export/V6_9: one .gltf per asset, shared maps, placements.csv
blender -b ... -P scripts/kit_v6_9.py -- check     reads everything back
"""
from collections import Counter
import csv
import json
from math import pi
from pathlib import Path
import re
import sys

import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from lod_v6_9 import reduce, triangles
from stream_v6_8_1 import KIT, UV, path, read
from stream_v6_9 import NEW, ROOT
from tidy_v6_9 import KEY, base, rename, unique

DEST = path(KIT, NEW)
EXPORT = ROOT/'models'/'export'/NEW
TEXTURES = ROOT/'models'/'textures'/NEW
# name, object in the building, place in the library, insertion point
FITTINGS = [
    ('教室标语', '_标语', (-4, -8, 1), '白板背面底中，5.4 m 白板上方'), ('国旗', '_国旗', (-1, -8, 1), '同白板背面底中'),
    ('壁挂音箱', '_音箱左', (.6, -8, 1.5), '背面中心'), ('教室副屏', '_副屏', (2, -8, 1.5), '背面中心'),
    ('插座面板', '_插座', (3.6, -8, 1.2), '背面中心'), ('墙面配电箱', '_配电箱', (4.6, -8, 1.4), '背面中心'),
    ('标语牌', '_标语牌', (5.6, -8, 1.7), '背面中心'), ('低位疏散标志', '_低位疏散标志01', (6.6, -8, .42), '背面中心'),
    ('门顶疏散标志', '_门顶疏散标志', (7.4, -8, 2.6), '背面中心'), ('自动消防水炮', 'ST_4F_中庭_自动消防水炮', (8.6, -8, 2), '两处中点，展示用')]
PLATES = ('专业教室', '实验室', '阶梯教室', '图书馆', '辅助用房', '卫生间', '楼梯间')
LIGHT = ('课椅', '课桌', '多媒体讲台', '组合白板', 'D21平开门', 'D31双扇门', '万向抽气罩', '钟形灯', '回廊筒灯')


def bounds(objects):
    p = [o.matrix_world@v.co for o in objects if o.type == 'MESH' for v in o.data.vertices]
    return [Vector([f(q[i] for q in p) for i in range(3)]) for f in (min, max)]


def register(g, note, source, spot):
    bpy.context.scene.collection.children.link(g)
    g.instance_offset = spot
    g.asset_mark()
    g.asset_data.description = note
    g['插入点与用途'], g['来源'] = note, source
    bpy.context.view_layer.update()
    lo, hi = bounds(g.objects)
    g['尺寸 m'] = [round(v, 5) for v in hi-lo]
    g['三角面'] = sum(triangles(o.data) for o in g.objects if o.type == 'MESH')


def build():
    bpy.ops.wm.open_mainfile(filepath=str(path(KIT, 'V6_8_1')), use_scripts=False)
    with (ROOT/'previews'/NEW/'names.csv').open(encoding='utf-8-sig', newline='') as f:
        known = {(a, b): c for a, b, c in list(csv.reader(f))[1:]}
    table = {}
    for kind, lead in (('collections', 'ST_'), ('objects', 'ST_'), ('meshes', 'ME_')):
        table[kind] = unique([(x.name, lead+base(x.name)) for x in sorted(getattr(bpy.data, kind), key=lambda x: x.name)])
    names = [(m.name, known.get(('materials', m.name)) or f"ST_{m.get('V681 类别', '专项')}_{base(m.name)}")
             for m in sorted(bpy.data.materials, key=lambda m: m.name)]
    table['materials'] = unique(names)
    rename(table)
    s = bpy.context.scene
    s.name = 'STREAM | V6.9 构件库'

    have = {m.name for m in bpy.data.materials}
    src = path('STREAM', NEW)
    with bpy.data.libraries.load(str(src), link=False) as (a, b):
        picks = []
        for name, tail, *_ in FITTINGS:
            picks.append(next(n for n in sorted(a.objects) if n.endswith(tail) and n.startswith('ST_')))
        b.objects = picks
        b.meshes = ['ME_门牌_'+t for t in PLATES if 'ME_门牌_'+t in a.meshes]
    def settle(m):
        """Point at the library's own copy of a shared material."""
        for i, q in enumerate(m.materials):
            stem = re.sub(r'\.\d{3}$', '', q.name)
            if q.name != stem and stem in have:
                m.materials[i] = bpy.data.materials[stem]
    for o, (name, _, spot, note) in zip(b.objects, FITTINGS, strict=True):
        g = bpy.data.collections.new('ST_'+name)
        g.objects.link(o)
        o.parent = None
        settle(o.data)
        o.matrix_world = Matrix.Translation(spot)
        o.name = 'ST_构件_'+name
        register(g, note+'，正面朝 −Y。依据见对象属性', src.name, spot)
    for i, m in enumerate(b.meshes):
        text = m.name.split('_')[-1]
        spot = (9.6+.3*(i % 4), -8, 1.6-.2*(i//4))
        g = bpy.data.collections.new('ST_门牌_'+text)
        o = bpy.data.objects.new('ST_构件_门牌_'+text, m)
        settle(m)
        for k in ('依据', '可信度', '未核实'):
            o[k] = dict(依据='四层门扇小牌照片', 可信度='大小按照片估读，文字按平面用途', 未核实='牌面文字和房间编号')[k]
        g.objects.link(o)
        register(g, '背面中心，贴门扇。文字可在「ST_房间标识」贴图中更换', src.name, spot)
        o.location = spot
        bpy.context.view_layer.update()

    bpy.context.view_layer.update()
    for g in [c for c in bpy.data.collections if c.asset_data]:  # sizes from the vertices, some earlier ones came from a cached box
        lo, hi = bounds(g.objects)
        g['尺寸 m'] = [round(v, 5) for v in hi-lo]
    for i, name in enumerate(LIGHT):                          # one static mesh per asset, insertion point at the origin
        g = next(c for c in bpy.data.collections if c.asset_data and c.name.replace('_', '').startswith('ST'+name) and 'LOD' not in c.name)
        full = [o for o in g.objects if o.type == 'MESH']
        pieces = []
        for o in full:
            m = o.data.copy()
            m.transform(Matrix.Translation(-Vector(g.instance_offset))@o.matrix_world)
            if o.matrix_world.determinant() < 0:
                m.flip_normals()
            t = bpy.data.objects.new('tmp', m)
            s.collection.objects.link(t)
            pieces.append(t)
        for o in bpy.context.selected_objects:
            o.select_set(False)
        for t in pieces:
            t.select_set(True)
        bpy.context.view_layer.objects.active = pieces[0]
        if len(pieces) > 1:
            bpy.ops.object.join()
        t = bpy.context.view_layer.objects.active
        light = reduce(t.data, 2, f'ME_{name}_LOD2')
        old = t.data
        bpy.data.objects.remove(t)
        bpy.data.meshes.remove(old)
        q = bpy.data.collections.new(f'ST_{name}_LOD2')
        o = bpy.data.objects.new(f'ST_构件_{name}_LOD2', light)
        q.objects.link(o)
        spot = (-6+1.8*i if i < 2 else -6+2.6*i, -12, 0)
        o.location = spot
        register(q, f'远景网格，静态。插入点同「{g.name}」，由其逐件降面', g.name, spot)
        q['近景三角面'] = sum(triangles(x.data) for x in full)
        print('LOD', name, q['近景三角面'], '->', q['三角面'], flush=True)
    for m in list(bpy.data.materials):
        if not m.users:
            bpy.data.materials.remove(m)
    bpy.ops.outliner.orphans_purge(do_recursive=True)
    t = bpy.data.texts.new('V6.9 | 构件索引')
    for g in sorted((c for c in bpy.data.collections if c.asset_data), key=lambda c: c.name):
        t.write(f"{g.name} / {' × '.join(f'{v:.3f}' for v in g['尺寸 m'])} m / {sum(triangles(o.data) for o in g.objects if o.type == 'MESH')} 三角面 / {g['插入点与用途']}\n")
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(DEST), compress=True)
    thumbs()


def thumbs():
    """Preview pictures for the assets that have none yet."""
    from stream_v6_4 import render_setup
    s = bpy.context.scene
    todo = [g for g in bpy.data.collections if g.asset_data and not (g.preview and min(g.preview.image_size) > 0)]
    s.render.engine = 'CYCLES'
    render_setup(s)
    s.render.resolution_x = s.render.resolution_y = 256
    s.render.resolution_percentage, s.cycles.samples, s.render.film_transparent = 100, 32, True
    s.world = bpy.data.worlds.new('Studio')
    s.world.color = (.30, .32, .35)
    cam = bpy.data.objects.new('Camera', bpy.data.cameras.new('Camera'))
    sun = bpy.data.objects.new('Sun', bpy.data.lights.new('Sun', 'SUN'))
    sun.data.energy, sun.rotation_euler = 3, (.9, .2, -.5)
    s.collection.objects.link(cam)
    s.collection.objects.link(sun)
    s.camera, cam.data.type = cam, 'ORTHO'
    tmp = Path(bpy.app.tempdir)
    files = {}
    everyone = [g for g in bpy.data.collections if g.asset_data]
    for i, g in enumerate(todo):
        for c in everyone:
            c.hide_render = c != g
        lo, hi = bounds(g.objects)
        axis = Vector((.45, -1, -.7 if '灯' in g.name or '抽气' in g.name else .35)).normalized()
        cam.location = (lo+hi)/2+axis*12
        cam.rotation_euler = axis.to_track_quat('Z', 'Y').to_euler()
        cam.data.ortho_scale = max((hi-lo).length*.92, .05)
        s.render.filepath = str(tmp/f'{i}.png')
        bpy.ops.render.render(write_still=True)
        files[g.name] = s.render.filepath
    bpy.ops.wm.open_mainfile(filepath=str(DEST), use_scripts=False)
    for name, file in files.items():
        with bpy.context.temp_override(id=bpy.data.collections[name]):
            assert bpy.ops.ed.lib_id_load_custom_preview(filepath=file) == {'FINISHED'}
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(DEST), compress=True)
    print('THUMBS', len(files), flush=True)


def portable(m, row, images):
    """Replace a node material by plain maps and factors that the exchange format can carry."""
    nt = m.node_tree
    nt.nodes.clear()
    new = lambda k, x, y: (lambda n: (setattr(n, 'location', (x, y)), n)[1])(nt.nodes.new('ShaderNode'+k))
    b, out = new('BsdfPrincipled', 0, 0), new('OutputMaterial', 350, 0)
    nt.links.new(b.outputs[0], out.inputs[0])
    b.inputs['Base Color'].default_value = (*row['color'], 1)
    b.inputs['Roughness'].default_value, b.inputs['Metallic'].default_value = min(1, row['roughness']), row['metallic']
    if row.get('blend') == 'glass':
        b.inputs['Alpha'].default_value = row['alpha']
        m.surface_render_method = 'BLENDED'
    def picture(file, scale, colour, y):
        im = images.get(file) or images.setdefault(file, bpy.data.images.load(str(TEXTURES/file)))
        im.colorspace_settings.name = 'sRGB' if colour else 'Non-Color'
        t, u = new('TexImage', -600, y), new('UVMap', -1000, y)
        t.image, u.uv_map = im, row['uv']
        source = u.outputs[0]
        if abs(scale-1) > 1e-6:
            p = new('Mapping', -800, y)
            p.inputs['Scale'].default_value = (scale, scale, 1)
            nt.links.new(source, p.inputs[0])
            source = p.outputs[0]
        nt.links.new(source, t.inputs[0])
        return t.outputs[0]
    if 'base_map' in row:
        c = picture(row['base_map'], row.get('base_scale', row['scale']), True, 300)
        nt.links.new(c, b.inputs['Base Color'])
        if row.get('emission_strength'):
            nt.links.new(c, b.inputs['Emission Color'])
    if row.get('emission_strength'):
        b.inputs['Emission Strength'].default_value = row['emission_strength']
        if 'base_map' not in row:
            b.inputs['Emission Color'].default_value = (*row['emission'], 1)
    if 'orm_map' in row:
        sep = new('SeparateColor', -300, 0)
        nt.links.new(picture(row['orm_map'], row['scale'], False, 0), sep.inputs[0])
        for channel, key in ((1, 'Roughness'), (2, 'Metallic')):
            k = new('Math', -140, -80*channel)
            k.operation = 'MULTIPLY'
            k.inputs[1].default_value = min(1, row['roughness']) if channel == 1 else row['metallic']
            nt.links.new(sep.outputs[channel], k.inputs[0])
            nt.links.new(k.outputs[0], b.inputs[key])
    if 'normal_map' in row:
        n = new('NormalMap', -250, -350)
        n.uv_map = row['uv']
        nt.links.new(picture(row['normal_map'], row['scale'], False, -350), n.inputs['Color'])
        nt.links.new(n.outputs[0], b.inputs['Normal'])


def export():
    EXPORT.mkdir(parents=True, exist_ok=True)
    for f in EXPORT.glob('*'):
        assert f.suffix in ('.gltf', '.bin', '.csv', '.json'), f
        f.unlink()
    # Placements of every repeated part first, from the building.
    s = read('STREAM', NEW)
    use = Counter(o.data.name for o in s.objects if o.type == 'MESH')
    rows = []
    for o in sorted((o for o in s.objects if o.type == 'MESH' and use[o.data.name] > 1 and o.name.startswith('ST_')), key=lambda o: (o.data.name, o.name)):
        p, q, k = o.matrix_world.decompose()
        rows.append([o.data.name, o.name, *(round(v, 4) for v in p), *(round(v, 6) for v in q), *(round(v, 4) for v in k)])
    with (EXPORT/'placements.csv').open('w', encoding='utf-8-sig', newline='') as f:
        w = csv.writer(f, lineterminator='\n')
        w.writerow(['mesh', 'object', 'x_m', 'y_m', 'z_m', 'qw', 'qx', 'qy', 'qz', 'sx', 'sy', 'sz'])
        w.writerows(rows)
    bpy.ops.wm.open_mainfile(filepath=str(DEST), use_scripts=False)
    table = json.loads((TEXTURES/'materials.json').read_text(encoding='utf8'))['materials']
    images = {}
    for m in bpy.data.materials:
        row = table.get(m.name)
        assert row, ('no maps for', m.name)
        portable(m, row, images)
    s = bpy.context.scene
    index = {}
    for g in sorted((c for c in bpy.data.collections if c.asset_data), key=lambda c: c.name):
        shift = Matrix.Translation(-Vector(g.instance_offset))
        for o in bpy.context.selected_objects:
            o.select_set(False)
        moved = []
        for o in g.objects:
            if not o.parent:
                moved.append((o, o.matrix_world.copy()))
                o.matrix_world = shift@o.matrix_world
            o.select_set(True)
        bpy.context.view_layer.update()
        file = EXPORT/(g.name+'.gltf')
        bpy.ops.export_scene.gltf(filepath=str(file), export_format='GLTF_SEPARATE', use_selection=True, export_keep_originals=True,
                                  export_apply=False, export_animations=False, export_extras=True, export_tangents=False, export_yup=True)
        for o, m in moved:
            o.matrix_world = m
        index[g.name] = dict(triangles=sum(triangles(o.data) for o in g.objects if o.type == 'MESH'), size_m=list(g['尺寸 m']), pivot=g['插入点与用途'])
    (EXPORT/'index.json').write_text(json.dumps(index, ensure_ascii=False, indent=1)+'\n', encoding='utf8')
    print('EXPORT', len(index), 'assets', len(rows), 'placements', round(sum(f.stat().st_size for f in EXPORT.iterdir())/1e6, 1), 'MB', flush=True)


def check():
    bpy.ops.wm.open_mainfile(filepath=str(DEST), use_scripts=False)
    groups = [g for g in bpy.data.collections if g.asset_data]
    assert not bpy.data.libraries and len(groups) == 27+len(FITTINGS)+len(PLATES)+len(LIGHT), len(groups)
    assert all(im.packed_file for im in bpy.data.images if im.source == 'FILE' and im.users), [im.name for im in bpy.data.images if not im.packed_file]
    assert not [x.name for k in ('collections', 'objects', 'materials', 'meshes') for x in getattr(bpy.data, k) if re.search(r'V\d|\.\d{3}$|白模', x.name)]
    for g in groups:
        assert g.preview and min(g.preview.image_size) > 0, g.name
        lo, hi = bounds(g.objects)
        assert (hi-lo-Vector(g['尺寸 m'])).length < 3e-5, (g.name, list(hi-lo), list(g['尺寸 m']))
        for o in g.objects:
            if o.animation_data:
                assert all(f.driver.is_valid and all(v.targets[0].id in list(g.objects) for v in f.driver.variables) for f in o.animation_data.drivers), o.name
            if o.type == 'MESH':
                assert UV in o.data.uv_layers and all(q for q in o.data.materials), o.name
    for name in LIGHT:
        q = bpy.data.collections[f'ST_{name}_LOD2']
        full = bpy.data.collections[q['来源']]
        a, b = q['尺寸 m'], full['尺寸 m']
        ratio = q['三角面']/q['近景三角面']
        assert all(abs(x-y) < max(.03, y*.06) for x, y in zip(a, b)), (name, list(a), list(b))
        assert ratio < .4, (name, ratio)
    for key, turn in (('D21平开门', 1), ('D31双扇门', 2)):
        g = next(c for c in groups if c.name.replace('_', '').startswith('ST'+key) and 'LOD' not in c.name)
        frame = next(o for o in g.objects if o.name.endswith('门套'))
        leaves = [o for o in g.objects if o.name.endswith('门扇')]
        assert len(leaves) == turn
        for i in range(13):
            frame['开度'] = i/12
            frame.update_tag()
            bpy.context.view_layer.update()
            assert all(abs(abs(o.rotation_euler.z)-pi*i/24) < 1e-5 for o in leaves), (key, i)
    print('PASS library', len(groups), 'assets,', sum(1 for m in bpy.data.materials), 'materials', flush=True)

    index = json.loads((EXPORT/'index.json').read_text(encoding='utf8'))
    assert set(index) == {g.name for g in groups}
    seen = set()
    for name, row in index.items():
        d = json.loads((EXPORT/(name+'.gltf')).read_text(encoding='utf8'))
        n = sum(d['accessors'][p['indices']]['count']//3 for node in d['nodes'] if 'mesh' in node for p in d['meshes'][node['mesh']]['primitives'])
        assert n == row['triangles'], (name, n, row['triangles'])
        for u in [i['uri'] for i in d.get('images', [])]+[b['uri'] for b in d['buffers']]:
            from urllib.parse import unquote
            f = (EXPORT/unquote(u)).resolve()
            assert f.exists() and ROOT.resolve() in f.parents and ':' not in u, (name, u)
            seen.add(f)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    for name in ('ST_课椅_LOD2', 'ST_教室副屏', 'ST_门牌_专业教室'):
        bpy.ops.object.select_all(action='SELECT')
        bpy.ops.object.delete()
        bpy.ops.import_scene.gltf(filepath=str(EXPORT/(name+'.gltf')))
        bpy.context.view_layer.update()
        lo, hi = bounds(bpy.context.scene.objects)
        assert (hi-lo-Vector(index[name]['size_m'])).length < 1e-3, (name, hi-lo)
    print('PASS exchange files', len(index), 'assets,', len(seen), 'linked files, three read back at true size', flush=True)


if __name__ == '__main__':
    {'build': build, 'export': export, 'check': check}[sys.argv[-1]]()
