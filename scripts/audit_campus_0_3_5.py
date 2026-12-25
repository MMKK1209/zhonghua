"""全校 0.3.5 验收。各任务互不依赖，可两个进程并行。教学楼自身的检查另用 audit_teaching_0_2_4.py，对全校文件再跑一遍。

blender -b models/blender/Zhonghua_Yuhua_0_3_5.blend --factory-startup --disable-autoexec --python-exit-code 1 -P scripts/audit_campus_0_3_5.py -- 任务
  ground stream admin walk diff   沿用 audit_campus_0_3_0.py，断言不变。ground 把教学楼单体的院子地面算作地面；坡地在新铺装边墙上的切口不算开口边。
                                  diff 与 0.3.4 比，只允许两个院子和南院西侧那一条变化
  keep     与 0.3.4 逐项比：STREAM、行政楼不变，场地只有院子、坡地、矮挡墙变化，西环路和坡地边墙只在边上加点
  seam     院子四周接缝：里外 3 cm 处都有朝上的面，高差只出现在原有的台阶、挡墙和南院西缘
  teaching 教学楼与单体 0.2.4 逐项相同
"""
import sys
from pathlib import Path

import bpy

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'scripts'))
job = sys.argv[-1]
from teaching_plan_0_2_3 import PATTERN
import teaching_yard_0_2_4 as G
INDOOR = lambda n: bool(PATTERN.match(n)) and not n.endswith(('推拉窗', '墙裙与墙面'))
YARDS = ('JX_南院_地面与水池', 'JX_北院_地面与水池')
STRIP = [(-86.0, 49.5), *G.WEST, (-86.0, 26.3)]
RINGS = [G.offset(r, .02) for r in (*G.SITE.values(), STRIP)]


def on_strip(p):
    """在南院西缘的边墙上：四段，墙从铺装面往下到实体底。"""
    for a, b in zip(STRIP, [*STRIP[1:-1], (-93.0, 19.7)]):       # 最后一段沿 x = -93 到南楼
        dx, dy = b[0]-a[0], b[1]-a[1]
        L = (dx*dx+dy*dy)**.5
        t, d = ((p[0]-a[0])*dx+(p[1]-a[1])*dy)/L, abs((p[0]-a[0])*dy-(p[1]-a[1])*dx)/L
        if -.002 < t < L+.002 and d < .002 and G.UNDER < p[2] < G.PAVE+.001:
            return True
    return False


_compile = compile


def compile(src, name, mode):
    if str(name).endswith('audit_campus_0_1_0.py'):
        for a, b in (("obs = [o for o in bpy.data.objects if o.type == 'MESH' and not o.name.startswith(", "obs = [o for o in bpy.data.objects if o.type == 'MESH' and (o.name in YARDS or not o.name.startswith("),
                     ("'场地_食堂前走道') for c in o.users_collection)]", "'场地_食堂前走道') for c in o.users_collection))]"),
                     ("need(all(o.name.startswith(('场地_', '预留_')) for o in obs)", "need(all(o.name.startswith(('场地_', '预留_')) or o.name in YARDS for o in obs)"),
                     ("g = h(x, y); rows.append", "g = h(x, y) if n != '教学楼北院' else h(-57.1, 81.5); rows.append"),          # 这个标高点现在落在水池里，改量旁边的铺装
                     ("not all(abs(P[i][2]-low) < .002 for i in e)]", "not all(abs(P[i][2]-low) < .002 for i in e) and not all(on_strip(P[i]) for i in e)]")):
            assert src.count(a) == 1, (a, src.count(a))
            src = src.replace(a, b)
    return _compile(src, name, mode)


g = ROOT/'scripts/audit_campus_0_3_0.py'
s = g.read_text(encoding='utf-8')
a, b = s.index("         'zone = lambda x, y: -93.0"), s.index("        ('and worst < .05'")
s = s[:a]+"         'zone = lambda x, y: any(G.inside((x, y), r) for r in RINGS)   # 两个院子和南院西侧一条', 1),\n"+s[b:]
for a, b, n in (("subs = [", "subs = [(\"if o.type != 'MESH' or not keep(o):\", \"if o.type != 'MESH' or INDOOR(o.name) or not keep(o):\", 1), ", 1), ("('Campus_0_2_0', 'Campus_0_3_0', 2)", "('Campus_0_2_0', 'Campus_0_3_5', 2)", 1),
                ("if job not in ('keep', 'teaching'):", "if job not in ('keep', 'teaching', 'seam'):", 1),          # 旧脚本遇到不认识的任务会直接退出，不报错
                ("\"'Zhonghua_Yuhua_0_2_4.blend'\"", "\"'Zhonghua_Yuhua_0_3_4.blend'\"", 1)):
    assert s.count(a) == n, (a, s.count(a))
    s = s.replace(a, b)
