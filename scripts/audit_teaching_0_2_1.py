"""教学楼 0.2.1 的检查，只对单体。前七项沿用 audit_teaching_0_2_0.py，断言不变；另加 board 和 diff。

blender -b 模型.blend --factory-startup --disable-autoexec --python-exit-code 1 -P scripts/audit_teaching_0_2_1.py -- 任务
  mesh walk rail doors faces spec room   见 audit_teaching_0_2_0.py
  board  后墙墙报：尺寸与照片量值比，立面上互不重叠，板面留白并带 0 到 1 的贴图坐标，不挡后墙前的通道
  diff   与 0.2.0 逐个对象比，只有后墙墙报的构件和两只小音箱有变化
"""
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'scripts'))
job = sys.argv[sys.argv.index('--')+1]
if job not in ('diff', 'board'):
    f = ROOT/'scripts/audit_teaching_0_2_0.py'
    t = f.read_text(encoding='utf-8')
    assert t.count('previews/Teaching_0_2_0') == 2 and t.count('import teaching_0_2_0 as W\n') == 1
    t = t.replace('previews/Teaching_0_2_0', 'previews/Teaching_0_2_1').replace('import teaching_0_2_0 as W\n', "import teaching_0_2_0 as W\nW.PREV = ROOT/'previews/Teaching_0_2_1'\n")
    exec(compile(t, str(f), 'exec'))
    raise SystemExit(0)

import bpy
import numpy as np
import teaching_0_2_1 as Y

PRE = Y.PRE
fails = []


def need(ok, t):
    print(('通过 ' if ok else '失败 ')+t, flush=True)
    fails.extend([] if ok else [t])


def done(**k):
    Y.PREV.mkdir(parents=True, exist_ok=True)
    (Y.PREV/f'audit_{job}.json').write_text(json.dumps(dict(k, 失败=fails), ensure_ascii=False, indent=1, default=str)+'\n', encoding='utf-8')
    print('结果', '全部通过' if not fails else f'{len(fails)} 项失败', flush=True)
    raise SystemExit(1 if fails else 0)


PARTS = ['墙报板_边框', '墙报板_板面', *(f'圆牌{k}_{n}' for k in '大中小' for n in ('边框', '牌面')), '圆牌之间的斜线', '白色五角星', '红色弧线', '后墙摄像头']
if job == 'diff':
    def sig(o):
        w = o.matrix_world
        p = [tuple(round(c, 3)+0. for c in w@v.co) for v in o.data.vertices]
        return sorted((o.data.materials[f.material_index].name, tuple(sorted(p[i] for i in f.vertices))) for f in o.data.polygons)
    prop = lambda o: {k: str(o[k]) for k in ('依据', '可信度', '未核实', '版本', '类别', '开度', '操作') if k in o.keys()}
    grab = lambda: {o.name: (hash(str((sig(o), [c.name for c in o.users_collection]))), prop(o)) for o in bpy.data.objects if o.type == 'MESH'}
    new = grab()
    marked = {o.name for o in bpy.data.objects if Y.REVIEW in o.keys()}
    mats = {m.name for m in bpy.data.materials if m.users}
    bpy.ops.wm.open_mainfile(filepath=str(Y.BASE))
    old = grab()
    ch, add, gone = sorted(k for k in old if k in new and old[k] != new[k]), sorted(new.keys()-old.keys()), sorted(old.keys()-new.keys())
    need(ch == sorted(PRE+k for k in Y.SPEAKERS), f'有变化的只有两只后墙小音箱 {ch}')
    need(add == sorted(PRE+k for k in PARTS), f'新增 {len(add)} 个，都是后墙墙报的构件')
    need(not gone, '没有移除')
    need(marked == set(ch+add), f'变化和新增的对象都写了复核属性 {sorted(marked ^ set(ch+add))[:4]}')
    extra = mats-{m.name for m in bpy.data.materials}
    need(extra == set(Y.MATS), f'新材质只有计划内的 {len(extra)} 种')
    print('未变', len(old)-len(ch), '个对象')
    done(变化=ch, 新增=add, 移除=gone, 未变=len(old)-len(ch))

I = Y.W.WORLD.inverted()
pts = {}
for n in PARTS+list(Y.SPEAKERS):
    o = bpy.data.objects[PRE+n]
    v = np.array([I@o.matrix_world@q.co for q in o.data.vertices])
    pts[n] = np.c_[v[:, 1], v[:, 2]-Y.Z0, v[:, 0]-Y.R.XR]      # h、z、离墙
