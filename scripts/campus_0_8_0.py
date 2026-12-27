"""全校 0.8.0：从 0.7.0 增量，沿西校区一圈铺围墙，把操场西侧墙外那条地削平到人行道标高。

blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P scripts/campus_0_8_0.py [-- 输出.blend]

零件取自 Fence_Set.blend，全部共用网格；转角和段尾的非标准跨由 fence_set.bay 另做。柱位在 fence_plan_0_8_0.py。
标高（用户 2026-12-27）：操场西侧、南侧的墙底与红线外人行道齐平，高差由基座挡住；其余各段按墙外侧地面。
"""
from math import atan2, cos, hypot, sin
from pathlib import Path
import csv, json, os, sys, time

import bpy
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree
from mathutils.geometry import delaunay_2d_cdt

sys.path.insert(0, str(Path(__file__).resolve().parent))
from campus_0_3_0 import I, M, MODEL, ROOT
import fence_plan_0_8_0 as F
import fence_set as K
import laolao_parts_0_6_0 as L

BASE, OUT = MODEL/'Zhonghua_Yuhua_0_7_0.blend', MODEL/'Zhonghua_Yuhua_0_8_0.blend'
PREV = ROOT/'previews/Campus_0_8_0'
VERSION, REVIEW = '0.8.0', '全校 0.8.0 复核'
COL, PRE = '场地_围墙', 'CC_围墙_'
SLOPES = '场地_操场_坡地', '场地_西区_坡地'
TAPER, STEP = 3., .01                                        # 削平段两头 3 m 内过渡；跨的标高取到 1 cm
AIR = 'references/操场/dy01、dy04、dy05、dy07、dy09（2024-12 航拍）'
OLD = '航拍 ref_17、ref_00（约 2022）'
SAID = '用户 2026-12-27'


def note(o, basis, sure, todo, what='新建'):
    o['全校版本'], o['依据'], o['可信度'], o['未核实'], o[REVIEW] = VERSION, basis, sure, todo, what


# ---------------------------------------------------------------- 地面
def is_ground(o):
    return o.type == 'MESH' and o.name.startswith('场地_') and not any(c.name.startswith(('场地_广场小品', '场地_食堂前走道', '场地_食堂周边')) for c in o.users_collection)


def ground_tree():
    V, P = [], []
    for o in bpy.data.objects:
        if is_ground(o):
            k, T = len(V), I@o.matrix_world
            V += [T@v.co for v in o.data.vertices]
            P += [[k+i for i in p.vertices] for p in o.data.polygons]
    t = BVHTree.FromPolygons(V, P)

    def z(x, y):
        for e in (.0013, -.0017, .011):
            h = t.ray_cast(Vector((x+e, y+e*.7, 40)), Vector((0, 0, -1)))
            if h[0] is not None:
                return h[0].z
        raise ValueError(('没有地面', x, y))
    return z


def red_level(z, x, y, d=.35):
    """离 (x, y) 最近的红线外 d 处的人行道标高。"""
    i, q = F.nearest(F.RED, (x, y))
    u = F.unit(F.RED[i], F.RED[i+1])
    return z(q[0]-u[1]*d, q[1]+u[0]*d)                     # 左手边是校外


def field_strip(cols):
    """操场西侧红线与围墙之间的多边形：围墙柱心（南→北）和红线。"""
    a, b = next(i for i, c in enumerate(cols) if hypot(c[0]-F.SW[0], c[1]-F.SW[1]) < 1e-6), next(i for i, c in enumerate(cols) if hypot(c[0]-F.GATE_S[0], c[1]-F.GATE_S[1]) < 1e-6)
    wall = [c[:2] for c in cols[a:b+1]]
    red = [F.RED[10]]+[p for p in F.RED[11:] if p[1] < F.GATE_S[1]]+[F.at_y(F.RED[10:], F.GATE_S[1])]
    return a, b, wall, red


