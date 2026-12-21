"""Remove the single spurious 3F post at the east gallery corner from the V6.8.4 pair."""
from pathlib import Path
import sys

import bmesh
import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stream_v6_8_4 import ROOT, STEMS, NEW as OLD, read, path
from stream_v6_8_2 import solid
from check_v6_3_1 import local

NEW = 'V6_8_5'
OUT = ROOT/'previews'/NEW
GRID = 'GEO-V4 3F | 柱网'
SKIN = 'GEO-V6.7 3F 公共走廊 | 墙面与踢脚'
FLOOR = 'GEO-V6.7 3F 公共走廊 | 地面'
CURB = 'GEO-V5 3F | 回廊与桥侧 · 白色封边和栏座'
X, Y = 48.48, 20.70 + (938.5-807.9)*9.6/130.4
BASE, TOP = 13.65, 17.79
NOTE = '三层平面 stream_69.jpg 在中庭东侧回廊转角无黑色柱位，四层 stream_70.jpg 此处挑空。移除旧柱网在此处多出的单段方柱，保留楼板、栏杆和一二层柱。'


def remove_post(o):
    m = o.data
    assert m.users == 1 and len(m.polygons)==306 and len(m.vertices)==408
    bm = bmesh.new()
    bm.from_mesh(m)
    bm.faces.ensure_lookup_table()
    selected = []
    for i in range(0,len(bm.faces),6):
        verts, _, slots = solid(bm, i)
        points = [local(o.matrix_world@v.co) for v in verts]
        target = ((X-.265,X+.265),(Y-.265,Y+.265),(BASE,TOP))
        if all(abs(min(values)-a)<.0001 and abs(max(values)-b)<.0001
               for values,(a,b) in zip(zip(*points),target)):
            assert len(slots)==1
            selected.append((i,verts))
    assert len(selected)==1
    index, verts = selected[0]
    bmesh.ops.delete(bm, geom=list(verts), context='VERTS')
    bm.to_mesh(m)
    bm.free()
    m.update()
    assert len(m.polygons)==300 and len(m.vertices)==400
    o['V6.8.5 复核'] = NOTE
    print('Removed isolated column, original faces',index,'to',index+5,flush=True)


def remove_finishes(o):
    # Four closed sets of plinth, reveal and paint survive independently of the post.
    assert o.data.users == 1
    bm = bmesh.new()
    bm.from_mesh(o.data)
    bm.faces.ensure_lookup_table()
    remove = set()
    for start in (900,1674,2916,3558):
        for offset, label in ((0,'踢脚'),(6,'阴缝'),(12,'白色平整饰面')):
            verts, _, slots = solid(bm,start+offset)
            assert len(slots)==1 and label in o.data.materials[next(iter(slots))].name
            for v in verts:
                x,y,z = local(o.matrix_world@v.co)
                assert .2649 < max(abs(x-X),abs(y-Y)) < .2811 and BASE<z<TOP
            remove.update(verts)
    assert len(remove)==96
    bmesh.ops.delete(bm,geom=list(remove),context='VERTS')
    bm.to_mesh(o.data)
    bm.free()
    o.data.update()
    o['V6.8.5 复核'] = '移除旧方柱四侧的踢脚、阴缝与涂层。'


def extend_floor(o, curb):
    # Keep the existing strip continuous. Extrapolate all face UVs along the two
    # lengthened edges, including the edges of the 12 mm finish.
    assert o.data.users == 1
    bm = bmesh.new()
    bm.from_mesh(o.data)
    bm.faces.ensure_lookup_table()
    verts, bounds, slot = solid(bm,348)
    _, neighbor, ref = solid(bm,336)
    assert slot==ref and abs(neighbor[1][0]-bounds[1][1])<.0001
    to_floor = o.matrix_world.inverted() @ curb.matrix_world
    def edge(first, axis):
        return max((to_floor@curb.data.vertices[i].co)[axis]
                   for p in curb.data.polygons[first:first+6] for i in p.vertices)
    for axis, value in enumerate((edge(132,0),edge(138,1))):
        lo,hi = bounds[axis]
        assert abs((lo-value)-(.42067,.04523)[axis])<.0001
        moved = [v for v in verts if v.co[axis]==lo]
        assert len(moved)==4
        for v in moved:
            for loop in v.link_loops:
                for other in (loop.link_loop_next,loop.link_loop_prev):
                    if other.vert.co[axis]==hi:
                        for layer in bm.loops.layers.uv.values():
                            uv = loop[layer].uv.copy()
                            loop[layer].uv = uv+(uv-other[layer].uv)*((lo-value)/(hi-lo))
        for v in moved:
            v.co[axis] = value
    bm.normal_update()
    bm.to_mesh(o.data)
    bm.free()
    o.data.update()
    o['V6.8.5 复核'] = '原地坪沿两边延至栏座内侧，补齐旧柱脚位置。'


def build(stem):
    s = read(stem,OLD)
    remove_post(s.objects[GRID])
    remove_finishes(s.objects[SKIN])
    extend_floor(s.objects[FLOOR], s.objects[CURB])
    s.name = stem+' V6.8.5'
    s['版本'] = 'V6.8.5 | 中庭东侧三层回廊转角柱网修正'
    bpy.data.texts.new('关于模型 | V6.8.5').write(NOTE+'\n沿用 V6.8.4 的 North、West、Eaves 机位和原屋面，试窗只用于预览。')
    s.render.filepath = '//../../previews/V6_8_5/'+stem+'_custom.png'
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(path(stem,NEW)),compress=True)


if __name__ == '__main__':
    assert bpy.app.background
    OUT.mkdir(parents=True,exist_ok=True)
    for stem in STEMS:
        build(stem)
