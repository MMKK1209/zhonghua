"""教学楼单体 0.2.1：从 0.2.0 增量，给高三(4)班样板间的后墙加墙报板块。

blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P scripts/teaching_0_2_1.py [-- 输出.blend]

用户 2026-12-25 同意的计划：墙报板、三个圆牌、白色五角星、红色弧线、圆牌之间的红色斜线，板面都留白不做内容；后墙两只小音箱上移，大圆牌上方加摄像头。
依据是学校官方号“家长开放日”帖（2024-04）里两间教室的后墙 jx06、jx29。位置由 jx06 反算：三个圆牌量得的宽和高相差不到 5%，斜线互相平行，间距均匀。
坐标：h 是楼的局部 y（站在教室里看后墙，向右为正），z 从楼面算，d 是离墙完成面的距离。
"""
import json
from math import cos, hypot, pi, radians, sin
from pathlib import Path
import sys

import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
import teaching_0_2_0 as W
from stream_v6_9_2 import Build
from teaching_0_1_0 import JX

N, B, R, Z0, PRE = W.N, W.B, W.R, W.Z0, W.PRE
ROOT = Path(__file__).resolve().parents[1]
BASE, OUT = W.OUT, ROOT/'models/blender/Teaching_0_2_1.blend'
PREV = ROOT/'previews/Teaching_0_2_1'
VERSION, REVIEW = '0.2.1', '教学楼 0.2.1 复核'
TAG = '教学楼 '+VERSION
N.REVIEW, W.REVIEW, B.TAG, W.TAG = REVIEW, REVIEW, TAG, TAG

# ---------------------------------------------------------------- 尺寸
BOARD = dict(h0=10.80, h1=14.80, z0=1.33, z1=2.55, r=.09, frame=.050)
DISCS = {'大': (16.080, 1.940, .625, .055), '中': (15.155, 1.675, .335, .035), '小': (15.260, 2.265, .245, .030)}      # h、z、半径、红边宽
GOLD_W = .013
STARS = [(9.98, 2.25, .27, 12), (10.40, 2.50, .17, -14), (14.93, 2.40, .115, 10)]                                    # h、z、半径、转角
ARC = dict(h=10.30, z=1.775, r=.30, a=52, w=.036)                                                                    # 圆心、半径、半张角、宽
SLASH = dict(angle=-50., first=12.782, step=.0417, n=10, w=.010, low=1.38)                                           # 法向偏移、间距、根数、下端
SPEAKERS = {'小音箱_3': (13.06, 2.84), '小音箱_4': (15.85, 2.84)}
CCTV = 16.47, 2.70

WOOD, CLOTH, GOLD, FACE, BRIGHT, SALMON = 'JX_木饰面_墙报边框浅橙', 'JX_织物_墙报板米灰', 'JX_涂料_圆牌金边', 'JX_涂料_圆牌白面', 'JX_涂料_墙饰亮红', 'JX_涂料_圆牌斜线浅红'
RED = W.Z.REDS
MATS = {WOOD: ((.66, .335, .165), .5), CLOTH: ((.60, .575, .50), .95), GOLD: ((.72, .46, .25), .4), FACE: ((.80, .80, .79), .45), BRIGHT: ((.52, .018, .030), .5), SALMON: ((.72, .27, .19), .5)}
WHY = '后墙墙报，用户 2026-12-25 要求添加，只做板块不做内容'
SRC = JX(6, 29)
AT = (R.XR, 13.4)
SPAN = {}                                                     # 面板对象 → 贴图范围，检查脚本也用


def materials():
    for name, (colour, rough) in MATS.items():
        m = bpy.data.materials.new(name)
        assert m.name == name
        m.use_nodes = True
        p = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
        p.inputs['Base Color'].default_value, p.inputs['Roughness'].default_value = (*colour, 1), rough
        m.diffuse_color, m.roughness = (*colour, 1), rough
        m['依据'], m['未核实'] = SRC, '颜色由照片目测，没有引擎贴图'


# ---------------------------------------------------------------- 画法：墙面上的轮廓 (h, z)，厚度 d0 到 d1
P3 = lambda ring, d: [(R.XR+d, h, Z0+z) for h, z in ring]
circle = lambda h, z, r, n=72: [(h+r*cos(2*pi*i/n), z+r*sin(2*pi*i/n)) for i in range(n)]


