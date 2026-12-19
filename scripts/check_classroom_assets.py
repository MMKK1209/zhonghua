"""Read the finished classroom pack and compare all eight GLBs in Blender."""
from pathlib import Path
import json
import math
import struct
import sys

import bmesh
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

sys.path.insert(0, str(Path(__file__).resolve().parent))
import classroom_assets as kit


def bounds(objects):
    points = [v.co for obj in objects for v in obj.data.vertices]
    return [(min(v[i] for v in points), max(v[i] for v in points)) for i in range(3)]


def check_mesh(obj):
    mesh = obj.data
    assert not mesh.validate(verbose=True), obj.name
    assert mesh.uv_layers.active and all(math.isfinite(c) for p in mesh.uv_layers.active.data for c in p.uv)
    bm = bmesh.new()
    bm.from_mesh(mesh)
    assert all(e.is_manifold and e.is_contiguous for e in bm.edges), obj.name
    assert all(f.calc_area() > 1e-12 for f in bm.faces), obj.name
    assert bm.calc_volume(signed=True) > 0 and '依据' in obj, obj.name
    bm.free()


def tree(obj, dx=0):
    mesh = obj.data
    return BVHTree.FromPolygons([v.co+Vector((dx,0,0)) for v in mesh.vertices],
                                [list(f.vertices) for f in mesh.polygons])


def check_board(group):
    moving = next(o for o in group.objects if '横移' in o.name)
    others = [(o.name, tree(o)) for o in group.objects if o != moving]
    assert moving.parent == group.objects[0]
    for i in range(13):
        dx = -kit.TRAVEL*i/12
        moving.location.x = dx
        bpy.context.view_layer.update()
        assert abs(moving.matrix_local.translation.x-dx) < 1e-5
        slide = tree(moving, dx)
        for name, fixed in others:
            assert not slide.overlap(fixed), (i, name)
        if i in (0,12):
            for x in (-2.14,-1.19,-.24):
                hit = slide.ray_cast((x,-1,.63),(0,1,0))[0]
                assert (hit is None) == (i == 0)
    moving.location.x = 0
    bpy.context.view_layer.update()


def check_glass(group):
    console = next(o for o in group.objects if '斜玻璃' in o.name)
    # From teacher's left, follow the normal through both glass surfaces to the LCD.
    n = kit.SLOPE @ Vector((0,0,1))
    assert n.y > 0 and abs(math.degrees(math.acos(n.z))-15) < .001
    shape = tree(console)
    for x in (-225,0,225):
        for y in (-115,0,115):
            center = (kit.SCREEN + kit.SLOPE @ Vector((x,y,0))) * .001
            assert center.x > 0 and center.y < 0
            origin = center+n*.06
            for distance, name in [(.001,'保护玻璃'),(.006,'保护玻璃'),(.014,'屏显')]:
                hit, _, idx, _ = shape.ray_cast(origin,-n)
                assert hit is not None and abs((hit-center).length-distance) < .00002
                assert name in console.data.materials[console.data.polygons[idx].material_index].name
                origin = hit-n*.0001


bpy.ops.wm.open_mainfile(filepath=str(kit.PACK))
assert not bpy.data.libraries
assert all(im.packed_file for im in bpy.data.images if im.users and im.type == 'IMAGE')
assets = [item for items in (bpy.data.collections,bpy.data.objects) for item in items if item.asset_data]
print('Assets', [(a.name, tuple(a.preview.image_size) if a.preview else None) for a in assets])
assert len(assets) == 9
assert all(a.preview and min(a.preview.image_size) > 0 for a in assets)
assert len({o.data.name for o in bpy.data.collections['课桌椅 | 双人组'].objects}) == 2
expected = {}
for lod in (0,1):
    for cn, en in [('课桌','Desk'),('课椅','Chair')]:
        obj = bpy.data.objects[f'SM_中华中学{cn}_LOD{lod}']
        expected[en,lod] = bounds([obj]), len(obj.data.loop_triangles)
    for cn, en in [(kit.LECTERN,'Lectern'), (kit.BOARD,'Whiteboard')]:
        group = bpy.data.collections[f'{cn} | LOD{lod}']
        layer = bpy.context.view_layer.layer_collection.children[group.name]
        layer.exclude = False
        bpy.context.view_layer.update()
        assert group.asset_data and not group.hide_render
        assert (group.objects[0].location-group.instance_offset).length < .00001
        for obj in group.objects:
            check_mesh(obj)
        if en == 'Whiteboard':
            check_board(group)
        else:
            check_glass(group)
        box = bounds(group.objects)
        size = [round((hi-lo)*1000,2) for lo,hi in box]
        print(en, lod, size)
        assert size == ([1400,720,1068] if en == 'Lectern' else [5400,178,1290])
        assert abs(box[2][0]) < 1e-6
        expected[en,lod] = box, sum(len(o.data.loop_triangles) for o in group.objects)

for (en,lod), (box, triangles) in expected.items():
    path = kit.seats.GLB/f'Classroom_{en}_LOD{lod}.glb'
    data = path.read_bytes()
    doc = json.loads(data[20:20+struct.unpack_from('<I', data, 12)[0]])
    assert not any('uri' in item for item in doc['buffers']+doc.get('images',[]))
    if en == 'Lectern':
        assert 'KHR_materials_transmission' in doc['extensionsUsed']
        assert len(doc['images']) == (2 if lod else 3)
    if en == 'Whiteboard':
        assert len(doc['images']) == 1
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=str(path))
    bpy.context.view_layer.update()
    objects = [o for o in bpy.context.scene.objects if o.type == 'MESH']
    assert all(o.matrix_world.is_identity for o in objects)
    d = max(abs(x-y) for a,b in zip(bounds(objects),box) for x,y in zip(a,b))
    assert d < .0001 and sum(len(o.data.loop_triangles) for o in objects) == triangles, path
    print('PASS', path.name, triangles, 'triangles')
print('PASS classroom library, console glazing, sliding panels and GLB round trips')