def flatten(cols, z, log):
    """墙外这条地降到人行道标高，沿围墙中线做一道立面，藏在基座里。只改两个坡地对象，别的边界不加点。"""
    _, _, wall, red = field_strip(cols)
    poly = np.array(wall+red[::-1])
    A, B = poly, np.roll(poly, -1, 0)

    def inside(x, y):
        c = (A[:, 1] > y) != (B[:, 1] > y)
        with np.errstate(divide='ignore', invalid='ignore'):
            return bool((c & (x < (B[:, 0]-A[:, 0])*(y-A[:, 1])/(B[:, 1]-A[:, 1])+A[:, 0])).sum() % 2)
    s = np.concatenate([[0], np.cumsum([hypot(q[0]-p[0], q[1]-p[1]) for p, q in zip(wall, wall[1:])])])

    def level(x, y, old):
        n = F.nearest(F.RED, (x, y))[1]
        if hypot(n[0]-x, n[1]-y) < .01:                       # 红线上的点是与人行道共用的边，不动
            return old
        i, q = F.nearest(wall, (x, y))
        t = s[i]+hypot(q[0]-wall[i][0], q[1]-wall[i][1])
        w = max(0., min(1., (t-.5)/TAPER, (s[-1]-.5-t)/TAPER))
        return old+(min(old, red_level(z, x, y))-old)*w
    lo, hi = poly.min(0)-.01, poly.max(0)+.01
    P0, P1 = np.array(wall[:-1]), np.array(wall[1:])

    def crosses(v):
        for a, b in zip(v, np.roll(v, -1, 0)):
            side = lambda p, q, r: (q[..., 0]-p[..., 0])*(r[..., 1]-p[..., 1])-(q[..., 1]-p[..., 1])*(r[..., 0]-p[..., 0])
            if ((side(P0, P1, a)*side(P0, P1, b) < -1e-9) & (side(a, b, P0)*side(a, b, P1) < -1e-9)).any():
                return True
        return False
    edge = {}
    for name in SLOPES:
        o = bpy.data.objects[name]
        me, T = o.data, I@o.matrix_world
        co = [T@v.co for v in me.vertices]
        keep, hit = [], []
        for p in me.polygons:
            v = np.array([co[i][:2] for i in p.vertices])
            r = False
            if (v.min(0) < hi).all() and (v.max(0) > lo).all() and p.normal.z > .1 and p.area > 1e-5:      # 原来补缝用的零面积面留着
                c = v.mean(0)
                pts = [c]+[a+(b-a)*t for a, b in zip(v, np.roll(v, -1, 0)) for t in np.linspace(.0, 1, 9)]
                r = any(inside(*(q+(c-q)*.02)) for q in pts)
                if not r:                                     # 围墙中线从边上切过一点，采样碰不到
                    r = crosses(v)
            (hit if r else keep).append(p.index)
        pts, seen, cons = [], {}, []

        def point(x, y):
            k = round(x, 4), round(y, 4)
            if k not in seen:
                seen[k] = len(pts)
                pts.append(Vector((x, y)))
            return seen[k]
        back, own = {}, []
        me.calc_loop_triangles()
        inhit = set(hit)
        tris = [(list(t.vertices), t.polygon_index) for t in me.loop_triangles if t.polygon_index in inhit]      # 四边形不一定平，按原来的三角剖分
        for v, f in tris:
            q = [point(*co[i][:2]) for i in v]
            back.update({a: i for a, i in zip(q, v)})
            cons += [tuple(sorted(e)) for e in zip(q, q[1:]+q[:1])]
            own.append((np.array([co[i][:2] for i in v]), f, v))
        w = [point(*p) for p in wall]
        cons = sorted(set(cons) | {tuple(sorted(e)) for e in zip(w, w[1:])})
        vo, ed, fa, ov, oe, _ = delaunay_2d_cdt(pts, cons, [], 0, 1e-5)
        zp = []

        def src(x, y):
            best = None
            for v, f, ids in own:
                n = np.roll(v, -1, 0)-v
                g = ((n[:, 0]*(y-v[:, 1])-n[:, 1]*(x-v[:, 0]))/np.hypot(*n.T)).min()
                if best is None or g > best[0]:
                    best = g, f, ids
            return best
        for k, p in enumerate(vo):
            b = next((back[j] for j in ov[k] if j in back), None)
            if b is not None:
                zp.append((co[b].z, b))
            else:
                c = [co[i] for i in src(p.x, p.y)[2]]
                n = (c[1]-c[0]).cross(c[2]-c[0])
                zp.append((c[0].z-((p.x-c[0].x)*n.x+(p.y-c[0].y)*n.y)/n.z, None))
        new = [tuple(v.co) for v in me.vertices]
        inv = T.inverted()
        top, low, faces, mats = {}, {}, [list(me.polygons[f].vertices) for f in keep], [me.polygons[f].material_index for f in keep]

        def vid(k, down):
            zz, b = zp[k]
            if b is not None and not down:
                return b
            d = low if down else top
            if k not in d:
                h = level(vo[k].x, vo[k].y, zz) if down else zz
                if down and abs(h-zz) < 1e-5:
                    d[k] = vid(k, False)
                else:
                    d[k] = len(new)
                    new.append(tuple(inv@Vector((vo[k].x, vo[k].y, h))))
            return d[k]
        given = {tuple(sorted(e)) for e, q in zip(ed, oe) if len(q)}      # 输入的边。从外缘往里，没被输入边隔开的三角形是凸包补出来的，去掉
        by = {}
        for k, t in enumerate(fa):
            for a, b in zip(t, list(t[1:])+[t[0]]):
                by.setdefault(tuple(sorted((a, b))), []).append(k)
        todo = [q[0] for e, q in by.items() if len(q) == 1 and e not in given]
        fill = set(todo)
        while todo:
            t = fa[todo.pop()]
            for a, b in zip(t, list(t[1:])+[t[0]]):
                e = tuple(sorted((a, b)))
                for k in by[e] if e not in given else ():
                    if k not in fill:
                        fill.add(k)
                        todo.append(k)
        side = {}
        for nt, t in enumerate(fa):
            if nt in fill:
                continue
            c = sum((vo[i] for i in t), Vector((0, 0)))/len(t)
            g, f, _ = src(c.x, c.y)
            if g < -1e-6 or abs((vo[t[1]]-vo[t[0]]).cross(vo[t[2]]-vo[t[0]])) < 1e-7:
                continue
            t = list(t) if (vo[t[1]]-vo[t[0]]).cross(vo[t[2]]-vo[t[0]]) > 0 else list(t)[::-1]
            d = inside(c.x, c.y)
            faces.append([vid(k, d) for k in t])
            mats.append(me.polygons[f].material_index)
            for a, b in zip(t, t[1:]+t[:1]):
                side[(a, b)] = d
        n0 = len(faces)
        for (a, b), d in side.items():                        # 墙内面的边 a→b，对面是墙外：立面朝外
            if not d and side.get((b, a)):
                q = [vid(b, False), vid(a, False), vid(a, True), vid(b, True)]
                q = [i for i, j in zip(q, q[1:]+q[:1]) if i != j]
                if len(q) > 2:
                    faces.append(q)
                    mats.append(0)
        for (a, b), d in side.items():                        # 与另一个坡地对象相接的边，留着核对
            if d and (b, a) not in side:
                for k in (a, b):
                    edge.setdefault((round(vo[k].x, 2), round(vo[k].y, 2)), {})[name] = round((T@Vector(new[vid(k, True)])).z, 3)
        old_uv = {}
        if me.uv_layers:
            u = me.uv_layers[0].data
            for f in keep:
                for li in me.polygons[f].loop_indices:
                    old_uv[me.loops[li].vertex_index] = tuple(u[li].uv)
        used = sorted({i for q in faces for i in q})
        rn = {i: j for j, i in enumerate(used)}
        nm = bpy.data.meshes.new('ME_'+name[3:]+'_0_8_0')
        nm.from_pydata([new[i] for i in used], [], [[rn[i] for i in q] for q in faces])
        for m in me.materials:
            nm.materials.append(m)
        nm.polygons.foreach_set('material_index', mats)
        nm.update()
        if me.uv_layers:
            n1 = me.uv_layers[0].name
            L.box_uv(nm, np.array([tuple(T@v.co) for v in nm.vertices]))
            nm.uv_layers[0].name = n1
            for k, f in enumerate(keep):                      # 没动的面照抄原来的 UV
                for a, b in zip(nm.polygons[k].loop_indices, me.polygons[f].loop_indices):
                    nm.uv_layers[0].data[a].uv = u[b].uv
        o.data = nm
        n2 = len(me.polygons)
        bpy.data.meshes.remove(me)
        note(o, f'{SAID}：操场高于外面地面，围墙底与外面地面同高', '人行道标高由总平面标高内插', '原来的斜坡宽度本来就是推定', '操场西侧红线到围墙之间削平到人行道标高，沿围墙中线做立面，两头 3 m 过渡；其余没有动')
        log[name] = dict(原面数=n2, 重做=len(hit), 新面数=len(faces), 立面=len(faces)-n0)
    odd = {k: v for k, v in edge.items() if len(v) == 2 and abs(v[SLOPES[0]]-v[SLOPES[1]]) > .002}
    assert not odd, list(odd.items())[:5]


