"""教学楼 0.1.2 的检查。单体和全校文件都能用。前五项沿用 audit_teaching_0_1_1.py，断言不变；另加 spec 和 diff。

blender -b 模型.blend --factory-startup --disable-autoexec --python-exit-code 1 -P scripts/audit_teaching_0_1_2.py -- 任务 [输出目录]
  mesh walk rail doors faces   见 audit_teaching_0_1_0.py；doors 会连班牌和门禁键盘一起查
  spec   从成品的几何量每樘门：数量、洞宽、扇宽、离地、框顶、亮窗、开向、合页侧，与平面读数和照片量值比
  diff   只对单体：与 0.1.1 逐个对象比，只有计划内的变化，且都写了复核属性
"""
from collections import Counter, defaultdict
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'scripts'))
import teaching_0_1_2 as Z                                    # 先导入，平面数据在这里换成 0.1.2 的

job = sys.argv[sys.argv.index('--')+1]
if job not in ('diff', 'spec'):
    f = ROOT/'scripts/audit_teaching_0_1_1.py'
    t = f.read_text(encoding='utf-8')
    a = "ROOT/'previews/Teaching_0_1_1'\")"
    assert t.count(a) == 1
    # 走查的射线从 1.5 m 高往下打，会落在贴墙的键盘顶上，与原来的呼梯盒一样不算地面
    t = t.replace(a, "ROOT/'previews/Teaching_0_1_2'\")\nsub(\"'边梁与白框', '井架')\", \"'边梁与白框', '井架', '门禁键盘')\")")
    exec(compile(t, str(f), 'exec'))
    raise SystemExit(0)

import bpy
from mathutils import Matrix, Vector

fails = []


def need(ok, t):
    print(('通过 ' if ok else '失败 ')+t, flush=True)
    fails.extend([] if ok else [t])


def done(name, **k):
    Z.PREV.mkdir(parents=True, exist_ok=True)
    (Z.PREV/f'audit_{name}.json').write_text(json.dumps(dict(k, 失败=fails), ensure_ascii=False, indent=1)+'\n', encoding='utf-8')
    print('结果', '全部通过' if not fails else f'{len(fails)} 项失败', flush=True)
    raise SystemExit(1 if fails else 0)


if job == 'diff':
    def sig(o):                                               # 顺序无关的几何签名，与构建脚本用的比较方法不同
        w = o.matrix_world
        p = [tuple(round(c, 3)+0. for c in w@v.co) for v in o.data.vertices]
        return sorted((o.data.materials[f.material_index].name, tuple(sorted(p[i] for i in f.vertices))) for f in o.data.polygons)
    grab = lambda: {o.name: hash(str((sig(o), [c.name for c in o.users_collection]))) for o in bpy.data.objects if o.type == 'MESH'}
    new, marked = grab(), {o.name for o in bpy.data.objects if Z.REVIEW in o.keys()}
    mats = {m.name for m in bpy.data.materials if m.users}
    bpy.ops.wm.open_mainfile(filepath=str(Z.BASE))
    old = grab()
    ch, add, gone = sorted(k for k in old if k in new and old[k] != new[k]), sorted(new.keys()-old.keys()), sorted(old.keys()-new.keys())
    vents = {f'JX_{f}_长廊_厕所高窗' for f in Z.B.FLOORS}
    ok = lambda n: Z.isdoor(n) or n in Z.WALLS or n in vents
    need(all(map(ok, ch+add+gone)), f'变化 {len(ch)}、新增 {len(add)}、移除 {len(gone)} 个对象都是门、班牌、键盘、高窗和门洞所在的墙 {[n for n in ch+add+gone if not ok(n)][:4]}')
    need(vents <= set(add) and sum(n in Z.WALLS for n in ch) == 40, '五层高窗都是新增，40 个墙体和饰面对象重做')
    need(all(n in ch+add for n in new if Z.isdoor(n)), '所有的门都已重做')
    need(marked == set(ch+add), f'变化和新增的对象都写了复核属性 {sorted(marked ^ set(ch+add))[:4]}')
    extra = mats-{m.name for m in bpy.data.materials}
    need(extra == set(Z.MATS), f'新材质只有计划内的 {sorted(extra)}')
    print('未变', len(old)-len(ch)-len(gone), '个对象')
    done('diff', 变化=ch, 新增=add, 移除=gone, 未变=len(old)-len(ch)-len(gone))

# ---------------------------------------------------------------- spec
D, F = Z.D, Z.F
I = (Z.TURN.to_4x4()@Matrix.Translation(Vector((-70, 50, 0)))).inverted()
# 平面上重新读的洞宽和合页侧（小房间门是两侧墙垛的净距），照片量的高度，都不取自构建数据
PLAN_W = {'教室门': (1.17, 1.25), '小房间门': (1.45, 1.50), '管井门': (.72, .80), '楼梯间北侧门': (1.44, 1.48)}
PHOTO = {'教室门': (0, 2.80, 2.12), '小房间门': (0, 2.80, 2.12), '厕所类门': (0, 2.30, 2.226), '管井门': (.22, 2.17, 2.14), '楼梯间北侧门': (0, 2.80, 2.12), '通往地下的门': (0, 2.20, 2.15)}
WEST = {'南楼_M16', '南楼_M17', '1F_长廊_M01'}                  # 平面上合页在西侧的单扇门
NORTH = {'长廊_M02', '长廊_M04', '长廊_M06', '长廊_M08'}         # 合页在北侧的，按一层编号；其余南北向的门合页在南
count, bad, rows, inward = Counter(), [], [], Counter()