size = lambda n: np.ptp(pts[n], 0)
mid = lambda n: (pts[n].max(0)+pts[n].min(0))/2
# 照片量值，见 references/教学楼/来源索引.md，不取自构建数据
PHOTO = {'圆牌大_边框': (1.25, 16.08, 1.94), '圆牌中_边框': (.67, 15.16, 1.68), '圆牌小_边框': (.48, 15.26, 2.26)}
for n, (d, h, z) in PHOTO.items():
    s, m = size(n), mid(n)
    need(abs(s[0]-s[1]) < .003 and abs(s[0]-d) < .03 and abs(m[0]-h) < .04 and abs(m[1]-z) < .04, f'{n} 是正圆，直径 {s[0]:.2f} m（照片 {d}），圆心 ({m[0]:.2f}, {m[1]:.2f})')
b = pts['墙报板_边框']
need(abs(size('墙报板_边框')[1]-1.22) < .05 and abs(b[:, 0].max()-14.80) < .04, f'墙报板高 {size("墙报板_边框")[1]:.2f} m，宽 {size("墙报板_边框")[0]:.2f} m，右端 {b[:, 0].max():.2f}（照片 14.78 至 14.82）')
need(min(p[:, 1].min() for p in pts.values()) > Y.R.DADO+.004, '所有构件都在墙裙以上')
need(max(p[:, 1].max() for p in pts.values()) < Y.R.GRILLE-.02, '所有构件都在格栅以下')

discs = {n: (mid(n)[:2], size(n)[0]/2) for n in PHOTO}
k = list(discs)
gap = [float(np.hypot(*(discs[a][0]-discs[c][0]))-discs[a][1]-discs[c][1]) for i, a in enumerate(k) for c in k[i+1:]]
need(min(gap) > 0, f'三个圆牌互不重叠，间隙 {[round(g*1000) for g in gap]} mm')
edge = {n: float(c[0]-r-b[:, 0].max()) for n, (c, r) in discs.items()}
need(min(edge.values()) > .005, f'圆牌与墙报板不重叠，最近 {min(edge.values())*1000:.0f} mm')
bad = []
for n in ('圆牌之间的斜线', '白色五角星', '红色弧线', '小音箱_3', '小音箱_4', '后墙摄像头'):
    p = pts[n]
    for m, (c, r) in discs.items():
        if (np.hypot(p[:, 0]-c[0], p[:, 1]-c[1]) < r).any():
            bad.append((n, m))
    if ((p[:, 0] > b[:, 0].min()) & (p[:, 0] < b[:, 0].max()) & (p[:, 1] > b[:, 1].min()) & (p[:, 1] < b[:, 1].max())).any():
        bad.append((n, '墙报板'))
need(not bad, f'斜线、五角星、弧线、音箱、摄像头在立面上不压墙报板和圆牌 {bad}')
a, c = pts['小音箱_4'], pts['后墙摄像头']
need(a[:, 0].max() < c[:, 0].min()-.05, '靠后门的音箱与摄像头错开')

# 斜线：每段单独量走向，都应平行
o = bpy.data.objects[PRE+'圆牌之间的斜线']
n = len(o.data.vertices)//8
ang = []
for i in range(n):
    q = pts['圆牌之间的斜线'][i*8:i*8+8, :2]
    w = np.linalg.svd(q-q.mean(0))[2][0]
    ang.append(float(np.degrees(np.arctan2(w[1], w[0])) % 180)-180)
need(n >= 9 and max(ang)-min(ang) < 1.5 and abs(np.mean(ang)+50) < 3, f'斜线 {n} 段互相平行，倾角 {np.mean(ang):.1f} 度（照片 -45 至 -51）')

panels = [x for x in PARTS if x.endswith('面')]
for x in panels:
    o = bpy.data.objects[PRE+x]
    me = o.data
    tex = [q for m in me.materials for q in m.node_tree.nodes if q.type == 'TEX_IMAGE']
    uv = np.array([d.uv for d in me.uv_layers['UVMap'].data])
    need(len(me.materials) == 1 and not tex and abs(uv.min()) < 1e-3 and abs(uv.max()-1) < 1e-3, f'{x} 留白，单独一个对象，贴图坐标铺满 0 到 1')
last = [o for o in bpy.data.objects if o.name.startswith(PRE+'课椅_') and o.name[-2] == '6']
chair = min((I@o.matrix_world@v.co).x for o in last for v in o.data.vertices)
out = max(p[:, 2].max() for q, p in pts.items() if '音箱' not in q and '摄像头' not in q)
need(chair-Y.R.XR-out > 1.10, f'墙报最多挑出 {out*1000:.0f} mm，到最后一排椅背还有 {chair-Y.R.XR-out:.2f} m')
done(构件=len(PARTS), 圆牌间隙=gap, 斜线=n, 倾角=ang)
