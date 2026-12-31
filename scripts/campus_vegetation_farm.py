"""植被：教学楼屋面和南楼温室位置的佛甲草换成 66 垄菜地，底图换成放了温室的全校。用户 2026-12-31 看图 2 同意，季节 11 月下旬。

    blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P scripts/campus_vegetation_farm.py [-- 底本.blend 输出.blend]

版本号见下面的 SRC、OUT。平面和每垄种什么在 roof_farm_plan.py。作物链接 models/crops/assets，按点撒，每垄一个对象，换种只改那一垄。
默认显示远景版；「植被_屋顶农场_近景」里是同样位置的近景版，关着。行政楼屋面和其余植被不动。
"""
import math
from pathlib import Path
import sys

import bpy
import numpy as np
from mathutils import Matrix, Vector

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'scripts'))
import roof_farm_plan as R

ARGS = sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
VEG = ROOT/'models/vegetation'
FROM, VERSION, CAMPUS = '0.3.9', '0.3.10', '0.8.13'
SRC = Path(ARGS[0]).resolve() if ARGS else VEG/f"Campus_Vegetation_{FROM.replace('.', '_')}.blend"
OUT = Path(ARGS[1]).resolve() if len(ARGS) > 1 else VEG/f"Campus_Vegetation_{VERSION.replace('.', '_')}.blend"
NEW, GROUP, TOP = f"Zhonghua_Yuhua_{CAMPUS.replace('.', '_')}.blend", '屋顶农场_温室', '植被_屋顶农场'
CROPS = ROOT/'models/crops/assets'
FILE = {'生菜': 'Lettuce', '紫叶生菜': 'LettucePurple', '青菜': 'BokChoy', '甘蓝': 'Cabbage', '小葱': 'Scallion', '菜苗': 'Seedling', '土垄': 'SoilBed'}
ROWS = {'生菜': (.32, (-.3, 0, .3)), '紫叶生菜': (.34, (-.3, 0, .3)), '青菜': (.25, (-.27, 0, .27)), '甘蓝': (.5, (-.24, .24)), '小葱': (.16, (-.28, -.09, .1, .28)), '菜苗': (.12, (-.32, -.16, 0, .16, .32))}
def ridges(r, axis):
    """一垄并排两条土垄；被设备占去一截、不够宽的只放一条。"""
    return (-.55, .55) if (r[3]-r[2] if axis == 'x' else r[1]-r[0]) > 2.2 else (0.,)


GONE = ('植被_屋面_教学楼', '植被_屋面_南楼温室位置')


def child(name, parent):
    c = bpy.data.collections.new(name)
    assert c.name == name, c.name
    parent.children.link(c)
    return c


def link(crop, lod):
    with bpy.data.libraries.load(str(CROPS/f'{FILE[crop]}.blend'), link=True, relative=True) as (a, b):
        b.collections = [f'NZ_{crop}_LOD{lod}']
    return b.collections[0]


def scatter(name, col, pts, src, M, note):
    """pts: (x, y, z, 转角, 缩放 3 个)"""
    a = np.array(pts, float)
    me = bpy.data.meshes.new('ME_'+name)
    me.from_pydata(a[:, :3].tolist(), [], [])
    me.attributes.new('rot', 'FLOAT_VECTOR', 'POINT').data.foreach_set('vector', np.c_[0*a[:, 3], 0*a[:, 3], a[:, 3]].astype('f4').ravel())
    me.attributes.new('scl', 'FLOAT_VECTOR', 'POINT').data.foreach_set('vector', a[:, 4:7].astype('f4').ravel())
    o = bpy.data.objects.new(name, me)
    assert o.name == name, o.name
    col.objects.link(o)
    o.matrix_world = M
    md = o.modifiers.new('撒点', 'NODES')
    tree = md.node_group = bpy.data.node_groups['ZB_撒点']
    getattr(md.properties.inputs, next(i.identifier for i in tree.interface.items_tree if i.name == '植物')).value = src
    for k, v in note.items():
        o[k] = v
    return len(a)


def rows(r, axis, step, offs, rng, margin=.3):
    """一块矩形里的株位，axis 是垄的长向。行是直的，每行起点随机、株位略有偏移，免得各垄横着对齐，看出格子。"""
    x0, x1, y0, y1 = r
    a, b, mid = (x0, x1, (y0+y1)/2) if axis == 'x' else (y0, y1, (x0+x1)/2)
    j = min(.035, step*.15)
    for c in ridges(r, axis):
        first = rng.uniform(0, step)
        for k, q in enumerate(offs):
            t = a+margin+(first+k*step/2) % step
            while t <= b-margin:
                u, v = t+rng.uniform(-j, j), mid+c+q+rng.uniform(-j, j)*.7
                yield (u, v) if axis == 'x' else (v, u)
                t += step


def ridge(r, axis, rng):
    """直段和两头：(直段点, 端头点)。直段 1 m 一节，略微伸缩凑满；逐节左右翻、逐条前后翻，看不出 1 m 一重复。"""
    x0, x1, y0, y1 = r
    a, b, mid = (x0, x1, (y0+y1)/2) if axis == 'x' else (y0, y1, (x0+x1)/2)
    a, b, z, t = a+.3, b-.3, R.Z+R.SOIL, 0 if axis == 'x' else math.pi/2
    n = max(1, round(b-a))
    w = (b-a)/n
    at = lambda u, v: (u, v) if axis == 'x' else (v, u)
    S, E = [], []
    for c in ridges(r, axis):
        f = float(rng.choice((-1, 1)))
        S += [(*at(a+(i+.5)*w, mid+c), z, t, w*rng.choice((-1, 1)), f, 1) for i in range(n)]
        E += [(*at(b-.5, mid+c), z, t, 1, f, 1), (*at(a+.5, mid+c), z, t+math.pi, 1, -f, 1)]      # 另一头转了 180°，前后要再翻一次才接得上
    return S, E


