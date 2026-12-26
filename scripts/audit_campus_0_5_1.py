"""全校 0.5.1 验收。各任务互不依赖，可两个进程并行。食堂另用 audit_canteen_0_2_0.py，教学楼另用 audit_teaching_0_2_4.py，对全校文件再跑一遍。

blender -b models/blender/Zhonghua_Yuhua_0_5_1.blend --factory-startup --disable-autoexec --python-exit-code 1 -P scripts/audit_campus_0_5_1.py -- 任务
  ground stream admin walk diff seam teaching mesh field   沿用 audit_campus_0_5_0.py。diff 与 0.5.0 比，只允许电梯和红色楼梯脚下变化
  keep     与 0.5.0 逐项比：STREAM、行政楼、教学楼、操场构件和主席台不变，场地只有计划内的对象变化
  canteen  食堂体育馆与单体 0.2.0 逐项相同
  lift     电梯三层门口各自走通到相接的走道，门洞净高，断开处两边有栏杆
"""
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'scripts'))
job = sys.argv[-1]
f50 = ROOT/'scripts/audit_campus_0_5_0.py'


def swap(t, pairs):
    for a, b, n in pairs:
        assert t.count(a) == n, (a, t.count(a))
        t = t.replace(a, b)
    return t


if job in ('keep', 'canteen', 'lift'):
    t2 = (ROOT/'scripts/audit_campus_0_2_0.py').read_text(encoding='utf-8').split("if job in ('ground', 'stream'):")[0]
    exec(compile(t2.replace('Campus_0_2_0', 'Campus_0_5_1'), 'audit_campus_0_2_0.py', 'exec'))
    import campus_0_5_1 as C
    if job == 'lift':
        import numpy as np
        from mathutils import Vector
        from mathutils.bvhtree import BVHTree
        V, P, own = [], [], []
        for o in bpy.data.objects:
            if o.type != 'MESH' or o.name.startswith(('ST_', 'XZ_', 'JX_')) or '_桌椅_' in o.name:
                continue
            A = C.I@o.matrix_world
            n = np.empty(len(o.data.vertices)*3)
            o.data.vertices.foreach_get('co', n)
            A = np.array(A)
            w = n.reshape(-1, 3)@A[:3, :3].T+A[:3, 3]
            for f in o.data.polygons:
                q = w[list(f.vertices)]
                if q[:, 0].max() > -6 and q[:, 0].min() < 20 and q[:, 1].max() > -66 and q[:, 1].min() < -50:
                    k = len(V)
                    V += q.tolist()
                    P.append(list(range(k, k+len(q))))
                    own.append(o.name)
        tree = BVHTree.FromPolygons(V, P)
        down, up = Vector((0, 0, -1)), Vector((0, 0, 1))
        x = sum(C.LIFT['door'])/2
        for name, z, line in (('一层', 0., [(x, -62.1), (x, -58), (3, -56)]), ('二层', 4.0, [(x, -62.1), (x, -60.0), (13.6, -60.0), (13.6, -56)]), ('三层', 9.0, [(x, -62.1), (x, -58), (14, -57)])):
            bad, head = [], 99
            for a, b in zip(line, line[1:]):
                a, b = Vector(a), Vector(b)
                m = max(1, int((b-a).length/.05))
                for i in range(m+1):
                    p = a+(b-a)*i/m
                    q = max((tree.ray_cast(Vector((p.x+e, p.y+e, z+.4)), down, 1.2) for e in (.003, -.003)), key=lambda r: r[0].z if r[0] else -99)
                    if q[0] is None or abs(q[0].z-z) > .02:
                        bad.append((round(p.x, 2), round(p.y, 2), q[0] and round(q[0].z-z, 3), q[0] and own[q[2]]))
                        continue
                    for h in (.3, .9, 1.15, 1.6):                # 人宽 0.5 m 的范围里没有东西挡着
                        d = (b-a).normalized()
                        for s in (-.25, .25):
                            r = tree.ray_cast(Vector((p.x, p.y, z+h)), Vector((-d.y*s*4, d.x*s*4, 0)), .25)
                            if r[0] is not None:
                                bad.append((round(p.x, 2), round(p.y, 2), h, own[r[2]]))
                    u = tree.ray_cast(Vector((*p, z+.1)), up, 30)
                    if u[0] is not None:
                        head = min(head, u[0].z-z)
            need(not bad and head > 2.05, f'{name}门口走通，净高 {head:.2f} m {bad[:3]}')
            q = tree.ray_cast(Vector((x+.2, -61.9, z+1.0)), Vector((0, -1, 0)), 1)
            need(q[0] is not None and own[q[2]].startswith('CC_电梯'), f'{name}厅门朝北，在 y = {q[0].y if q[0] else 0:.2f}')
        side = [('三层断开处', [((x, y), (s, 0), 9.0) for y in np.arange(-62.05, -61.3, .1) for s in (-1, 1)]), ('小平台', [((7.0, y), (-1, 0), 4.0) for y in np.arange(-62.0, -59.2, .1)]+[((u, -59.4), (0, 1), 4.0) for u in np.arange(6.5, 11.2, .1)]+[((u, -61.8), (0, -1), 4.0) for u in np.arange(9.6, 11.2, .1)])]
        for name, L in side:
            miss = [(round(float(p[0]), 2), round(float(p[1]), 2)) for p, d, z in L if all(tree.ray_cast(Vector((*p, z+h)), Vector((*d, 0)), 2.)[0] is None for h in np.arange(1.0, 1.25, .02))]
            need(not miss, f'{name} {len(L)} 处临空边都有栏杆 {miss[:4]}')
        save('lift')
        raise SystemExit(0)
    KINDS = 'ST_', 'XZ_', 'JX_', 'CC_', 'SG_'
    pick = [(lambda n, p=p: n.startswith(p)) for p in KINDS]+[lambda n: not n.startswith(KINDS)]
    grab = lambda: [{o.name: mesh_sig(o) for o in bpy.data.objects if o.type == 'MESH' and k(o.name)} for k in pick]
    other = lambda: {o.name: (o.type, [round(c, 4) for r in o.matrix_world for c in r]) for o in bpy.data.objects if o.type != 'MESH'}
    new = grab()
    if job == 'canteen':
        bpy.ops.wm.open_mainfile(filepath=str(C.CANTEEN))
        there = grab()[4]
        d = sorted(k for k in new[4].keys() | there.keys() if new[4].get(k) != there.get(k))
        need(there and not d, f'食堂体育馆 {len(there)} 个对象与单体逐项相同 {d[:4]}')
        save('canteen', 对象=len(there), 差异=d)
        raise SystemExit(0)
    lost = [i.name for i in bpy.data.images if i.source == 'FILE' and not i.packed_file]
    linked = [d.name for q in (bpy.data.objects, bpy.data.meshes, bpy.data.materials, bpy.data.images) for d in q if d.library]
    need(not lost and not linked, f'贴图都已内嵌，没有外部链接 {lost[:4]} {linked[:4]}')
    rest = other()
    edited = {o.name for o in bpy.data.objects if C.REVIEW in o.keys()}
    hidden = sorted(c.name for c in bpy.data.collections if c.name.endswith('_核图_外缘') and c.hide_render)
    bpy.ops.wm.open_mainfile(filepath=str(C.BASE))
    old, rest0 = grab(), other()
    for i, n in enumerate(('STREAM', '行政楼', '教学楼')):
        need(old[i] and new[i] == old[i], f'{n} {len(old[i])} 个网格与 0.5.0 逐项相同')
    need(rest == rest0, f'{len(rest0)} 个非网格对象不变')
    cc = sorted(k for k in old[3] if new[3].get(k) != old[3][k])
    add = sorted(new[3].keys()-old[3].keys())
    need(not cc and len(add) == 6 and all(n.startswith(('CC_电梯_食堂西北_', 'CC_红色楼梯_')) for n in add), f'操场和主席台原有 {len(old[3])} 个构件不变，新增 {add}')
    ch = sorted(k for k in old[5] if k in new[5] and new[5][k] != old[5][k])
    need(new[5].keys() == old[5].keys(), '场地没有增减对象')
    must = {'场地_食堂前走道_白色挡板', '场地_食堂前走道_花槽内沿与土面', '场地_食堂前走道_不锈钢栏杆', '场地_食堂前_西侧平台栏杆', '场地_西区_坡地', '场地_操场_挡墙', '场地_训练馆西南_土坡补块',
            '场地_西区_食堂东路', '场地_西区_食堂东坡道', '场地_西区_食堂后勤台阶', '场地_挡墙_西区_坡地', '场地_挡墙_西区_食堂东路', '场地_挡墙_西区_食堂东坡道'}      # 后六个是食堂东墙以内的部分
    dots = {'场地_操场_跑道与红色塑胶', '场地_西区_25_60地面', '场地_西区_下沉院台阶_顶', '场地_西区_训练馆东台阶_顶', '场地_西区_食堂东下沉院', '场地_西区_食堂楼下地面', '场地_西区_训练馆楼下地面'}
    need(must <= set(ch) <= must | dots, f'场地 {len(old[5])} 个对象里改 {len(ch)} 个 {sorted(set(ch) ^ must)}')
    need(len(hidden) == 4, f'STREAM 的四个核图线集合已隐藏，对象不变 {hidden}')
    need(edited == set(ch) | set(add), f'改动和新增的 {len(edited)} 个对象都有复核属性 {sorted(edited ^ (set(ch) | set(add)))[:6]}')
    save('keep', 场地变化=ch, 新增=add, 食堂=len(new[4]))
    raise SystemExit(0)

