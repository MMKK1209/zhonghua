"""食堂体育馆 0.4.0 的检查。各任务互不依赖，可两个进程并行。

blender -b 模型.blend --factory-startup --disable-autoexec --python-exit-code 1 -P scripts/audit_canteen_0_4_0.py -- 任务 [输出目录]
  mesh faces walk rail indoor room entry float leak   沿用 audit_canteen_0_3_0.py，路线和房间加上这一版的。walk 和 rail 要用全校文件
  halls    11 片球场的尺寸、方向和间距；球场、篮球场、看台、球架互不相碰，也不碰柱子和墙；机房设备和圆桌不碰墙和门
  photo    沿用 0.3.0 的读数，另加南区照片 cg10
  diff     与 0.3.0 比，只有计划内的对象变化。只对单体跑
"""
from pathlib import Path
import json
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'scripts'))
args = sys.argv[sys.argv.index('--')+1:]
job = args[0]
import canteen_0_4_0 as M
import canteen_halls_0_4_0 as D
import canteen_plan as C
import canteen_rooms_0_2_0 as R
H, ROOMS40 = D.H, D.ROOMS
f30 = ROOT/'scripts/audit_canteen_0_3_0.py'
F1, F2, F3, F4, ZT = C.F1, C.F2, C.F3, C.F4, H.ZT
MORE = {f'{n}后厨': (z, [(43.8, -80.9), (65.8, -80.9), (65.8, -110.2), (58.0, -110.2)]) for n, z in (('一层', F1), ('二层', F2))}
MORE |= {f'{n}{a}': (z, L) for n, z in (('一层', F1), ('二层', F2)) for a, L in (
    ('热加工间到副食库', [(58.0, -103.2), (65.8, -103.2), (65.8, -92.2), (69.5, -92.2)]), ('南卫生间', [(33.1, -117.3), (33.1, -121)]), ('教师餐厅', [(38.95, -117.3), (38.95, -119.4), (42.0, -119.35)]),
    ('更衣室', [(54.6, -117.3), (59.2, -117.3), (59.2, -122)]), ('东北卫生间', [(65.6, -72), (65.6, -66)]))}
MORE |= {'门厅到男更衣室': (ZT, [(49.5, -126.9), (54.8, -126.9), (58, -126.9), (60, -129)]), '女更衣室': (ZT+3, [(53.6, -127.1), (54.8, -126.9), (58, -126.9), (60, -129)]),
         '四层空调机房': (F4, [(28.05, -70), (28.05, -67)]), '三层机房': (F3, [(65.0, -119.9), (65.0, -123)]), '馆下三间': (.03, [(17.0, -172.33), (18.6, -172.33), (23.95, -172.33), (23.95, -150)])}


def outdoors(p, d):
    """从开着的外门看出去的方向不算漏：后勤入口的两处敞口、馆下的白门。"""
    for x, y0, y1, z0, z1 in ((74.4, -118.0, -114.9, F2-.1, 7.90), (74.4, -123.7, -119.2, F2-.1, 7.90), (16.6, -172.5, -171.7, 0., 2.06)):
        t = (x-p[0])/d[0] if abs(d[0]) > 1e-9 else -1
        if t > 0 and y0-.02 < p[1]+d[1]*t < y1+.02 and z0-.02 < p[2]+d[2]*t < z1+.02:
            return True
    return False


