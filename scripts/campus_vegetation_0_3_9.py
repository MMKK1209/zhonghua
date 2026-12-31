"""植被 0.3.9：照北面正面照片补行政楼北面的树和灌木；这一带的地被改成不规则撒法，去掉 1 m 方格感。用户 2026-12-31 批准。

    blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P scripts/campus_vegetation_0_3_9.py [-- 底本.blend 输出.blend]

编号和位置见仓库外 references/行政楼/标注_北面_图2_树.png。坐标是全校局部坐标（米），机位在 measure_admin_0_2_2.py。
地被：原来的 1 m 方块按行列排，方向只有四个。现在随机落点、随机转向、大小混用、互相搭接，边线不变。
"""
import math
from pathlib import Path
import sys

import bpy
import numpy as np
from mathutils import Matrix, Vector
from mathutils.kdtree import KDTree

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'scripts'))
import campus_vegetation_0_3_8 as B

R = B.R
ARGS = sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
SRC = Path(ARGS[0]).resolve() if ARGS else ROOT/'models/vegetation/Campus_Vegetation_0_3_8.blend'
OUT = Path(ARGS[1]).resolve() if len(ARGS) > 1 else ROOT/'models/vegetation/Campus_Vegetation_0_3_9.blend'
VERSION = '0.3.9'
PHOTO = '北面正面照片 references/行政楼/xz01（抖音号 MR373，拍摄日期未核实），图2'
SEEN, PART, GUESS = '看得到落地点，误差约 0.5 m', '落地点部分被挡，误差约 1 m', '看不到落地点，位置为推断'
# 图2编号: (编号, 由哪棵挪来, 资产, x, y, 横向缩放, 竖向缩放, 位置把握, 说明)
TREES = {
    '1': ('V272', None, '乔木_香樟', -40.8, -10.2, .50, .75, SEEN, '照片里截过冠，用缩窄的香樟代替，外形不像'),
    '2': ('V192', 'V192', '乔木_香樟', -42.8, -14.0, .58, .76, SEEN, '树种没有核实'),
    '3': ('V273', None, '乔木_低分枝树', -51.1, -13.1, .48, .48, SEEN, '树种没有核实'),
    '4': ('V274', None, '乔木_枇杷', -53.1, -15.0, .95, .98, PART, '树种没有核实，松散多干的外形用缩小的枇杷比修剪过的圆冠灌木接近；照片里紧贴墙根（y = -17.1），模型墙边留了走道，往外挪约 2 m'),
    '5': ('V195', 'V195', '乔木_枇杷', -53.8, -10.1, 1.10, 1.45, SEEN, '树种没有核实'),
    '6': ('V275', None, '乔木_低分枝树', -56.6, -14.5, .85, .90, PART, '树种没有核实'),
    '7': ('V194', 'V194', '乔木_羽叶树', -61.8, -10.8, 1.40, 1.48, PART, '羽状叶看得清，树种没有核实'),
    '8': ('V276', None, '灌木_圆冠多干', -63.3, -13.9, 1.10, .92, GUESS, '树种没有核实'),
    '9': ('V277', None, '灌木_圆冠多干', -37.2, -15.0, 1.10, 1.20, GUESS, '照片里紧贴墙根，模型墙边留了走道，往外挪约 2 m'),
    '10': ('V190', 'V190', '乔木_香樟', -41.3, -2.4, .62, .80, GUESS, '树干出画面，按长在靠教学楼一侧的花坛算'),
    '11': ('V278', None, '乔木_香樟', -44.9, -2.4, .58, .84, GUESS, '树干出画面，按长在靠教学楼一侧的花坛算'),
    '12': ('V189', 'V189', '乔木_枇杷', -48.8, -2.4, 1.50, 2.00, GUESS, '树干出画面，按长在靠教学楼一侧的花坛算；像枇杷一类，放大后叶子偏大'),
    'A': ('V279', None, '灌木_圆球绿', -41.6, -11.9, .72, .75, SEEN, '种类没有核实'),
    'B': ('V280', None, '灌木_红叶丛', -42.3, -11.9, 1.05, 1.00, SEEN, '种类没有核实'),
    'C': ('V281', None, '灌木_圆球金边', -42.9, -12.7, 1.10, 1.10, SEEN, '种类没有核实'),
    'D': ('V282', None, '灌木_圆球金边', -54.1, -13.1, .90, .95, SEEN, '种类没有核实'),
    'E': ('V283', None, '灌木_圆球金边', -54.0, -11.8, .80, .85, SEEN, '种类没有核实')}