def rounded(h0, h1, z0, z1, r, n=8):
    out = []
    for ch, cz, a in ((h1-r, z1-r, 0), (h0+r, z1-r, pi/2), (h0+r, z0+r, pi), (h1-r, z0+r, 3*pi/2)):
        out += [(ch+r*cos(a+pi/2*i/n), cz+r*sin(a+pi/2*i/n)) for i in range(n+1)]
    return out


def plate(P, mat, ring, d0, d1):
    P.solid(mat, P3(ring, d0), P3(ring, d1))


def band(P, mat, outer, inner, d0, d1):
    """两圈轮廓之间的一圈，点数相同。"""
    if mat not in P.names:
        P.names.append(mat)
    k = P.names.index(mat)
    v = [[P.bm.verts.new(q) for q in P3(ring, d)] for ring, d in ((outer, d0), (outer, d1), (inner, d1), (inner, d0))]
    n = len(outer)
    for a, b in zip(v, v[1:]+v[:1]):
        for i in range(n):
            P.bm.faces.new((a[i], a[(i+1) % n], b[(i+1) % n], b[i])).material_index = k


def picture(o, h0, h1, z0, z1):
    """正面铺满 0 到 1 的贴图坐标，以后换材质就能贴内容。"""
    me = o.data
    uv = me.uv_layers.new(name='UVMap')
    I = W.WORLD.inverted()@o.matrix_world
    for l in me.loops:
        q = I@me.vertices[l.vertex_index].co
        uv.data[l.index].uv = (q.y-h0)/(h1-h0), (q.z-Z0-z0)/(z1-z0)
    o['贴图'] = 'UVMap 层的正面是 0 到 1，左下角为原点，可直接换图'
    SPAN[o.name] = (h0, h1, z0, z1)


def board():
    b = BOARD
    q = lambda e: rounded(b['h0']+e, b['h1']-e, b['z0']+e, b['z1']-e, b['r']-e*.8)
    P = Build()
    band(P, WOOD, q(0), q(b['frame']), 0, .032)
    W.solid(P, '墙报板_边框', '高 1.22 m 和右端位置由照片量得，浅木色圆角边框按照片', '宽 4.0 m 由另一间教室的透视推算，可能差几十厘米；边框截面目测', SRC, AT)
    P = Build()
    e = b['frame']+.0005
    plate(P, CLOTH, q(e), 0, .016)
    o = W.solid(P, '墙报板_板面', '米灰色板面按照片', '按用户要求留白；厚度目测', SRC, AT)
    picture(o, b['h0']+e, b['h1']-e, b['z0']+e, b['z1']-e)


def discs():
    for name, (h, z, r, w) in DISCS.items():
        P = Build()
        band(P, RED, circle(h, z, r), circle(h, z, r-w), 0, .030)
        band(P, GOLD, circle(h, z, r-w-.0002), circle(h, z, r-w-GOLD_W), 0, .022)
        W.solid(P, f'圆牌{name}_边框', '位置和直径由照片量得，误差约 0.03 m；深红边、内圈细金边按照片', '厚度目测', SRC, AT)
        P = Build()
        k = r-w-GOLD_W-.0005
        plate(P, FACE, circle(h, z, k), 0, .014)
        o = W.solid(P, f'圆牌{name}_牌面', '白色牌面按照片', '按用户要求留白；照片里依次是'+{'大': '“中小学生守则”', '中': '“社会主义核心价值观”', '小': '“中国梦”'}[name], SRC, AT)
        picture(o, h-k, h+k, z-k, z+k)


def slashes():
    """一组平行斜线，被圆牌遮住的部分断开。"""
    s = SLASH
    a = radians(s['angle'])
    u, n = (cos(a), sin(a)), (-sin(a), cos(a))
    P, count = Build(), 0
    for i in range(s['n']):
        c = s['first']+s['step']*i
        at = lambda t: (n[0]*c+u[0]*t, n[1]*c+u[1]*t)
        # 线宽两侧都要在圆外，留 3 mm
        free = lambda t: all(hypot(h+n[0]*e-ch, z+n[1]*e-cz) > r+.003 for h, z in [at(t)] for e in (-s['w']/2, s['w']/2) for ch, cz, r, _ in DISCS.values())
        ok = lambda t: free(t) and at(t)[1] > s['low']+(.04 if i == 0 else 0) and 15.28 < at(t)[0] < 15.80 and at(t)[1] < 2.12
        T = [t/1000 for t in range(-20000, 20000) if ok(t/1000)]
        run = []
        for t in T:
            if run and t-run[-1][1] < .0015:
                run[-1][1] = t
            else:
                run.append([t, t])
        for t0, t1 in run:
            if t1-t0 < .02 or 1.60 < at((t0+t1)/2)[1] < 1.90:  # 两个大圆牌相切处的碎头，照片里没有
                continue
            e = s['w']/2
            ring = [(at(t)[0]+n[0]*k, at(t)[1]+n[1]*k) for t, k in ((t0, -e), (t1, -e), (t1, e), (t0, e))]
            plate(P, SALMON, ring, 0, .006)
            count += 1
    W.solid(P, '圆牌之间的斜线', f'{count} 段，走向和间距由照片量得，互相平行', '厚度目测', SRC, AT)
    return count


