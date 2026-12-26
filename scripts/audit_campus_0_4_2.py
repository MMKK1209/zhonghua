"""全校 0.4.2 验收。各任务互不依赖，可两个进程并行。教学楼自身的检查另用 audit_teaching_0_2_4.py，对全校文件再跑一遍。

blender -b models/blender/Zhonghua_Yuhua_0_4_2.blend --factory-startup --disable-autoexec --python-exit-code 1 -P scripts/audit_campus_0_4_2.py -- 任务
  ground stream admin walk diff seam teaching   沿用 audit_campus_0_4_0.py，断言不变。diff 与 0.4.1 比，只允许操场范围内变化
  keep     与 0.4.1 逐项比：STREAM、行政楼、教学楼不变，场地和操场只有计划内的对象变化
  mesh     沿用 0.4.1，另查东侧篮球架离食堂预留的距离
  field    沿用 0.4.1，另查红边和路缘整圈、球场尺寸
"""
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
job = sys.argv[-1]
f41 = ROOT/'scripts/audit_campus_0_4_1.py'
t = f41.read_text(encoding='utf-8')


def swap(t, pairs):
    for a, b, n in pairs:
        assert t.count(a) == n, (a, t.count(a))
        t = t.replace(a, b)
    return t


KEEP = """KEEP = '''
lost = [i.name for i in bpy.data.images if i.source == 'FILE' and not i.packed_file]
linked = [d.name for q in (bpy.data.objects, bpy.data.meshes, bpy.data.materials, bpy.data.images) for d in q if d.library]
need(not lost and not linked, f'贴图都已内嵌，没有外部链接 {lost[:4]} {linked[:4]}')
pick = [(lambda n, p=p: n.startswith(p)) for p in ('ST_', 'XZ_', 'JX_', 'CC_')]+[lambda n: not n.startswith(('ST_', 'XZ_', 'JX_', 'CC_'))]
grab = lambda: [{o.name: mesh_sig(o) for o in bpy.data.objects if o.type == 'MESH' and k(o.name)} for k in pick]
other = lambda: {o.name: (o.type, [round(c, 4) for r in o.matrix_world for c in r]) for o in bpy.data.objects if o.type != 'MESH'}
place = lambda: {o.name: [round(c, 4) for r in I@o.matrix_world for c in r] for o in bpy.data.objects if o.name.startswith('CC_')}
def shape(names):
    out = {}
    for n in names:
        o = bpy.data.objects[n]
        P = [I@o.matrix_world@v.co for v in o.data.vertices]
        out[n] = (sum(q.area for q in o.data.polygons), *[f(p[i] for p in P) for i in range(3) for f in (min, max)])
    return out
DOTS = {'场地_校外_西区红线外人行道边', '预留_食堂体育馆'}
CUT = {'场地_西区_坡地': 76.3, '场地_西区_25_60地面': 173.7, '场地_西区_南环路': 2.1}
new, rest, here, cut1, at1 = grab(), other(), shape(DOTS), shape(CUT), place()
edited = {o.name for o in bpy.data.objects if C.REVIEW in o.keys()}
bpy.ops.wm.open_mainfile(filepath=str(C.BASE))
old, rest0, there, cut0, at0 = grab(), other(), shape(DOTS), shape(CUT), place()
for i, n in enumerate(('STREAM', '行政楼', '教学楼')):
    need(old[i] and new[i] == old[i], f'{n} {len(old[i])} 个网格与 0.4.1 逐项相同')
need(rest == rest0, f'{len(rest0)} 个非网格对象不变')
ch = sorted(k for k in old[4] if k in new[4] and new[4][k] != old[4][k])
plan = {'场地_操场_'+k for k in ('小花园', '器械区', '西侧步道', '跑道与红色塑胶', '坡地', '挡墙', '篮球场', '足球场', '铺装')}
need(set(ch) == plan | set(CUT) | DOTS, f'场地 {len(old[4])} 个对象里重做 {len(plan)} 个操场地面，{len(CUT)} 个让出边角，{len(DOTS)} 个只在边上加点 {sorted(set(ch) ^ (plan | set(CUT) | DOTS))}')
need(new[4].keys() == old[4].keys(), '场地没有增减对象')
got = {n: round(cut0[n][0]-cut1[n][0], 1) for n in CUT}
need(all(abs(got[n]-CUT[n]) < .15 for n in CUT), f'让出的面积 {got}')
worst = max(abs(a-b) for n in DOTS for a, b in zip(here[n], there[n]))
need(worst < .003, f'只加点的对象面积和外形不变，最大差 {worst:.5f}')
cc = sorted(k for k in old[3] if new[3].get(k) != old[3][k] or at1.get(k) != at0[k])
want = {f'CC_篮球架_{n}_东' for n in C.F.HOOPS_Y} | {f'CC_篮球架_{n}_西' for n in C.F.HOOPS_Y if n[0] == '南'} | {'CC_排球网_东', 'CC_排球网_西', 'CC_羽毛球网_南', 'CC_羽毛球网_北', 'CC_高杆灯_西', 'CC_花园_台阶边石_北', 'CC_花园_台阶边石_南'} | LAMPS
need(set(cc) == want, f'操场原有 {len(old[3])} 个构件里改 {len(cc)} 个 {sorted(set(cc) ^ want)}')
added = sorted(new[3].keys()-old[3].keys())
need(not old[3].keys()-new[3].keys() and added == ['CC_高杆灯_西北'], f'新增构件 {added}，没有删除')
need(edited == set(ch) | set(cc) | set(added), f'改动和新增的 {len(edited)} 个对象都有复核属性 {sorted(edited ^ (set(ch) | set(cc) | set(added)))[:5]}')
save('keep', 场地变化=ch, 构件变化=cc, 构件新增=added, 让出面积=got)
'''
"""
a, b = t.index("KEEP = '''"), t.index("\nif job == 'mesh':\n")+1
t = t[:a]+KEEP.replace('| LAMPS', '| set(C.MOVED_LAMPS)')+'\n'+t[b:]
t = swap(t, (("'Campus_0_4_1', 2)\"", "'Campus_0_4_2', 2)\"", 1), ("'Zhonghua_Yuhua_0_4_0.blend'", "'Zhonghua_Yuhua_0_4_1.blend'", 1), ('import field_plan_0_4_1 as F', 'import field_plan_0_4_2 as F', 1),
             ("'Campus_0_2_0', 'Campus_0_4_1')\"", "'Campus_0_2_0', 'Campus_0_4_2')\"", 1), ('import campus_0_4_1 as C', 'import campus_0_4_2 as C', 1),
             ('if x > 12.95:', 'if x > F.WALL_X+.15:', 1), ('东侧六副篮球架离食堂一侧的边界都有余量', '东侧六副篮球架尾部都在矮墙线 x = 14.9 附近，离食堂预留 2.1 m 以上', 1),
             ("'-22.5 < s[0] < 13.1 and s[1] < -190'", "'-22.5 < s[0] < 15.0 and s[1] < -190'", 1),
             ("code = head+'if True:\\n'+field", "code = head+'if True:\\n'+more(field)", 1)))


