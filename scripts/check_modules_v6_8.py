"""Read back the independent kit, including driver targets and embedded previews."""
import sys
from pathlib import Path
from math import pi
import bpy
from mathutils import Vector
sys.path.insert(0,str(Path(__file__).resolve().parent))
from modules_v6_8 import DEST, BOX, old, UV
from check_v6_8 import check_box

bpy.ops.wm.open_mainfile(filepath=str(DEST),use_scripts=False)
groups = [g for g in bpy.data.collections if g.asset_data]
mats = [m for m in bpy.data.materials if m.asset_data]
print(len(groups),'collections',len(mats),'materials',len(bpy.data.objects),'objects',flush=True)
assert len(groups)==27 and len(mats)==22,[m.name for m in mats]
assert not bpy.data.libraries and len(bpy.data.scenes)==1
assert set(bpy.data.objects)=={o for g in groups for o in g.objects},[o.name for o in bpy.data.objects if o.name not in bpy.context.scene.objects]
for x in groups+mats:
    assert x.preview and min(x.preview.image_size)>0,x.name
for g in groups:
    lo,hi = old.bounds(g)
    assert (hi-lo-Vector(g['尺寸 m'])).length<.00003,g.name
    for o in g.objects:
        assert o.type=='MESH' and o.data.uv_layers.active and not o.hide_render,o.name
        if g.name.startswith('V68'):
            assert UV in o.data.uv_layers
        for m in o.data.materials:
            for n in m.node_tree.nodes:
                if n.type=='TEX_IMAGE':
                    assert n.image.packed_file,m.name
                if n.type=='UVMAP':
                    assert n.uv_map in o.data.uv_layers,m.name
        if o.animation_data:
            for f in o.animation_data.drivers:
                assert f.driver.is_valid,o.name
                for v in f.driver.variables:
                    assert v.targets[0].id in list(g.objects),o.name
check_box(bpy.data.collections[BOX],False)
for name in ('V64 | D21 平开门','V68 | D31 双扇门','V68 | E02 电梯厅门'):
    g = bpy.data.collections[name]
    root = next(o for o in g.objects if '门套' in o.name)
    leaves = [o for o in g.objects if o.name.endswith('门扇')]
    assert len(leaves)==(1 if 'D21' in name else 2)
    for i in range(13):
        root['开度'] = i/12
        root.update_tag()
        bpy.context.view_layer.update()
        for leaf in leaves:
            if 'E02' in name:
                assert abs(abs(leaf.location.x)-.56476687*i/12)<1e-5
            else:
                assert abs(abs(leaf.rotation_euler.z)-pi*i/24)<1e-5
assert len(bpy.data.texts['V6.8 | 材质索引'].as_string().strip().splitlines())==23
for m in mats:
    for n in m.node_tree.nodes:
        if n.type=='TEX_IMAGE':
            assert n.image and n.image.packed_file,m.name
print('PASS kit, local controls and thumbnails')

# Simulate an append into an otherwise empty architectural project.
bpy.ops.wm.read_factory_settings(use_empty=True)
with bpy.data.libraries.load(str(DEST),link=False) as (src,dst):
    dst.collections = [BOX]
box = dst.collections[0]
bpy.context.scene.collection.children.link(box)
bpy.context.view_layer.update()
assert len(bpy.data.objects)==19,len(bpy.data.objects)
assert not any(x.library for x in bpy.data.user_map())
assert (box.instance_offset-box.objects['SM_V68_消火栓箱体'].location).length<1e-6
check_box(box,False)
print('PASS standalone cabinet append')
