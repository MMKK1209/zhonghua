"""全校 0.7.0：从 0.6.0 增量，建西大门、门卫、景石、伸缩门、闸机、防撞柱，重做门前铺地，加慢行道和路缘石。

blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P scripts/campus_0_7_0.py [-- 输出.blend]

STREAM、行政楼、教学楼、食堂、操场、花园不动。原来的路面不动：慢行道是压在路面上的薄板。
门前铺地沿用原来的外圈，只有东边抬高到慢行道内侧，两头 4.4 m 内放坡接回原标高。
"""
from pathlib import Path
import csv, json, os, sys, time

import bpy
import numpy as np
from mathutils import Matrix, Vector
from mathutils.geometry import delaunay_2d_cdt

sys.path.insert(0, str(Path(__file__).resolve().parent))
from campus_0_3_0 import I, M, MODEL, ROOT
import gate_parts_0_7_0 as P
import gate_plan_0_7_0 as G
import laolao_parts_0_6_0 as L

BASE, OUT = MODEL/'Zhonghua_Yuhua_0_6_0.blend', MODEL/'Zhonghua_Yuhua_0_7_0.blend'
PREV = ROOT/'previews/Campus_0_7_0'
VERSION, REVIEW = '0.7.0', '全校 0.7.0 复核'
FORE, RESERVE, COL, PRE = '场地_西区_育德路人行入口', '预留_西大门', '场地_西大门', 'CC_西大门_'

W = 'references/西大门/'
FRONT = f'IMG_7453（2024-06 发布）；{W}xd01（2024-09）、xd02（2025-06）、xd03（约 2022）'
PLAN = '总平面 zhzx_yuhua_site_0d.jpg；全校剖面 zhzx_yuhua_sec_b0.jpg'
BACK = '背面照片 085DED3D….png（2025-10-07）'
AIR = '航拍 ref_00.jpg、references/围墙/wq03（约 2022）'
SAID = '用户 2026-12-27'


def note(o, basis, sure, todo, what='新建'):
    o['全校版本'], o['依据'], o['可信度'], o['未核实'], o[REVIEW] = VERSION, basis, sure, todo, what


def put(shape, name, origin, sure, todo, basis):
    o = bpy.data.objects.new(PRE+name, shape.mesh('ME_'+PRE+name, origin))
    o.matrix_world = M@Matrix.Translation(Vector(origin))
    bpy.data.collections[COL].objects.link(o)
    note(o, basis, sure, todo)
    return o


# ---------------------------------------------------------------- 门前标高
def lift(y):
    a, b = G.ENDS
    return max(0., min(1., (y-a)/G.RAMP, (b-y)/G.RAMP))


def edge(y):
    return P.road(y)+lift(y)*(G.KERB+.012*(G.BANDS[-1]-G.ROAD))


def ground(x, y):
    """门前地面标高。红线以西是铺地，以东是薄板顶面。"""
    if x > G.ROAD:
        return P.road(y)+lift(y)*(G.KERB+.012*(G.BANDS[-1]-x))
    return 4.0+(edge(y)-4.0)*(x-G.EDGE)/(G.ROAD-G.EDGE)