# ---------------------------------------------------------------- 围墙
def section(line, i, m):
    """第 i 跨属于哪一段、依据和可信度。m 是中点。"""
    x, y = m
    if line == '南线':
        if x > 91:
            return '经九路南段', OLD, '车行口往南第一组由照片反算，离路边白线的距离误差约 0.4 m，沿路方向约 1 m，再往南按 5 跨规律排'
        if y > -46:
            return '停车场', f'{AIR}；{OLD}', '柱位由 dy01 和 ref_17 反算，两者相差 1 至 2 m，按模型里的路边定'
        if i < 64:
            return '龙翔路', AIR, '拍到的柱位误差约 0.7 m'
        return '育群路南段', AIR, '宽柱由 dy04、dy09 反算，误差约 1 m'
    if line == '北线_西':
        if x > -1:
            return '北门坡道西', OLD, '柱位误差约 1 m，按坡道边定'
        return ('育群路北段', f'references/教学楼/jx05（2024-10）；{OLD}', '北头 9 根由照片反算，误差约 0.7 m，再往南按规律排') if y < 112 and x < -84 else ('竹苑路西段', OLD, '西北角由照片反算，误差约 1 m，往东按规律排')
    if line == '北线_东':
        if x < 10.5 and y > 80:
            return '北门坡道东', OLD, '柱位误差约 1 m，按坡道边定'
        if y > 88:
            return '竹苑路东段', OLD, '只量到三根柱；花园叠石伸到红线外，围墙从外侧绕过，最多出红线约 1.1 m'
        return ('经九路北段', OLD, '没有近照，离红线 1.2 m 和柱位都是推定') if x > 90.5 else ('门卫北侧', SAID, '没有照片，照南墩那边对称推定')
    return ('南墩南侧', OLD, '柱位由 ref_00 反算，误差约 0.5 m；天桥下面一段被挡住，按直线接') if y > -65 else ('经九路中段', OLD, '柱位由 ref_00 反算，误差约 0.7 m')