ZONE = "(5.9 <= x <= 11.6 and -64.8 <= y <= -58.7) or (14.7 <= x <= 22.6 and -193.7 <= y <= -183.1) or (64.6 <= x <= 74.3 and -128.1 <= y <= -60.8)"
t = f50.read_text(encoding='utf-8')
a, b = t.index('ZONE = "'), t.index('\nSUBS')
t = t[:a]+f'ZONE = "{ZONE}"'+t[b:]
t = swap(t, (("'Campus_0_5_0', 2)", "'Campus_0_5_1', 2)", 1), ("\"'Zhonghua_Yuhua_0_4_2.blend'\"", "\"'Zhonghua_Yuhua_0_5_0.blend'\"", 1), ("'Campus_0_2_0', 'Campus_0_5_0')", "'Campus_0_2_0', 'Campus_0_5_1')", 2),
             ("'audit_campus_0_5_0:'+job", "'audit_campus_0_5_1:'+job", 1), ("   # 食堂和主席台'", "   # 电梯、红色楼梯脚下、食堂东墙以内'", 1)))
if job == 'mesh':                                             # 电梯和石台贴着走道、平台，不适用“立在地面、不与建筑相碰”，封闭和重合面在 audit_canteen_0_2_0.py 查
    import bpy
    for o in bpy.data.objects:
        if o.name.startswith(('CC_电梯_食堂', 'CC_红色楼梯')):
            o.name = '场地_附'+o.name[3:]
exec(compile(t, 'audit_campus_0_5_1:'+job, 'exec'), globals())
