"""Read both V6 models back in Blender and compare the staircase at world scale."""
import hashlib
from pathlib import Path

import bmesh
import bpy
from mathutils import Matrix, Vector
from math import radians

MODELS = Path(__file__).resolve().parents[1]/'models/blender'


def verify(stem, version='V6'):
    bpy.ops.wm.open_mainfile(filepath=str(MODELS/(stem+'_'+version+'.blend')),use_scripts=False)
    s = bpy.context.scene
    assert s.unit_settings.scale_length == 1 and len(s.view_layers)==5
    bpy.context.window.view_layer = s.view_layers['整楼']
    bpy.context.view_layer.update()
    dep = bpy.context.evaluated_depsgraph_get()
    col = bpy.data.collections['V6 | 1F 大阶梯近景']
    assert len(col.objects)==6
    assert not any('座阶压边与踏步鼻口' in o.name for o in s.objects)
    result = {}
    for name in ['V6_Oak','V6_Stone']:
        im = bpy.data.images[name]
        assert im.packed_file and tuple(im.size)==(1024,1024)
        result[name] = hashlib.sha256(im.packed_file.data).hexdigest()
    count = 0
    for o in list(col.objects)+[o for o in bpy.data.collections['V5 | 1F 中庭实景细化'].objects if '扶手' in o.name]:
        assert o.name in s.view_layers['1F | 白模'].objects
        assert o.name in s.view_layers['整楼'].objects
        assert o.data.uv_layers.active
        digest = hashlib.sha256()
        for m in [o.data, o.evaluated_get(dep).data]:
            bm = bmesh.new()
            bm.from_mesh(m)
            assert all(e.is_manifold and e.is_contiguous for e in bm.edges),o.name
            assert bm.calc_volume(signed=True)>0, o.name
            bm.free()
            m.calc_loop_triangles()
            assert all(t.area>1e-12 for t in m.loop_triangles),o.name
            for v in m.vertices:
                digest.update(repr(tuple(o.matrix_world @ v.co)).encode())
            for p in m.polygons:
                digest.update(repr((tuple(p.vertices),m.materials[p.material_index].name)).encode())
            for loop in m.uv_layers.active.data:
                digest.update(repr(tuple(loop.uv)).encode())
        count += len(m.loop_triangles)
        result[o.name] = digest.hexdigest()
    assert len(result)==10
    # Probe all 40 step centres using the base stair's plan coordinates.
    rot = Matrix.Rotation(radians(-15),3,'Z')
    for j,(a,b) in enumerate([(0,.40),(.57,1)]):
        for n,w,offset in [(15,.16,.018),(5,.55,.043)]:
            for i in range(n):
                f=a+(b-a)*(i+.5)/n
                x=(897+60*f)*(1-w)+1043*w
                y=(819-139*f)*(1-w)+(882-161*f)*w
                z=4.15+2.5*(j+(i+1)/n)+offset
                p=rot@Vector((.48+(x-394.5)*9.6/130.4-70,70.70+(938.5-y)*9.6/130.4,z+.08))
                hit,q,_,_,o,_=s.ray_cast(dep,p,Vector((0,0,-1)),distance=.1)
                assert hit and o.name in col.objects and abs(q.z-z)<.0002,(j,n,i,q)
    print(stem,'PASS: 40 surfaces, 2 embedded textures, 8 meshes, evaluated tris',count)
    return result


if __name__=='__main__':
    assert verify('STREAM')==verify('Zhonghua_Yuhua')
    print('PASS: matching world geometry, material assignments, UVs and packed textures')
