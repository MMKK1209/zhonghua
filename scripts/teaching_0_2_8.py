"""教学楼单体 0.2.8：从 0.2.7 增量，30 间储物间摆蓝白储物柜。原有对象一个不动。

blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P scripts/teaching_0_2_8.py [-- 输出.blend]

用户 2026-12-30 看图 3 选定并同意的计划。摆法在 teaching_lockers_0_2_8.py，柜子取自资产 models/lockers/assets/LockerBlueWhite.blend 的近景版。
OPENABLE 那一间柜门是单独的对象，绕 Z 转 0 到 110° 打开；其余 29 间每组合成一个对象，并删掉关着门时从外面看不见的面，所以网格不封闭。
"""
import json
import math
from pathlib import Path
import sys

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

sys.path.insert(0, str(Path(__file__).resolve().parent))
import teaching_0_2_7 as A
import teaching_lockers_0_2_8 as L

W, F, ROOT = A.W, A.F, A.ROOT
BASE, OUT = A.OUT, ROOT/'models/blender/Teaching_0_2_8.blend'
ASSET = ROOT/'models/lockers/assets/LockerBlueWhite.blend'
PREV = ROOT/'previews/Teaching_0_2_8'
VERSION, REVIEW = '0.2.8', '教学楼 0.2.8 复核'
TAG = '教学楼 '+VERSION
GROUP = '储物柜'
SAID = '用户 2026-12-30 看图 3（references/储物柜）选定摆法，30 间相同；抖音“华雨视界”2024-11-06 储物间实景 cw01、cw02、cw05、cw10'
ONE = '只拍到一间，哪栋哪层不明，其余各间照做；位置由照片反算，误差约 0.1 至 0.3 m'
COUNT = 720


def parts():
    """从资产文件取近景版的网格：{型号: [(部件名, 网格, 局部变换)]}，柜体在前。"""
    with bpy.data.libraries.load(str(ASSET), link=False) as (src, dst):
        dst.objects = [n for n in src.objects if n.startswith('SM_储物柜_蓝白') and n.endswith('_LOD0')]
    got = {}
    for o in dst.objects:
        kind, name = o.name.split('_')[2][-1], '_'.join(o.name.split('_')[3:-1])
        got.setdefault(kind, []).append((name, o.data, o.matrix_basis.copy() if o.parent else Matrix()))
    for m in {m for v in got.values() for _, d, _ in v for m in d.materials}:
        m.name = 'JX_'+m.name.replace(' | ', '_').replace(' · ', '_').replace('(可换色)', '')
        m['依据'], m['未核实'] = '储物柜资产 models/lockers', '颜色目测；没有引擎贴图'
        assert m.name[-4:-3] != '.', m.name
    for m in {d for v in got.values() for n, d, _ in v if n != '柜体'}:      # 钥匙孔只比锁芯凸出 0.25 mm，远看会闪，往外拉到 0.5 mm；资产原件不改
        near = [v for v in m.vertices if v.co.y < -.0291]
        assert len(near) == 8, (m.name, len(near))
        for v in near:
            v.co.y -= .00025
    for o in list(dst.objects):
        bpy.data.objects.remove(o, do_unlink=True)
    for v in got.values():
        v.sort(key=lambda q: q[0] != '柜体')
        assert len(v) == 7 and v[0][0] == '柜体', [q[0] for q in v]
    assert set(got) == {'A', 'B'}
    return got


