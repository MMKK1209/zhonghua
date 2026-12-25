"""行政楼 0.2.0 一层与平面图的比对。平面图只在本地读，写出的表和剖切图里没有原图。

blender -b models/blender/Admin_0_2_0.blend --factory-startup --disable-autoexec --python-exit-code 1 -P scripts/measure_admin_0_2_0.py [-- 本地拼图目录]
  隔墙  每段墙面沿长度方向把平面的灰度取平均，在墙面两侧 0.20 m 内找最近的墙线，差值即误差
  门洞  洞口两边同样处理，沿墙厚方向取平均
  剖切  成品在一层地面以上 1.35 m 处的水平剖切，写 previews/Admin_0_2_0/plan_section.png；给了目录就另存一张与平面叠合的图（含原图，不要入库）
量的是成品网格，不是脚本里的数。像素 0.06 m。
"""
import csv
import sys
from pathlib import Path

import bpy
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import admin_0_2_0 as A
import preview_campus_0_2_0 as C

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT/'previews/Admin_0_2_0'
OUT.mkdir(parents=True, exist_ok=True)
LIMIT, REACH = .105, .20
im = bpy.data.images.load(str(next((ROOT.parent/'references').glob('*174532_86_16.jpg'))))
w, h = im.size
px = np.empty(w*h*4, 'f')
im.pixels.foreach_get(px)
G = px.reshape(h, w, 4)[::-1, :, :3].mean(2)
u = lambda x: (x-.46)/.05962+1650.5
v = lambda y: (4.44-y)/.05956+155


def grey(x, y):
    a, b = u(np.asarray(x)), v(np.asarray(y))
    i, j = np.floor(a).astype(int), np.floor(b).astype(int)
    p, q = a-i, b-j
    return G[j, i]*(1-p)*(1-q)+G[j, i+1]*p*(1-q)+G[j+1, i]*(1-p)*q+G[j+1, i+1]*p*q


# ---------------------------------------------------------------- 成品的水平剖切
Z = A.FL1+1.35
I = C.M.inverted()
box = []
for o in bpy.data.objects:
    if o.type != 'MESH' or not o.name.startswith(('XZ_一层', 'XZ_室内', 'XZ_外立面')):
        continue
    T, me = I@o.matrix_world, o.data
    co = np.empty(len(me.vertices)*3)
    me.vertices.foreach_get('co', co)
    co = co.reshape(-1, 3)@np.array(T.to_3x3()).T+np.array(T.translation)
    par = np.arange(len(co))
    e = np.empty(len(me.edges)*2, 'i')
    me.edges.foreach_get('vertices', e)
    e = e.reshape(-1, 2)
    while True:                                               # 连通块编号
        lo = np.minimum(par[e[:, 0]], par[e[:, 1]])
        new = par.copy()
        np.minimum.at(new, e[:, 0], lo)
        np.minimum.at(new, e[:, 1], lo)
        if (new == par).all():
            break
        par = new
    ids, inv = np.unique(par, return_inverse=True)
    mn, mx = np.full((len(ids), 3), 1e9), np.full((len(ids), 3), -1e9)
    np.minimum.at(mn, inv, co)
    np.maximum.at(mx, inv, co)
    ok = (mn[:, 2] < Z) & (mx[:, 2] > Z)
    box += [(o.name, *map(float, (a[0], b[0], a[1], b[1]))) for a, b in zip(mn[ok], mx[ok])]
walls = [b[1:] for b in box if b[0] == 'XZ_一层_隔墙']
assert len(walls) > 60


# ---------------------------------------------------------------- 比对
def nearest(profile, off, contrast=.10):
    """离 0 最近的一条暗线。"""
    k = [i for i in range(1, len(off)-1) if profile[i] <= profile[i-1] and profile[i] < profile[i+1] and profile.max()-profile[i] > contrast]
    return off[min(k, key=lambda i: abs(off[i]))] if k else None


def line(axis, plane, s0, s1):
    off = np.arange(-REACH, REACH+.001, .01)
    s = np.linspace(s0, s1, max(6, int((s1-s0)/.03)))
    g = [grey(s, np.full_like(s, plane+d)) if axis == 'x' else grey(np.full_like(s, plane+d), s) for d in off]
    return nearest(np.array([q.mean() for q in g]), off)