def main():
    assert SRC != OUT and (ARGS or not OUT.exists()), OUT
    bpy.ops.wm.open_mainfile(filepath=str(SRC))
    bpy.context.preferences.filepaths.save_version = 0
    s = bpy.context.scene
    local = {o.name for o in bpy.data.objects if o.library is None}
    bpy.ops.wm.save_as_mainfile(filepath=str(OUT), compress=True)
    lib, = [l for l in bpy.data.libraries if Path(l.filepath).name.startswith('Zhonghua_Yuhua_')]
    lib.filepath = lib.filepath.replace(Path(lib.filepath).name, NEW)
    lib.name = NEW
    path = bpy.path.abspath(lib.filepath)
    lib.reload()                                               # 重新载入后 lib 不能再用
    base = next(c for c in bpy.data.collections if c.library is None and c.name.startswith('底图_全校_'))
    base.name = f'底图_全校_{CAMPUS.replace(".", "_")}（链接）'
    with bpy.data.libraries.load(path, link=True, relative=True) as (a, b):
        b.collections = [GROUP]
    base.children.link(b.collections[0])
    bpy.context.view_layer.update()
    assert any(o.name == 'JX_屋面_菜地土面' for o in base.all_objects), '底图里的教学楼不是 0.3.1'
    M = next(o for o in base.all_objects if o.name == '场地_西区_劳劳亭花园').matrix_world.copy()
    roof = next(o for o in base.all_objects if o.name == 'JX_屋面_菜地土面').matrix_world@Matrix.Translation((50, -50, -R.Z))
    assert max(abs(roof[i][j]-M[i][j]) for i in range(3) for j in range(4)) < 1e-3, '教学楼和场地的坐标不一致'
    for n in GONE:
        c = bpy.data.collections[n]
        for o in list(c.objects):
            bpy.data.objects.remove(o, do_unlink=True)
        bpy.data.collections.remove(c)
    top = child(TOP, s.collection)
    far = {k: child(f'{TOP}_{k}', top) for k in ('土垄', *ROWS)}
    near = child(TOP+'_近景', top)
    near.hide_viewport = near.hide_render = True
    src = {}
    for lod in (0, 1):
        for k in ROWS:
            src[k, lod] = link(k, lod)
        c = link('土垄', lod)
        for part, names in (('直段', ('直段', '滴灌管')), ('端头', ('端头',))):      # 资产里三个部件在一个集合，撒点要分开
            q = src[part, lod] = bpy.data.collections.new(f'NC_土垄_{part}_LOD{lod}')
            for o in c.objects:
                if o.name.endswith(names):
                    q.objects.link(o)
            assert len(q.objects) == len(names)
    rng, made, count = np.random.default_rng(20261231), set(), {}
    for bed, zone, crop, axis, r in R.beds():
        seg, end, pts = [], [], []
        for q in R.clear(r):
            a, b = ridge(q, axis, rng)
            seg += a
            end += b
            if crop in ROWS:
                step, offs = ROWS[crop]
                pts += [(x, y, R.Z+R.SOIL+R.RIDGE, rng.uniform(0, 6.283), *[rng.uniform(.9, 1.1)]*3) for x, y in rows(q, axis, step, offs, rng)]
        note = dict(依据=f'{R.NOTE}；{R.SAID}', 可信度='垄的位置高，种什么是推定', 未核实='11 月下旬没有农场实景', 区=zone, 垄号=bed, 作物=crop if crop != '空' else '翻好的空地')
        for lod in (0, 1):
            tail = '' if lod else '_近景'
            for part, p in (('直段', seg), ('端头', end)):
                n = f'NC_屋顶_{bed}_土垄{part}{tail}'
                scatter(n, far['土垄'] if lod else near, p, src[part, lod], M, note)
                made.add(n)
            if pts:
                n = f'NC_屋顶_{bed}_{crop}{tail}'
                k = scatter(n, far[crop] if lod else near, pts, src[crop, lod], M, note)
                made.add(n)
                count[crop] = count.get(crop, 0)+(k if lod else 0)
    s.name, s['版本'], s['底本'], s['底图'] = f'植被 {VERSION}', f'植被 {VERSION}', SRC.name, f'全校 {CAMPUS}'
    for l in bpy.data.libraries:
        l.filepath = bpy.path.relpath(bpy.path.abspath(l.filepath), start=str(OUT.parent)).replace('\\', '/')
    now = {o.name for o in bpy.data.objects if o.library is None}
    lost = local-now
    assert now-local == made and all(n.startswith(('ZB_屋面_教学楼_', 'ZB_屋面_南楼温室位置_')) for n in lost) and len(lost) == 4, (lost, len(now-local-made))
    bpy.data.orphans_purge(do_local_ids=True, do_linked_ids=True, do_recursive=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(OUT), compress=True)
    print('SAVED', OUT, round(OUT.stat().st_size/1e6, 1), 'MB', count, '去掉', sorted(lost), '新增', len(made))


if __name__ == '__main__':
    main()
