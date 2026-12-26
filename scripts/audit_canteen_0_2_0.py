"""食堂体育馆 0.2.0 的检查。各任务互不依赖，可两个进程并行。

blender -b 模型.blend --factory-startup --disable-autoexec --python-exit-code 1 -P scripts/audit_canteen_0_2_0.py -- 任务 [输出目录]
  mesh faces walk rail   沿用 audit_canteen_0_1_0.py，路线和扶手的取点随这一版改。walk 和 rail 要用全校文件
  indoor   室内路线：两个西门、主入口到打饭窗口，四部楼梯，级高不超过 0.18 m，净高不低于 2.05 m。单体就能跑
  room     桌椅 237 组、948 座，不碰柱子和墙；窗口、门、灯不越界；楼梯临空边有栏杆
  diff     与 0.1.0 比，只有计划内的对象变化。只对单体跑
"""
from pathlib import Path
import sys
import types

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'scripts'))
import canteen_rooms_0_2_0 as R
import canteen_plan as C

args = sys.argv[sys.argv.index('--')+1:]
job = args[0]
src = (ROOT/'scripts/audit_canteen_0_1_0.py').read_text(encoding='utf-8')


def swap(t, pairs):
    for a, b, n in pairs:
        assert t.count(a) == n, (a[:60], t.count(a))
        t = t.replace(a, b)
    return t


foot = R.PLATFORM
src = swap(src, [
    ('def soup(pick', "DARK = {o.name for c in bpy.data.collections if c.hide_render for o in c.all_objects}\n\n\ndef soup(pick", 1),
    ("or o.hide_render or not pick(o)", "or o.hide_render or o.name in DARK or not pick(o)", 1),
    ("'previews/Canteen_0_1_0'", "'previews/Canteen_0_2_0'", 1),
    ("NEW = ('SG_', 'CC_主席台',", "NEW = ('SG_', 'CC_电梯_食堂', 'CC_红色楼梯', '场地_训练馆西南', 'CC_主席台',", 1),
    ("FLAT = {'SG_附件_馆名'}", "FLAT = {'SG_附件_馆名', 'SG_1F_打饭窗口_号码', 'SG_2F_打饭窗口_号码'}", 1),
    ("    obs = [o for o in bpy.data.objects if o.type == 'MESH' and o.name.startswith(NEW)]\n", "    obs = [o for o in bpy.data.objects if o.type == 'MESH' and o.name.startswith(NEW)]\n    total = len(obs)\n    once = {}\n    for o in obs:                                             # 共用网格的桌椅只查一份\n        once.setdefault(o.data.name, o)\n        for k in ('依据', '可信度', '未核实'):\n            if not o.get(k):\n                bad.append(f'{o.name} 缺 {k}')\n    obs = list(once.values())\n", 1),
    ("need(not bad, f'{len(obs)} 个对象、", "need(not bad, f'{total} 个对象、{len(obs)} 份网格、", 1),
    ("save(对象=len(obs), 三角面=tris)", "save(对象=total, 网格=len(obs), 三角面=tris)", 1),
    ("    V, P, own = soup()\n    A = np.array(V)\n", "    V, P, own = soup(lambda o: '_桌椅_' not in o.name or o.name.endswith(('_001', '_060', '_120')))      # 桌椅是同一份网格，各取三组\n    A = np.array(V)\n", 1),
    ("'走道南端楼梯到球场': (3.1, [(17.1, -181.5), (17.1, -183.0), (17.1, -190.3), (15.6, -190.3), (15.6, -186.0), (13.0, -185.0)])",
     f"'走道南端楼梯到球场': (3.1, [(17.1, -181.5), (17.1, -183.0), (17.1, {foot['y'][1]-1.0:.2f}), (13.0, {foot['y'][1]-1.0:.2f}), (13.0, -185.0)])", 1),
    ("np.arange(-189.8, -183.6, .1)", f"np.arange({R.RED_END+.15:.2f}, -183.6, .1)", 1)])

