"""Read back the V6.3.1 pair in Blender 5.3, with automatic script execution off.

Runs every V6.3 regression on the new files, then checks the overhead pass.
"""
import sys
from pathlib import Path
from hashlib import sha256

import bpy
import bmesh
import numpy as np
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
import check_v6_3
from check_v6_2 import compare, tree
from stream_v6_2_1 import south_doors
from stream_v6_3 import FFL, X, Y, DOORS, world, TURN
from stream_v6_3_1 import GROUP, CEIL, PANEL, L, R, S0, S1

signatures = []
COUNTS = {'筒灯': 24, '喷淋头': 22, '感烟探测器': 9, '疏散指示 | 教室门内': 2,
          '疏散指示 | 北廊吊挂': 2, '应急照明': 2}


def local(p):
    return TURN.transposed()@p+Vector((70, -50, 0))


def digest(o, dep):
    h = sha256()
    h.update(repr([tuple(r) for r in o.matrix_world]).encode())
    for m in (o.data, o.evaluated_get(dep).data):
        bm = bmesh.new()
        bm.from_mesh(m)
        assert all(e.is_manifold and e.is_contiguous for e in bm.edges), o.name
        assert bm.calc_volume(signed=True) > 0, o.name
        bm.free()
        m.calc_loop_triangles()
        assert all(t.area > 1e-12 for t in m.loop_triangles), o.name
        for seq, key, n, dtype in [(m.vertices, 'co', 3, np.float32), (m.loops, 'vertex_index', 1, np.int32),
                                   (m.polygons, 'material_index', 1, np.int32)]:
            arr = np.empty(n*len(seq), dtype=dtype)
            seq.foreach_get(key, arr)
            assert np.isfinite(arr).all()
            h.update(arr.tobytes())
        h.update(repr([mat.name for mat in m.materials]).encode())
        uv = m.uv_layers.active.data
        arr = np.empty(len(uv)*2, dtype=np.float32)
        uv.foreach_get('uv', arr)
        assert np.isfinite(arr).all() and arr.size
        if m == o.data:
            h.update(arr.tobytes())
    return h.hexdigest()