def forecourt(log):
    """把入口坡道和预留块合成一片铺地。外圈的点照抄，东边抬高，用立面接回原来的边。"""
    o, r = bpy.data.objects[FORE], bpy.data.objects[RESERVE]
    T = I@o.matrix_world
    loc, tri = [], []
    for q in (o, r):
        k = len(loc)
        loc += [I@q.matrix_world@v.co for v in q.data.vertices]
        tri += [tuple(k+i for i in p.vertices) for p in q.data.polygons]
    key = lambda i: (round(loc[i].x, 3), round(loc[i].y, 3))
    e = {(key(a), key(b)) for f in tri for a, b in zip(f, f[1:]+f[:1])}
    rim = [k for k in e if (k[1], k[0]) not in e]
    at = {key(i): i for i in range(len(loc)-1, -1, -1)}
    P.ROADZ[:] = sorted((round(p.y, 4), p.z) for p in {key(i): loc[i] for i in range(len(loc))}.values() if abs(p.x-G.ROAD) < 1e-3)
    pts, seen, edges = [], {}, []

    def point(p):
        k = (round(p[0], 3), round(p[1], 3))
        if k not in seen:
            seen[k] = len(pts)
            pts.append(Vector(p[:2]))
        return seen[k]
    fixed = {}
    for a, b in rim:
        i, j = point(loc[at[a]]), point(loc[at[b]])
        fixed[i], fixed[j] = at[a], at[b]
        chain = [i, j]
        if abs(a[0]-G.ROAD) < 2e-3 and abs(b[0]-G.ROAD) < 2e-3:      # 东边的顶边加密到和慢行道薄板一样的断点，下边不加点
            mid = sorted((y for y in P.stations()[1:-1] if min(a[1], b[1])+.03 < y < max(a[1], b[1])-.03), reverse=a[1] > b[1])
            chain = [i, *(point((G.ROAD, y)) for y in mid), j]
        edges += list(zip(chain, chain[1:]))
    nb = len(pts)
    old = np.array([p[:] for p in pts])
    for y in P.stations()[1:-1]:
        row = [point((float(x), float(y))) for x in np.arange(G.EDGE+1.42, G.ROAD-1, 1.42) if (((old-(x, y))**2).sum(1)).min() > .06]
        if lift(y) < .999:                                    # 放坡段一排一排连起来，坡面才平整
            row.append(point((G.ROAD, float(y))))
            edges += list(zip(row, row[1:]))
    v, _, f, orig, *_ = delaunay_2d_cdt(pts, edges, [], 1, 1e-4)
    back = {k: fixed[s] for k, src in enumerate(orig) for s in src if s in fixed}
    co, names = [], ['CC_石材_门前石板', '场地_立面']
    for k, p in enumerate(v):
        if k in back and abs(p.x-G.ROAD) > 1e-3:
            co.append(loc[back[k]])
        else:
            co.append(Vector((p.x, p.y, ground(min(p.x, G.ROAD), p.y))))
    faces, mats = [], []
    for t in f:
        a, b, d = (v[i] for i in t[:3])
        z = (b-a).cross(d-a)
        if abs(z) > 1e-7:
            faces.append(list(t) if z > 0 else list(t)[::-1])
            mats.append(0)
    low = {}                                                  # 东边立面，接到原来的边
    east = sorted((k for k in back if abs(v[k].x-G.ROAD) < 1e-3), key=lambda k: v[k].y)
    for k in east:
        q = loc[back[k]]
        if co[k].z-q.z > 1e-4:
            low[k] = len(co)
            co.append(q)
        else:
            co[k] = q
            low[k] = k
    line = sorted((k for k, p in enumerate(v) if abs(p.x-G.ROAD) < 1e-3), key=lambda k: v[k].y)
    for a, b in zip(east, east[1:]):
        q = [a, low[a], low[b], b, *[k for k in line if v[a].y+1e-4 < v[k].y < v[b].y-1e-4][::-1]]
        q = [i for i, j in zip(q, q[1:]+q[:1]) if i != j]
        if len(q) > 2:
            faces.append(q)
            mats.append(1)
    inv = T.inverted()
    me = bpy.data.meshes.new('ME_西大门_门前铺地')
    me.from_pydata([tuple(inv@p) for p in co], [], faces)
    for n in names:
        me.materials.append(bpy.data.materials[n])
    me.polygons.foreach_set('material_index', mats)
    me.update()
    L.box_uv(me, np.array([tuple(p) for p in co]))
    was = o.data
    o.data = me
    bpy.data.meshes.remove(was)
    bpy.data.objects.remove(r)
    z = [p.z+25.6 for p in co]
    o['绝对标高'] = f'{min(z):.3f} 至 {max(z):.3f}'
    note(o, f'{PLAN}；{FRONT}', '西边 29.60、东边原路面标高有图；石板 0.9 × 0.3 m 由照片拉正后量得', '东边比原路面高约 0.19 m，按路缘石高 0.15 m 推定；两头 4.4 m 放坡为推定', '并入西大门预留块，换石板，东边抬高接慢行道；四周边界没有动')
    log['铺地'] = dict(外圈=len(rim), 面=len(faces), 标高=[round(min(z), 2), round(max(z), 2)])


