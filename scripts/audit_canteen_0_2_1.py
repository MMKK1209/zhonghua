"""食堂体育馆 0.2.1 的检查。各任务互不依赖，可两个进程并行。

blender -b 模型.blend --factory-startup --disable-autoexec --python-exit-code 1 -P scripts/audit_canteen_0_2_1.py -- 任务 [输出目录]
  mesh faces walk rail indoor room   沿用 audit_canteen_0_2_0.py，路线加上一层北入口。walk 和 rail 要用全校文件
  entry    一层北入口：平台、台阶、玻璃线的位置和高度；平台上方是室外；餐厅外墙没有漏缝；桌椅、灯、风口都在室内
  diff     与 0.2.0 比，只有计划内的对象变化。只对单体跑
"""
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'scripts'))
args = sys.argv[sys.argv.index('--')+1:]
job = args[0]
import canteen_0_2_1 as N

f20 = ROOT/'scripts/audit_canteen_0_2_0.py'
EXTRA = {'通道到一层北入口': (0.0, [(12, -57.2), (30, -57.2), (51, -57.2), (51, -64), (51, -69.5)]),
         **{f'走道上台阶 x={x}': (N.WALK, [(x, -57.2), (x, -66.5)]) for x in (48.2, 53.5, 58, 62.9)},
         '走道东头到西头': (N.WALK, [(63.3, -57.2), (24, -58.8)]),
         '平台到东边挑空': (N.PLAT, [(60, -63.2), (66.9, -63.2), (66.9, -57)])}
t = f20.read_text(encoding='utf-8')
subs = [("'previews/Canteen_0_2_0'", "'previews/Canteen_0_2_1'", 2), ("    ('def soup(pick',", "    ('ROUTES = {', 'ROUTES = {**EXTRA, ', 1), ('def soup(pick',", 1), ("'CC_红色楼梯', ", "'CC_红色楼梯', 'CC_食堂北走道_', ", 1),
        ("INDOOR = {\n", "INDOOR = {\n    '一层北入口到窗口': (.135, [(51, -63), (51, -80.9), (43.8, -80.9), (43.8, -100), (SERVE, -100)]), '平台到东北楼梯': (.135, [(51, -63.2), (67.3, -63.2)]),\n", 1)]
if job in ('mesh', 'faces', 'walk', 'rail', 'indoor', 'room'):
    for a, b, n in subs:
        assert t.count(a) == n, (a, t.count(a))
        t = t.replace(a, b)
    exec(compile(t, 'audit_canteen_0_2_0.py', 'exec'), {**globals(), '__file__': str(f20)})
    raise SystemExit(0)

import json
import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
OUT = Path(args[1]).resolve() if len(args) > 1 else ROOT/'previews/Canteen_0_2_1'
OUT.mkdir(parents=True, exist_ok=True)
fails = []


def need(ok, text):
    print(('通过 ' if ok else '失败 ')+text, flush=True)
    if not ok:
        fails.append(text)


if job == 'diff':
    def sig():
        out = {}
        for o in bpy.data.objects:
            if o.type == 'MESH':
                v = np.empty(len(o.data.vertices)*3)
                o.data.vertices.foreach_get('co', v)
                out[o.name] = (len(o.data.polygons), [round(c, 4) for r in o.matrix_world for c in r], hash(np.round(v, 4).tobytes()), tuple(m.name for m in o.data.materials))
        return out
    new, marked = sig(), {o.name for o in bpy.data.objects if N.REVIEW in o.keys()}
    bpy.ops.wm.open_mainfile(filepath=str(N.BASE))
    old = sig()
    ch = {k for k in old if k in new and new[k] != old[k]}
    gone, added = sorted(old.keys()-new.keys()), new.keys()-old.keys()
    need(not gone and set(added) == N.NEW, f'0.2.0 的 {len(old)} 个对象一个不少，新增 {sorted(added)} {gone}')
    need(ch == N.WANT, f'只改了计划内的 {len(ch)} 个 {sorted(ch)}，其余 {len(old)-len(ch)} 个逐项相同 {sorted(ch ^ N.WANT)}')
    need(marked == ch | set(added), f'复核属性与实际改动一致 {sorted(marked ^ (ch | set(added)))}')