def world(o, m=None):
    A = I@(m or o.matrix_world)
    v = [A@q.co for q in o.data.vertices]
    return [(min(q[i] for q in v), max(q[i] for q in v)) for i in range(3)]


for k in range(5):
    for no, b, kind, axis, r, p in D.doors(k):
        c = D.NAMES[p['cls']]
        name = f'JX_{Z.B.FLOORS[k]}_{no}'
        fr = bpy.data.objects.get(name+'_门框')
        if not fr or fr['类别'] != c:
            bad.append(name+' 缺门框或类别不符')
            continue
        count[c] += 1
        s, d = (0, 1) if axis == 'x' else (1, 0)
        q = world(fr)
        lo, hi, top = PHOTO[c]
        hi -= .20 if k and '教室门 小房间门 楼梯间北侧门'.count(c) else 0
        w = q[s][1]-q[s][0]
        L = [o for t in ('', 'L', 'R') for o in [bpy.data.objects.get(name+'_门扇'+t)] if o]
        e = [world(o) for o in L]
        wide = sorted(x[s][1]-x[s][0] for x in e)
        glazed = any(m.name == Z.GLASS for m in fr.data.materials)
        msg = []
        if c in PLAN_W and not PLAN_W[c][0]-.02 <= w <= PLAN_W[c][1]+.02:
            msg.append(f'洞宽 {w:.2f}')
        if abs(q[2][0]-F[k]-lo) > .01 or abs(q[2][1]-F[k]-hi) > .01 or max(abs(x[2][1]-F[k]-top) for x in e) > .02:
            msg.append(f'高度 {q[2][0]-F[k]:.2f} {q[2][1]-F[k]:.2f} {e[0][2][1]-F[k]:.2f}')
        if glazed != (c in ('教室门', '小房间门', '楼梯间北侧门')):
            msg.append('亮窗')
        n = {'教室门': 2, '小房间门': 2, '楼梯间北侧门': 2}.get(c, 2 if '中楼' in no and c == '通往地下的门' else 1)
        if len(L) != n:
            msg.append(f'{len(L)} 扇')
        if c in ('教室门', '小房间门') and not (wide[0] < .5 < .7 < wide[1]):
            msg.append(f'扇宽 {wide}')
        # 开向和合页侧：把最宽的一扇转 85 度，看边缘去了哪边
        o = max(zip(L, e), key=lambda t: t[1][s][1]-t[1][s][0])[0]
        expr = o.animation_data.drivers[0].driver.expression
        ang = float(expr.split('*min')[0].replace('-', '+-').split('+')[-1])
        x = world(o, o.matrix_world@Matrix.Rotation(ang, 4, 'Z'))
        go = 1 if x[d][1]-q[d][1] > q[d][0]-x[d][0] else -1
        hinge = (I@o.matrix_world).translation[s]
        side = 1 if hinge > (q[s][0]+q[s][1])/2 else -1
        if c == '教室门':                                     # 房间在楼的中线一侧
            mid = {'南楼': 13.4, '中楼': 57.5, '北楼': 94.7}[b]
            room = 1 if mid > (r[2]+r[3])/2 else -1
            inward[go == room] += 1
            if go != room:
                msg.append('开向')
        if c == '小房间门' and go != (1 if {'南楼': 13.4, '中楼': 57.5, '北楼': 94.7}[b] > (r[2]+r[3])/2 else -1):
            msg.append('开向')
        if c in ('厕所类门', '管井门', '通往地下的门') and len(L) == 1:
            key = no if b != '长廊' or k == 0 else f'长廊_M{int(no[-2:])+1:02d}'      # 二层以上长廊少一樘，编号错一位
            want = -1 if axis == 'x' else 1 if key in NORTH else -1
            if axis == 'x' and not (no in WEST or f'{Z.B.FLOORS[k]}_{no}' in WEST):
                msg.append('没列出合页侧')
            if side != want:
                msg.append('合页侧')
        if msg:
            bad.append(f'{name} {"、".join(msg)}')
        if k == 0:
            rows.append((name, c, round(w, 3), [round(v, 3) for v in wide], round(q[2][0]-F[k], 2), round(q[2][1]-F[k], 2), '亮窗' if glazed else '无亮窗'))
want = {'教室门': 135, '小房间门': 60, '厕所类门': 70, '管井门': 25, '楼梯间北侧门': 15, '通往地下的门': 2}
need(dict(count) == want, f'各类门的数量 {dict(count)}，共 {sum(count.values())}')
need(not bad, f'洞宽、扇数、离地、框顶、亮窗、开向和合页侧都符合 {bad[:6]}（共 {len(bad)}）')
need(inward[True] == 135, f'135 樘教室门都往教室里开')
signs = [o for o in bpy.data.objects if o.name.endswith('_班牌')]
keys = [o for o in bpy.data.objects if o.name.endswith('_门禁键盘')]
need(len(signs) == 60 and len(keys) == 120 and not [o for o in bpy.data.objects if o.type == 'FONT'], f'班牌 {len(signs)} 块，键盘 {len(keys)} 个，没有文字')
z = [world(o)[2] for o in signs]
fl = [min(F, key=lambda f: abs(a-1.74-f)) for a, _ in z]
need(max(abs(a-f-1.74) for (a, _), f in zip(z, fl)) < .01, '班牌下端离地 1.74 m')
done('spec', 数量=dict(count), 不符=bad, 一层=rows)
