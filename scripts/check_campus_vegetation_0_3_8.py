"""检查植被 0.3.8，只读：只有两片地被和一棵香樟变了；植物都不压小路；新花坛里没有大片漏种。

    blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P scripts/check_campus_vegetation_0_3_8.py -- 报告.txt

同一套量法也量 0.3.7 当反例：它必须被判为压到新小路。
"""
from pathlib import Path
import sys

import bpy
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'scripts'))
import campus_vegetation_0_3_8 as N

REPORT = Path(sys.argv[sys.argv.index('--')+1:][0]).resolve()
rep, bad = [], []
say = lambda *a: (rep.append(' '.join(map(str, a))), print('REP', rep[-1], flush=True))


def need(ok, t):
    say('通过' if ok else '失败', t)
    if not ok:
        bad.append(t)


def sig(o):
    g = ()
    if o.type == 'MESH':
        g = [len(o.data.vertices), len(o.data.polygons), tuple(m.name for m in o.data.materials if m)]
        for a in o.data.attributes:
            k = {'FLOAT_VECTOR': ('vector', 3), 'INT': ('value', 1), 'FLOAT2': ('vector', 2), 'FLOAT_COLOR': ('color', 4)}.get(a.data_type)
            if k and not a.name.startswith('.'):
                b = np.empty(len(a.data)*k[1], 'i4' if k[1] == 1 else 'f4')
                a.data.foreach_get(k[0], b)
                g.append((a.name, hash(b.tobytes())))
    return (o.type, tuple(round(x, 4) for r in o.matrix_world for x in r), o.instance_collection.name if o.instance_collection else '', tuple(g), o.hide_render)


def load(v):
    bpy.ops.wm.open_mainfile(filepath=str(ROOT/f'models/vegetation/Campus_Vegetation_{v}.blend'))
    INV = next(o for o in bpy.data.objects if o.name == '场地_西区_劳劳亭花园').matrix_world.inverted()
    path, over, bare = N.R.PAVE['北面小路2'], [], {}
    for n, (bed, _) in N.BEDS.items():
        q = N.get(bpy.data.objects[n].data)
        for p in q:
            h = p[6]/1.09/2
            if any(N.R.inside(p[0]+a*h, p[1]+b*h, path) for a in (-1, 1) for b in (-1, 1)):
                over.append((n[-6:], round(float(p[0]), 2), round(float(p[1]), 2)))
        X, Y = np.meshgrid(np.arange(*((-64.2, -48.5) if bed == '花坛2' else (-44.8, -31.4)), .05), np.arange(-15.5, -8.9, .05))
        want = N.clear(bed, X, Y) > .05
        have = np.zeros(X.shape, bool)
        for p in q:
            have |= (np.abs(X-p[0]) < p[6]*.53) & (np.abs(Y-p[1]) < p[6]*.53)
        miss = want & ~have
        big = max((float(miss[j:j+8, i:i+8].mean()) for j in range(0, miss.shape[0]-7, 2) for i in range(0, miss.shape[1]-7, 2)), default=0)
        bare[bed] = round(float(miss.sum()/want.sum()), 3), round(big, 2)      # 露土比例；0.4 m 见方里最空的一处
    single = []
    for o in bpy.data.objects:
        if o.library is None and o.type == 'EMPTY' and o.name.startswith('ZB_'):
            p = INV@o.matrix_world.translation
            if N.R.inside(p.x, p.y, path) or N.R.dist((p.x, p.y), [*path, path[0]]) < .3:
                single.append(o.name)
    return {o.name: sig(o) for o in bpy.data.objects if o.library is None}, over, single, bare


old, o0, s0, b0 = load('0_3_7')
new, o1, s1, b1 = load('0_3_8')
libs = list(bpy.data.libraries)
need(all(l.filepath.startswith('//') and Path(bpy.path.abspath(l.filepath)).exists() for l in libs), f'{len(libs)} 个链接都是相对路径，都找得到')
need([Path(l.filepath).name for l in libs if 'Zhonghua' in l.filepath] == [N.NEW] and not [o.name for o in bpy.data.objects if o.library and o.is_missing], f'底图是 {N.NEW}，没有丢失的对象')
diff = {k for k in old.keys() & new.keys() if old[k] != new[k]}
plan = set(N.BEDS) | {k for k in old if k.startswith(f'ZB_{N.TREE}_')}
need(old.keys() == new.keys() and diff == plan, f'{len(old)} 个对象不多不少，只变了 {sorted(diff)}')
need(len(o0) > 10 and s0, f'反例：0.3.7 有 {len(o0)} 块地被和 {s0} 压在新小路上')
need(not o1 and not s1, f'0.3.8 没有地被和单株压在小路上 {o1[:3]} {s1[:3]}')
need(all(v[0] < .03 and v[1] < .75 for v in b1.values()), f'两片花坛的露土比例、0.4 m 见方里最空一处的露土比例 {b1}（0.3.7 {b0}）')
REPORT.parent.mkdir(parents=True, exist_ok=True)
REPORT.write_text('\n'.join(rep)+'\n', encoding='utf-8')
assert not bad, bad
print('OK')