def test(frames, ray, grouped=True):
    check_v6_3.test(frames, ray, grouped)
    scene = bpy.context.scene
    dep = bpy.context.evaluated_depsgraph_get()
    col = bpy.data.collections[GROUP]
    objs = [o for o in col.all_objects if o.type == 'MESH']
    room = bpy.data.collections['V6.3 | 北侧教室样板']
    ceiling = bpy.data.objects['GEO-V6.3.1 教室 | 吊顶、边角线与窗头封板']
    assert ceiling.name in room.objects
    objs.append(ceiling)
    # Provenance, view layers and the paired-file signature.
    sig = {}
    for o in objs:
        for k in ('依据', '可信度', '未核实'):
            assert o.get(k), (o.name, k)
        for layer in scene.view_layers:
            assert (o.name in layer.objects) == (layer.name in ('整楼', '2F | 白模')), (o.name, layer.name)
        sig[o.name] = digest(o, dep)
    signatures.append(sig)
    # Counts and one shared mesh per repeated device.
    for key, n in COUNTS.items():
        group = [o for o in objs if key in o.name]
        assert len(group) == n, (key, len(group))
        assert len({o.data.name for o in group}) == 1, key
    assert 'GEO-V6.3 北廊 | 线灯与墙裙' not in bpy.data.objects
    dado = bpy.data.objects['GEO-V6.3 北廊 | 墙裙']
    assert not any('线灯' in m.name for m in dado.data.materials if m) or all(
        dado.data.materials[p.material_index].name != 'V6.3 | 线灯扩散面' for p in dado.data.polygons)
    assert max((dado.matrix_world@v.co).z for v in dado.data.vertices) < FFL+1
    # Every ceiling device sits on its mount: ceiling just beside it is at the device's top.
    mounted = 0
    for o in objs:
        if any(k in o.name for k in ('筒灯', '喷淋头', '感烟探测器')):
            p = local(o.matrix_world.translation)
            top = max(local(o.matrix_world@v.co).z for v in o.data.vertices)
            assert abs(top-p.z) < 1e-4, o.name
            name = ray(world(Vector((p.x+.08, p.y, p.z-.01))), Vector((0, 0, 1)), .02)
            assert name and ('3F | 主楼板' in name or '吊顶' in name), (o.name, name)
            if '筒灯' in o.name:
                assert abs(p.z-CEIL) < 1e-4
            mounted += 1
    # Nothing new hangs into head height. Wall units stay above the door architraves.
    for o in objs:
        low = min(local(o.matrix_world@v.co).z for v in o.data.vertices)-FFL
        assert low > 2.4, (o.name, low)
    # Exit signs and emergency lights are flush on their walls.
    face = Y(565)+.098
    for o in objs:
        if '教室门内' in o.name or ('应急照明' in o.name and local(o.matrix_world.translation).y < 49):
            ys = [local(o.matrix_world@v.co).y for v in o.data.vertices]
            assert abs(min(ys)-face) < 1e-4, (o.name, min(ys))
    # Study ceiling: lights on joints, grilles inside panels, window head closed.
    px, py = (R-L)/10, (S1-S0)/12
    for x in [L+px*i for i in (2, 5, 8)]:
        assert '吊顶' in ray(world(Vector((x, 49.69, FFL+2.9))), Vector((0, 0, 1)), .2)
        hit, loc, *_ = scene.ray_cast(dep, world(Vector((x, 51.05, FFL+3.3))), Vector((0, 0, 1)), distance=.4)
        assert hit and abs(loc.z-(FFL+PANEL+.018)) < 1e-4, (x, loc.z)
        hit, loc, *_ = scene.ray_cast(dep, world(Vector((x+.01, 51.05, FFL+3.3))), Vector((0, 0, 1)), distance=.4)
        assert hit and abs(loc.z-(FFL+PANEL)) < 1e-4
    for i in (3, 6):
        for j in (3, 8):
            x, y = L+px*(i+.5), S0+py*(j+.5)
            for dx, dy in [(-.235, 0), (.235, 0), (0, -.305), (0, .305)]:
                hit, loc, *_ = scene.ray_cast(dep, world(Vector((x+dx, y+dy, FFL+3.3))), Vector((0, 0, 1)), distance=.4)
                assert hit and loc.z < FFL+PANEL-.0001, (x, y, dx, dy, loc.z)
    for x in (39.5, 43.6, 47.7):
        for z in (3.6, 3.8, 4.05):
            name = ray(world(Vector((x, 58.95, FFL+z))), TURN@Vector((0, 1, 0)), .3)
            assert name and '窗头封板' in name, (x, z, name)
    # Door heads: one continuous painted face across each head, both sides.
    for _, a, b in DOORS:
        for x in np.linspace(X(a)-.04, X(b)+.04, 9):
            for sg in (-1, 1):
                hit, loc, *_ = scene.ray_cast(dep, world(Vector((x, Y(565)+sg*.4, FFL+3.0))),
                                              TURN@Vector((0, -sg, 0)), distance=.5)
                assert hit and abs(local(loc).y-(Y(565)+sg*.098)) < 2e-4, (x, sg, local(loc).y)
    # Display fills are untouched; they can be switched off to check the finishes.
    fills = [o for o in bpy.data.collections['V5 | 中庭相机与展示补光'].objects if o.type == 'LIGHT']
    assert all(not o.hide_render for o in fills)
    print('V6.3.1', len(objs), 'objects,', mounted, 'ceiling devices mounted, door heads, study joints and window head')


if __name__ == '__main__':
    compare(version='V6_3_1', south=list(south_doors()), test_heads=test)
    assert len(check_v6_3.signatures) == 2 and check_v6_3.signatures[0] == check_v6_3.signatures[1]
    assert len(signatures) == 2 and signatures[0] == signatures[1], [
        n for n, h in signatures[0].items() if signatures[1].get(n) != h]
    print('PASS: V6.3.1 pair matches; all V6.3 regressions and the overhead checks pass')