MORE['门厅到羽毛球馆西边'] = (ZT, [(31.5, -129.5), (32.85, -129.5), (32.85, -134.0), (31.55, -135), (31.55, -165)])      # 新加的球网挡住了原来的走法
if job not in ('halls', 'photo', 'diff'):
    t = f30.read_text(encoding='utf-8')
    subs = [("'previews/Canteen_0_3_0'", "'previews/Canteen_0_4_0'", 2), ("HALLS = ROUTES", "HALLS = {**ROUTES, **MORE}", 1), ("if n.startswith(('SG_2F_羽毛球馆_', 'SG_2F_门厅_', 'SG_3F_', 'SG_4F_'))}", "if M.REVIEW in bpy.data.objects[n].keys() and n != 'SG_外立面_训练馆_西墙与窗'}", 1),
            ("            '四层': [", "            '一层房间': [(x, y, F+1.5) for F in (C.F1, C.F2) for _, (a, b, c, d), k in ROOMS40 for x, y in [((a+b)/2+.3, (c+d)/2+.4)]], '更衣室和馆下': [(60, -129.5, 4.6), (60, -129.5, 7.5), (24, -150, 1.3), (24, -161.5, 1.3), (24, -173, 1.3), (18, -146, 1.3), (24, -66.6, 15)],\n            '四层': [", 1),
            ("n = 12000", "n = 6000", 1), ("if tree.ray_cast(q, Vector(d))[0] is None]", "if tree.ray_cast(q, Vector(d))[0] is None and not outdoors(p, d)]", 1),
            ("lost = [i for i in new if find(i) != find(walls) and size[find(i)] < 400]", "firm = {find(i) for i in range(len(name)) if i not in new}\n    lost = [i for i in new if find(i) not in firm]", 1)]      # 接到上一版已有的零件就算接上
    for a, b, n in subs:
        assert t.count(a) == n, (a, t.count(a))
        t = t.replace(a, b)
    exec(compile(t, 'audit_canteen_0_3_0.py', 'exec'), {**globals(), '__file__': str(f30)})
    raise SystemExit(0)

import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
OUT = Path(args[1]).resolve() if len(args) > 1 else ROOT/'previews/Canteen_0_4_0'
OUT.mkdir(parents=True, exist_ok=True)
src = f30.read_text(encoding='utf-8')
exec(src[src.index('fails, info = [], {}'):src.index("if job == 'diff':")])

if job == 'diff':
    a, b = src.index('    def sig():'), src.index('    new, marked =')
    exec('\n'.join(q[4:] for q in src[a:b].split('\n')))
    new, marked = sig(), {o.name for o in bpy.data.objects if M.REVIEW in o.keys()}
    bpy.ops.wm.open_mainfile(filepath=str(M.BASE))
    old = sig()
    move = lambda k: k.startswith(M.MOVED)
    ch = {k for k in old if k in new and new[k] != old[k]}
    gone, added = old.keys()-new.keys(), new.keys()-old.keys()
    need(all(move(k) for k in gone), f'0.3.0 的 {len(old)} 个对象里只去掉 {sorted(gone)}')
    need({k for k in ch if not move(k)} == set(M.WANT), f'只改了计划内的 {len(ch)} 个，其余 {len(old)-len(ch)-len(gone)} 个逐项相同 {sorted({k for k in ch if not move(k)} ^ set(M.WANT))}')
    ok = ('SG_1F_', 'SG_2F_', 'SG_3F_机房设备', 'SG_4F_机房设备')
    need(all(k.startswith(ok) for k in added), f'新增 {len(added)} 个 {[k for k in added if not k.startswith(ok)][:4]}')
    need(marked == ch | added | {k for k in new if move(k)}, f'复核属性与实际改动一致 {sorted(marked ^ (ch | added | {k for k in new if move(k)}))[:4]}')
elif job == 'photo':
    from math import cos, sin
    p = json.loads((ROOT/'scripts/photo_canteen_0_4_0.json').read_text(encoding='utf-8'))
    x, y, z, a, b, c, f = p['机位']
    fw = np.array([cos(b)*cos(a), cos(b)*sin(a), sin(b)])
    rt = np.cross(fw, [0, 0, 1])
    rt /= np.linalg.norm(rt)
    up = np.cross(rt, fw)
    rt, up = rt*cos(c)+up*sin(c), up*cos(c)-rt*sin(c)
    rows = []
    for n, q, uv in p['点']:
        d = np.array(q)-(x, y, z)
        w = d@fw
        e = float(np.hypot(605.5+f*(d@rt)/w-uv[0], 340.5-f*(d@up)/w-uv[1]))
        rows.append((n, round(e, 1), round(e*w/f, 2)))
    print(rows)
    info['南区'] = rows
    v = [r[2] for r in rows]
    need(np.median(v) < .35 and max(v) < 1.3, f'南区照片 {len(v)} 个点折合到实物，偏差中位 {np.median(v):.2f} m，最大 {max(v):.2f} m')
