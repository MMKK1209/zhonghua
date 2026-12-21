"""Build V6.8.2 from V6.8.1. Remove redundant solids and butt the D22 finishes."""
from pathlib import Path
import sys

import bpy
import bmesh
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stream_v6 import ROOT, STEMS
from stream_v6_8_1 import NEW as OLD, read, path

NEW = 'V6_8_2'
OUT = ROOT/'previews'/NEW
# First polygon of each (keep, remove) pair, in the saved V6.8.1 meshes.
TARGETS = {
    'GEO-STREAM · 北面 · 斜向挑窗与垂直百叶': [(1662, 1668)],
    'GEO-南立面 V3 | 06 转梯 · 休息台与扶手': [(132, 330)],
    **{f'GEO-V4 {n}F | 图示 · 外缘剖切线': [(0, 36), (24, 96)] for n in (3, 4)}
}
GABLE = 'GEO-STREAM · 东山墙 · 深窗洞与灰砖'
STAIR = 'GEO-V4 1F | 东侧及东内区隔墙'
D22 = 'GEO-V6.3 北廊 | 展示橱窗与墙脚'
HEAD = 'GEO-V6.7 2F 公共走廊 | 墙面与踢脚'
NOTES = {
    HEAD: 'D22 东邻门头的白色涂层西端与旧涂层重叠 45 mm，缩至相接。保留原门洞与门套。',
    GABLE: '首层 D167 与旧山墙砖面、窗台及窗格相交。缺该处近照或详图，暂不改窗及洞口。',
    STAIR: '首层旧洞后为实体大阶梯，现有剖透视无法读取梯下净高。维持封闭，待补剖面。',
    D22: '东侧饰面已在 V6.3.2 延伸至下一洞口，本轮复核涂层、踢脚与金属收边。'
}


def solid(bm, start):
    """Certify an isolated, axis-aligned rectangular box (no attached geometry)."""
    faces = {bm.faces[i] for i in range(start, start+6)}
    verts = {v for f in faces for v in f.verts}
    assert len(verts) == 8 and {f for v in verts for f in v.link_faces} == faces
    assert all(len(f.verts) == 4 and f.normal.length > .999 and
               max(map(abs, f.normal)) > .999999 for f in faces)
    assert all(e.is_manifold and e.is_contiguous for f in faces for e in f.edges)
    bounds = [sorted({v.co[i] for v in verts}) for i in range(3)]
    assert all(len(b) == 2 for b in bounds) and len({tuple(v.co) for v in verts}) == 8
    center = sum((v.co for v in verts), Vector())/8
    assert all(f.normal.dot(f.calc_center_median()-center) > 0 for f in faces)
    return verts, bounds, {f.material_index for f in faces}


def clean(o, pairs):
    m = o.data
    assert m.users == 1
    bm = bmesh.new()
    bm.from_mesh(m)
    bm.faces.ensure_lookup_table()
    remove = set()
    for keep, drop in pairs:
        _, outer, mat = solid(bm, keep)
        verts, inner, material = solid(bm, drop)
        assert len(mat) == 1 and mat == material
        assert all(a <= c < d <= b for (a,b),(c,d) in zip(outer, inner)), (o.name, outer, inner)
        remove.update(verts)
        print(o.name, keep, drop, outer, inner, flush=True)
    before = len(m.polygons)
    bmesh.ops.delete(bm, geom=list(remove), context='VERTS')
    bm.to_mesh(m)
    bm.free()
    m.update()
    assert len(m.polygons) == before-6*len(pairs)
    o['V6.8.2'] = '移除同材质且完全被包含的独立封闭体。V6.8.1 首面编号（保留、移除）' + str(pairs)


def trim(s):
    m = s.objects[HEAD].data
    assert m.users == 1
    # Both finish meshes have the same building-local XY axes.
    end = max(s.objects[D22].data.vertices[i].co.x for i in range(32,40))
    assert abs(end-48.66405) < .00001
    ids = {i for p in m.polygons[3528:3534] for i in p.vertices}
    assert ids == set(range(4704,4712))
    moved = {i for i in ids if abs(m.vertices[i].co.x-end+.045)<.00001}
    assert len(moved) == 4
    for i in moved:
        m.vertices[i].co.x = end
    # Both UV layers use signed x/1.6 on longitudinal faces. End grain follows YZ.
    for p in m.polygons[3528:3534]:
        if abs(p.normal.x) > .9:
            continue
        for i in p.loop_indices:
            if m.loops[i].vertex_index in moved:
                for layer in m.uv_layers:
                    uv = layer.data[i].uv
                    assert abs(abs(uv.x)*1.6-(end-.045)) < .00001
                    uv.x = (end if uv.x>0 else -end)/1.6
    m.update()


def build(stem):
    s = read(stem, OLD)
    for name, pairs in TARGETS.items():
        clean(s.objects[name], pairs)
    trim(s)
    for name, note in NOTES.items():
        s.objects[name]['V6.8.2 复核'] = note
    s.name = stem+' V6.8.2'
    s['版本'] = 'V6.8.2 | STREAM 饰面交界与重合构件复核'
    bpy.data.texts.new('关于模型 | V6.8.2').write(
        '移除北面百叶、南转梯栏杆和三四层图示中共六个冗余实体。保留独立封闭构件的反向接触面。\n'
        + '\n'.join(NOTES.values()) + '\n材质与独立构件库沿用 V6.8.1。')
    s.render.filepath = '//../../previews/V6_8_2/'+stem+'_custom.png'
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(path(stem, NEW)), compress=True)


if __name__ == '__main__':
    assert bpy.app.background
    OUT.mkdir(parents=True, exist_ok=True)
    for stem in STEMS:
        build(stem)