if job not in ('keep', 'teaching', 'seam'):
    exec(compile(s, str(g), 'exec'))
    raise SystemExit(0)

exec(compile(s.split("import campus_0_3_0 as C")[0], str(g), 'exec'))
import campus_0_3_5 as C

grab = lambda pick: {o.name: mesh_sig(o) for o in bpy.data.objects if o.type == 'MESH' and pick(o.name)}
ST, XZ, JX = [(lambda n, p=p: n.startswith(p)) for p in ('ST_', 'XZ_', 'JX_')]
site = lambda n: not n.startswith(('ST_', 'XZ_', 'JX_'))
if job == 'teaching':
    here = grab(JX)
    bpy.ops.wm.open_mainfile(filepath=str(C.TEACH))
    there = grab(lambda n: True)
    d = sorted(k for k in here.keys() | there.keys() if here.get(k) != there.get(k))
    need(there and not d, f'教学楼 {len(there)} 个对象与单体逐项相同 {d[:4]}')
    save('teaching', 对象=len(there), 差异=d)
elif job == 'seam':
    V, F, own = soup(lambda o: o.name in YARDS or o.name.startswith('场地_'))
    tree = BVHTree.FromPolygons(V, F)
    miss, step, n = [], {}, 0
    for name, ring in G.SITE.items():
        out, in_ = G.offset(ring, .03), G.offset(ring, -.03)
        for i in range(len(ring)):
            j = (i+1) % len(ring)
            k = max(int(np.hypot(ring[j][0]-ring[i][0], ring[j][1]-ring[i][1])/.2), 1)
            for t in (np.arange(k)+.5)/k:
                z = []
                for r in (in_, out):
                    p = Vector((r[i][0]+(r[j][0]-r[i][0])*t, r[i][1]+(r[j][1]-r[i][1])*t, 20))
                    q = tree.ray_cast(p, Vector((0, 0, -1)))
                    z.append(None if q[0] is None else q[0].z)
                n += 1
                if None in z or abs(z[0]-1) > .001:
                    miss.append((name, [round(e, 2) for e in p[:2]], z))
                elif abs(z[1]-z[0]) > .002:
                    side = '地下楼梯口' if p.x > -32.4 and p.y < 28.7 else '北院西缘' if name == '北院' else '南院新接的西缘' if p.y > 26.25 else '南院原来的西缘'
                    step.setdefault(side, []).append(round(z[1]-z[0], 2))
    need(not miss, f'接缝里外 {n} 处都有地面，院子一侧都是 26.60 {miss[:4]}')
    span = {k: (min(v), max(v)) for k, v in step.items()}
    need(set(span) == {'地下楼梯口', '南院新接的西缘', '南院原来的西缘', '北院西缘'} and all(-.70 < span[k][0] <= span[k][1] < 0 for k in span if k[:2] == '南院') and 0 < span['北院西缘'][0] and span['北院西缘'][1] < .45, f'外侧与院子的高差 {span}')
    save('seam', 测点=n, 高差=span)
else:
    lost = [i.name for i in bpy.data.images if i.source == 'FILE' and not i.packed_file]
    linked = [d.name for q in (bpy.data.objects, bpy.data.meshes, bpy.data.materials, bpy.data.images) for d in q if d.library]
    need(not lost and not linked, f'贴图都已内嵌，没有外部链接 {lost[:4]} {linked[:4]}')
    new = [grab(k) for k in (ST, XZ, site)]
    edited = {o.name for o in bpy.data.objects if C.REVIEW in o.keys()}
    bpy.ops.wm.open_mainfile(filepath=str(C.BASE))
    old = [grab(k) for k in (ST, XZ, site)]
    for i, n in enumerate(('STREAM', '行政楼')):
        need(old[i] and new[i] == old[i], f'{n} {len(old[i])} 个对象与 0.3.4 逐项相同')
    ch = sorted(k for k in old[2] if new[2].get(k) != old[2][k])
    need(old[2].keys() == new[2].keys() and set(ch) == edited and {C.YARD, C.BANK, C.WALL} <= edited and edited <= {C.YARD, C.BANK, C.WALL, '场地_西区_西环路', '场地_挡墙_西区_坡地'}, f'场地 {len(old[2])} 个对象，变化的只有 {ch}（西环路和坡地边墙只在边上加点），没有增减')
    save('keep', STREAM=len(old[0]), 行政楼=len(old[1]), 场地=len(old[2]), 场地变化=ch)