SERVE, AISLE = 45.45, 24.72
INDOOR = {
    '一层北边西门到窗口': (.025, [(18.2, -78.2), (20.6, -78.2), (AISLE, -78.2), (AISLE, -109.9), (41.5, -109.9), (41.5, -100), (SERVE, -100)]),
    '一层南边西门到窗口': (.025, [(18.4, -111.8), (18.4, -108.8), (21.1, -108.8), (21.3, -109.9), (41.5, -109.9), (41.5, -86), (SERVE, -86)]),
    '二层主入口到窗口': (4.635, [(51, -66.5), (51, -80.9), (43.8, -80.9), (43.8, -100), (SERVE, -100)]),
    '二层西门到窗口': (4.6, [(18.4, -78.95), (21.9, -78.95), (23.6, -78.2), (AISLE, -78.2), (AISLE, -109.9), (41.5, -109.9), (41.5, -100)]),
    '后面的过道': (4.65, [(41.5, -112), (41.5, -117.3), (30.9, -117.3), (30.9, -124.8)]),
    **{f'{n}楼梯 {a}到{a+1}层': (z0, [(q['x']-q['d']*1.0, sum(q['first'])/2), (q['x']+q['d']*(14*q['tread']+.6), sum(q['first'])/2), (q['x']+q['d']*(14*q['tread']+.6), sum(q['second'])/2), (q['x']-q['d']*.12 if n == '东北' and a == 2 else q['x']-q['d']*1.0, sum(q['second'])/2)])
       for n, q in (('西北', R.H1), ('西南', R.H2), ('东北', R.H3), ('后勤', R.H4)) for a, z0 in enumerate(q['tops'][:-1], 1)}}

if job in ('mesh', 'faces', 'walk', 'rail'):
    exec(compile(src, 'audit_canteen_0_1_0.py', 'exec'), {**globals(), '__name__': 'audit'})
elif job == 'indoor':
    a, b = src.index('ROUTES = {'), src.index("if job == 'walk':")
    t = src[:a]+'ROUTES = INDOOR\n\n'+src[b:].replace("if job == 'walk':\n    assert campus, '要用全校文件'", "if job == 'indoor':", 1)
    exec(compile(t, 'audit_canteen_0_1_0.py', 'exec'), {**globals(), '__name__': 'audit'})
elif job == 'room':
    t = src[:src.index("if job == 'mesh':")]
    exec(compile(t, 'audit_canteen_0_1_0.py', 'exec'), globals())
    from mathutils import Vector as V3
    for lv in ('1F', '2F'):
        T = R.tables(lv)
        obs = [o for o in bpy.data.objects if o.name.startswith(f'SG_{lv}_餐厅_桌椅_')]
        need(len(obs) == len(T) == 237, f'{lv} 桌椅 {len(obs)} 组，{len(obs)*4} 座')
        z = R.FLOOR[lv]
        Vs, Ps, own = soup(lambda o: o.name.startswith('SG_') and '_桌椅_' not in o.name, box=(19, 76, -128, -58, z+.05, z+1.0))
        tree = BVHTree.FromPolygons(Vs, Ps)
        hit = []
        for x, y, _ in T:
            for u, v, h in ((s*a, t*b, h) for a in (.0, .30, .60) for b in (.0, .45, .88) for s in (-1, 1) for t in (-1, 1) for h in (.2, .6, .84)):
                q = tree.find_nearest(V3((x+u, y+v, z+h)), .04)
                if q[0] is not None:
                    hit.append((round(x, 2), round(y, 2), own[q[2]]))
                    break
        need(not hit, f'{lv} 桌椅离柱子和墙都在 4 cm 以上 {hit[:4]}')
        n = [(round(a[0], 2), round(a[1], 2)) for i, a in enumerate(T) for b in T[:i] if abs(a[0]-b[0]) < 1.20 and abs(a[1]-b[1]) < 1.74]
        need(not n, f'{lv} 桌椅互不相碰 {n[:4]}')
        for key in ('条形灯', '餐厅_电视', '餐厅_四向风口', '打饭窗口_点餐机号牌与电视'):
            o = bpy.data.objects[f'SG_{lv}_{key}']
            A = np.array(I@o.matrix_world)
            w = np.array([v.co for v in o.data.vertices])@A[:3, :3].T+A[:3, 3]
            need(20.8 < w[:, 0].min() and w[:, 0].max() < 74.1 and w[:, 1].max() < -60.8 and w[:, 1].min() > -126 and w[:, 2].min() > z+1.55, f'{lv} {key} 在室内，最低 {w[:, 2].min()-z:.2f} m')
    Vs, Ps, own = soup(lambda o: o.name.startswith('SG_'))
    tree = BVHTree.FromPolygons(Vs, Ps)
    for n, q in (('西北', R.H1), ('西南', R.H2), ('东北', R.H3), ('后勤', R.H4)):
        miss, k = [], 0
        for z0, z1 in zip(q['tops'], q['tops'][1:]):
            for f, up in (('first', 1), ('second', 0)):
                y = sum(q[f])/2
                for i in range(2, 60):
                    s = i/62
                    x = q['x']+q['d']*q['tread']*14*s
                    z = z0+(z1-z0)*(s/2 if up else 1-s/2)
                    for d in (1, -1):
                        k += 1
                        if all(tree.ray_cast(V3((x, y, z+h)), V3((0, d, 0)), 1.3)[0] is None for h in np.arange(.90, 1.22, .02)):     # 扶手的高度
                            miss.append((round(x, 2), round(y, 2), round(z, 2), d))
        need(not miss, f'{n}楼梯两侧 {k} 处都有墙或栏杆 {miss[:4]}')
    save(桌椅=2*237)
    print('结果', '全部通过' if not fails else f'{len(fails)} 项失败', flush=True)
    if fails:
        raise SystemExit(1)
