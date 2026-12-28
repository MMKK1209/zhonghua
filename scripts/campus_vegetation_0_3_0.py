"""植被 0.3.0：在 0.2.0 上增量加教学楼、行政楼屋面的佛甲草。前两批的对象不动，手工改过的也保留。

    blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P scripts/campus_vegetation_0_3_0.py [-- 底本.blend 输出.blend]

范围是全校 0.8.4 里屋面草皮的那些面，上方 2 m 内有设备或墙的地方让开。颜色分绿、黄绿、红褐三种，教学楼的分布取自 2025-06 卫星影像（vegetation_roof_0_3_0.npz），
行政楼没有清楚的影像，按同样比例推定。南楼西边约三分之二现在是温室（用户定过不做温室），那一段单独一个集合。
"""
import ast
from pathlib import Path
import sys

import bpy
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
ARGS = sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
SRC = Path(ARGS[0]).resolve() if ARGS else ROOT/'models/vegetation/Campus_Vegetation_0_2_0.blend'
OUT = Path(ARGS[1]).resolve() if len(ARGS) > 1 else ROOT/'models/vegetation/Campus_Vegetation_0_3_0.blend'
assert SRC != OUT
_src = ast.parse((ROOT/'scripts/campus_vegetation_0_1_0.py').read_text(encoding='utf-8'))
_keep = {'PLANTS', 'INDEX', 'PARTS', '_lib', 'HIDE', 'rot2'}
_src.body = [n for n in _src.body if isinstance(n, (ast.Import, ast.ImportFrom, ast.FunctionDef, ast.ClassDef)) or isinstance(n, ast.Assign) and getattr(n.targets[0], 'id', '') in _keep]
exec(compile(_src, 'campus_vegetation_0_1_0.py', 'exec'))
LAWN = {'佛甲草': '屋顶_佛甲草1m'}
TINT = {0: ('绿', (.58, .80, .58)), 1: ('黄绿', (.92, .84, .66)), 2: ('红褐', (.98, .54, .50))}      # 乘在贴图颜色上
MAP = np.load(ROOT/'scripts/vegetation_roof_0_3_0.npz')
RNG = np.random.default_rng(20261230)
HOUSE = -41.5                                                  # 南楼温室的东头，影像量得，误差约 1 m
bpy.ops.wm.open_mainfile(filepath=str(SRC))
bpy.context.preferences.filepaths.save_version = 0
SC = bpy.context.scene
base = next(c for c in bpy.data.collections if c.name.startswith('底图_全校_0_8_4'))
SITE = {o.name: o for o in base.all_objects}
M = SITE['场地_西区_劳劳亭花园'].matrix_world.copy()
INV = M.inverted()
OLD = {o.name for o in bpy.data.objects if o.library is None}
bpy.ops.wm.save_as_mainfile(filepath=str(OUT), compress=True)
top = child('植被_屋面', SC.collection)
SET = {k: child(f'植被_屋面_{k}', top) for k in ('教学楼', '南楼温室位置', '行政楼')}


