"""植被 0.3.8：底图换成全校 0.8.11；行政楼北面东边小路挪了位置，两侧地被重新裁边，一棵香樟往东让 1 m。用户 2026-12-31 批准。

    blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P scripts/campus_vegetation_0_3_8.py [-- 底本.blend 输出.blend]

地被是 1 m 小块按点撒的：伸出新边线的块去掉，空出来的地方从大到小补，其余点不动。平面在 road_plan_0_8_11.py。
"""
import math
from pathlib import Path
import sys

import bpy
import numpy as np
from mathutils import Matrix, Vector

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'scripts'))
import road_plan_0_8_11 as W

ARGS = sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
SRC = Path(ARGS[0]).resolve() if ARGS else ROOT/'models/vegetation/Campus_Vegetation_0_3_7.blend'
OUT = Path(ARGS[1]).resolve() if len(ARGS) > 1 else ROOT/'models/vegetation/Campus_Vegetation_0_3_8.blend'
OLD, NEW = 'Zhonghua_Yuhua_0_8_10.blend', 'Zhonghua_Yuhua_0_8_11.blend'
VERSION, CAMPUS = '0.3.8', '0.8.11'
R = W.apply()
BEDS = {'ZB_道路花坛_06_绿地被': ('花坛2', (-52.2, -48.5)), 'ZB_道路花坛_07_绿地被': ('花坛3', (-44.9, -42.6))}      # 只在这段 x 里补
TREE, TO, KEEP = 'V192', (-43.5, -12.4), .16                  # 香樟让到离新边线 1.1 m，树脚留空半径同 0.2.0
PHOTO = '北面正面照片 references/行政楼/xz01'
FIELD = (('position', 'co'), ('rot', 'rot'), ('scl', 'scl'))


def lines(bed):
    """花坛各边收边条的里线：(外线, 宽)。"""
    k = '17南3' if bed == '花坛2' else '17南5'
    return [(R.EDGE[bed], R.EDGE_W), (R.CH[k]['pts'], R.KERB['w'])]+([([*W.WEST[:2]], R.EDGE_W)] if bed == '花坛2' else [])


LINES = {bed: lines(bed) for bed in ('花坛2', '花坛3')}


def clear(bed, x, y):
    """离花坛里线的距离，负的是在外面。x、y 可以是数组。"""
    x, y = np.asarray(x, float), np.asarray(y, float)
    out = np.full(x.shape, 99.)
    for l, w in LINES[bed]:
        q = np.array(l, float)
        for a, b in zip(q, q[1:]):
            d = b-a
            t = np.clip(((x-a[0])*d[0]+(y-a[1])*d[1])/max(d@d, 1e-12), 0, 1)
            out = np.minimum(out, np.hypot(x-a[0]-t*d[0], y-a[1]-t*d[1])-w)
    return np.where(R.inside(x, y, R.BED[bed]), out, -9.)


def get(me):
    out = []
    for a, _ in FIELD:
        v = np.empty(len(me.vertices)*3, 'f4')
        me.attributes[a].data.foreach_get('vector', v)
        out.append(v.reshape(-1, 3))
    return np.concatenate(out, 1)


def fits(bed, x, y, half):
    a, b = np.meshgrid((-half, 0, half), (-half, 0, half))
    return bool((clear(bed, x+a, y+b) >= -.02).all())


def pressed(bed, x, y, half):
    """压到新小路或它的收边条。只看新边线，别处的边原来怎么铺就怎么留。"""
    a, b = np.meshgrid(np.linspace(-half, half, 5), np.linspace(-half, half, 5))
    q = np.array(W.WEST if bed == '花坛2' else W.EAST, float)
    d = np.full(a.shape, 99.)
    for m, n in zip(q, q[1:]):
        v = n-m
        t = np.clip(((x+a-m[0])*v[0]+(y+b-m[1])*v[1])/max(v@v, 1e-12), 0, 1)
        d = np.minimum(d, np.hypot(x+a-m[0]-t*v[0], y+b-m[1]-t*v[1]))
    return bool((R.inside(x+a, y+b, R.PAVE['北面小路2']) | (d < R.EDGE_W-.03)).any())