def pending():
    with (ROOT/'previews/Campus_0_6_0/pending.csv').open(encoding='utf-8-sig', newline='') as f:
        rows = list(csv.reader(f))
    n = max(int(r[0][1:]) for r in rows[1:])
    add = [['西大门的进深', '82', '-31', '总平面 6.1 m，四张照片反算 6.8 m，两边误差各约 0.35 m', '取 6.5 m；长 28.9、高 7.8 按总平面', '量一下墩子侧面的宽度'],
           ['南墩背面的红字', '80', '-43', 'xd05 从边上斜着露出一条，字比北墩的小，内容认不出', '用户同意留空', '从校内拍一张南墩背面'],
           ['北墩背面的红字', '80', '-20', '看得清“物”“理”，“业”“明”露出一点', '按校训做四行两列；“物”“理”照照片描，其余六个字用隶书字体', '没有树挡住的照片'],
           ['金字和校徽的笔画', '84', '-20', '照 IMG_7453、xd03、xd05 放大手描', '校徽一圈小字用行楷字体代替', '近照'],
           ['南墩、矮墙和景石的背面', '82', '-35', '没有照片', '南墩照北墩，矮墙照正面，景石背面做成粗糙石面', '从校内拍一张'],
           ['防撞柱的数量', '93', '-31', 'xd02 只拍到南边 9 根，间距量得 1.28 m', '按门宽补齐 23 根', '数一下根数'],
           ['慢行道的起止', '94', '-29', '沿整条经九路都有，ref_00 能看到南边一段', '只做门前 47.5 m，两头 4.4 m 放坡；路面没有标线', '以后和道路一起做'],
           ['顶面凹多少、谷底长缝', '82', '-31', '用户指出顶面往中间凹；ref_00 量得谷底低约 0.36 m，长缝在谷底，离南端约 3.8 m 起，北端照南端', '凹 0.36 m，长缝按排水沟做，深 0.13 m', '设计图或顶面近照'],
           ['门卫室内', '84', '-14', '没有照片', '只有白墙、地面、平顶和灯', '用户同意，不急'],
           ['大门的檐口灯带', '85', '-31', '夜景有暖光（xd07、xd08）', '做成实体，不发光', '要不要夜景'],
           ['大门没做的东西', '86', '-31', '拦车架、遮阳棚、花箱、横幅、塑料栅栏、墙上摄像头和插座、门卫蓝色小牌', '用户同意不做能搬动的；其余太小', '无需资料']]
    rows += [[f'G{n+1+i}', *r] for i, r in enumerate(add)]
    PREV.mkdir(parents=True, exist_ok=True)
    with (PREV/'pending.csv').open('w', encoding='utf-8-sig', newline='') as f:
        csv.writer(f).writerows(rows)
    return len(rows)-1