def fence(z, log):
    with bpy.data.libraries.load(str(K.BLEND), link=False) as (src, dst):
        dst.objects = ['WQ_'+k for k in K.LENGTH]
    kit = {}
    for o in dst.objects:
        kit[o.name[3:]] = o.data
    for o in list(dst.objects):
        bpy.data.objects.remove(o)
    parent = next(q for q in bpy.data.collections if '场地_食堂周边' in q.children)
    col = bpy.data.collections.new(COL)
    parent.children.link(col)
    odd, total, posts = {}, {}, []
    for line, cols, shown, plain, *cut in F.lines():
        bays, ang = F.bays(cols)
        mark = F.emblems(cols, shown, plain)
        sub = bpy.data.collections.new(f'{COL}_{line}')
        col.children.link(sub)
        lev = []
        for i, (m, a, net, over) in enumerate(bays):
            h = net/2
            if line == '南线' and cut[0] <= i < cut[2]:       # 操场南侧、西侧：红线外人行道
                q = [red_level(z, m[0]+cos(a)*t, m[1]+sin(a)*t) for t in (-h, 0, h)]
            else:                                             # 墙外侧（左手边）地面
                q = [z(m[0]+cos(a)*t-sin(a)*.16, m[1]+sin(a)*t+cos(a)*.16) for t in np.linspace(-h, h, 5)]
            lev.append(round(float(np.mean(q))/STEP)*STEP)
        def put(kind, me, x, y, zz, a, i, m):
            o = bpy.data.objects.new(f'{PRE}{line}_{i:03d}_{kind}', me)
            o.matrix_world = M@Matrix.Translation((x, y, zz))@Matrix.Rotation(a, 4, 'Z')
            sub.objects.link(o)
            part, basis, sure = section(line, i, m)
            e = '' if '跨' not in kind else '圆徽位置照照片；' if i in shown else '圆徽按每 5 跨一块推定；' if '圆徽' in kind else ''
            note(o, f'{basis}；零件见 Fence_Set', sure, e+('错台还是斜着走没有拍清，做成逐跨水平；' if '跨' in kind else '')+'宽柱间隔由 dy07、dy09、jx05、ref_00 量得都是 5 跨')
            o['段'], o['墙底绝对标高'] = part, round(zz+25.6, 3)
            total[kind] = total.get(kind, 0)+1
        for i, (m, a, net, over) in enumerate(bays):
            k = '圆徽跨' if i in mark else '普通跨'
            if net == F.BAY and not over:
                me = kit[k]
            else:
                q = (k, net, over)
                if q not in odd:
                    odd[q] = K.bay(k == '圆徽跨', net, over).mesh(f'ME_围墙_{k}_{round(net*100)}_{round(over*1000)}')
                me = odd[q]
            put(k, me, *m, lev[i], a, i, m)
        for i, c in enumerate(cols):
            zz = max(lev[max(i-1, 0)], lev[min(i, len(lev)-1)])
            put(c[2], kit[c[2]], c[0], c[1], zz, ang[i], i, c[:2])
            posts.append((line, i, c[2], round(c[0], 3), round(c[1], 3), round(zz, 3), section(line, i, c[:2])[0]))
        log[line] = dict(跨=len(bays), 圆徽=len(mark), 最大错台=round(max(abs(p-q) for p, q in zip(lev, lev[1:])), 2), 标高=[round(min(lev)+25.6, 2), round(max(lev)+25.6, 2)])
    PREV.mkdir(parents=True, exist_ok=True)
    with (PREV/'columns.csv').open('w', encoding='utf-8-sig', newline='') as f:
        csv.writer(f).writerows([('线', '序号', '种类', 'x', 'y', '柱脚z', '段'), *posts])
    log['零件'], log['非标准跨网格'] = total, len(odd)