def bedding(o, bed, span, rng):
    q = get(o.data).astype(float)
    ok = np.array([not pressed(bed, p[0], p[1], p[6]/1.09/2) for p in q])
    s = .0625
    X, Y = np.meshgrid(np.arange(span[0], span[1], s)+s/2, np.arange(-15.6, -8.8, s)+s/2)
    free = clear(bed, X, Y) > .01
    if bed == '花坛3':
        free &= np.hypot(X-TO[0], Y-TO[1]) > KEEP
    for p in q[ok]:
        h = p[6]/1.09/2+.02
        free &= ~((np.abs(X-p[0]) < h) & (np.abs(Y-p[1]) < h))
    add = []
    for w in (1., .75, .5, .375, .3):
        n = max(1, round(w/s))
        for j in range(0, free.shape[0]-n+1):
            for i in range(0, free.shape[1]-n+1):
                if free[j:j+n, i:i+n].mean() > {1.: .97, .75: .9, .5: .7, .375: .4, .3: .2}[w]:
                    x, y = X[j, i]+(n-1)*s/2, Y[j, i]+(n-1)*s/2
                    if not fits(bed, x, y, w/2-.03):
                        continue
                    k = w*rng.uniform(1.07, 1.13)
                    add.append((x, y, .08, 0, 0, rng.integers(-1, 3)*math.pi/2+rng.uniform(-.09, .09), k, k, rng.uniform(.9, 1.06) if w > .6 else rng.uniform(.62, .85)))
                    free[j:j+n, i:i+n] = False
    out = np.concatenate([q[ok], np.array(add)]) if add else q[ok]
    me = bpy.data.meshes.new(o.data.name)
    me.from_pydata(out[:, :3].tolist(), [], [])
    for k, a in enumerate(('rot', 'scl')):
        me.attributes.new(a, 'FLOAT_VECTOR', 'POINT').data.foreach_set('vector', out[:, 3+3*k:6+3*k].astype('f4').ravel())
    old = o.data
    name = old.name
    o.data = me
    bpy.data.meshes.remove(old)
    me.name = name
    o['株数'], o['依据'] = len(out), f"{o['依据']}；{PHOTO}"
    o['复核'] = f'{VERSION}：随小路重新裁边'
    return dict(原有=len(q), 去掉=int((~ok).sum()), 补=len(add), 没盖住平方米=round(float(free.sum())*s*s, 2))


def main():
    assert SRC != OUT
    bpy.ops.wm.open_mainfile(filepath=str(SRC))
    bpy.context.preferences.filepaths.save_version = 0
    s = bpy.context.scene
    local = {o.name for o in bpy.data.objects if o.library is None}
    bpy.ops.wm.save_as_mainfile(filepath=str(OUT), compress=True)
    libs = [l for l in bpy.data.libraries if Path(l.filepath).name == OLD]
    assert len(libs) == 1
    lib = libs[0]
    lib.filepath = lib.filepath.replace(OLD, NEW)
    lib.name = NEW
    lib.reload()
    base = next(c for c in bpy.data.collections if c.library is None and c.name.startswith('底图_全校_'))
    base.name = f'底图_全校_{CAMPUS.replace(".", "_")}（链接）'
    bpy.context.view_layer.update()
    assert any(o.name == 'XZ_外立面_北面三四层_白色竖片与窗' and o.get('版本') == '行政楼 0.2.2' for o in base.all_objects), '底图里的行政楼不是 0.2.2'
    rng = np.random.default_rng(20261231)
    for n, (bed, span) in BEDS.items():
        print('地被', n, bedding(bpy.data.objects[n], bed, span, rng), flush=True)
    M = next(o for o in base.all_objects if o.name == '场地_西区_劳劳亭花园').matrix_world
    d = None
    for o in [o for o in bpy.data.objects if o.library is None and o.name.startswith(f'ZB_{TREE}_')]:
        p = M.inverted()@o.matrix_world.translation
        d = M.to_3x3()@Vector((TO[0]-p.x, TO[1]-p.y, 0))
        o.matrix_world = Matrix.Translation(d)@o.matrix_world
        o['复核'] = f'{VERSION}：小路加宽，往东让 {TO[0]-p.x:.2f} m'
    assert d is not None
    s.name, s['版本'], s['底本'], s['底图'] = f'植被 {VERSION}', f'植被 {VERSION}', SRC.name, f'全校 {CAMPUS}'
    for l in bpy.data.libraries:
        l.filepath = bpy.path.relpath(bpy.path.abspath(l.filepath), start=str(OUT.parent)).replace('\\', '/')
    assert local == {o.name for o in bpy.data.objects if o.library is None}, '本文件的对象有增减'
    bpy.ops.wm.save_as_mainfile(filepath=str(OUT), compress=True)
    print('SAVED', OUT, round(OUT.stat().st_size/1e6, 1), 'MB')


if __name__ == '__main__':
    main()