def more(field):
    """0.4.1 的 field 检查里，场地宽 7.0 和高差上限跟着改，再加红边、路缘和球场尺寸。"""
    field = swap(field, (('(xm+3, y+s*7)', '(xm+3, y+s*F.COURT[2])', 1), ('0 < s[2] < .8', '0 < s[2] < 1.15', 1)))
    k = "    wrong = [(a, p, at(*p)[1]) for a, p, m in wants"
    assert field.count(k) == 1
    return field.replace(k, '''    from math import cos as _c, sin as _s, radians as _r
    ring = lambda r, d: (F.CX+r*_c(_r(d)), F.CY+(F.HALF if _s(_r(d)) > 0 else -F.HALF)+r*_s(_r(d)))
    wants += [(f'红边 {d}°', ring(F.R_RED-.3, d), 'CC_塑胶_红') for d in range(5, 360, 10)]
    wants += [(f'路缘 {d}°', ring(F.R_RED+.07, d), 'CC_路缘_浅灰') for d in (*range(112, 151, 6), *range(172, 210, 6), 236, 242, 248, 254, 270, 280, 290, 300, 308)]
    for k_, y in F.HOOPS_Y.items():
        wants += [(f'篮球场{k_} 外 {i}', p, 'CC_塑胶_红') for i, p in enumerate(((F.COURT[0]-.3, y+4), (F.COURT[1]+1.2, y+4), (2, y+F.COURT[2]+.3), (2, y-F.COURT[2]-.3))) if k_ != '南1' or i != 2]          # 南1 北边就是主席台
    need(abs(F.COURT[1]-F.COURT[0]-27.4) < .01 and abs(2*F.COURT[2]-15.1) < .01, f'球场 {F.COURT[1]-F.COURT[0]:.1f} x {2*F.COURT[2]:.1f} m')
'''+k)


exec(compile(t, 'audit_campus_0_4_2:'+job, 'exec'), {**globals(), '__file__': str(f41)})