def ornaments():
    P = Build()
    for h, z, r, turn in STARS:                               # 空心五角星
        star = lambda k: [(h+q*k*sin(radians(turn)+pi*i/5), z+q*k*cos(radians(turn)+pi*i/5)) for i in range(10) for q in [r if i % 2 == 0 else r*.42]]
        band(P, W.SHELL, star(1.), star(.74), 0, .028)
    W.solid(P, '白色五角星', '左侧两颗、小圆牌旁一颗，照片可见', '左侧两颗的位置和大小由 jx29 目测；照片里小圆牌上方还有一颗只露出一角，没有做', SRC, AT)
    a = ARC
    P = Build()
    n = 20
    t = [radians(-90-a['a']+2*a['a']*i/n) for i in range(n+1)]
    q = lambda r: [(a['h']+r*cos(x), a['z']+r*sin(x)) for x in t]
    out, inn = q(a['r']+a['w']/2), q(a['r']-a['w']/2)
    P.names.append(BRIGHT)
    v = [[P.bm.verts.new(p) for p in P3(ring, d)] for ring, d in ((out, 0), (out, .012), (inn, .012), (inn, 0))]
    for x, y in zip(v, v[1:]+v[:1]):
        for i in range(n):
            P.bm.faces.new((x[i], x[i+1], y[i+1], y[i]))
    for i in (0, n):
        P.bm.faces.new([x[i] for x in v])
    W.solid(P, '红色弧线', '照片可见，在左侧五角星下面', '位置和大小由 jx29 目测', SRC, AT)


def main():
    args = sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
    out = Path(args[0]).resolve() if args else OUT
    bpy.ops.wm.open_mainfile(filepath=str(BASE))
    for c in bpy.data.collections['教学楼'].children:
        B.COLL[c.name[3:]] = c
    before = {o.name for o in bpy.data.objects if o.type == 'MESH'}
    materials()
    board()
    discs()
    n = slashes()
    ornaments()
    for name, (h, z) in SPEAKERS.items():
        o = bpy.data.objects[PRE+name]
        o.matrix_world = W.WORLD@Matrix.Translation(Vector((R.XR, h, Z0+z)))@Matrix.Rotation(pi/2, 4, 'Z')
        o['未核实'] = '为让开墙报，由离地约 2.4 m 移到 2.84 m'+('，并南移 0.48 m 给摄像头让位' if name[-1] == '4' else '')+'；2024 年两间教室的照片里没有拍到后墙音箱'
        o['版本'], o[REVIEW] = TAG, '让开墙报'
    W.put('后墙摄像头', bpy.data.objects[PRE+'摄像头'].data, (R.XR, *CCTV), pi/2, sure='jx06 大圆牌上方可见，位置由照片量得', unknown='外形简化，与前墙的同款', source=SRC)
    bpy.data.objects[PRE+'后墙摄像头'][REVIEW] = WHY
    bpy.context.view_layer.update()
    now = {o.name for o in bpy.data.objects if o.type == 'MESH'}
    new = sorted(now-before)
    assert before <= now and all(x.startswith(PRE) for x in new) and not N.CHANGED and not N.REMOVED
    for x in new:
        bpy.data.objects[x][REVIEW] = WHY
    log = dict(移动=[PRE+k for k in SPEAKERS], 新增=new, 斜线段数=n)
    s = bpy.context.scene
    s.name = f'教学楼 {VERSION}'
    s['版本'] = s['版本'].replace('0.2.0 |', VERSION+' |')+'，后墙墙报板块'
    print('LOG', json.dumps(log, ensure_ascii=False), flush=True)
    if out == OUT:
        PREV.mkdir(parents=True, exist_ok=True)
        (PREV/'changes.json').write_text(json.dumps(log, ensure_ascii=False, indent=1)+'\n', encoding='utf-8')
    bpy.data.orphans_purge(do_recursive=True)
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(out), compress=True)
    print('SAVED', out, flush=True)


if __name__ == '__main__':
    main()