def main():
    args = sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
    out = Path(args[0]).resolve() if args else OUT
    bpy.ops.wm.open_mainfile(filepath=os.environ.get('GATE_BASE', str(BASE)))
    log, t0 = {}, time.time()
    P.materials()
    parent = next(q for q in bpy.data.collections if '场地_食堂周边' in q.children)
    parent.children.link(bpy.data.collections.new(COL))
    forecourt(log)
    mid = (G.XM, (G.YS+G.YN)/2, G.ZERO)
    o1, o2 = (G.XM, G.YS, G.ZERO), (G.XM, G.YN, G.ZERO)
    put(P.canopy(), '顶盖', mid, '长、高按总平面，倒三角断面按剖面，檐口缝和中缝高度由照片反算，误差约 0.1 m；顶面往中间凹 0.36 m 由航拍量得', '进深 6.5 m 取总平面和照片的中间值；凹的深度误差约 0.1 m，谷底长缝按排水沟做，深度为推定；灯带不发光', f'{PLAN}；{FRONT}；{AIR}；{SAID}')
    s, log['格栅'] = P.slats()
    put(s, '顶盖_格栅', mid, '间距 0.228 m、暗缝约 0.04 m 由照片量得', '厚 0.10 m 为推定；西坡照东坡', f'{FRONT}；{BACK}')
    s, a = P.pier('S')
    put(s, '南墩', o1, '横缝 0.60 m 一皮、斜面四列由照片量得', '背面没有照片，照北墩做；背面有红字，内容认不出，留空', f'{PLAN}；{FRONT}')
    s, b = P.pier('N')
    put(s, '北墩', o2, '横缝 0.60 m 一皮、斜面四列由照片量得', '进深取中间值', f'{PLAN}；{FRONT}；{BACK}')
    s, t, c = P.guard()
    g = (84.0, -14.3, G.ZERO)
    put(s, '门卫', g, '轮廓按总平面，街面斜墙、横窗和高度由照片反算', '北面和东面没有照片；室内没有照片，只有白墙、地面和平顶', f'{PLAN}；{FRONT}；{BACK}；{SAID}')
    put(t, '门卫_门窗雨棚和标识牌', g, '门、雨棚和标识牌的位置由背面照片量得', '窗的分格、雨棚长度和挑出为推定；标识牌的字看不清，只做牌子', f'{FRONT}；{BACK}')
    log['石板'] = dict(南墩=a, 北墩=b, 门卫=c)
    s, t = P.letters()
    put(s, '校名', (G.XF, G.YN-2, 7), '四个字照放大照片描笔画，位置误差约 0.05 m', '笔画边缘有小出入；厚 5 cm 为推定', FRONT)
    put(t, '北墩背面红字', (G.XB, G.YN-3, 7), '“物”“理”照照片描，位置按石缝定', '上面两行和左边一列被树挡住，按校训推定，用隶书字体代替', f'{BACK}；{SAID}')
    put(P.badge(), '校徽', (G.XF, G.YS+2.5, 8), '直径 2.07 m；图案照照片逐笔描', '一圈小字用行楷字体代替；厚度为推定', f'{W}xd02、xd05')
    put(P.boulder(ground), '景石', (85.45, -31.6, 4), '长、高和顶边由照片反算', '厚度和背面没有照片；浪纹是程序纹理，走向不逐条对应', FRONT)
    put(P.store(), '矮墙', (82.35, -31.55, 4), '长 9.0、高约 2.0 m，两头内收，由照片反算', '背面照正面做；收纳口的深度为推定', f'{FRONT}；{BACK}；{SAID}')
    put(P.planter(ground), '花池', (86.6, -32, 3.8), '范围由照片拉正量得，误差约 0.3 m', '植物没有建，只有石边和土面', FRONT)
    for k, n in enumerate(('南', '北')):
        s, log[f'伸缩门_{n}'] = P.folding(ground, k)
        put(s, f'伸缩门_{n}', (G.GATE_X, G.GATES[k][0], 3.9), '高 1.48 m、拱距 0.455 m 由照片量得', '关着；交叉杆的截面和轮子为推定', f'{FRONT}；{BACK}')
    put(P.turnstiles(ground), '闸机', (80.9, -22.9, 3.9), '四根立柱三条通道，间距由背面照片量得', '机箱长 1.1 m、玻璃翼的尺寸为推定，玻璃翼做成收着', f'{BACK}；{FRONT}')
    put(P.bollards(ground), '防撞柱', (93.05, -31.6, 3.7), '间距 1.28、高 0.55 m 由 xd02 量得', '只拍到南边 9 根，按门宽补齐 23 根', f'{W}xd02')
    put(P.lane(ground), '慢行道和路缘石', (94, -28.75, 3.7), '五条带的宽度由照片拉正量得，误差约 0.3 m', '只做门前 47.5 m，两头放坡；路缘石高 0.15 m 为推定', f'{FRONT}；{SAID}')
    if '写字' in bpy.data.scenes:
        bpy.data.scenes.remove(bpy.data.scenes['写字'])
    dup = [m.name for m in bpy.data.materials if m.name[-4:-3] == '.' and m.name[-3:].isdigit()]
    assert not dup, dup
    s = bpy.context.scene
    s.name = f'南京市中华中学 · 雨花校区 {VERSION}'
    s['全校版本'] = VERSION
    s['范围'] = s['范围'].replace('西大门、', '')+'、西大门和门前铺地（植物未建）'
    log['待核'] = pending()
    log['秒'] = round(time.time()-t0, 1)
    print('LOG', json.dumps(log, ensure_ascii=False), flush=True)
    bpy.data.orphans_purge(do_local_ids=True, do_linked_ids=True, do_recursive=True)
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(out), compress=not args)
    print('SAVED', out, flush=True)


if __name__ == '__main__':
    main()
