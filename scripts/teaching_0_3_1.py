"""教学楼单体 0.3.1：从 0.3.0 增量，屋面由草皮改成教学农场的菜地。只换「JX_屋面_草皮与走道」一个对象，其余不动。

blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P scripts/teaching_0_3_1.py [-- 输出.blend]

用户 2026-12-31 看图 1、图 2 同意。平面在 roof_farm_plan.py。作物在植被文件里，温室在全校文件里，这里只有土面、砖和压边。
南楼西段是温室的位置，做成平地。太阳能板和空调外机按计划不做，占地空着。
"""
import json
from pathlib import Path
import sys

import bpy
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import roof_farm_plan as R
import teaching_0_1_0 as B

ROOT = Path(__file__).resolve().parents[1]
BASE, OUT = ROOT/'models/blender/Teaching_0_3_0.blend', ROOT/'models/blender/Teaching_0_3_1.blend'
PREV = ROOT/'previews/Teaching_0_3_1'
VERSION, REVIEW = '0.3.1', '教学楼 0.3.1 复核'
TAG = '教学楼 '+VERSION
OLD = 'JX_屋面_草皮与走道'
NEW = ('JX_屋面_地面与压边', 'JX_屋面_红砖走道', 'JX_屋面_菜地土面')
SOIL, BRICK = 'JX_专项_屋面菜土', 'JX_石材_屋面红砖'
O = (-50, 50, R.Z)                                             # 沿用旧对象的原点


class Mesh:
    def __init__(s):
        s.v, s.f, s.m = [], [], []

    def box(s, x0, x1, y0, y1, z0, z1, m=0):
        k = len(s.v)
        s.v += [(x-O[0], y-O[1], z) for z in (z0, z1) for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))]
        for f in ((4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7), (3, 2, 1, 0)):
            s.f.append(tuple(k+i for i in f))
            s.m.append(m)

    def mesh(s, name, mats):
        me = bpy.data.meshes.new(name)
        me.from_pydata(s.v, [], s.f)
        for m in mats:
            me.materials.append(bpy.data.materials[m])
        me.polygons.foreach_set('material_index', s.m)
        me.update()
        uv = me.uv_layers.new(name='UVMap').data
        for p in me.polygons:
            i, j = ((1, 2), (0, 2), (0, 1))[max(range(3), key=lambda a: abs(p.normal[a]))]
            for l in p.loop_indices:
                c = me.vertices[me.loops[l].vertex_index].co
                uv[l].uv = c[i], c[j]
        return me


def materials():
    with bpy.data.libraries.load(str(ROOT/'models/crops/assets/SoilBed.blend'), link=False) as (a, b):
        b.materials = ['NZ_菜土']                               # 和土垄资产同一张贴图，颜色接得上
    m = b.materials[0]
    m.name = SOIL
    m['依据'], m['未核实'] = R.NOTE+'；学校视频 nc13', '颜色目测'
    m.asset_clear()
    m = bpy.data.materials.new(BRICK)
    m.use_nodes = True
    p = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED').inputs
    c = (.50, .27, .23)
    p['Base Color'].default_value, p['Roughness'].default_value = (*c, 1), .85
    m.diffuse_color, m.roughness = (*c, 1), .85
    m['依据'], m['未核实'] = R.NOTE+'：粉红色方砖', '砖的尺寸按 0.45 m，颜色目测'


def main():
    args = sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
    out = Path(args[0]).resolve() if args else OUT
    assert args or not out.exists(), f'不覆盖已有文件 {out}'
    bpy.ops.wm.open_mainfile(filepath=str(BASE))
    old = bpy.data.objects[OLD]
    M, cols = old.matrix_world.copy(), list(old.users_collection)
    was = old.data
    bpy.data.objects.remove(old, do_unlink=True)
    bpy.data.meshes.remove(was)
    materials()
    soil = [r[1:5] for r in R.ZONES.values()]
    blocks = soil+R.WALKS
    ring = R.minus(R.union([(a-R.KERB, b+R.KERB, c-R.KERB, d+R.KERB) for a, b, c, d in blocks]), blocks)
    heads = [(a-.35, b+.35, c-.35, d+.35) for a, b, c, d in B.T.STAIRHEAD.values()]
    field = B.polygons(5, .30)
    z = 0
    P, Q, S = Mesh(), Mesh(), Mesh()
    for r in R.minus(field, blocks+ring+heads):
        P.box(*r, z-.010, z+.04, 0)
    for r in R.minus(ring, heads):
        P.box(*r, z-.010, z+R.KERB_TOP, 1)
    for x, y, w in B.T.VENTS:                                  # 原有风口照旧
        P.box(x-w/2, x+w/2, y-.45, y+.45, z-.020, z+.95, 2)
        P.box(x-w/2-.12, x+w/2+.12, y-.57, y+.57, z+.95, z+1.05, 2)
    for *r, t in R.bricks():
        Q.box(*r, z+R.SOIL-.06 if t < R.WALK_TOP else z+.02, z+t, 0)
    for r in R.WALKS:
        Q.box(*r, z-.010, z+R.WALK_TOP-.006, 1)               # 砖缝里的砂浆
    for r in soil:
        S.box(*r, z-.010, z+R.SOIL, 0)
    unknown = ('压边的宽和高为推定；太阳能板和空调外机没有做', '砖的尺寸为推定；踏步砖的间距按航拍目测', '中楼楼梯间 2 门前的土面收了 1.2 m 留通道，长廊中段让开原有风口')
    made = {}
    for name, m, mats, u in zip(NEW, (P, Q, S), ((B.PAVING, B.STONE, B.DARK), (BRICK, B.STONE), (SOIL,)), unknown):
        me = m.mesh('ME_'+name[3:], mats)
        o = bpy.data.objects.new(name, me)
        assert o.name == name
        for c in cols:
            c.objects.link(o)
        o.matrix_world = M
        o['依据'], o['可信度'], o['未核实'], o['版本'], o[REVIEW] = f'{R.NOTE}；{R.SAID}', '范围、走道和垄间踏步砖由航拍量得', u, TAG, '新增，替换草皮与走道'
        made[name] = len(me.polygons)
    a = bpy.data.objects[NEW[2]].data
    a.color_attributes.new('Color', 'FLOAT_COLOR', 'POINT').data.foreach_set('color', np.full(4*len(a.vertices), .92, 'f4'))      # 土的贴图要乘顶点色
    for s in bpy.data.scenes:
        if '版本' in s:
            s['版本'] = str(s['版本']).replace('0.3.0', VERSION)
    bpy.data.orphans_purge(do_recursive=True)
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(out), compress=True)
    if not args:
        PREV.mkdir(parents=True, exist_ok=True)
        (PREV/'changes.json').write_text(json.dumps(dict(base=BASE.name, 去掉=[OLD], 新增=made, 土面=round(sum((b-a)*(d-c) for a, b, c, d in soil), 1)), ensure_ascii=False, indent=1)+'\n', encoding='utf-8')
    print('SAVED', out, made, '土面', round(sum((b-a)*(d-c) for a, b, c, d in soil), 1), 'm²')


if __name__ == '__main__':
    main()
