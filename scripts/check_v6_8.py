"""Reopen both deliverables and run the V6.7 suite plus cabinet checks."""
import sys
from pathlib import Path
from math import pi
import bpy
from mathutils import Vector
sys.path.insert(0,str(Path(__file__).resolve().parent))
import check_v6_7 as prev
from check_v6_2 import tree
from stream_v6_8 import GROUP, BODY, DOOR, UV, STEMS, MODELS

pairs = []


def check_box(col,site):
    body,door = col.objects[BODY],col.objects[DOOR]
    assert len(col.objects)==19,len(col.objects)
    assert all(o.data.uv_layers.get(UV) for o in col.objects)
    assert (body.dimensions-Vector((.56,.215,.924))).length<.0001,body.dimensions
    for o in col.objects:
        if '丝印' in o.name:
            assert len(o.data.polygons)>100 and o.parent==door
    if site:
        assert 'SM_V632_梯侧白框红芯箱体' not in bpy.data.objects
        stationary = [o for o in bpy.context.scene.objects if o.type=='MESH' and '1F' in o.name and
                      any(k in o.name for k in ('大阶梯','木座面','踏面','压边','首级'))]
        obstacles = [(o.name,tree(o)) for o in stationary]
        for o in col.objects:
            geo = tree(o)
            for name,t in obstacles:
                assert not geo.overlap(t),(o.name,name)
        pairs.append({o.name:(tuple(map(tuple,o.matrix_world)),tuple(m.name for m in o.data.materials),
                              tuple(tuple(v.co) for v in o.data.vertices),
                              tuple(tuple(uv.uv) for uv in o.data.uv_layers[UV].data)) for o in col.objects})
    else:
        obstacles = []
    obstacles += [(o.name,tree(o)) for o in col.objects if o!=door and o.parent!=door and o!=body]
    for i in range(13):
        body['开度'] = i/12
        body.update_tag()
        bpy.context.view_layer.update()
        assert abs(door.rotation_euler.z+pi*i/24)<.00001
        panel = tree(door)
        for name,t in obstacles:
            assert not panel.overlap(t),(i,name)
    body['开度'] = 0.
    body.update_tag()
    bpy.context.view_layer.update()
    print('PASS cabinet, 13 positions',flush=True)


def run(frames,ray):
    check_box(bpy.data.collections[GROUP],True)
    prev.legacy(frames,ray)
    assert not prev.failed,prev.failed


if __name__=='__main__':
    if 'quick' in sys.argv:
        for stem in STEMS:
            bpy.ops.wm.open_mainfile(filepath=str(MODELS/(stem+'_V6_8.blend')),use_scripts=False)
            check_box(bpy.data.collections[GROUP],True)
    else:
        base = prev.previous.previous.previous.baseline
        base.compare(version='V6_8',south=list(base.south_doors()),test_heads=run)
        assert prev.signatures[0]==prev.signatures[1]
    assert len(pairs)==2 and pairs[0]==pairs[1]
    print('PASS V6.8 pair')
