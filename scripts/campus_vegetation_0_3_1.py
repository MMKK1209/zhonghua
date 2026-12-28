"""植被 0.3.1：底图从全校 0.8.4 换成 0.8.5，雕塑柱脚底下的草叶让开。植物一棵不动，手工改过的也保留。用户 2026-12-28 要求。

    blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P scripts/campus_vegetation_0_3_1.py [-- 底本.blend 输出.blend]

只改链接的文件名，不重新链接对象，所以植被里引用的底图对象都还在原位。
"""
from pathlib import Path
import sys

import bpy
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'scripts'))
import sculpture_plan_0_1_0 as G

ARGS = sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
SRC = Path(ARGS[0]).resolve() if ARGS else ROOT/'models/vegetation/Campus_Vegetation_0_3_0.blend'
OUT = Path(ARGS[1]).resolve() if len(ARGS) > 1 else ROOT/'models/vegetation/Campus_Vegetation_0_3_1.blend'
OLD, NEW = 'Zhonghua_Yuhua_0_8_4.blend', 'Zhonghua_Yuhua_0_8_5.blend'
AT, SCULPT, EDGE = (49.5, -31.0, 4.0), 'DS_广场雕塑', .02


def legs():
    """四条柱脚在地面的矩形，局部坐标，四角。"""
    k = G.HEIGHT/G.RAW
    a1, d0 = G.FOOT
    q = np.array([(d0-EDGE, -a1-EDGE), (d0+G.THICK+EDGE, -a1-EDGE), (d0+G.THICK+EDGE, -a1+G.WIDE+EDGE), (d0-EDGE, -a1+G.WIDE+EDGE)])*k
    out = []
    for i in range(4):
        c, s = [(1, 0), (0, 1), (-1, 0), (0, -1)][i]
        out.append(q@np.array([[c, s], [-s, c]])+AT[:2])
    return out


def under(p):
    """点在不在柱脚里。矩形都与坐标轴平行。"""
    r = np.zeros(len(p), bool)
    for q in legs():
        r |= ((p[:, :2] > q.min(0)) & (p[:, :2] < q.max(0))).all(1)
    return r


def main():
    assert SRC != OUT
    bpy.ops.wm.open_mainfile(filepath=str(SRC))
    bpy.context.preferences.filepaths.save_version = 0
    s = bpy.context.scene
    local = {o.name for o in bpy.data.objects if o.library is None}
    bpy.ops.wm.save_as_mainfile(filepath=str(OUT), compress=True)
    libs = [l for l in bpy.data.libraries if Path(l.filepath).name == OLD]
    assert len(libs) == 1, [l.filepath for l in bpy.data.libraries][:3]
    lib = libs[0]
    lib.filepath = lib.filepath.replace(OLD, NEW)
    lib.name = NEW
    lib.reload()
    base = next(c for c in bpy.data.collections if c.library is None and c.name.startswith('底图_全校_'))
    base.name = '底图_全校_0_8_5（链接）'
    if not any(o.name.startswith('DS_') for o in base.all_objects):       # 底图是按集合链接的，新集合不在里面就补链
        with bpy.data.libraries.load(bpy.path.abspath(lib.filepath), link=True, relative=True) as (a, b):
            b.collections = [SCULPT]
        base.children.link(b.collections[0])
    bpy.context.view_layer.update()                           # 重新载入后坐标要刷新，不然底图都在原点
    inv = next(o for o in base.all_objects if o.name == '场地_西区_广场草坪').matrix_world.inverted()
    cut = {}
    for o in [o for o in bpy.data.objects if o.library is None and o.type == 'MESH' and o.name.endswith('_草叶') and o.modifiers]:
        T = np.array(inv@o.matrix_world)
        me, n = o.data, len(o.data.vertices)
        c = np.empty(n*3, np.float32)
        me.vertices.foreach_get('co', c)
        p = c.reshape(-1, 3)@T[:3, :3].T+T[:3, 3]
        hit = under(p)
        if not hit.any():
            continue
        assert len(me.edges) == 0 and me.users == 1, o.name
        keep, nm = ~hit, bpy.data.meshes.new(me.name+'_新')
        nm.from_pydata(c.reshape(-1, 3)[keep].tolist(), [], [])
        for a in me.attributes:
            if a.name == 'position' or a.name.startswith('.') or a.domain != 'POINT':
                continue
            key, w, t = {'FLOAT_VECTOR': ('vector', 3, np.float32), 'INT': ('value', 1, np.int32), 'FLOAT': ('value', 1, np.float32), 'BOOLEAN': ('value', 1, bool)}[a.data_type]
            v = np.empty(n*w, t)
            a.data.foreach_get(key, v)
            nm.attributes.new(a.name, a.data_type, 'POINT').data.foreach_set(key, v.reshape(n, w)[keep].ravel())
        name = me.name
        o.data = nm
        bpy.data.meshes.remove(me)
        nm.name = name
        cut[o.name] = int(hit.sum())
        o['让开雕塑'] = f'雕塑柱脚底下去掉 {cut[o.name]} 块草叶（植被 0.3.1）'
    assert list(cut) == ['ZB_前广场_01_草坪_草叶'], cut
    print('让开', cut)
    s.name, s['版本'], s['底本'], s['底图'] = '植被 0.3.1', '植被 0.3.1', SRC.name, '全校 0.8.5'
    for l in bpy.data.libraries:
        l.filepath = bpy.path.relpath(bpy.path.abspath(l.filepath), start=str(OUT.parent)).replace('\\', '/')
    assert local == {o.name for o in bpy.data.objects if o.library is None}, '本文件的对象有增减'
    bpy.ops.wm.save_as_mainfile(filepath=str(OUT), compress=True)
    print('SAVED', OUT, round(OUT.stat().st_size/1e6, 1), 'MB')


if __name__ == '__main__':
    main()