def pending():
    with (ROOT/'previews/Campus_0_7_0/pending.csv').open(encoding='utf-8-sig', newline='') as f:
        rows = list(csv.reader(f))
    by = {r[0]: r for r in rows}
    by['G31'][1:] = ['校园围栏', '-122', '-150', '全校 0.8.0 已沿西校区铺好；尺寸和柱位由照片反算，不是实测', '见 G73 至 G80；东校区未建', '现场量一下柱距、柱高和基座高']
    by['G42'][5] = '红线没有动，坡在 1 m 内落下去；围墙按 dy05、dy07 贴着红线内 0.4 m（0.8.0）'
    by['G61'][5] += '；临竹苑路的围墙已在 0.8.0 铺好'
    by['G61'][4] = by['G61'][4].replace('临竹苑路的围栏和灯柱', '临竹苑路的路灯')
    n = max(int(r[0][1:]) for r in rows[1:])
    add = [['围墙顺坡的做法', '-120', '-150', '照片里看不清是逐跨水平还是斜着走', '逐跨水平，在柱子处错台', '沿育群路或龙翔路的近照'],
           ['围墙没拍到的柱位', '91', '40', '经九路北段、竹苑路大部分被树挡住', '柱距 5 m、每 5 跨一根宽柱、每 5 跨一块圆徽，挨着宽柱', '沿街走一遍的录像'],
           ['西北角的长跨', '-88', '108', 'ref_17 量得一跨约 7 m，另有两跨偏短', '照量到的柱位做，长跨是直的', '西北角路口近照'],
           ['花园外的围墙', '70', '101', '0.6.0 的叠石有五块伸到红线上或红线外', '石头没有动，围墙从外侧绕，最多出红线约 1.1 m', '临竹苑路的近照；定下来后可以改石头或围墙'],
           ['天桥下的一段', '89', '-60', 'ref_00 里被天桥挡住，露出的一截基座朝东南斜', '从 (85.8, -55) 斜着直线接到经九路', '天桥下的近照'],
           ['门卫北侧的围墙', '87', '-4', '没有照片', '照南墩那边对称推定（用户同意）', '近照'],
           ['围墙开口的门', '-108', '-36', '西门、北门、食堂东车行口有道闸和铁门', '只留开口（用户同意）', '要不要做门'],
           ['操场西侧围墙内外的地面', '-122', '-150', '用户说明操场高于外面，围墙底与外面同高', '墙外削平到人行道标高，墙内原来的斜坡没有动', '墙内侧地面到基座多高的近照']]
    rows += [[f'G{n+1+i}', *r] for i, r in enumerate(add)]
    PREV.mkdir(parents=True, exist_ok=True)
    with (PREV/'pending.csv').open('w', encoding='utf-8-sig', newline='') as f:
        csv.writer(f).writerows(rows)
    return len(rows)-1


def main():
    args = sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
    out = Path(args[0]).resolve() if args else OUT
    bpy.ops.wm.open_mainfile(filepath=str(BASE))
    log, t0 = {}, time.time()
    z = ground_tree()
    fence(z, log)
    flatten(F.lines()[0][1], z, log)
    for q in list(bpy.data.scenes):
        if q.name == '写字':
            bpy.data.scenes.remove(q)
    dup = [m.name for m in bpy.data.materials if m.name[-4:-3] == '.' and m.name[-3:].isdigit()]
    assert not dup, dup
    s = bpy.context.scene
    s.name = f'南京市中华中学 · 雨花校区 {VERSION}'
    s['全校版本'] = VERSION
    s['范围'] += '、西校区围墙（开口处没有门）'
    log['待核'], log['秒'] = pending(), round(time.time()-t0, 1)
    print('LOG', json.dumps(log, ensure_ascii=False), flush=True)
    bpy.data.orphans_purge(do_local_ids=True, do_linked_ids=True, do_recursive=True)
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(out), compress=not args)
    print('SAVED', out, flush=True)


if __name__ == '__main__':
    main()