FILES = {'乔木_香樟': 'Tree_Camphor', '乔木_低分枝树': 'Tree_LowBranch', '乔木_枇杷': 'Tree_Loquat', '乔木_羽叶树': 'Tree_Pinnate', '灌木_圆冠多干': 'Shrub_Round_MultiStem', '灌木_圆球绿': 'Shrub_Ball_Green', '灌木_圆球金边': 'Shrub_Ball_Variegated', '灌木_红叶丛': 'Shrub_Red'}
RED = [(-51.75, -10.35), (-52.9, -10.0), (-54.6, -10.1), (-56.9, -11.3), (-58.3, -12.3), (-57.7, -13.6), (-55.3, -13.9), (-52.9, -13.7), (-51.5, -13.2)]      # 5 号树周围的红叶地被，照片描边，北边线外还有一圈绿色矮篱
G6, G7, G21, R22 = 'ZB_道路花坛_06_绿地被', 'ZB_道路花坛_07_绿地被', 'ZB_道路花坛_21_绿地被', 'ZB_道路花坛_22_红叶地被'
R23 = 'ZB_道路花坛_23_红叶地被'
STEP = .0625


def footprint(q, x, y):
    """旧方块盖住的范围，用来当没有平面数据的那两片的边界。"""
    m = np.zeros(x.shape, bool)
    for p in q:
        h = p[6]/1.09/2+.02
        c, s = math.cos(p[5]), math.sin(p[5])
        u, v = (x-p[0])*c+(y-p[1])*s, -(x-p[0])*s+(y-p[1])*c
        m |= (np.abs(u) < h) & (np.abs(v) < h)
    return m


def road(x, y):
    """沥青路面。花坛的范围画得比实际大，靠道路盖住，撒之前要扣掉。"""
    return R.inside(x, y, R.RINGS['西']) & ~R.inside(x, y, R.RINGS['教学楼'])


def grid(box):
    return np.meshgrid(np.arange(box[0], box[1], STEP)+STEP/2, np.arange(box[2], box[3], STEP)+STEP/2)


def sprinkle(X, Y, mask, rng):
    """随机撒：离边线够远才放大块，越靠边用越小的；每块的中心部分互不重叠，外圈互相搭接。返回 (x, y, 转角, 宽)。"""
    pad = np.pad(mask, 1)
    rim = ~pad[1:-1, 1:-1] & (pad[:-2, 1:-1] | pad[2:, 1:-1] | pad[1:-1, :-2] | pad[1:-1, 2:])
    edge = np.pad(rim, 0) | (mask & ~(pad[:-2, 1:-1] & pad[2:, 1:-1] & pad[1:-1, :-2] & pad[1:-1, 2:]))
    pts = np.c_[X[edge], Y[edge]]
    t = KDTree(len(pts))
    for i, p in enumerate(pts):
        t.insert((*p, 0), i)
    t.balance()
    J, I = np.nonzero(mask)
    far = np.zeros(mask.shape)
    far[J, I] = [t.find((X[j, i], Y[j, i], 0))[2] for j, i in zip(J, I)]
    bare, out = mask.copy(), []
    for w, core, tries in ((1.05, .47, 1.), (.8, .44, 1.), (.58, .40, 1.), (.40, .36, 1.), (.30, .30, 1.)):
        j, i = np.nonzero(bare & (far > w*.50 if w > .35 else bare & (far > .10)))
        for k in rng.permutation(len(j)):
            a, b = j[k], i[k]
            if not bare[a, b]:
                continue
            x, y, v = X[a, b]+rng.uniform(-.03, .03), Y[a, b]+rng.uniform(-.03, .03), w*rng.uniform(.88, 1.12)
            n = int(v*core/STEP)+1
            A, C = slice(max(a-n, 0), a+n+1), slice(max(b-n, 0), b+n+1)
            near = np.hypot(X[A, C]-x, Y[A, C]-y) < v*core
            if w > .5 and bare[A, C][near].mean() < .55:       # 大块别叠得太多，留给小块补
                continue
            bare[A, C] &= ~near
            out.append((x, y, rng.uniform(0, 2*math.pi), v))
    return np.array(out), float(bare.sum()/mask.sum())


