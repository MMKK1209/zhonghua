"""教学楼单体 0.2.6：从 0.2.5 增量，五层长廊饮水机间和南楼一层饮水间各放一台饮水机，两类房间贴墙砖、做吊顶、装筒灯和地漏。

blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P scripts/teaching_0_2_6.py [-- 输出.blend]

用户 2026-12-30 看图 3 选定并同意的计划。布置在 teaching_water_0_2_6.py，饮水机用资产 drinking_water.py 的同一套构造，六台共用网格。
原有对象一个不动。
"""
import json
from pathlib import Path
import sys

import bpy
import numpy as np
from mathutils import Matrix, Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
import drinking_water as D
import teaching_0_2_5 as A
import teaching_water_0_2_6 as L

W, N, B, K, F, Build = A.W, A.N, A.B, A.K, A.F, A.Build
ROOT = A.ROOT
BASE, OUT = A.OUT, ROOT/'models/blender/Teaching_0_2_6.blend'
PREV = ROOT/'previews/Teaching_0_2_6'
VERSION, REVIEW = '0.2.6', '教学楼 0.2.6 复核'
TAG = '教学楼 '+VERSION
Z = A.A.Z
N.REVIEW, W.REVIEW, Z.REVIEW, A.A.REVIEW, A.REVIEW, B.TAG, W.TAG, Z.TAG, A.A.TAG, A.TAG = (REVIEW,)*5+(TAG,)*5
SAID = '用户 2026-12-30 看图 3（references/饮水机）选定台数和位置，同意装修照厕所做'
GROUP = '饮水'
made = A.made


def materials():
    """装修沿用 0.2.5 的材质，饮水机的材质新建。"""
    old = {k: bpy.data.materials[n] for k, n in A.NAME.items() if n in bpy.data.materials}
    old['glow'], old['plaster'] = bpy.data.materials['ST_专项_线灯扩散面'], bpy.data.materials[W.PLASTER]
    new = D.materials()
    for m in new.values():
        name = 'JX_'+m.name.replace(' | ', '_').replace(' · ', '_').replace('(可换色)', '')
        m.name = name
        assert m.name == name, m.name
        m['依据'], m['未核实'] = '饮水机资产 models/drinking_water', '颜色目测；没有引擎贴图'
    return old, new


def room(old, name, k, log):
    r = L.ROOMS[name]
    at, base, top = r['at'], F[k]+r['rise'], F[k]+r['rise']+L.CEIL
    g, body, grow = A.skin(k)
    m = A.flood(g, at)
    ring = m & g.mask([grow(q) for q in body])
    P, doors = Build(), 0
    for c in g.rects(ring):
        P.box(A.WALL, *c, base, top)
    for o in B.here(k):
        q = np.zeros_like(m)
        a = g.at(grow(o[3]))
        q[a] = m[a]
        q &= ~ring
        if q.any():
            assert o[1] == 'wc', (name, k, o)                  # 除了门没有别的洞口
            doors += 1
            for c in g.rects(q):
                P.box(A.WALL, *c, base+L.DOOR_TOP-(L.Q.WET_T if name == '廊饮' else 0), top)
    assert doors == 1, (name, k, doors)
    N.WHY['now'] = '新增，饮水机房间'
    title = f'JX_{k+1}F_{GROUP}_{name}_'
    o = B.make(P, title+'墙砖', GROUP, (*at, base), '照厕所的白墙砖做，用户同意', '没有这间房的照片，贴不贴砖和砖的规格都是推定；贴到吊顶', SAID)
    A.tile(o, .6*2, .3*2, base)
    log.setdefault('墙砖面积', {})[title[3:-1]] = round(sum(f.area for f in o.data.polygons if abs(f.normal.z) < .5)/2, 1)
    P = Build()
    for c in g.rects(m):
        P.box(W.PLASTER, *c, top, top+.03)
    c = B.make(P, title+'吊顶', GROUP, (*at, base), '照厕所的白色平顶做，用户同意', '没有照片；高 2.70 m 为推定；检修口、风口没有做', SAID)
    made.extend((o.name, c.name))
    b = K.Build()
    for x, y in r['lamps']:
        assert m[g.cell(x, y)] and not ring[g.cell(x, y)], (name, x, y)
        b.lathe('white', (x-at[0], y-at[1], L.CEIL), -K.Z, [(.080, 0), (.080, .005), (.074, .008), (.062, .008), (.060, .003)])
        b.disc('glow', (x-at[0], y-at[1], L.CEIL-.0025), -K.Z, .0585, .0015, .0003)
    o = b.object(title+'筒灯', old, B.COLL[GROUP], '示范')
    o.data.name = f'ME_{GROUP}_{name}_筒灯'
    o.matrix_world = W.WORLD@Matrix.Translation(Vector((*at, base)))
    A.tell(o, SAID, '照厕所的圆形筒灯做', '没有照片，数量、位置和直径为推定', '新增，饮水机房间')
    o = bpy.data.objects.new(title+'地漏_01', bpy.data.meshes['ME_厕所_地漏'])
    B.COLL[GROUP].objects.link(o)
    o.matrix_world = W.WORLD@Matrix.Translation(Vector((*r['drain'], base)))
    A.tell(o, SAID, '样式同厕所', '没有照片，位置为推定；没有找坡', '新增，饮水机房间')


