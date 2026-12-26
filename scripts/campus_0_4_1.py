"""全校 0.4.1：从 0.4.0 增量改操场。STREAM V6.9.4、行政楼 0.2.1、教学楼 0.2.4 不变。

blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P scripts/campus_0_4_1.py [-- 输出.blend]

改动：东侧六副篮球架换成鹅颈式，西侧六副改细部；球场灯加软垫；小花园重描，坡道换成台阶；器械区、西侧步道、东南角起跑区按航拍重做。
做法：地面沿用 campus_0_4_0.ground，范围内整张重新分区；算出来与旧网格相同的对象换回旧的，所以只有计划内的对象变。
"""
import csv
import json
from math import atan2, cos, hypot, pi, sin
from pathlib import Path
import sys

import bmesh
import bpy
from mathutils import Matrix, Vector
from mathutils.kdtree import KDTree

sys.path.insert(0, str(Path(__file__).resolve().parent))
import campus_0_4_0 as P
import field_plan_0_4_1 as F
from campus_0_3_0 import I, M, MODEL, ROOT
from campus_0_3_5 import cut

BASE, OUT = MODEL/'Zhonghua_Yuhua_0_4_0.blend', MODEL/'Zhonghua_Yuhua_0_4_1.blend'
PREV = ROOT/'previews/Campus_0_4_1'
VERSION, REVIEW = '0.4.1', '全校 0.4.1 复核'
VIDEO = '抖音“跑操比赛进行中”（华雨视界，2024-12-18）截图 dy01–dy10，见 references/操场/来源索引.md'
SHOT = 'A56A320A….png 与 13E0DF68….png（均 2024-12-15）'
SAT = 'Esri 历史卫星影像 2024-01-01'
P.F, P.VERSION, P.REVIEW = F, VERSION, REVIEW
RIM = ('场地_西区_坡地', '场地_西区_25_60地面', '场地_西区_行政楼南场地', '场地_挡墙_西区_坡地')     # 0.4.0 挖开过的四个，范围边的标高由它们定

P.COLORS.update({'器械区_浅蓝': ('84C4DE', .9, .05), '器械区_中蓝': ('5C9CCB', .9, .05), '器械区_深蓝': ('3F78A8', .9, .05), '器械区_黄': ('D9C480', .9, .05), '步道_淡紫': ('A29CCB', .95, .08),
                 '花园_淡紫': ('AFB0DA', .9, .05), '花园_蓝': ('5E84CE', .9, .05), '花园_白': ('DADFE8', .9, .04), '石材_浅灰': ('B9BAB6', .8, 0), '石材_踢面': ('8B8C88', .85, 0), '路缘_浅灰': ('CFCFCA', .85, 0), '路缘_白': ('E3E3DF', .8, 0),
                 '墙_白': ('E2E9EB', .7, 0), '坐面_褐': ('6E615C', .7, 0), '钢_浅绿': ('3FA07A', .45, 0), '软垫_深绿': ('17604A', .75, 0), '钢_细灰': ('8E979C', .4, 0)})