def patches():
    """佛甲草的草叶切成 16 块 0.25 m，每块三种颜色。隔一根取一根，加宽 1.4 倍。"""
    PARTS['佛甲草'] = lawn_parts('佛甲草')
    b = PARTS['佛甲草']['blades']
    c = bpy.data.collections.new('ZB_屋顶_佛甲草1m_草叶小块')
    for t, (_, tint) in TINT.items():
        for k in range(16):
            cx, cy = -.5+(k % 4+.5)*.25, -.5+(k//4+.5)*.25
            bag = Bag()
            for q in [q for q in b if abs(q['foot'][0]-cx) <= .125 and abs(q['foot'][1]-cy) <= .125][::2]:
                f = q['foot']
                q = dict(q, co=np.column_stack(((q['co'][:, :2]-f)*1.4+f, q['co'][:, 2])), col=q['col']*np.array((*tint, 1.)))
                bag.blade(q, np.eye(2), (-cx, -cy), 0)
            o = bpy.data.objects.new(f'{c.name}_{t*16+k:02d}', bag.mesh(f'ME_{c.name}_{t*16+k:02d}', PARTS['佛甲草']['mats']))
            o['说明'] = '从屋顶佛甲草资产切出的草叶，颜色乘在顶点色上；材质仍链接资产文件'
            c.objects.link(o)
    return c


def noise(x, y, r=np.random.default_rng(9).random((60, 60))):
    u, v = (x+100)/5, (y+60)/5
    i, j = int(u) % 58, int(v) % 58
    f, g = u-int(u), v-int(v)
    return (r[j, i]*(1-f)+r[j, i+1]*f)*(1-g)+(r[j+1, i]*(1-f)+r[j+1, i+1]*f)*g


share = MAP['share'].cumsum()
CUT = np.quantile([noise(x, y) for x in np.arange(-72, -31, .5) for y in np.arange(-43, -18, .5)], share[:2])


def tone(x, y, admin):
    """这一点的颜色编号。边界上掺一掺，免得成方块。"""
    if admin:
        return int(np.digitize(noise(x, y)+RNG.normal(0, .06), CUT))
    x, y = x+RNG.normal(0, .8), y+RNG.normal(0, .8)
    a = MAP['color']
    return int(a[int(np.clip(y-MAP['box'][1], 0, a.shape[0]-1)), int(np.clip(x-MAP['box'][0], 0, a.shape[1]-1))])


def equipment():
    """屋面以上的全校构件：外框两角和 BVH，局部坐标。只收底图，不收植被，不然几万个实例会拖慢射线。"""
    out = []
    for n, o in SITE.items():
        if o.type != 'MESH' or not o.data.polygons or o.hide_render:
            continue
        T = INV@o.matrix_world
        q = [T@Vector(c) for c in o.bound_box]
        a, b = (Vector([f(v[k] for v in q) for k in range(3)]) for f in (min, max))
        if b.z > 17.2 and a.z < 23.4 and a.x < -13 and b.x > -92 and a.y < 101 and b.y > -45:
            out.append((a, b, BVHTree.FromPolygons([T@v.co for v in o.data.vertices], [tuple(p.vertices) for p in o.data.polygons])))
    return out


def main():
    small = patches()
    tree = bpy.data.node_groups['ZB_撒点_挑块']
    above = equipment()
    data = {k: ([], [], [], [], [], []) for k in SET}          # 点、转角、编号、地面顶点、面、颜色；UV 另算
    uvs = {k: [] for k in SET}
    skipped = 0
    for name in ('JX_屋面_草皮与走道', 'XZ_屋面_绿化分区'):
        o, admin = SITE[name], name.startswith('XZ')
        T = INV@o.matrix_world
        for p in o.data.polygons:
            if '草皮' not in o.data.materials[p.material_index].name:
                continue
            v = [T@o.data.vertices[i].co for i in p.vertices]
            if (v[1]-v[0]).cross(v[2]-v[0]).z < 1e-4:
                continue
            x0, x1, y0, y1, z = min(q.x for q in v), max(q.x for q in v), min(q.y for q in v), max(q.y for q in v), max(q.z for q in v)
            assert abs((x1-x0)*(y1-y0)-p.area) < .02, '不是矩形'
            nx, ny = max(round((x1-x0)/.25), 1), max(round((y1-y0)/.25), 1)
            sx, sy = (x1-x0)/nx, (y1-y0)/ny
            for j in range(ny):
                for i in range(nx):
                    cx, cy = x0+(i+.5)*sx, y0+(j+.5)*sy
                    if any(b.ray_cast(Vector((cx, cy, z+2)), Vector((0, 0, -1)), 1.985)[0] for a, c, b in above if a.x < cx < c.x and a.y < cy < c.y and a.z < z+2 and c.z > z+.015):
                        skipped += 1
                        continue
                    key = '行政楼' if admin else '南楼温室位置' if cy < 20 and cx < HOUSE else '教学楼'
                    P, R, I, V, F, C = data[key]
                    t = tone(cx, cy, admin)
                    P.append((cx, cy, z+.004))
                    R.append((0, 0, int(RNG.integers(0, 4))*math.pi/2+RNG.uniform(-.1, .1)))
                    I.append(t*16+int(RNG.integers(0, 16)))
                    a = len(V)
                    q = [(x0+i*sx, y0+j*sy), (x0+(i+1)*sx, y0+j*sy), (x0+(i+1)*sx, y0+(j+1)*sy), (x0+i*sx, y0+(j+1)*sy)]
                    V += [(*w, z+.006) for w in q]
                    F.append((a, a+1, a+2, a+3))
                    C += [(*TINT[t][1], 1.)]*4
                    uvs[key] += q
    for key, (P, R, I, V, F, C) in data.items():
        name, grade = f'ZB_屋面_{key}_佛甲草', '推' if key != '教学楼' else '照'
        basis = {'教学楼': '90_16（2022）看得到草皮；颜色分布取自 2025-06 卫星影像', '行政楼': '90_16（2022）看得到草皮；颜色分布推定', '南楼温室位置': '90_16（2022）是草皮；2024-10 以后盖了温室，用户定过不做温室，关掉本集合就是现状'}[key]
        me = bpy.data.meshes.new('ME_'+name+'_地面')
        me.from_pydata(V, [], F)
        me.materials.append(PARTS['佛甲草']['ground'])
        me.uv_layers.new(name='UVMap').data.foreach_set('uv', np.array(uvs[key], np.float32).ravel())
        me.color_attributes.new('Color', 'FLOAT_COLOR', 'POINT').data.foreach_set('color', np.array(C, np.float32).ravel())
        pt = bpy.data.meshes.new('ME_'+name+'_草叶')
        pt.from_pydata(P, [], [])
        pt.attributes.new('rot', 'FLOAT_VECTOR', 'POINT').data.foreach_set('vector', np.array(R, np.float32).ravel())
        pt.attributes.new('idx', 'INT', 'POINT').data.foreach_set('value', np.array(I, np.int32))
        for m, tail in ((me, '_地面'), (pt, '_草叶')):
            o = bpy.data.objects.new(name+tail, m)
            o.matrix_world = M
            SET[key].objects.link(o)
            note(o, LAWN['佛甲草'], grade, basis, 区='屋面', 面积=round(sum(p.area for p in me.polygons), 1))
        md = o.modifiers.new('撒点', 'NODES')
        md.node_group = tree
        getattr(md.properties.inputs, next(i.identifier for i in tree.interface.items_tree if i.name == '植物')).value = small
        k = np.bincount(np.array(I)//16, minlength=3)/len(I)
        print('屋面', key, len(P), '块', round(sum(p.area for p in me.polygons), 1), 'm²，绿、黄绿、红褐', k.round(2), flush=True)
    print('让开设备', skipped, '块')
    SC.name, SC['版本'], SC['底本'] = '植被 0.3.0', '植被 0.3.0', SRC.name
    for lib in bpy.data.libraries:
        lib.filepath = bpy.path.relpath(bpy.path.abspath(lib.filepath), start=str(OUT.parent)).replace('\\', '/')
    assert OLD <= {o.name for o in bpy.data.objects}, '原有对象少了'
    bpy.data.orphans_purge(do_recursive=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(OUT), compress=True)
    print('SAVED', OUT, round(OUT.stat().st_size/1e6, 1), 'MB')


main()
