"""Read back the V6.3 pair in Blender 5.3, with automatic script execution off."""
import sys
from pathlib import Path
from hashlib import sha256

import bpy
import bmesh
import numpy as np
from mathutils import Vector

sys.path.insert(0,str(Path(__file__).resolve().parent))
from stream_v6_3 import DOORS, GROUP, FFL, X, Y, TURN, world, TABLES
from stream_v6_2_1 import south_doors
from check_v6_2 import compare, tree
from check_v6_2_1 import heads

signatures = []


def geometry(scene,meshes,grouped=True):
    dep = bpy.context.evaluated_depsgraph_get()
    result = {}
    assert sum('座椅' in o.name for o in meshes)==(36 if grouped else 0)
    assert sum('共用实验桌' in o.name for o in meshes)==(6 if grouped else 0)
    for o in meshes:
        assert o.name in scene.view_layers['2F | 白模'].objects
        assert o.name in scene.view_layers['整楼'].objects
        assert all(o.name not in scene.view_layers[f'{i}F | 白模'].objects for i in [1,3,4])
        h = sha256()
        h.update(repr([tuple(row) for row in o.matrix_world]).encode())
        for m in (o.data,o.evaluated_get(dep).data):
            if '字面' not in o.name:
                bm = bmesh.new()
                bm.from_mesh(m)
                assert all(e.is_manifold and e.is_contiguous for e in bm.edges),o.name
                assert bm.calc_volume(signed=True)>0,o.name
                bm.free()
                m.calc_loop_triangles()
                assert all(t.area>1.e-12 for t in m.loop_triangles),o.name
            for seq,key,n,dtype in [(m.vertices,'co',3,np.float32),(m.loops,'vertex_index',1,np.int32),
                                    (m.polygons,'material_index',1,np.int32)]:
                arr = np.empty(n*len(seq),dtype=dtype)
                seq.foreach_get(key,arr)
                assert np.isfinite(arr).all()
                h.update(arr.tobytes())
            h.update(repr([mat.name for mat in m.materials]).encode())
            uv = m.uv_layers.active.data
            arr = np.empty(len(uv)*2,dtype=np.float32)
            uv.foreach_get('uv',arr)
            assert np.isfinite(arr).all() and arr.size
            if m==o.data:
                h.update(arr.tobytes())
        result[o.name] = h.hexdigest()
    signatures.append(result)
    print('V6.3',len(result),'meshes', 'including 6 tables and 36 chairs' if grouped else 'excluding replaced furniture')


def test(frames,ray,grouped=True):
    heads(frames,ray)
    scene = bpy.context.scene
    meshes = list(bpy.data.collections[GROUP].all_objects)
    geometry(scene,meshes,grouped)
    dep = bpy.context.evaluated_depsgraph_get()
    leaves = [o for o in meshes if o.name.endswith('门扇')]
    assert len(leaves)==2
    fixed = [o for o in meshes if not o.parent or '止口' in o.name]
    fixed.extend(o for o in scene.objects if 'V4 2F' in o.name and o.type=='MESH')
    blocks = [(o.name,tree(o)) for o in fixed]
    points = [(42.77,39.55),(42.67,40.14),(42.67,43.12),(42.67,45.16),(43.77,45.66),
              (27.38,41.18),(28.81,38.2),(28.47,28.6),(33.21,19.1),(41.32,21.35),(51.03,26.29),
              (41.33,49.25),(47.25,50.51),(42.55,51.36)]
    for x,y in points:
        hit,p,n,_,obj,_ = scene.ray_cast(dep,world(Vector((x,y,FFL+.1))),Vector((0,0,-1)),distance=.14)
        assert hit and 'V6.3' in obj.name and abs(p.z-FFL)<.0001,(x,y,p,obj)
    for x,y in [(47.2,50.51),(42.67,39.55)]:
        hit,p,_,_,obj,_ = scene.ray_cast(dep,world(Vector((x,y,FFL+.1))),Vector((0,0,-1)),distance=.14)
        assert hit and abs(p.z-FFL+.003)<.0001,(x,y,p,obj)
    if grouped:
        for x,y in TABLES:
            assert '共用实验桌' in ray(world(Vector((x,y+.11,FFL+.89))),Vector((0,0,-1)),.15)
    assert '北窗' in ray(world(Vector((42.25,58.81,10.81))),TURN@Vector((0,1,0)),.7)
    for x,y in [(36,33),(34,41),(44,26),(X(750),Y(700))]:
        assert not ray(world(Vector((x,y,FFL+.1))),Vector((0,0,-1)),.4)
    def walk(a,b):
        for z in [.08,1.04,1.61,2.12]:
            start = world(Vector((*a,FFL+z)))
            delta = world(Vector((*b,FFL+z)))-start
            name = ray(start,delta.normalized(),delta.length)
            assert not name,(a,b,z,name)
    walk((42.67,39.45),(42.67,45.19))
    for key,a,b in DOORS:
        x = X((a+b)/2)
        walk((42.67,45.19),(x,45.19))
        for dx in [-.28,0,.28]:
            for z in [2.311,2.314,2.32,2.365]:
                assert ray(world(Vector((x+dx,Y(565)-.4,FFL+z))),TURN@Vector((0,1,0)),.8)
        assert key in ray(world(Vector((x,47.3,FFL+1.12))),TURN@Vector((0,1,0)),1.35)
    for f in range(1,121):
        scene.frame_set(f)
        for o in leaves:
            t = bpy.data.objects['CTRL-V6.2 | 开合演示']['演示']
            assert abs(o.rotation_euler.z-1.57079633*t)<.00001,(o.name,f)
            arm = next(c for c in o.children if '连杆' in c.name)
            assert ((arm.matrix_world@Vector((0,.315,0)))-arm.constraints[0].target.matrix_world.translation).length<.0001
            if 10<=f<=46 and f%3==1:
                swept = tree(o)
                for name,blocker in blocks:
                    assert not swept.overlap(blocker),(o.name,f,name)
        if f==46:
            for _,a,b in DOORS:
                for d in [-.28,0,.28]:
                    x = X((a+b)/2)+d
                    walk((x,45.19),(x,48.87))
            walk((45.59,48.87),(45.59,57.86))
    scene.frame_set(1)
    for leaf in leaves:
        for obj in (leaf,leaf.parent):
            obj['开度'] = .5
            obj.update_tag()
            scene.frame_set(1)
            for o in leaves:
                assert abs(o.rotation_euler.z-(.78539816 if o==leaf else 0))<.00001
            obj['开度'] = 0.
            obj.update_tag()
            scene.frame_set(1)
    print('PASS: 14 floors, 4 voids, north glazing, two new doors, 120 frames, 13 sweep angles and route probes')


if __name__=='__main__':
    compare(version='V6_3',south=list(south_doors()),test_heads=test)
    assert len(signatures)==2 and signatures[0]==signatures[1],[
        name for name,h in signatures[0].items() if signatures[1].get(name)!=h]
    print('PASS: V6.3 pair matches in geometry, transforms, source UVs and material assignments')