elif job == 'entry':
    from campus_0_3_0 import I
    V, P, own = [], [], []
    for o in bpy.data.objects:
        if o.type != 'MESH' or not o.name.startswith('SG_') or '_桌椅_' in o.name:
            continue
        T, k = I@o.matrix_world, len(V)
        V += [T@v.co for v in o.data.vertices]
        P += [[k+i for i in p.vertices] for p in o.data.polygons]
        own += [o.name]*len(o.data.polygons)
    tree = BVHTree.FromPolygons(V, P)
    down = lambda x, y, z=2.: tree.ray_cast(Vector((x+.013, y+.011, z)), Vector((0, 0, -1)))
    xs, ys = np.arange(47.3, 64.2, .37), np.arange(-67.6, N.EDGE-.05, .23)
    off = [(round(x, 2), round(y, 2), round(down(x, y)[0].z, 3)) for x in xs for y in ys if abs(down(x, y)[0].z-N.PLAT) > .05 and (x < 64.0 or y > -63.9)]
    need(not off, f'平台 {len(xs)*len(ys)} 点都在 {N.PLAT} 左右 {off[:3]}')
    rise = [round(down(50.5, N.EDGE+.35*i-.17)[0].z, 3) for i in range(N.STEP['n'])]
    want = [round(N.PLAT-N.RISE*i, 3) for i in range(N.STEP['n'])]
    need(all(abs(a-b) < .002 for a, b in zip(rise, want)), f'踏步面 {rise}，设计 {want}，走道面 {N.WALK}')
    # 平台三面：南边和西边是玻璃墙，东边通楼梯，北边敞开
    P0 = [(x, -65.0) for x in np.arange(47.2, 63.9, .11)]
    for name, pts, d in (('南边', P0, (0, -1, 0)), ('西边', [(52., y) for y in np.arange(-67.5, -60.95, .11)], (-1, 0, 0))):
        miss = [(round(float(x), 2), round(float(y), 2), z) for x, y in pts for z in np.arange(.2, 4.0, .19) if (r := tree.ray_cast(Vector((x, y, z)), Vector(d), 6.))[0] is None]
        need(not miss, f'{name}外墙 {len(pts)*20} 条射线都被挡住，没有漏缝 {miss[:3]}')
    gap = [y for y in np.arange(-63.8, N.EDGE-.1, .1) if tree.ray_cast(Vector((62., y, 1.2)), Vector((1, 0, 0)), 5.)[0] is not None]
    need(not gap, f'东边 y = -63.8 至 {N.EDGE-.1:.2f} 敞开，宽约 {N.EDGE+64:.2f} m {gap[:3]}')
    shut = [x for x in np.arange(47.3, 63.9, .2) if not 55.1 < x < 55.9 and tree.ray_cast(Vector((x, -64., 1.2)), Vector((0, 1, 0)), 6.)[0] is not None]
    need(not shut, f'北边除了一根柱子都敞开 {shut[:3]}')
    top = [tree.ray_cast(Vector((x, y, .5)), Vector((0, 0, 1)))[0].z for x in xs for y in ys]
    need(min(top) > 3.9, f'平台净高最低 {min(top)-N.PLAT:.2f} m')
    for lv, k in (('1F', ('格栅吊顶', '条形灯', '四向风口', '地面')),):
        for o in [o for o in bpy.data.objects if o.name.startswith('SG_1F_') and o.name.endswith(('格栅吊顶', '条形灯', '四向风口', '餐厅_地面'))]+[o for o in bpy.data.objects if o.name.startswith('SG_1F_餐厅_桌椅')]:
            T = I@o.matrix_world
            w = np.array([T@v.co for v in o.data.vertices])
            m = (w[:, 0] > 47.0) & (w[:, 0] < 64.0) & (w[:, 1] > -67.84) & (w[:, 1] < -60.9)
            if m.any():
                fails.append(o.name)
                print('失败', o.name, '伸到平台上', w[m][0].round(2))
    need(not [f for f in fails if f.startswith('SG_')], '餐厅的地面、吊顶、灯、风口、桌椅都没有伸到平台上')
    inside = [(round(float(x), 2), z) for x in np.arange(30, 46, .13) for z in np.arange(.2, 4., .21) if tree.ray_cast(Vector((x, -62.5, z)), Vector((0, 1, 0)), 4.)[0] is None]
    need(not inside, f'一层北墙没有漏缝 {inside[:3]}')
    inside = [(round(float(x), 2), round(float(z), 2)) for x in np.arange(30, 46, .13) for z in np.arange(4.7, 7.9, .21) if tree.ray_cast(Vector((x, -62.5, z)), Vector((0, 1, 0)), 4.)[0] is None]
    need(not inside, f'二层北墙没有漏缝 {inside[:3]}')
else:
    raise SystemExit('没有这个任务 '+job)
(OUT/f'audit_{job}.json').write_text(json.dumps(dict(失败=fails), ensure_ascii=False, indent=1)+'\n', encoding='utf-8')
print('结果', '全部通过' if not fails else f'{len(fails)} 项失败', flush=True)
if fails:
    raise SystemExit(1)
