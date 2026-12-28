"""按编号修改植被文件：挪、转、缩放、换种、删、加。结果存成新文件，不覆盖原文件；改了什么写进场景属性「修改记录」。

    blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P scripts/vegetation_edit.py -- 原文件.blend 修改.json 新文件.blend

修改.json 是一个列表，坐标是全校局部坐标（米，x 向东、y 向北）：
    {"编号": "V128", "挪到": [-112.5, -81.0]}          根部高度自动按地面算
    {"编号": "V128", "转": 90, "缩放": 0.9}            在原来的基础上转多少度、乘多少倍
    {"编号": "V128", "换成": "乔木_香樟"}              名称见 models/vegetation/index.json
    {"编号": "V128", "删": true}
    {"编号": "V300", "加": "灌木_圆球绿", "挪到": [-60, 30]}
也可以直接在 Blender 里拖 ZB_V编号_ 开头的对象，存盘就行，之后再用本工具或增量脚本都会保留。
"""
import json
import math
from pathlib import Path
import sys

import bpy
from mathutils import Matrix, Vector

ROOT = Path(__file__).resolve().parents[1]
INDEX = {r['name']: r for r in json.loads((ROOT/'models/vegetation/index.json').read_text(encoding='utf-8'))}


def main(src, todo, out):
    assert src != out, '不能覆盖原文件'
    bpy.ops.wm.open_mainfile(filepath=str(src))
    bpy.context.preferences.filepaths.save_version = 0
    sc = bpy.context.scene
    base = next(c for c in bpy.data.collections if c.name.startswith('底图_全校'))
    M = next(o for o in base.all_objects if o.name == '场地_西区_劳劳亭花园').matrix_world.copy()
    INV = M.inverted()
    veg = [c for c in sc.collection.children if c.name.startswith('植被_')]
    own = lambda i: [o for o in bpy.data.objects if o.library is None and o.name.startswith(f'ZB_{i}_')]

    def ground(x, y, near):
        """从上往下逐层找地面，取离参考高度最近的一层。先藏起植被，免得打到树上。"""
        for c in veg:
            c.hide_viewport = True
        dg = bpy.context.evaluated_depsgraph_get()
        p, z, down = 60., [], M.to_3x3()@Vector((0, 0, -1))
        for _ in range(30):
            ok, q, n, _, o, _ = sc.ray_cast(dg, M@Vector((x, y, p)), down)
            if not ok:
                break
            h = (INV@q).z
            if n.z > .5:
                z.append((h, o.name))
            p = h-.01
        for c in veg:
            c.hide_viewport = False
        assert z, ('那里没有地面', x, y)
        return min(z, key=lambda t: abs(t[0]-near)) if near is not None else z[0]

    def asset(name):
        c = bpy.data.collections.get(f'ZB_{name}_LOD0_深秋') or next((q for q in bpy.data.collections if q.name == f'ZB_{name}_LOD0'), None)
        if not c:
            with bpy.data.libraries.load(str(ROOT/'models/vegetation/plants'/f"{INDEX[name]['file']}.blend"), link=True) as (a, b):
                b.collections = [f'ZB_{name}_LOD0']
            c = b.collections[0]
        return c

    log = []
    for t in todo:
        i, obs = t['编号'], own(t['编号'])
        if '加' in t:
            assert not obs, (i, '已经有了')
            x, y = t['挪到']
            h, on = ground(x, y, t.get('高度'))
            o = bpy.data.objects.new(f"ZB_{i}_{t['加'].split('_', 1)[1]}", None)
            o.instance_type, o.instance_collection, o.empty_display_size = 'COLLECTION', asset(t['加']), .3
            o.matrix_world = M@Matrix.Translation((x, y, h-.02))@Matrix.Rotation(math.radians(t.get('转', 0)), 4, 'Z')@Matrix.Scale(t.get('缩放', 1.), 4)
            c = bpy.data.collections.get('植被_后加') or bpy.data.collections.new('植被_后加')
            if c.name not in sc.collection.children:
                sc.collection.children.link(c)
            c.objects.link(o)
            r = INDEX[t['加']]
            o['编号'], o['资产'], o['依据'], o['等级'], o['可信度'], o['未核实'] = i, t['加'], t.get('依据', '用户指定'), '用户指定', r['confidence'], r['unverified']
            log.append(f"{i} 加 {t['加']} 到 ({x}, {y})，落在 {on}")
            continue
        assert obs, (i, '找不到')
        if t.get('删'):
            for o in obs:
                bpy.data.objects.remove(o)
            log.append(f'{i} 删掉')
            continue
        if '换成' in t:
            o = max(obs, key=lambda o: '资产' in o and not o['资产'].startswith('配件'))
            old, o['资产'], o.instance_collection = o['资产'], t['换成'], asset(t['换成'])
            o['可信度'], o['未核实'], o['依据'] = INDEX[t['换成']]['confidence'], INDEX[t['换成']]['unverified'], t.get('依据', '用户指定')
            o.name = f"ZB_{i}_{t['换成'].split('_', 1)[1]}"
            log.append(f"{i} 由 {old} 换成 {t['换成']}")
        for o in obs:
            L = INV@o.matrix_world
            if '挪到' in t:
                x, y = t['挪到']
                h, on = ground(x, y, L.translation.z)
                sunk = 0. if '圆盆' in o.name else .02
                L.translation = Vector((x, y, h-sunk))
            p = L.translation.copy()
            q = Matrix.Translation(p)@Matrix.Rotation(math.radians(t.get('转', 0)), 4, 'Z')@Matrix.Scale(t.get('缩放', 1.), 4)
            o.matrix_world = M@q@Matrix.Translation(-p)@L
        if {'挪到', '转', '缩放'} & set(t):
            log.append(f"{i} "+'，'.join(f'{k} {t[k]}' for k in ('挪到', '转', '缩放') if k in t)+(f'，落在 {on}' if '挪到' in t else ''))
    sc['修改记录'] = (sc.get('修改记录', '')+'\n'+'\n'.join(log)).strip()
    bpy.ops.wm.save_as_mainfile(filepath=str(out), compress=True)
    for lib in bpy.data.libraries:
        lib.filepath = bpy.path.relpath(bpy.path.abspath(lib.filepath), start=str(out.parent)).replace('\\', '/')
    bpy.ops.wm.save_as_mainfile(filepath=str(out), compress=True)
    print('\n'.join('改 '+k for k in log))
    print('SAVED', out)


a = sys.argv[sys.argv.index('--')+1:]
main(Path(a[0]).resolve(), json.loads(Path(a[1]).read_text(encoding='utf-8')), Path(a[2]).resolve())
