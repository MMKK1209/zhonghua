"""广场雕塑单体 0.1.0。从空文件建，原点在地面中心，x 向东。用户 2026-12-28 批准。

blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P scripts/sculpture_0_1_0.py [-- 输出.blend]

改形状只改 sculpture_plan_0_1_0.py 再重建。四条共用七份网格（六片板加板槽里的芯），在 Blender 里改一片，四条一起变。
"""
from pathlib import Path
from math import pi
import sys

import bpy
from mathutils import Matrix

sys.path.insert(0, str(Path(__file__).resolve().parent))
import sculpture_plan_0_1_0 as G

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT/'models/blender/Sculpture_0_1_0.blend'
VERSION, PRE, COL, MAT = '0.1.0', 'DS_', 'DS_广场雕塑', 'DS_涂装_红褐'
PHOTO = 'references/广场雕塑/ds02（2026-12）、ds04（2025-05）、ds05（2025-04）'
NOTE = {'名称': '花开中华（单一来源：小红书“璀璨雨花”2025-03-27）', '依据': PHOTO+'；四张照片联合反算',
        '可信度': '轮廓、每条六片、扭转走向、颜色有照片；总高按 10 m 归一，误差约 0.5 m',
        '未核实': '四条旋转对称为推定；板厚、板距按照片估；照片里板槽后面不透光，所以槽里做了往里缩 0.18 m 的芯，深度为推定；顶部内侧怎么连接没有照片，没有加连接件；材质种类和宽面上的竖线没有核实；草下有没有底座不清楚',
        '雕塑版本': VERSION}


def srgb(h):
    c = [int(h[i:i+2], 16)/255 for i in (0, 2, 4)]
    return (*[v/12.92 if v <= .04045 else ((v+.055)/1.055)**2.4 for v in c], 1)


def material():
    m = bpy.data.materials.new(MAT)
    m.use_nodes = True
    p = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    p.inputs['Base Color'].default_value = srgb('8C3F30')
    p.inputs['Roughness'].default_value, p.inputs['Metallic'].default_value = .52, 0.
    m.diffuse_color = srgb('8C3F30')
    m['依据'], m['未核实'] = PHOTO, '颜色目测；是涂装还是耐候钢分不清，按哑光涂装做，没有锈斑'
    return m


def build(col):
    mat, meshes = material(), []
    for name, (V, F, UV, sharp) in [(f'板{k+1}', G.plate(k)) for k in range(G.PLATES)]+[('板槽芯', G.core())]:
        me = bpy.data.meshes.new(f'ME_{PRE}{name}')
        me.from_pydata(V.tolist(), [], F)
        me.materials.append(mat)
        me.uv_layers.new(name='UVMap').data.foreach_set('uv', [c for f in UV for p in f for c in p])
        me.polygons.foreach_set('use_smooth', [True]*len(F))
        keep = {tuple(sorted(e)) for e in sharp}
        me.attributes.new('sharp_edge', 'BOOLEAN', 'EDGE').data.foreach_set('value', [tuple(sorted(e.vertices)) in keep for e in me.edges])
        me.update()
        assert not me.validate(), me.name
        meshes.append(me)
    for i in range(4):
        for me in meshes:
            o = bpy.data.objects.new(f'{PRE}缎带{i+1}_'+me.name.removeprefix(f'ME_{PRE}'), me)
            o.matrix_world = Matrix.Rotation(i*pi/2, 4, 'Z')
            col.objects.link(o)
            for a, b in NOTE.items():
                o[a] = b


def main():
    args = sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s = bpy.context.scene
    s.name = f'南京市中华中学 · 雨花校区 广场雕塑 {VERSION}'
    s.unit_settings.system, s.unit_settings.length_unit = 'METRIC', 'METERS'
    for a, b in NOTE.items():
        s[a] = b
    col = bpy.data.collections.new(COL)
    s.collection.children.link(col)
    build(col)
    print('顶高', round(G.top(), 3), '对象', len(col.objects), '三角面', 4*sum(len(p.vertices)-2 for m in bpy.data.meshes for p in m.polygons), flush=True)
    bpy.context.preferences.filepaths.save_version = 0
    out = Path(args[0]).resolve() if args else OUT
    bpy.ops.wm.save_as_mainfile(filepath=str(out), compress=True)
    print('SAVED', out, flush=True)


if __name__ == '__main__':
    main()
