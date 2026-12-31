"""检查植被 0.3.9，只读：只有计划内的对象变了；树和灌木都在花坛里、不压路；地被没有方格规律，也没有大片露土。

    blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P scripts/check_campus_vegetation_0_3_9.py -- 报告.txt

同一套量法也量 0.3.8 当反例：它必须被判为有方格。
"""
from pathlib import Path
import math
import sys

import bpy
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'scripts'))
sys.argv, ARGV = sys.argv[:1], sys.argv
import campus_vegetation_0_3_9 as N

REPORT = Path(ARGV[ARGV.index('--')+1:][0]).resolve()
t = (ROOT/'scripts/check_campus_vegetation_0_3_8.py').read_text(encoding='utf-8')
rep, bad = [], []
exec(t[t.index('say = lambda'):t.index('def load(v)')])       # say、need、sig
B, R = N.B, N.R
COVERS = (N.G6, N.G7, N.G21, N.R22)


def lattice(p):
    """同行同列的程度：大块的 x、y 小数部分落在 10 格里最挤一格的占比；完全随机约 0.1。转角同样按 90° 折叠。"""
    p = p[p[:, 6] > .8]
    f = lambda v: float(np.histogram(v % 1, 10, (0, 1))[0].max()/len(v))
    return round(max(f(p[:, 0]+.05), f(p[:, 1]+.05)), 2), round(f(p[:, 5]/(math.pi/2)+.05), 2)


def load(v):
    bpy.ops.wm.open_mainfile(filepath=str(ROOT/f'models/vegetation/Campus_Vegetation_{v}.blend'))
    inv = next(o for o in bpy.data.objects if o.name == '场地_西区_劳劳亭花园').matrix_world.inverted()
    q = {n: B.get(bpy.data.objects[n].data).astype(float) for n in (*COVERS, N.R23) if n in bpy.data.objects}
    one = {}
    for o in bpy.data.objects:
        if o.library is None and o.type == 'EMPTY' and o.name.startswith('ZB_V'):
            p = inv@o.matrix_world.translation
            one[o.name] = (round(p.x, 2), round(p.y, 2), round(p.z, 2))
    return {o.name: sig(o) for o in bpy.data.objects if o.library is None}, q, one


old, q0, s0 = load('0_3_8')
new, q1, s1 = load('0_3_9')
libs = list(bpy.data.libraries)
need(all(l.filepath.startswith('//') and Path(bpy.path.abspath(l.filepath)).exists() for l in libs), f'{len(libs)} 个链接都是相对路径，都找得到')
need(not [o.name for o in bpy.data.objects if o.library and o.is_missing], '没有丢失的链接对象')
gone, add = old.keys()-new.keys(), new.keys()-old.keys()
moved = tuple(f'ZB_{t[1]}_' for t in N.TREES.values() if t[1])
plan = {f'ZB_{t[0]}_{t[2].split("_", 1)[1]}' for t in N.TREES.values()}
diff = {k for k in old.keys() & new.keys() if old[k] != new[k]}
need(all(k.startswith(moved) for k in gone) and add <= plan | {N.R23} and diff <= set(COVERS) | plan and plan <= new.keys(), f'原有 {len(old)} 个对象，只动了四片地被和 {len(moved)} 棵挪位的树；放入 {len(plan)} 棵树和灌木、一片红叶地被')
off = []
for t in N.TREES.values():
    x, y, _ = s1[f'ZB_{t[0]}_{t[2].split("_", 1)[1]}']
    bed = '花坛3' if x > -47 else '花坛2'
    ok = y > -5 and R.dist((x, y), R.CH['17北']['pts']) > .5 and not N.road(x, y) or y < -5 and float(B.clear(bed, x, y)) > .3
    if abs(x-t[3])+abs(y-t[4]) > .02 or not ok:
        off.append((t[0], x, y))
need(not off, f'{len(N.TREES)} 棵树和灌木都在图 2 定的位置，都在花坛里，离边线 0.3 m 以上 {off}')
a, b = {n[8:]: lattice(q0[n]) for n in COVERS}, {n[8:]: lattice(q1[n]) for n in q1}
need(all(max(v) > .3 for v in a.values()), f'反例：0.3.8 的地被有方格（最挤一格的占比：位置、转角）{a}')
need(all(max(v) < .2 or len(q1[f'ZB_道路花坛_{k}' if not k.startswith('ZB') else k]) < 200 for k, v in b.items()), f'0.3.9 的地被没有方格 {b}')
bare = {}
for name, bed, box in ((N.G6, '花坛2', (-64.5, -48.4, -15.7, -7.4)), (N.G7, '花坛3', (-44.9, -31.2, -15.7, -9.0))):
    X, Y = N.grid(box)
    want = (B.clear(bed, X, Y) > .05) & ~N.road(X, Y)
    for t in N.TREES.values():
        want &= np.hypot(X-t[3], Y-t[4]) > .5
    have = N.footprint(q1[name], X, Y)
    if name == N.G6:
        have |= N.footprint(q1[N.R23], X, Y)
    miss = want & ~have
    big = max(float(miss[j:j+6, i:i+6].mean()) for j in range(0, miss.shape[0]-5, 2) for i in range(0, miss.shape[1]-5, 2))
    bare[bed] = round(float(miss.sum()/want.sum()), 3), round(big, 2)
need(all(v[0] < .03 and v[1] < .75 for v in bare.values()), f'两片花坛的露土比例、0.4 m 见方里最空一处的比例 {bare}')
path = [*R.PAVE['北面小路2']]
over = [(n[8:], round(float(p[0]), 2), round(float(p[1]), 2)) for n in (N.G6, N.G7) for p in q1[n] if R.inside(p[0], p[1], path) or min(R.dist((p[0], p[1]), l) for l in (B.W.WEST, B.W.EAST)) < min(p[6]*.38, .12)]
need(not over, f'地被不压小路 {over[:4]}')
wet = {n[8:]: int(N.road(q[:, 0], q[:, 1]).sum()) for n, q in q1.items()}
need(not any(wet.values()), f'没有地被长在沥青路面上 {wet}')
REPORT.parent.mkdir(parents=True, exist_ok=True)
REPORT.write_text('\n'.join(rep)+'\n', encoding='utf-8')
assert not bad, bad
print('OK')