def swap(o, tiles, z, rng):
    """把撒好的块写进对象。"""
    n = len(tiles)
    k = tiles[:, 3]*1.09
    tall = np.where(tiles[:, 3] > .5, rng.uniform(.86, 1.06, n), rng.uniform(.68, .90, n))
    q = np.c_[tiles[:, :2], z, np.zeros((n, 2)), tiles[:, 2], k, k, tall]
    old, name = o.data, o.data.name
    me = bpy.data.meshes.new('临时')
    me.from_pydata(q[:, :3].tolist(), [], [])
    for i, a in enumerate(('rot', 'scl')):
        me.attributes.new(a, 'FLOAT_VECTOR', 'POINT').data.foreach_set('vector', q[:, 3+3*i:6+3*i].astype('f4').ravel())
    o.data = me
    if old.users == 0:
        bpy.data.meshes.remove(old)
    me.name = name
    o['株数'], o['复核'] = n, f'{VERSION}：不规则撒，去掉方格感'


def covers(rng):
    log = {}
    trunk = [(t[3], t[4], .45 if k in 'ABCDE' else .30 if t[2] == '灌木_圆冠多干' else .17) for k, t in TREES.items()]
    trunk += [(-36.0, -12.4, .17), (-53.0, -2.2, .17), (-36.5, -2.5, .17), (-61.5, -.8, .17)]      # 没动的 V193、V188、V191、V187
    free = lambda X, Y: np.all([np.hypot(X-x, Y-y) > r for x, y, r in trunk], 0)
    red = lambda X, Y: R.inside(X, Y, RED)
    for name, bed, box in ((G6, '花坛2', (-64.5, -48.4, -15.7, -7.4)), (G7, '花坛3', (-44.9, -31.2, -15.7, -9.0))):
        X, Y = grid(box)
        soil = (B.clear(bed, X, Y) > .02) & ~road(X, Y) & free(X, Y)
        o = bpy.data.objects[name]
        parts = [(o, soil & ~red(X, Y))]
        if bed == '花坛2':
            r = bpy.data.objects[R22].copy()
            r.data = r.data.copy()
            r.name, r.data.name = R23, 'ME_'+R23[3:]
            for c in bpy.data.objects[R22].users_collection:
                c.objects.link(r)
            r['依据'], r['等级'], r['可信度'], r['未核实'], r['分区编号'] = PHOTO, '照片看得到', '范围误差约 0.5 m，颜色中，种类低', '像红花檵木，没有核实；高度为推定', 23
            r['面积'] = round(float((soil & red(X, Y)).sum())*STEP**2, 1)
            parts.append((r, soil & red(X, Y)))
        for q, m in parts:
            t, left = sprinkle(X, Y, m, rng)
            swap(q, t, np.full(len(t), .08), rng)
            log[q.name] = dict(块=len(t), 露土=round(left, 3))
    for name in (G21, R22):
        o = bpy.data.objects[name]
        q = B.get(o.data).astype(float)
        X, Y = grid((q[:, 0].min()-.7, q[:, 0].max()+.7, q[:, 1].min()-.7, q[:, 1].max()+.7))
        t, left = sprinkle(X, Y, footprint(q, X, Y) & ~road(X, Y) & free(X, Y), rng)
        tree = KDTree(len(q))
        for i, p in enumerate(q):
            tree.insert((p[0], p[1], 0), i)
        tree.balance()
        z = np.array([np.average([q[i, 2] for _, i, _ in f], weights=[1/(d+.05) for *_, d in f]) for f in (tree.find_n((x, y, 0), 3) for x, y in t[:, :2])])
        log[name] = dict(原有=len(q), 块=len(t), 露土=round(left, 3))
        swap(o, t, z, rng)
    return log