def machines(new, log):
    meshes = {}
    for name, fn, note, text in D.PARTS:
        b = D.Build()
        fn(b)
        o = b.object('SM_TMP', new, bpy.context.scene.collection, note, text)
        o.data.name = 'ME_'+name
        meshes[name.split('_')[-1]] = o.data, note, text
        bpy.data.objects.remove(o, do_unlink=True)
    assert tuple(meshes) == L.PARTS
    for name, r in L.ROOMS.items():
        d = r['face']
        x, y = r['wall'][0]+d[0]*L.TILE, r['wall'][1]+d[1]*L.TILE
        for k in r['floors']:
            body = None
            for part, (me, note, text) in meshes.items():
                o = bpy.data.objects.new(f'JX_{k+1}F_{GROUP}_{name}_{part}_01', me)
                B.COLL[GROUP].objects.link(o)
                if body:
                    o.parent = body
                else:
                    body = o
                    o.matrix_world = W.WORLD@Matrix.Translation(Vector((x, y, F[k]+r['rise'])))@Matrix.Rotation(np.radians(A.TURN[d]), 4, 'Z')
                src, sure = D.SRC[note]
                A.tell(o, f'{SAID}；{src}', f'放在{L.WHAT[name]}，一台，居中，由用户选定。{sure}', '没有这间房的照片；本校机器的实测尺寸和水管接法', '新增，饮水机')
                o['说明'] = text
    log['饮水机'] = sum(len(r['floors']) for r in L.ROOMS.values())


def main():
    args = sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
    out = Path(args[0]).resolve() if args else OUT
    bpy.ops.wm.open_mainfile(filepath=str(BASE))
    top = bpy.data.collections['教学楼']
    for c in top.children:
        B.COLL[c.name[3:]] = c
    c = bpy.data.collections.new('JX_'+GROUP)
    top.children.link(c)
    B.COLL[GROUP] = c
    before = {o.name for o in bpy.data.objects if o.type == 'MESH'}
    log = {}
    old, new = materials()
    for name, r in L.ROOMS.items():
        for k in r['floors']:
            room(old, name, k, log)
    machines(new, log)
    bpy.context.view_layer.update()
    now = {o.name for o in bpy.data.objects if o.type == 'MESH'}
    assert before <= now and now-before == set(made) and len(made) == len(set(made)) == L.COUNT, (len(now-before), len(made), L.COUNT)
    log['新增'] = len(made)
    s = bpy.context.scene
    s.name = f'教学楼 {VERSION}'
    assert '0.2.5 |' in s['版本']
    s['版本'] = s['版本'].replace('0.2.5 |', VERSION+' |')+'；长廊饮水机间和南楼一层饮水间的饮水机和装修'
    if '未建' in s.keys():
        log['未建原文'] = s['未建']
    print('LOG', json.dumps(log, ensure_ascii=False), flush=True)
    if out == OUT:
        PREV.mkdir(parents=True, exist_ok=True)
        (PREV/'changes.json').write_text(json.dumps(log, ensure_ascii=False, indent=1)+'\n', encoding='utf-8')
    bpy.data.orphans_purge(do_recursive=True)
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(out), compress=True)
    print('SAVED', out, out.stat().st_size, flush=True)


if __name__ == '__main__':
    main()