def materials():
    """两种要特别处理的材质：带缝的石材、透明篮板。"""
    m = P.material('CC_石材_浅灰')
    N, L = m.node_tree.nodes, m.node_tree.links
    b = next(n for n in N if n.type == 'BSDF_PRINCIPLED')
    uv, br = N.new('ShaderNodeUVMap'), N.new('ShaderNodeTexBrick')
    uv.uv_map = 'UVMap'
    rgb = P.tone('B9BAB6')
    br.inputs['Color1'].default_value = (*rgb, 1)
    br.inputs['Color2'].default_value = (*[c*.9 for c in rgb], 1)
    br.inputs['Mortar'].default_value = (*P.tone('83847F'), 1)
    br.inputs['Scale'].default_value = 1
    br.inputs['Mortar Size'].default_value = .004
    br.inputs['Brick Width'].default_value = .60
    br.inputs['Row Height'].default_value = F.GO
    L.new(uv.outputs[0], br.inputs['Vector'])
    L.new(br.outputs['Color'], b.inputs['Base Color'])
    g = bpy.data.materials.new('CC_篮板_玻璃')
    g.use_nodes = True
    g.diffuse_color = (.75, .85, .85, .25)
    b = next(n for n in g.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    b.inputs['Base Color'].default_value = (.72, .84, .84, 1)
    b.inputs['Roughness'].default_value = .08
    b.inputs['Alpha'].default_value = .22


# ---------------------------------------------------------------- 地面
def sig(me):
    return sorted(tuple(round(c, 3) for c in v.co) for v in me.vertices), len(me.polygons), round(sum(p.area for p in me.polygons), 2)


def dig(log):
    """先拿走旧的操场地面，再按新范围切外面的场地。返回值与 campus_0_4_0.dig 相同。"""
    B, X, Y = {}, *zip(*F.RING)
    side = {o.name for g in P.BESIDE for o in bpy.data.collections[g].objects}
    for o in [o for g in P.GROUNDS+P.BESIDE for o in bpy.data.collections[g].objects]:
        if o.type == 'MESH':
            b = bmesh.new()
            b.from_mesh(o.data)
            v = [k.co for k in b.verts]
            if min(k.x for k in v) < max(X)+30 and max(k.x for k in v) > min(X)-30 and min(k.y for k in v) < max(Y)+30 and max(k.y for k in v) > min(Y)-30:
                B[o.name] = b
            else:
                b.free()
    k3 = lambda c: tuple(round(x, 3) for x in c)
    had = {k3(v.co): v.co.copy() for b in B.values() for v in b.verts}
    before = {n: len(b.verts) for n, b in B.items()}
    old = KDTree(len(had))
    for i, c in enumerate(had.values()):
        old.insert(c, i)
    old.balance()
    area = {n: 0 for n in RIM}
    import numpy as np
    e = list(zip(F.RING, F.RING[1:]+F.RING[:1]))
    e = [q for q in e if q[0] not in F.B.RING or q[1] not in F.B.RING or abs(F.B.RING.index(q[0])-F.B.RING.index(q[1])) not in (1, len(F.B.RING)-1)]     # 只切新加的边
    for n, b in B.items():
        if n in side:
            continue
        c = np.array([f.calc_center_median()[:2] for f in b.faces])
        lo, hi = np.array([v.co[:2] for v in b.verts]).min(0), np.array([v.co[:2] for v in b.verts]).max(0)
        if any(min(p[0], q[0]) < hi[0] and max(p[0], q[0]) > lo[0] and min(p[1], q[1]) < hi[1] and max(p[1], q[1]) > lo[1] for p, q in e):
            for p, q in e:
                cut(b, p, q, lambda f: True)
            c = np.array([f.calc_center_median()[:2] for f in b.faces])
        fs = [f for f, k in zip(b.faces, P.inside(c, F.RING)) if k]
        if fs:
            area[n] = round(sum(f.calc_area() for f in fs), 1)
            bmesh.ops.delete(b, geom=fs, context='FACES')
            assert b.faces, n
    fresh = {}
    for v in [v for b in B.values() for v in b.verts if k3(v.co) not in had]:
        c, _, d = old.find(v.co)
        k = c if d < 1e-3 else next((q for q in fresh.values() if (q-v.co).length < 1e-3), None)
        if k is None:
            fresh[k3(v.co)] = v.co.copy()
        else:
            v.co = k
    log['相邻网格补点'] = dots = {}
    for n, b in B.items():
        for q in fresh.values():
            for ed in list(b.edges):
                a, c = ed.verts[0].co, ed.verts[1].co
                if min(a.x, c.x)-.001 < q.x < max(a.x, c.x)+.001 and min(a.y, c.y)-.001 < q.y < max(a.y, c.y)+.001:
                    d = c-a
                    L = d.length
                    t = (q-a).dot(d)/L/L if L > 1e-5 else -1
                    if 1e-3/L < t < 1-1e-3/L and (a+d*t-q).length < 3e-3:
                        bmesh.utils.edge_split(ed, ed.verts[0], t)[1].co = q
                        dots[n] = dots.get(n, 0)+1
    for n, b in B.items():
        if n not in area and len(b.verts) != before[n]:
            dots.setdefault(n, len(b.verts)-before[n])
    log['挖开'] = {k: v for k, v in area.items() if v}
    log['整个移除'] = []
    return B, area, []


INFO = {'小花园': (SAT+'；'+VIDEO+'；用户 2026-12-26 说明：跑道到花园是砖石台阶，两处圆形是树', '轮廓、种植池描自影像，视频俯拍核对过；弧带颜色按视频；低 1.5 m 由视频和影像互相印证', '台阶级数、踏面和石材分缝为推定；弧带边界误差约 0.5 m；树没有建'),
        '器械区': (VIDEO, '地面分色、步道由视频反算，误差约 0.3 m', '铺地材料'),
        '西侧步道': (VIDEO+'；'+SAT, '中段由视频反算，误差约 0.5 m；接花园的一段被树遮住，按影像', '接花园一段的坡度为推定'),
        '跑道与红色塑胶': (P.SITE+'；'+VIDEO, '跑道按总平面；东南角起跑区的边、起跑线和道次数字由视频反算，误差约 0.3 m', '其他起终点和分道标记没有做；整圈外侧约 1.1 m 宽的红边没有做'),
        '坡地': (P.SITE+'；'+SAT, '无标高，按四周地面顺接推定', '绿化坡面的实际起伏；绿化没有建'), '挡墙': (P.SITE+'；'+VIDEO, '高差由两侧地面定；台阶踢面按推定级数', '有没有压顶和护栏')}


def ground(log):
    cols = [bpy.data.collections[g] for g in P.GROUNDS]
    was = {}
    for c in cols:                                          # 旧的操场地面先收起来
        for o in [o for o in c.objects if o.name.startswith('场地_操场_')]:
            was[o.name] = (o, c, o.data.name)
            c.objects.unlink(o)
    for n, (o, _, _) in was.items():
        o.name, o.data.name = '旧_'+n, '旧_ME_'+n
    outer = {o.name: (o, o.data.copy()) for g in P.GROUNDS+P.BESIDE for o in bpy.data.collections[g].objects if o.type == 'MESH'}
    P.dig = dig
    P.ground(log)
    kept, changed = [], []
    for n, (o, c, dn) in was.items():
        new = bpy.data.objects.get(n)
        if new and sig(new.data) == sig(o.data):
            me = new.data
            bpy.data.objects.remove(new)
            bpy.data.meshes.remove(me)
            o.name, o.data.name = n, dn
            c.objects.link(o)
            kept.append(n)
        else:
            me = o.data
            bpy.data.objects.remove(o)
            bpy.data.meshes.remove(me)
            changed.append(n)
            assert new, n
            new.data.name = dn
            new['依据'], new['可信度'], new['未核实'] = INFO[n[6:]]
            new[REVIEW] = '重做'
    edge = []
    for n, (o, me) in outer.items():                        # 外面的场地：没变的换回原网格
        if REVIEW in o.keys():
            if sig(o.data) == sig(me):
                x = o.data
                name = x.name
                o.data = me
                bpy.data.meshes.remove(x)
                me.name = name
                del o[REVIEW]
                continue
            o[REVIEW] = '东南角起跑区往外扩，边上改接「场地_操场_…」'
            edge.append(n)
        bpy.data.meshes.remove(me)
    log['不变的操场地面'], log['重做的操场地面'], log['改边的场地'] = sorted(kept), sorted(changed), sorted(edge)
    stairs()


def stairs():
    """台阶踢面换成石材；踏面和踢面的 UV 顺着台阶。"""
    f0, a, u = Vector((*F.FOOT[0], 0)), Vector((*F.ALONG, 0)), Vector((*F.UP, 0))
    st, front = P.material('CC_石材_浅灰'), P.material('CC_石材_踢面')
    w = bpy.data.objects['场地_操场_挡墙'].data
    w.materials.append(front)                                 # 踢面颜色略深，级数才看得清
    for me in (w, bpy.data.objects['场地_操场_小花园'].data):
        k = me.materials.find((front if me is w else st).name)
        uv = me.uv_layers['UVMap']
        for p in me.polygons:
            c = p.center-f0
            s, t = c.dot(a), c.dot(u)
            up = me is w
            if up and -.05 < s < 8.05 and -.02 < t < F.RUN+.02 and abs(p.normal.dot(u)) > .99:
                p.material_index = k
            if p.material_index == k:
                for li, vi in zip(p.loop_indices, p.vertices):
                    q = me.vertices[vi].co-f0
                    uv.data[li].uv = (q.dot(a), q.z*F.GO/F.RISE) if up else (q.dot(a), q.dot(u))


# ---------------------------------------------------------------- 构件
def tube_h(s, a, b, z, r, mat, n=8):
    s.tube((*a, z), (*b, z), r, mat, n)


def board(s, x):
    """篮板：透明板、白边、白色内框、下沿深绿软垫，橙圈白网。x 是板的正面。"""
    s.box(x-.025, -.86, 2.95, x-.013, .86, 3.90, '篮板_玻璃')
    for y0, y1, z0, z1 in ((-.90, .90, 3.90, 3.95), (-.90, .90, 2.90, 2.95), (-.90, -.86, 2.95, 3.90), (.86, .90, 2.95, 3.90)):
        s.box(x-.035, y0, z0, x, y1, z1, '钢_白')
    for y0, y1, z0, z1 in ((-.93, .93, 2.87, 2.90), (-.93, -.90, 2.90, 3.27), (.90, .93, 2.90, 3.27)):
        s.box(x-.045, y0, z0, x+.012, y1, z1, '软垫_深绿')
    for y0, y1, z0, z1 in ((-.295, .295, 3.05, 3.10), (-.295, .295, 3.45, 3.50), (-.295, -.245, 3.10, 3.45), (.245, .295, 3.10, 3.45)):
        s.box(x-.012, y0, z0, x-.004, y1, z1, '钢_白')
    c = x+.375
    p = [(c+.225*cos(2*pi*i/20), .225*sin(2*pi*i/20), 3.05) for i in range(20)]
    v, f = [], []
    for q in p:                                              # 篮圈做成一整个圆环
        d = Vector((q[0]-c, q[1], 0)).normalized()
        v += [Vector(q)+d*(.010*cos(2*pi*j/6))+Vector((0, 0, .010*sin(2*pi*j/6))) for j in range(6)]
    for i in range(20):
        f += [(i*6+j, i*6+(j+1) % 6, (i+1) % 20*6+(j+1) % 6, (i+1) % 20*6+j) for j in range(6)]
    s.add(v, f, '篮筐_橙')
    s.box(x, -.08, 2.99, x+.13, .08, 3.045, '篮筐_橙')
    for i in range(10):
        a, b = 2*pi*i/10, 2*pi*(i+1)/10
        s.net([(c+.13*cos(a), .13*sin(a), 2.62), (c+.13*cos(b), .13*sin(b), 2.62), (c+.22*cos(b), .22*sin(b), 3.04), (c+.22*cos(a), .22*sin(a), 3.04)], '球门网')


def hoop_west():
    """直立方柱式。原点在柱脚，伸臂朝 +x。"""
    s = P.Solid()
    s.box(-.25, -.25, 0, .25, .25, .03, '钢_浅绿')
    s.box(-.17, -.17, .03, .17, .17, 2.0, '软垫_深绿')
    s.box(-.135, -.135, 2.0, .135, .135, 3.80, '钢_浅绿')
    s.box(-.36, -.17, 3.80, .24, .17, 3.87, '钢_浅绿')
    x = F.POST+1.2
    s.prism([(.135, 2.90), (x-.045, 2.94), (x-.045, 3.04), (.135, 3.08)], 'y', -.07, .07, '钢_浅绿')
    for k in (-1, 1):
        s.path([(.10, k*.12, 3.835), (.36, k*.12, 3.80), (1.38, k*.055, 3.06)], .028, '钢_浅绿')      # 柱顶斜到臂端
        s.path([(x-.03, k*.70, 3.80), (x-.30, k*.62, 3.80), (.55, k*.055, 3.06)], .024, '钢_浅绿')     # 篮板上角斜回臂根
    board(s, x)
    return s


def hoop_east():
    """鹅颈式。原点在斜柱脚中心，伸臂朝 +x；底座尾部在 -x。尺寸由 2024-12-15 的侧面照片量。"""
    s = P.Solid()
    s.prism([(-1.25, .03), (-.10, .03), (-.10, .16), (-.60, .32), (-1.25, .32)], 'y', -.45, .45, '钢_浅绿')
    s.box(-1.38, -.40, 0, -1.25, .40, .20, '底座_黑蓝')
    for x in (-1.10, -.25):
        for y in (-.36, .36):
            s.box(x-.05, y-.04, 0, x+.05, y+.04, .03, '底座_黑蓝')
    s.prism([(-.48, 0), (.48, 0), (.48, .24), (.15, .52), (-.15, .52), (-.48, .24)], 'x', -.10, .22, '软垫_深绿')
    lean = lambda z: -.09*z/2.52                               # 柱子往后微斜
    for z0, z1, w, mat in ((.52, 2.42, .125, '软垫_深绿'), (2.42, 2.60, .10, '钢_浅绿')):
        a, b = lean(z0), lean(z1)
        s.add([(a-w, -w, z0), (a+w, -w, z0), (a+w, w, z0), (a-w, w, z0), (b-w, -w, z1), (b+w, -w, z1), (b+w, w, z1), (b-w, w, z1)],
              [(3, 2, 1, 0), (4, 5, 6, 7), *[(i, (i+1) % 4, (i+1) % 4+4, i+4) for i in range(4)]], mat)
    x = 1.33
    s.prism([(-.46, 2.36), (-.02, 2.60), (.48, 2.89), (x-.045, 2.92), (x-.045, 3.04), (.46, 3.05), (-.14, 2.74), (-.48, 2.48)], 'y', -.075, .075, '钢_浅绿')
    for k in (-1, 1):
        s.path([(-.42, k*.05, 2.44), (-.68, k*.38, .30)], .024, '钢_浅绿')
        s.path([(.56, k*.055, 3.03), (.84, k*.68, 3.78), (x-.03, k*.80, 3.80)], .024, '钢_浅绿')
    board(s, x)
    return s


def offset(p, d):
    """开口折线往左平移 d。"""
    out = []
    for i, q in enumerate(p):
        a, b = p[max(i-1, 0)], p[min(i+1, len(p)-1)]
        n = Vector((-(b[1]-a[1]), b[0]-a[0])).normalized()
        out.append((q[0]+n.x*d, q[1]+n.y*d))
    return out


def strip(s, p, a, b, z0, z1, mat, close=False):
    """沿折线的一条矩形截面体，左右边离折线 a、b（往左为正），底和顶标高 z0、z1。"""
    if close:
        ring = lambda d: F.inset(p, d)
        L, R = ring(b), ring(a)
    else:
        L, R = offset(p, b), offset(p, a)
    n = len(p)
    v = [(*q, z) for q in R for z in (z0, z1)]+[(*q, z) for q in L for z in (z0, z1)]
    f = []
    for i in range(n if close else n-1):
        j = (i+1) % n
        r0, r1, l0, l1 = 2*i, 2*j, 2*n+2*i, 2*n+2*j
        f += [(r0, r1, r1+1, r0+1), (l1, l0, l0+1, l1+1), (r0+1, r1+1, l1+1, l0+1), (l0, l1, r1, r0)]
    if not close:
        e = 2*(n-1)
        f += [(0, 1, 2*n+1, 2*n), (e+1, e, 2*n+e, 2*n+e+1)]
    s.add(v, f, mat)


def seat(p, z=0.0, flip=1, deep=.40):
    """坐凳矮墙：白色墙身，褐色坐面，两端白色端头。p 是靠路一侧的墙脚线，墙身在它的左边（flip = -1 在右边）。背后是坡地，墙脚往下埋 deep。"""
    s = P.Solid()
    w, h = F.WALL_W, F.WALL_H
    p = p if flip > 0 else p[::-1]
    strip(s, p, 0, w, z-deep, z+h-.05, '墙_白')
    L = [hypot(b[0]-a[0], b[1]-a[1]) for a, b in zip(p, p[1:])]
    cap = .35
    a, b = Vector(p[0]), Vector(p[-1])
    p1 = a+(Vector(p[1])-a)*(cap/L[0])
    q1 = b+(Vector(p[-2])-b)*(cap/L[-1])
    strip(s, [tuple(a), tuple(p1)], 0, w, z+h-.05, z+h, '墙_白')
    strip(s, [tuple(q1), tuple(b)], 0, w, z+h-.05, z+h, '墙_白')
    strip(s, [tuple(p1), *p[1:-1], tuple(q1)], .04, w, z+h-.05, z+h, '坐面_褐')
    return s


def gym():
    """器械：位置和高度由视频反算。横梁粗细、肋木档距为推定。"""
    s = P.Solid()
    for n, (q, h) in F.EQUIP.items():
        a, b, c, d = [Vector((*k, 0)) for k in q]
        thin = n.startswith('细')
        r = .024 if thin or n == '双杠_低' else .05
        post = '钢_灰' if thin else '钢_蓝'
        bar = '钢_细灰' if n == '平行高杠' else '钢_黄'
        for k in (a, b, c, d):
            s.tube(k, k+Vector((0, 0, h-.03)), r, post, 10)
        up = Vector((0, 0, h))
        for u, v in ((a, c), (b, d)):
            t = (v-u).normalized()*(.25 if '杠' in n and n != '平行高杠' else .10)
            s.tube(u-t+up, v+t+up, .032 if '天梯' in n else .022, bar, 10)
        if '天梯' in n:
            m = int((c-a).length/.33)
            for i in range(1, m):
                s.tube(a+(c-a)*(i/m)+up, b+(d-b)*(i/m)+up, .016, '钢_黄', 8)
    for a, b in F.STALL.values():                             # 肋木：三根立柱两跨，顶上往前挑
        a, b = Vector((*a, 0)), Vector((*b, 0))
        e = (b-a).normalized()
        f = Vector((e.y, -e.x, 0))                            # 朝场内
        for t in (0, .5, 1):
            c = a+(b-a)*t
            s.path([c, c+Vector((0, 0, F.STALL_H-.12)), c+f*.22+Vector((0, 0, F.STALL_H))], .035, '钢_蓝', 8)
        for i in range(11):
            z = Vector((0, 0, .28+i*.21))
            s.tube(a+z, b+z, .016, '钢_白', 8)
        z = f*.22+Vector((0, 0, F.STALL_H))
        s.tube(a+z, b+z, .025, '钢_蓝', 8)
    return s


def path_lamp():
    """步道灯：细杆，顶上一根横臂三个小灯头，臂朝 +x。"""
    s = P.Solid()
    s.tube((0, 0, 0), (0, 0, .02), .10, '钢_灰', 12)
    s.tube((0, 0, .02), (0, 0, 3.75), .038, '钢_灰', 10)
    s.tube((0, 0, 3.70), (1.25, 0, 3.72), .018, '钢_灰', 8)
    for x in (.62, .92, 1.2):
        s.box(x-.07, -.06, 3.56, x+.07, .06, 3.69, '灯面')
    return s


def court_lamp():
    s = P.court_lamp()
    s.tube((0, 0, .03), (0, 0, 2.25), .105, '软垫_深绿', 12)
    return s


def curbs():
    """小花园的白边：两个种植池一圈，外轮廓一圈（台阶口、两条小路口和南边矮墙处断开）。"""
    s = P.Solid()
    z0, z1 = F.LOW, F.LOW+F.CURB_H
    for p in F.BEDS.values():
        strip(s, p, -F.CURB, 0, z0, z1, '路缘_白', True)
    g = F.inset(F.GARDEN, F.CURB+.02)
    near = lambda q, c, r: hypot(q[0]-c[0], q[1]-c[1]) < r
    f0, f1 = F.FOOT
    A = sum(a[0]*b[1]-b[0]*a[1] for a, b in zip(g, g[1:]+g[:1]))

    def free(q):
        t = ((q[0]-f0[0])*F.ALONG[0]+(q[1]-f0[1])*F.ALONG[1], (q[0]-f0[0])*F.UP[0]+(q[1]-f0[1])*F.UP[1])
        return not (-.4 < t[0] < 8.4 and t[1] > -1.4 or near(q, F.WEST_PATH[-1], 1.3) or near(q, (-101.3, -235.6), 1.5)
                    or q[1] < -238 and F.GARDEN_WALL[0]-.3 < q[0] < F.GARDEN_WALL[1]+.3)
    pts = []
    for a, b in zip(g, g[1:]+g[:1]):                           # 加密后按开口切成几段
        n = max(1, int(hypot(b[0]-a[0], b[1]-a[1])/.25))
        pts += [(a[0]+(b[0]-a[0])*i/n, a[1]+(b[1]-a[1])*i/n) for i in range(n)]
    k = next(i for i, q in enumerate(pts) if not free(q))
    run, runs = [], []
    for q in pts[k:]+pts[:k]:
        if free(q):
            run.append(q)
        elif run:
            runs.append(run)
            run = []
    if run:
        runs.append(run)
    for r in runs:
        if len(r) > 4:
            r = r[::4]+([r[-1]] if (len(r)-1) % 4 else [])
            strip(s, r, *((-F.CURB, 0) if A > 0 else (0, F.CURB)), z0, z1, '路缘_白')
    return s, len(runs)


def garden_wall():
    g = F.inset(F.GARDEN, .06)
    q = sorted(p for p in g if p[1] < -238 and F.GARDEN_WALL[0] < p[0] < F.GARDEN_WALL[1])
    return seat(q, F.LOW, 1, 0)                                     # 从西往东走，花园在左边，墙身占花园一侧


def cheek(side):
    """台阶两侧的斜面边石。一头埋进地里。"""
    s = P.Solid()
    o = Vector((*F.FOOT[0], 0))+Vector((*F.ALONG, 0))*(-.27 if side < 0 else 8.02)
    u, a = Vector((*F.UP, 0)), Vector((*F.ALONG, 0))
    c = Vector((F.CX, F.CY-F.HALF, 0))
    t1 = next(t for t in [F.RUN+i*.02 for i in range(400)] if min((o+u*t+a*w-c).length for w in (0, .25)) < F.R_OUT+.10)
    prof = [(0, F.LOW-.30), (F.RUN, -.45), (t1, -.30), (t1, .06), (F.RUN, .06), (0, F.LOW+F.RISE+.06)]
    v = [o+u*t+a*w+Vector((0, 0, z)) for w in (0, .25) for t, z in prof]
    s.add(v, [tuple(range(6))[::-1], tuple(range(6, 12)), *[(i, (i+1) % 6, (i+1) % 6+6, i+6) for i in range(6)]], '路缘_白')
    return s


def tree_ring():
    s = P.Solid()
    r, n = F.TREE_R, 40
    strip(s, [(r*cos(2*pi*i/n), r*sin(2*pi*i/n)) for i in range(n)], 0, F.CURB, 0, F.CURB_H+.05, '路缘_白', True)
    return s


def objects(log):
    top = bpy.data.collections['操场']

    def col(group):
        c = bpy.data.collections.get('操场_'+group)
        if not c:
            c = bpy.data.collections.new('操场_'+group)
            top.children.link(c)
        return c

    def note(o, basis, sure, todo, what):
        o['全校版本'], o['依据'], o['可信度'], o['未核实'], o[REVIEW] = VERSION, basis, sure, todo or '无', what

    def put(name, group, me, at=(0, 0, 0), turn=0, **k):
        o = bpy.data.objects.new(name, me)
        o.matrix_world = M@Matrix.Translation(at)@Matrix.Rotation(turn, 4, 'Z')
        col(group).objects.link(o)
        note(o, k.get('basis', VIDEO), k['sure'], k.get('todo'), '新建')
        return o
    west, east = hoop_west().mesh('CC_篮球架_直立式'), hoop_east().mesh('CC_篮球架_鹅颈式')
    for n, y in F.HOOPS_Y.items():
        o = bpy.data.objects[f'CC_篮球架_{n}_西']
        o.data = west
        note(o, SHOT+'；'+VIDEO+'；用户 2026-12-26 确认', '式样按照片，位置沿用 0.4.0 的反算，误差约 0.3 m；杆件尺寸由照片量，约 ±0.1 m', '杆件截面和连接；柱上的字看不清，没有做', '改细部')
        o = bpy.data.objects[f'CC_篮球架_{n}_东']
        o.data = east
        o.matrix_world = M@Matrix.Translation((F.COURT[1]+.25, y, 0))@Matrix.Rotation(pi, 4, 'Z')
        note(o, SHOT+'；'+VIDEO+'；用户 2026-12-26 确认六副都是这一种', '式样按照片；底座前沿贴着端线，由视频量；尺寸约 ±0.1 m', '视频量得球场长约 27.4 m，模型是 24.7 m，端线没有动；柱上的字看不清，没有做', '换成鹅颈式')
    me = court_lamp().mesh('CC_球场灯_带软垫')
    for i in range(len(F.LAMPS)):
        o = bpy.data.objects[f'CC_球场灯_{i+1:02d}']
        o.data = me
        o[REVIEW], o['依据'] = '下段加绿色软垫，高 2.25 m 由视频量', o['依据']+'；'+VIDEO
    o = bpy.data.objects['CC_器械']
    o.data = gym().mesh('CC_器械_重做')
    note(o, VIDEO, '每根立柱的位置由视频反算，误差约 0.2 m，高度约 ±0.1 m', '横梁和横档的粗细；平行高杠的横杠看不清，按同类做', '重做')
    for n, p, g, f in (('器械区坐凳墙_西', F.GYM_WEST, '器械区', -1), ('器械区坐凳墙_北', F.GYM_NORTH, '器械区', -1), ('步道坐凳墙_北', F.PATH_WALL_N, '步道', -1), ('步道坐凳墙_西', F.PATH_WALL_W, '步道', -1)):
        put('CC_'+n, g, seat(p, 0.0, f).mesh('CC_'+n), sure='位置由视频反算，误差约 0.3 m；高约 0.46 m 由视频量', todo='墙厚 0.50 m 为估计；坐面材料')
    me = path_lamp().mesh('CC_步道灯')
    for i, (x, y, a) in enumerate(F.PATH_LAMPS):
        put(f'CC_步道灯_{i+1}', '步道', me, (x, y, P.HEIGHT(x, y)), a, sure='位置和高度由视频反算，误差约 0.4 m' if i < 2 else '视频可见，位置误差约 1 m，样式按另两盏', todo='灯头样式；有没有别的灯')
    s, n = curbs()
    log['花园路缘段数'] = n
    put('CC_花园_路缘', '小花园', s.mesh('CC_花园_路缘'), basis=VIDEO+'；'+SAT, sure='白边视频可见', todo='高 0.10 m、宽 0.15 m 为推定')
    put('CC_花园_矮墙', '小花园', garden_wall().mesh('CC_花园_矮墙'), basis=VIDEO+'；'+SAT, sure='位置按视频和影像；做法照西侧步道的坐凳墙', todo='高度和坐面，视频里只看到白色端头和墙身')
    me = tree_ring().mesh('CC_花园_树池')
    for k, c in F.TREES.items():
        put('CC_花园_树池_'+k, '小花园', me, (*c, F.LOW), basis=VIDEO+'；用户 2026-12-26 说明是树', sure='位置误差约 0.5 m，外径 3.2 m 由视频量', todo='树没有建，树种不明；边高为推定')
    for k, d in (('北', -1), ('南', 1)):
        put('CC_花园_台阶边石_'+k, '小花园', cheek(d).mesh('CC_花园_台阶边石_'+k), basis=VIDEO+'；用户 2026-12-26 说明', sure='视频里两侧绿地有白边', todo='斜面做法为推定')
    log['灯脚调整'] = {}
    for o in bpy.data.collections['操场_灯'].objects:             # 坡地重算后，坡上的灯脚跟着调
        if '高杆灯' in o.name:
            q = I@o.matrix_world
            z = P.HEIGHT(q.translation.x, q.translation.y)
            if abs(z-q.translation.z) > .02:
                log['灯脚调整'][o.name] = [round(q.translation.z, 3), round(z, 3)]
                q.translation.z = z
                o.matrix_world = M@q
                o[REVIEW] = '坡地重算，灯脚标高跟着调'
    log['构件'] = {c.name: len(c.objects) for c in top.children}


def pending():
    with (ROOT/'previews/Campus_0_4_0/pending.csv').open(encoding='utf-8-sig', newline='') as f:
        rows = list(csv.reader(f))
    by = {r[0]: r for r in rows}
    by['G08'][1:] = ['小花园台阶', '-104', '-210', '用户说明是砖石台阶；视频和影像印证花园低约 1.5 m，看不清级数', '10 级，每级高 0.15、踏面 0.35，浅灰石材', '数一下级数，或一张台阶照片']
    by['G09'][1:] = ['小花园', '-117', '-222', '轮廓、分色、树池、种植池已按影像和航拍重描；没有地面照片', '白边高 0.10、矮墙高 0.46、北端小路坡度为推定；树没有建', '小花园地面照片']
    by['G34'][1:] = ['跑道标记', '-64', '-52', '东南角起跑区已按航拍做；其余接力区、起终点短线没有近照', '其余只画分道线和内侧排水缝', '跑道近照']
    by['G37'][1:] = ['高杆灯', '-107', '-68', '航拍里器械区西南（约 -107, -67）还有一座高杆灯，模型没有；西侧那座在小花园西北（约 -128, -210），模型放在（-115, -190），差二十多米', '仍是三座，位置没有动', '按航拍改位置、补第四座，等用户同意']
    by['G38'][1:] = ['器械区', '-100', '-55', '器械、地面、矮墙已按航拍重做', '横梁粗细、肋木档距、平行高杠的横杠为推定', '器械近照']
    n = max(int(r[0][1:]) for r in rows[1:])
    new = [('篮球场长度', 11, -140, '航拍四帧平差得场地约 27.4 × 15.1 m，接近标准 28 × 15；模型按总平面是 24.7 × 14', '没有动。改长要把东端线往东推约 2.7 m，会越过食堂预留位置的西边', '用户决定是否改；食堂西墙的实际位置'),
           ('跑道外侧红边', -113, -140, '航拍里最外一条道线以外还有约 1.1 m 宽的红色塑胶和浅色路缘，整圈都有', '只在东南角起跑区做了', '用户同意后整圈补'),
           ('跑道弯道半径', -64, -100, '北弯道按航拍反算，道线比模型往里约 1 m，可能是标准的内半径 36.5、直段 84.39；东西直道与模型相符', '没有动，仍按总平面的 48.0 和 79.4', '跑道竣工图或实测')]
    rows += [[f'G{n+1+i}', *map(str, r)] for i, r in enumerate(new)]
    PREV.mkdir(parents=True, exist_ok=True)
    with (PREV/'pending.csv').open('w', encoding='utf-8-sig', newline='') as f:
        csv.writer(f).writerows(rows)
    return len(rows)-1


def main():
    args = sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
    out = Path(args[0]).resolve() if args else OUT
    bpy.ops.wm.open_mainfile(filepath=str(BASE))
    log = {}
    materials()
    ground(log)
    bpy.context.view_layer.update()
    objects(log)
    s = bpy.context.scene
    s.name = f'南京市中华中学 · 雨花校区 {VERSION}'
    s['全校版本'], s['操场版本'] = VERSION, VERSION
    s['范围'] = s['范围'].replace('小花园粗略，主席台未做', '小花园没有地面照片，主席台未做')
    dup = [m.name for m in bpy.data.materials if m.name[-4:-3] == '.' and m.name[-3:].isdigit()]
    assert not dup, dup
    log['待核'] = pending()
    print('LOG', json.dumps(log, ensure_ascii=False), flush=True)
    bpy.data.orphans_purge(do_local_ids=True, do_linked_ids=True, do_recursive=True)
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(out), compress=not args)
    print('SAVED', out, flush=True)


if __name__ == '__main__':
    main()