def asset(name):
    for n in (f'ZB_{name}_LOD0_深秋', f'ZB_{name}_LOD0'):
        c = next((c for c in bpy.data.collections if c.name == n), None)
        if c:
            return c
    with bpy.data.libraries.load(str(ROOT/'models/vegetation/plants'/f'{FILES[name]}.blend'), link=True) as (a, b):
        b.collections = [f'ZB_{name}_LOD0']
    return b.collections[0]


def singles(M, rng):
    inv, col = M.inverted(), bpy.data.collections['植被_道路花坛_单株']
    gone, made = [], []
    height = {}
    for o in [o for o in bpy.data.objects if o.library is None and o.name.startswith(('ZB_V189_', 'ZB_V190_', 'ZB_V192_', 'ZB_V194_', 'ZB_V195_'))]:
        height[o.name.split('_')[1]] = (inv@o.matrix_world.translation).z
        gone.append(o.name)
        bpy.data.objects.remove(o)
    for k, (no, was, name, x, y, sx, sz, sure, todo) in TREES.items():
        z = height[was] if was else .30 if y > -5 else .08
        o = bpy.data.objects.new(f'ZB_{no}_{name.split("_", 1)[1]}', None)
        o.instance_type, o.instance_collection, o.empty_display_size = 'COLLECTION', asset(name), .5
        o.matrix_world = M@Matrix.Translation((x, y, z))@Matrix.Rotation(rng.uniform(-math.pi, math.pi), 4, 'Z')@Matrix.Diagonal((sx, sx, sz, 1))
        o['资产'], o['依据'], o['编号'], o['区'], o['图2编号'] = name, PHOTO, no, '道路花坛', k
        o['等级'], o['可信度'], o['未核实'] = '推定' if sure == GUESS else '照片看得到', sure+'；高和冠幅由照片量', todo
        o['复核'] = f'{VERSION}：由原来的 {was} 挪来，照片里没有支撑，去掉树撑和绑带' if was else f'{VERSION}：新增'
        col.objects.link(o)
        made.append(o.name)
    return gone, made


def main():
    assert SRC != OUT
    bpy.ops.wm.open_mainfile(filepath=str(SRC))
    bpy.context.preferences.filepaths.save_version = 0
    s = bpy.context.scene
    bpy.ops.wm.save_as_mainfile(filepath=str(OUT), compress=True)
    local = {o.name for o in bpy.data.objects if o.library is None}
    M = next(o for o in bpy.data.objects if o.name == '场地_西区_劳劳亭花园').matrix_world.copy()
    rng = np.random.default_rng(20261239)
    print('地被', covers(rng), flush=True)
    gone, made = singles(M, rng)
    print('单株 去掉', len(gone), '放入', len(made), flush=True)
    assert {o.name for o in bpy.data.objects if o.library is None} == (local-set(gone)) | set(made) | {R23}
    s.name, s['版本'], s['底本'] = f'植被 {VERSION}', f'植被 {VERSION}', SRC.name
    for l in bpy.data.libraries:
        l.filepath = bpy.path.relpath(bpy.path.abspath(l.filepath), start=str(OUT.parent)).replace('\\', '/')
    bpy.ops.wm.save_as_mainfile(filepath=str(OUT), compress=True)
    print('SAVED', OUT, round(OUT.stat().st_size/1e6, 1), 'MB')


if __name__ == '__main__':
    main()