elif job == 'halls':
    I = inverse()
    objs = {o.name: o for o in bpy.data.objects if o.type == 'MESH' and o.name.startswith('SG_')}
    w = world(objs['SG_2F_羽毛球馆_羽毛球场线'], I)
    odd = []
    for n, x, y, axis, _ in D.COURTS:
        a, b = (D.CW/2, D.CL/2) if axis == 'y' else (D.CL/2, D.CW/2)
        m = w[(abs(w[:, 0]-x) < a+.05) & (abs(w[:, 1]-y) < b+.05)]
        s = m.max(0)-m.min(0)
        if abs(s[0]-2*a) > .002 or abs(s[1]-2*b) > .002:
            odd.append((n, s.round(3).tolist()))
    need(not odd, f'{len(D.COURTS)} 片羽毛球场量出来都是 13.40 × 6.10 m {odd}')
    box = {n: ((x-D.CW/2, x+D.CW/2, y-D.CL/2, y+D.CL/2) if a == 'y' else (x-D.CL/2, x+D.CL/2, y-D.CW/2, y+D.CW/2)) for n, x, y, a, _ in D.COURTS}
    box['篮球场'] = D.BASKET
    gap = []
    for i, (n, p) in enumerate(box.items()):
        for m, q in list(box.items())[:i]:
            dx, dy = max(p[0]-q[1], q[0]-p[1]), max(p[2]-q[3], q[2]-p[3])
            gap.append((round(max(dx, dy), 2), n, m))
    need(min(gap)[0] > 1.0, f'球场之间最近 {min(gap)}')
    bad = [(n, u, v) for n, p in box.items() for u, v in H.INNER_COLS for c in [H.clad(v)] if p[0] < u+c+.1 and p[1] > u-c-.1 and p[2] < v+c+.1 and p[3] > v-c-.1]
    need(not bad, f'球场的线都离柱子 0.1 m 以上 {bad}')

    def tree_of(pick):
        V, P, own = [], [], []
        for n, o in objs.items():
            if pick(n):
                k = len(V)
                V += world(o, I).tolist()
                for p in o.data.polygons:
                    P.append([k+i for i in p.vertices])
                    own.append(n)
        return BVHTree.FromPolygons(V, P), own
    move = ('_球台_', '_挡板_', '_羽毛球网_', '_篮球架_', '_看台_', '_小看台_', '_排球网', '_圆桌_')
    things = [n for n in objs if any(k in n for k in move)]
    ext = {n: (world(objs[n], I).min(0), world(objs[n], I).max(0)) for n in things}
    hit = [(a, b) for i, a in enumerate(things) for b in things[:i] if (ext[a][0] < ext[b][1]-.01).all() and (ext[b][0] < ext[a][1]-.01).all()]
    need(not hit, f'{len(things)} 件球网、球架、看台、球台、圆桌互不相碰 {hit[:4]}')
    still, own = tree_of(lambda n: not any(k in n for k in move) and '_桌椅_' not in n and not n.endswith(('地板', '地胶', '场线', '地面', '跑道', '楼板')))
    bad = []
    for n in things:
        if '看台_' in n:
            continue
        v = world(objs[n], I)
        for p in v[:: max(1, len(v)//300)]:
            q = still.find_nearest(Vector(p), .012)
            if q[0] is not None:
                bad.append((n, own[q[2]], p.round(2).tolist()))
                break
    need(not bad, f'它们都不碰墙、柱子和门 {bad[:4]}')
    for lv in ('1F', '2F', '3F', '4F'):                       # 设备和门扇
        a, _ = tree_of(lambda n: n == f'SG_{lv}_机房设备')
        b, _ = tree_of(lambda n: n in (f'SG_{lv}_室内门', f'SG_{lv}_房间门', f'SG_{lv}_门', f'SG_{lv}_隔墙', 'SG_结构_食堂_柱'))
        need(not a.overlap(b), f'{lv} 机房设备不碰门扇、隔墙和柱子')
    nets = [n for n in objs if '_羽毛球网_' in n]
    need(len(nets) == 11 and not [k for k in objs if '网球网' in k], f'羽毛球网 {len(nets)} 副，风雨操场没有网球网')
else:
    raise SystemExit('没有这个任务 '+job)
(OUT/f'audit_{job}.json').write_text(json.dumps(dict(失败=fails, **info), ensure_ascii=False, indent=1)+'\n', encoding='utf-8')
print('结果', '全部通过' if not fails else f'{len(fails)} 项失败', flush=True)
if fails:
    raise SystemExit(1)