def closed(kind, pieces, log):
    """合成一个网格，删掉看不见的面：面心和各角附近往外发 320 条射线，没有一条能出去的才删；再从外面随机打 120 万条射线，先碰到的面都留下，补上从门缝里看得到的隔板。"""
    bm, mats = bmesh.new(), []
    for _, d, M in pieces:
        q = d.copy()
        q.transform(M)
        for m in q.materials:
            if m not in mats:
                mats.append(m)
        at, n = [mats.index(m) for m in q.materials], len(bm.faces)
        bm.from_mesh(q)
        bm.faces.ensure_lookup_table()
        for f in bm.faces[n:]:
            f.material_index = at[f.material_index]
        bpy.data.meshes.remove(q)
    bm.normal_update()
    tree, N = BVHTree.FromBMesh(bm), 320
    rays = []
    for i in range(N):
        z = 1-2*(i+.5)/N
        r = math.sqrt(1-z*z)
        rays.append(Vector((r*math.cos(i*2.399963), r*math.sin(i*2.399963), z)))

    def seen(f):
        c = f.calc_center_median()
        for p in [c]+[c.lerp(v.co, .92) for v in f.verts]:
            p = p+f.normal*1e-5
            if any(d.dot(f.normal) > .01 and tree.ray_cast(p, d)[0] is None for d in rays):
                return True
        return False
    tris = lambda: sum(len(f.verts)-2 for f in bm.faces)
    was, keep = tris(), set()
    rng = np.random.default_rng(2028)
    D = rng.normal(size=(1200000, 3))
    D[::4, 1] = -abs(D[::4, 1])
    D[1::4, 1] = -abs(D[1::4, 1])
    D /= np.linalg.norm(D, axis=1)[:, None]
    aim = rng.uniform((-.48, -.38, 0), (.48, 0, .75), (len(D), 3))
    aim[1::4, 0] = rng.choice((-.4795, -.16, .16, .4795), len(aim[1::4]))+rng.uniform(-.003, .003, len(aim[1::4]))      # 四分之一对着竖缝
    for p, d in zip((aim+D*3).tolist(), (-D).tolist()):
        i = tree.ray_cast(p, d)[2]
        if i is not None:
            keep.add(i)
    bm.faces.ensure_lookup_table()
    bm.faces.index_update()
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.index not in keep and not seen(f)], context='FACES')
    me = bpy.data.meshes.new(f'ME_储物柜_蓝白{kind}_关闭')
    log.setdefault('关闭款三角面', {})[kind] = [was, tris()]
    bm.to_mesh(me)
    bm.free()
    for m in mats:
        me.materials.append(m)
    return me


def main():
    args = sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
    out = Path(args[0]).resolve() if args else OUT
    bpy.ops.wm.open_mainfile(filepath=str(BASE))
    before = {o.name for o in bpy.data.objects}
    c = bpy.data.collections.new('JX_'+GROUP)
    bpy.data.collections['教学楼'].children.link(c)
    log, made = {}, []
    kinds = parts()
    shut = {k: closed(k, v, log) for k, v in kinds.items()}

    def put(name, me, sure, unknown, text):
        o = bpy.data.objects.new(name, me)
        assert o.name == name, name
        c.objects.link(o)
        o['依据'], o['可信度'], o['未核实'], o['版本'], o['说明'], o[REVIEW] = SAID, sure, unknown, TAG, text, '新增，储物柜'
        made.append(name)
        return o
    for b, i, k, side, n, lv, kind, x, y, turn, why in L.places():
        name = f'JX_{k+1}F_{GROUP}_{b[0]}{i}_{side}{n}{"下上"[lv]}'
        M = W.WORLD@Matrix.Translation(Vector((x, y, F[k]+L.O.FLOOR_T+lv*L.H)))@Matrix.Rotation(math.radians(turn), 4, 'Z')
        sure = '组数和排法按实景；'+('近南门的这一组照片只拍到边，位置按与西墙北端一组对称推定；' if (side, n) == ('东', 5) else '')+why
        if (b, i, k) != L.OPENABLE:
            put(name, shut[kind], sure, ONE, f'蓝白{kind}型，门关着，合成一个对象，已删掉看不见的面；要开门请换用 models/lockers 的原件').matrix_world = M
            continue
        top = None
        for part, me, T in kinds[kind]:
            o = put(f'{name}_{part}', me, sure, ONE, f'蓝白{kind}型柜体' if top is None else '绕 Z 转 0 到 110° 打开')
            if top is None:
                top = o
                o.matrix_world = M
            else:
                o.parent, o.matrix_basis = top, T
                o.lock_location, o.lock_rotation = (True,)*3, (True, True, False)
    bpy.context.view_layer.update()
    now = {o.name for o in bpy.data.objects}
    assert before <= now and now-before == set(made) and len(made) == COUNT, len(made)
    for v in kinds.values():
        for _, d, _ in v:
            if not d.name.startswith('ME_'):
                d.name = 'ME_'+d.name
    log['新增'], log['可打开'] = len(made), f'{L.OPENABLE[2]+1} 层{L.OPENABLE[0]} {L.OPENABLE[1]}'
    s = bpy.context.scene
    s.name = f'教学楼 {VERSION}'
    assert '0.2.7 |' in s['版本']
    s['版本'] = s['版本'].replace('0.2.7 |', VERSION+' |')+'；30 间储物间的蓝白储物柜'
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