grid = A.G
free = grid.own == 0
region = np.any([A.MASK[n] for n, _, _ in A.ROOMS], 0)
hit = lambda x, y: any(a-1e-3 < x < b+1e-3 and c-1e-3 < y < d+1e-3 for a, b, c, d in walls)
rows, blur, absent = [], [], []
for axis, plane, out, s0, s1 in grid.edges(region, 1):
    if s1-s0 < .35:
        continue
    m = (s0+s1)/2
    p = (m, plane-out*.01) if axis == 'x' else (plane-out*.01, m)
    q = (m, plane+out*.02) if axis == 'x' else (plane+out*.02, m)
    if not hit(*p) or hit(*q):                                # 成品里墙面确实在这里
        absent.append((axis, plane, m))
        continue
    d = line(axis, plane, s0+.12, s1-.12)
    item = f'{"东西" if axis == "x" else "南北"}向墙面，{"y" if axis == "x" else "x"} = {plane:.2f}，{s0:.2f} 至 {s1:.2f}'
    if d is None:
        blur.append(item)
    else:
        rows.append(['隔墙', item, f'{plane:.2f}', f'{plane+d:.2f}', f'{abs(d):.2f}'])
assert not absent, absent
for no, axis, (s0, s1), (d0, d1), *_ in A.DOORS+[(n, 'x', s, A.LIFT_WALL) for n, s in A.LIFTS]:
    fr = [b for b in box if b[0].startswith(f'XZ_一层_{no}_') and not '门扇' in b[0]]
    k = 1 if axis == 'x' else 3
    a, b = min(q[k] for q in fr), max(q[k+1] for q in fr)
    assert abs(a-s0) < .002 and abs(b-s1) < .002, (no, a, b)
    for side, s in (('西边' if axis == 'x' else '南边', a), ('东边' if axis == 'x' else '北边', b)):
        t = line('y' if axis == 'x' else 'x', s, d0-.0, d1+.0)
        item = f'{no} 洞口{side} {"x" if axis == "x" else "y"}'
        if t is None:
            blur.append(item)
        else:
            rows.append(['门洞', item, f'{s:.2f}', f'{s+t:.2f}', f'{abs(t):.2f}'])
over = [r for r in rows if float(r[4]) > LIMIT]
with open(OUT/'measure.csv', 'w', encoding='utf-8-sig', newline='') as f:
    csv.writer(f).writerows([['部位', '项目', '模型 (m)', '平面 (m)', '相差', '备注'], *[r+['超出 0.10 m' if r in over else ''] for r in rows], *[['图上不清', b, '', '', '', '附近没有可辨认的线'] for b in blur]])
e = np.array([float(r[4]) for r in rows])
print(f'共 {len(rows)} 项（隔墙 {sum(r[0] == "隔墙" for r in rows)}，门洞 {sum(r[0] == "门洞" for r in rows)}），中位 {np.median(e):.2f} m，{len(rows)-len(over)} 项不超过 0.10 m，图上不清 {len(blur)} 项')
print('超出：', *over, sep='\n  ')
print('不清：', *blur, sep='\n  ')

# ---------------------------------------------------------------- 剖切图
K = 30
X0, X1, Y0, Y1 = -76.5, -20.5, -46., -16.
W, H = int((X1-X0)*K), int((Y1-Y0)*K)
pic = np.ones((H, W, 3), 'f')
tone = {'XZ_一层_隔墙': (.25, .25, .28), 'XZ_室内_柱': (.05, .05, .05), 'XZ_一层_补柱': (.75, .1, .1), '外立面': (.45, .45, .48), '门扇': (.80, .45, .10), '门套': (.80, .45, .10), '厅门': (.1, .45, .75), '楼梯': (.55, .75, .55)}
order = sorted(box, key=lambda b: ('外立面' not in b[0], '门' in b[0]))
for n, a, b, c, d in order:
    col = next((q for k, q in tone.items() if k in n), (.7, .7, .7))
    i0, i1, j0, j1 = int(round((a-X0)*K)), max(int(round((b-X0)*K)), int(round((a-X0)*K))+1), int(round((Y1-d)*K)), max(int(round((Y1-c)*K)), int(round((Y1-d)*K))+1)
    pic[max(j0, 0):j1, max(i0, 0):i1] = col


def write(name, a):
    q = bpy.data.images.new('p', a.shape[1], a.shape[0])
    q.pixels.foreach_set(np.concatenate([a, np.ones((*a.shape[:2], 1), 'f')], 2)[::-1].astype('f').ravel())
    q.filepath_raw, q.file_format = str(name), 'PNG'
    q.save()


write(OUT/'plan_section.png', pic)
if '--' in sys.argv:
    gx, gy = np.meshgrid(X0+(np.arange(W)+.5)/K, Y1-(np.arange(H)+.5)/K)
    g = grey(gx, gy)[..., None]
    write(Path(sys.argv[-1]).resolve()/'plan_overlay.png', np.where(pic < 1, pic*.0+np.array([1, .55, .45], 'f'), 1)*(.15+.85*g))
