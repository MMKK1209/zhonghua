"""Read back both V6.2 models with autoexec disabled and exercise the door rigs."""
from pathlib import Path
import sys
from hashlib import sha256

import bpy
import bmesh
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

sys.path.insert(0,str(Path(__file__).resolve().parent))
from check_v6 import verify
from stream_v6_2 import GROUP, DEMO, HALF, schedule, BASE, X, Y, world, TURN


def tree(o):
    return BVHTree.FromPolygons([o.matrix_world@v.co for v in o.data.vertices],
                                [p.vertices[:] for p in o.data.polygons])


def check(stem,version='V6_2',south=(),test_heads=None):
    result = verify(stem,version)
    scene = bpy.context.scene
    dep = bpy.context.evaluated_depsgraph_get()
    assert not bpy.data.libraries
    im = bpy.data.images['V61_Atrium_Aggregate']
    result[im.name] = sha256(im.packed_file.data).hexdigest()
    root = bpy.data.collections[GROUP]
    meshes = [o for o in root.all_objects if o.type=='MESH']
    floors = {o.name:1 for o in meshes}
    if south:
        for floor in range(1,4):
            group = bpy.data.collections[f'V6.2.1 | {floor}F 南入口']
            meshes.extend(group.all_objects)
            floors.update({o.name:floor for o in group.all_objects})
    leaves = [o for o in meshes if o.name.endswith('门扇')]
    assert len(leaves)==15+len(south)*2
    frames = {key:next(o for o in meshes if key in o.name and '门套' in o.name)
              for key,*_ in [*schedule(),*south]}
    assert len(frames)==10+len(south)
    assert scene.frame_current==1 and scene.render.fps==30 and scene.frame_end==120
    tris = 0
    evaluated_uvs = {}
    for o in meshes:
        for layer in scene.view_layers:
            assert (o.name in layer.objects)==(layer.name in ('整楼',f'{floors[o.name]}F | 白模'))
        digest = sha256()
        for mesh in [o.data,o.evaluated_get(dep).data]:
            bm = bmesh.new()
            bm.from_mesh(mesh)
            assert all(e.is_manifold and e.is_contiguous for e in bm.edges),o.name
            assert bm.calc_volume(signed=True)>0,o.name
            bm.free()
            mesh.calc_loop_triangles()
            assert all(t.area>1e-12 for t in mesh.loop_triangles),o.name
            for v in mesh.vertices:
                digest.update(repr(tuple(o.matrix_world@v.co)).encode())
            for p in mesh.polygons:
                digest.update(repr((p.vertices[:],mesh.materials[p.material_index].name)).encode())
            uv = mesh.uv_layers.active.data
            coords = np.empty(len(uv)*2,dtype=np.float32)
            uv.foreach_get('uv',coords)
            assert np.isfinite(coords).all()
            if mesh==o.data:
                digest.update(coords.tobytes())
            else:
                evaluated_uvs[o.name] = coords
        result[o.name] = digest.hexdigest()
        tris += len(mesh.loop_triangles)
    print(stem,len(meshes),'meshes,',tris,'triangles')
    walls = [o for o in scene.objects if o.type=='MESH' and
             ('V4 1F' in o.name and ('隔墙' in o.name or '柱网' in o.name or '梯体量' in o.name)
              or 'W01 北楼梯' in o.name or 'W02 北入口' in o.name or '北面 · 斜向' in o.name)]
    if south:
        walls.extend(o for o in scene.objects if o.type=='MESH' and (
            any(k in o.name for k in ('转梯 · 休息台','南侧隔墙','门厅固定窗','三层外梯平台收口',
                                       '门头止口','转梯外框','3F | 柱网','2F | 柱网')) and o not in walls))
    obstacles = [(o.name,tree(o)) for o in walls]
    def ray(org,vec,distance):
        hit,_,_,_,obj,_ = scene.ray_cast(dep,org,vec,distance=distance)
        return obj.name if hit else ''
    def passage(opened):
        for key,frame in frames.items():
            for x in [-.28,.18,.29]:
                for h in [.08,1.04,1.62,2.12]:
                    pos = frame.matrix_world@Vector((x,-.38,h))
                    name = ray(pos,frame.matrix_world.to_3x3()@Vector((0,1,0)),.84)
                    if opened:
                        assert not name,(key,x,h,name)
                    else:
                        assert key in name and '门扇' in name,(key,x,h,name)
        for px in [853,905]:
            name = ray(world(Vector((X(px),Y(550)-.3,BASE+1.5))),TURN@Vector((0,1,0)),.55)
            assert 'W01' in name,name
    passage(False)
    if test_heads:
        test_heads(frames,ray)
    for x,y,kind in [(35.1,26.1,'主铺装'),(30.88,24.5,'分带'),(30.926,24.5,'嵌条'),
                     (35,22.3,'分带'),(35,22.346,'嵌条'),(30,23,'回廊铺装'),
                     (33.15,47.3,'回廊铺装'),(27.6,32,'回廊铺装')]:
        assert kind in ray(world(Vector((x,y,BASE+.04))),Vector((0,0,-1)),.05)
    prev = 0.
    origins = {o.name:o.matrix_world.translation.copy() for o in leaves}
    for f in range(1,121):
        scene.frame_set(f)
        t = bpy.data.objects[DEMO]['演示']
        assert 0<=t<=1 and (t>=prev if f<=46 else t<=prev)
        prev = t
        if f in (1,120):
            assert t==0
        if f==46:
            assert t==1
            passage(True)
        if f==28:
            assert abs(t-.5)<.001,t
        for o in leaves:
            assert all(fc.driver.is_valid and fc.driver.is_simple_expression for fc in o.animation_data.drivers)
            if '电梯' in o.name:
                assert abs(abs(o.location.x)-(.5*(X(758)-X(741))-.061)*t)<1e-5
            else:
                assert abs(abs(o.rotation_euler.z)-HALF*t)<1e-5,(f,o.name,o.rotation_euler.z,t)
                assert (o.matrix_world.translation-origins[o.name]).length<1e-5
                arm = next(c for c in o.children if '连杆' in c.name)
                end = arm.matrix_world@Vector((0,.315,0))
                target = arm.constraints[0].target
                assert (target.matrix_world.translation-end).length<.0001,(o.name,f)
        if 10<=f<=46 and f%3==1:
            trees = [(o.name,tree(o)) for o in leaves]
            for i,(name,bvh) in enumerate(trees):
                for other,blocker in trees[:i]+obstacles:
                    assert not bvh.overlap(blocker),(f,name,other)
    passage(False)
    # Test independent leaf control, paired opening and demo bypass.
    ctrl = bpy.data.objects[DEMO]
    ctrl['启用'] = False
    ctrl.update_tag()
    for key,frame in frames.items():
        group = [o for o in leaves if o.parent==frame]
        for obj in group+[frame]:
            obj['开度'] = .5
            obj.update_tag()
            scene.frame_set(46)
            for o in leaves:
                moving = abs(o.location.x if '电梯' in o.name else o.rotation_euler.z)>.01
                assert moving==(o==obj or o.parent==obj),(obj.name,o.name)
            obj['开度'] = 0.
            obj.update_tag()
    print(stem,'PASS: 120 frames,',len(leaves),'leaves,',len(frames),'groups, 13 sweep samples,',
          len(leaves)-2,'rigid links, 8 floor probes')
    return result,evaluated_uvs


def compare(**options):
    standalone,uv_a = check('STREAM',**options)
    campus,uv_b = check('Zhonghua_Yuhua',**options)
    assert standalone==campus
    # Parallel bevel evaluation can differ by one float32 ULP near U=±2.7.
    # Only modifier UVs allow roundoff. Source UVs and geometry match exactly.
    for name,coords in uv_a.items():
        np.testing.assert_allclose(coords,uv_b[name],rtol=0,atol=5e-7,err_msg=name)
    print('PASS: matched geometry, materials, UVs and packed texture data')


if __name__=='__main__':
    compare()