elif job == 'diff':
    import bpy
    import numpy as np

    def sig():
        out = {}
        for o in bpy.data.objects:
            if o.type != 'MESH':
                continue
            v = np.empty(len(o.data.vertices)*3)
            o.data.vertices.foreach_get('co', v)
            out[o.name] = (len(o.data.polygons), [round(c, 4) for r in o.matrix_world for c in r], hash(np.round(v, 4).tobytes()), tuple(m.name for m in o.data.materials))
        return out
    new = sig()
    marked = {o.name for o in bpy.data.objects if '食堂 0.2.0 复核' in o.keys()}
    bpy.ops.wm.open_mainfile(filepath=str(ROOT/'models/blender/Canteen_0_1_0.blend'))
    old = sig()
    ch = sorted(k for k in old if k in new and new[k] != old[k])
    gone, added = sorted(old.keys()-new.keys()), sorted(new.keys()-old.keys())
    want = {'SG_结构_食堂_楼板', 'SG_外立面_西面_一层窗墙', 'SG_走道_坐凳与柱廊地面', 'SG_走道_南端楼梯'}
    ok = set(ch) == want and gone == ['SG_外立面_北面_门廊地面与外楼梯'] and marked == set(ch) | set(added)
    other = [k for k in added if not k.startswith(('SG_1F_', 'SG_2F_', 'SG_3F_', 'SG_楼梯_')) and k not in ('SG_外立面_北面_门廊地面', 'SG_走道_南端楼梯_冲孔网')]
    print('通过' if ok and not other else '失败', f'0.1.0 的 {len(old)} 个对象里改 {len(ch)} 个 {ch}，移除 {gone}，新增 {len(added)} 个，其余 {len(old)-len(ch)-len(gone)} 个逐项相同', sorted(set(ch) ^ want), other[:4], sorted(marked ^ (set(ch) | set(added)))[:4], flush=True)
    import json
    o = ROOT/'previews/Canteen_0_2_0'
    o.mkdir(parents=True, exist_ok=True)
    (o/'audit_diff.json').write_text(json.dumps(dict(改=ch, 移除=gone, 新增=len(added)), ensure_ascii=False, indent=1)+'\n', encoding='utf-8')
    if not ok or other:
        raise SystemExit(1)
