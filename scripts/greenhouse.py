"""教学楼南楼屋顶的玻璃温室 0.1.1，单独资产。用户 2026-12-31 定：只做单独资产，不放上屋顶；弧顶半透明、四面玻璃；里面摆满草莓架；东端推拉门可开；样式再考证一遍。

    blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P scripts/greenhouse.py

先跑 crops.py -- 草莓架。原点在温室地面中心，X 朝东，Y 朝北，Z=0 是地面完成面。依据都在 references/农场/。
航拍 nc01：比例按草皮东缘和楼西端定（20.1 px/m），镜头高度由南楼北立面的倾倒量反算，约在屋面以上 85 m；去掉视差后温室 48.4 × 8.65 m，檐口高 3.0 至 3.3 m，
横档高 1.7 m 左右，屋脊比檐口高约 0.85 m（街景 jx05 量得 0.65 至 0.8 m）。南坡贴着屋脊有通长天窗，两头各空一个开间。
室内 nc04、nc09：每 4 m 一道格构桁架，桁架两边是收拢的白色遮阳帘；上排玻璃 1 m 一格，下排隔一个开间是一组白框推拉窗；草莓架朝着长边的墙横着摆，中心距约 2.7 m。
"""
import json
import math
from pathlib import Path

import bpy
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
PACK = ROOT/'models/greenhouse'
BAY, BAYS, SPAN, EAVE, RISE, RAIL, SILL = 2., 24, 4.3, 3.1, .85, 1.7, .30
HX, HY = BAY*BAYS/2, SPAN
DOOR = (.30, .80, 2.10)                                       # 门中心的 Y、每扇宽、门高
PITCH, LONG = 8/3, 3                                          # 草莓架中心距；一排三段，共 6 m
RACKS = [-HX+PITCH*(i+.5) for i in range(int(round(2*HX/PITCH))-1)]      # 最东一排不摆，留出门口
PLACE = {'所在': '教学楼南楼屋面西段', '教学楼坐标 (x, y)': [-65.0, 13.4], '转角': 0, '说明': '由航拍 nc01 用八个楼角校正，误差约 0.35 m；地面放在屋面铺装上，高出屋面 0.14 m'}
SEEN, INSIDE = '现代快报 2025-03-20 报道的楼顶航拍（references/农场/ nc01）', '同一篇报道的内景和学校官方号“璀璨雨花”2024-05、2025-03 的视频（nc03、nc04、nc05、nc09）'


def material(name, colour, rough=.5, metal=0., alpha=1., spec=.5, glow=0.):
    m = bpy.data.materials.new('WS_'+name); m.use_nodes = True; p = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    p.inputs['Base Color'].default_value, p.inputs['Roughness'].default_value, p.inputs['Metallic'].default_value, p.inputs['Alpha'].default_value, p.inputs['Specular IOR Level'].default_value = (*colour, 1), rough, metal, alpha, spec
    m.diffuse_color = (*colour, alpha)
    if alpha < 1:
        m.surface_render_method = 'BLENDED'; m.use_transparent_shadow = True
    return m


class Mesh:
    def __init__(s):
        s.v, s.f, s.m, s.smooth = [], [], [], []

    def quad(s, pts, mat=0, smooth=False):
        k = len(s.v); s.v += [tuple(map(float, p)) for p in pts]; s.f.append(tuple(range(k, k+len(pts)))); s.m.append(mat); s.smooth.append(smooth)

    def box(s, x0, x1, y0, y1, z0, z1, mat=0):
        k = len(s.v); s.v += [(x, y, z) for z in (z0, z1) for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))]
        for f in ((3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)):
            s.f.append(tuple(k+i for i in f)); s.m.append(mat); s.smooth.append(False)

    def rod(s, pts, r, mat=0, sides=8, ring=None):
        """圆管；弯管用折线，两头封口。"""
        P = np.asarray(pts, float); T = np.gradient(P, axis=0); T /= np.linalg.norm(T, axis=1)[:, None]; ref = np.array([0, 0, 1.]) if abs(T[:, 2]).max() < .95 else np.array([1., 0, 0]) if abs(T[:, 0]).max() < .95 else np.array([0, 1., 0])
        A = np.cross(T, ref); A /= np.linalg.norm(A, axis=1)[:, None]; B = np.cross(T, A); k = len(s.v); a = np.arange(sides)*2*math.pi/sides
        for p, u, w in zip(P, A, B):
            s.v += [tuple(p+r*(math.cos(q)*u+math.sin(q)*w)) for q in a]
        for i in range(len(P)-1):
            for j in range(sides):
                q = (j+1) % sides; s.f.append((k+i*sides+j, k+i*sides+q, k+(i+1)*sides+q, k+(i+1)*sides+j)); s.m.append(mat); s.smooth.append(True)
        s.f.append(tuple(k+j for j in range(sides))[::-1]); s.f.append(tuple(k+(len(P)-1)*sides+j for j in range(sides))); s.m += [mat]*2; s.smooth += [False]*2

    def object(s, name, mats, col, basis, trust, open_, uv=1.):
        me = bpy.data.meshes.new('ME_'+name); me.from_pydata(s.v, [], s.f)
        for m in mats:
            me.materials.append(m)
        me.polygons.foreach_set('material_index', s.m); me.polygons.foreach_set('use_smooth', s.smooth); me.update(); l = me.uv_layers.new(name='UVMap')
        for p in me.polygons:
            ax = max(range(3), key=lambda i: abs(p.normal[i])); i, j = [(1, 2), (0, 2), (0, 1)][ax]
            for q in p.loop_indices:
                c = me.vertices[me.loops[q].vertex_index].co; l.data[q].uv = (c[i]*uv, c[j]*uv)
        o = bpy.data.objects.new(name, me); col.objects.link(o); o['依据'], o['可信度'], o['未核实'], o['来源'] = basis, trust, open_, '自建，scripts/greenhouse.py'; return o


def arch(y0, n=13, lift=0.):
    """一跨弧顶的 (y, z)，圆弧过两边檐口。"""
    R = (SPAN**2/4+RISE**2)/2/RISE; a = math.asin(SPAN/2/R); t = np.linspace(-a, a, n); return np.stack([y0+SPAN/2+(R+lift)*np.sin(t), EAVE+RISE-R+(R+lift)*np.cos(t)], 1)


def top(y):
    """这个 Y 处弧顶的高度。"""
    R = (SPAN**2/4+RISE**2)/2/RISE; u = (y+SPAN) % SPAN-SPAN/2 if abs(y) < SPAN else SPAN/2; return EAVE+RISE-R+math.sqrt(R*R-u*u)


def drape(D, x):
    """一道收拢的遮阳帘：沿 Y 的波形褶，两头垂下一截。"""
    zt = EAVE-.45; n = 86; y = np.linspace(-HY+.10, HY-.10, n); u = np.array([-1, -.5, 0, .5, 1])
    P = [[(x+.13*q+.012*math.sin(i*1.9+q*2), v, zt-.10*(1-q*q)-.018*(i % 2)*(1-abs(q)*.4)) for q in u] for i, v in enumerate(y)]
    for i in range(n-1):
        for k in range(4):
            D.quad([P[i][k], P[i][k+1], P[i+1][k+1], P[i+1][k]], 0, True)
    for q in (-1, 1):
        D.box(x+q*.13-.008, x+q*.13+.008, -HY+.06, HY-.06, zt-.008, zt+.008, 1)      # 牵引杆
        v = q*(HY-.10); m = 13; e = [(x-.13+.26*k/(m-1), v+.022*(-1)**k) for k in range(m)]
        for (xa, ya), (xb, yb) in zip(e, e[1:]):
            D.quad([(xa, ya, zt), (xb, yb, zt), (xb, yb, zt-.42), (xa, ya, zt-.42)], 0, True)


def build():
    bpy.ops.wm.read_factory_settings(use_empty=True); bpy.context.preferences.filepaths.save_version = 0; sc = bpy.context.scene; sc.name = '南楼屋顶温室'; sc.unit_settings.system = 'METRIC'
    root = bpy.data.collections.new('温室'); sc.collection.children.link(root); C = {}
    for k in ('骨架', '玻璃', '弧顶', '遮阳帘', '门窗扇', '地面', '草莓架_近景', '草莓架_远景'):
        C[k] = bpy.data.collections.new('温室_'+k); root.children.link(C[k])
    steel, white, glass, film, green, concrete, rubber, red, cloth, plastic = (material('镀锌钢', (.52, .54, .55), .36, .8), material('铝框_银白', (.74, .76, .77), .4, .25), material('玻璃', (.42, .58, .56), .03, 0, .10, .6), material('弧顶_半透明', (.86, .92, .96), .28, 0, .42), material('地面_浅绿地坪', (.30, .60, .47), .32),
                                                              material('混凝土', (.50, .49, .46), .9), material('密封胶条', (.03, .03, .03), .8), material('门垫_红', (.38, .05, .05), .95), material('遮阳帘_白', (.90, .85, .74), .9, 0, .88), material('种植槽_端盖', (.74, .73, .68), .4))
    bays = [-HX+BAY*i for i in range(BAYS+1)]; S, D, V = Mesh(), Mesh(), Mesh()
    # ---- 骨架：立柱、檐沟、弧拱、檩条、拉杆
    for i, x in enumerate(bays):
        for y in (-HY, HY):
            S.box(x-.03, x+.03, y-.03, y+.03, 0, EAVE)
        if i % 4 == 0 and 0 < i < BAYS:                        # 中柱 8 m 一根，正好落在草莓架之间的走道里
            S.box(x-.035, x+.035, -.035, .035, 0, EAVE-.09)
        if i % 2 == 0 and 0 < i < BAYS:                        # 每 4 m 一道格构桁架
            z0, z1 = EAVE-.47, EAVE-.13
            for z in (z0, z1):
                S.box(x-.02, x+.02, -HY+.03, -.036, z-.02, z+.02); S.box(x-.02, x+.02, .036, HY-.03, z-.02, z+.02); S.box(x-.02, x+.02, -.036, .036, z-.02, z+.02) if i % 4 else None
            for q in (-1, 1):
                w = np.linspace(.06, HY-.05, 9)
                for k in range(8):
                    S.rod([(x, q*w[k], z0 if k % 2 else z1), (x, q*w[k+1], z1 if k % 2 else z0)], .010, 0, 6)
            for sd in (-1, 1):                                 # 两边收拢的遮阳帘
                drape(D, x+sd*.17)
        for y0 in (-SPAN, 0):
            S.rod([(x, y, z) for y, z in arch(y0, 17)], .024)
    for y0 in (-SPAN, 0):
        for y, z in arch(y0, 9)[1:-1]:
            S.rod([(-HX, y, z-.036), (HX, y, z-.036)], .012, 0, 6)
        ridge = y0+SPAN/2                                      # 南坡天窗：贴着屋脊，抬高 5 cm，两头各空一个开间
        s = [(y, top(y)+.060) for y in np.linspace(ridge-1.10, ridge, 7)]; x0, x1 = -HX+BAY, HX-BAY
        for (ya, za), (yb, zb) in zip(s, s[1:]):
            V.quad([(x0, ya, za), (x1, ya, za), (x1, yb, zb), (x0, yb, zb)], 0, True)
        for y, z in (s[0], s[3], s[-1]):
            V.box(x0, x1, y-.015, y+.015, z-.034, z-.004, 1)
        for k in range(2*BAYS-3):
            V.rod([(x0+k*BAY/2, y, z-.016) for y, z in s], .010, 1, 5)
    for y in (-HY, 0, HY):                                     # 檐沟：两边和中间
        w = .10 if y else .13; S.box(-HX-.06, HX+.06, y-w, y+w, EAVE-.012, EAVE); S.box(-HX-.06, HX+.06, y-w, y-w+.006, EAVE, EAVE+.11); S.box(-HX-.06, HX+.06, y+w-.006, y+w, EAVE, EAVE+.11)
        for x in (-HX-.06, HX+.054):
            S.box(x, x+.006, y-w+.006, y+w-.006, EAVE, EAVE+.11)
        S.box(-HX, HX, y-.03, y+.03, EAVE-.09, EAVE-.012)
        if y:                                                  # 落水管贴在外侧
            for x in (-HX+2, HX-2):
                q = y+math.copysign(.075, y); S.rod([(x, q, .06), (x, q, EAVE-.01)], .03, 1, 10); [S.box(x-.036, x+.036, min(y+math.copysign(.03, y), q), max(y+math.copysign(.03, y), q), z, z+.02, 1) for z in (.8, 2.3)]
    # ---- 墙：下槛、2.1 m 横档、竖挺和玻璃
    G, W, A = Mesh(), Mesh(), Mesh()
    def pane(axis, at, a0, a1, z0, z1):
        """一块玻璃，四边嵌进框 8 mm，黑胶条压边。"""
        t = .003
        if axis == 'x':
            G.box(a0-.008, a1+.008, at-t, at+t, z0-.008, z1+.008)
        else:
            G.box(at-t, at+t, a0-.008, a1+.008, z0-.008, z1+.008)
    slid = 0
    for y in (-HY, HY):
        for i in range(BAYS):
            a, b = bays[i]+.03, bays[i+1]-.03; c = (a+b)/2; S.box(a, b, y-.025, y+.025, 0, SILL, 1); S.box(a, b, y-.025, y+.025, RAIL, RAIL+.05); S.box(c-.02, c+.02, y-.02, y+.02, RAIL+.05, EAVE-.09)
            for u, v in ((a, c-.02), (c+.02, b)):
                pane('x', y, u, v, RAIL+.05, EAVE-.09)
            if i % 2:                                          # 一组白框推拉窗：外框加两扇
                slid += 1; e = .045
                S.box(a, b, y-.05, y+.05, SILL, SILL+.03, 1); S.box(a, b, y-.05, y+.05, RAIL-.03, RAIL, 1); S.box(a, a+.03, y-.05, y+.05, SILL+.03, RAIL-.03, 1); S.box(b-.03, b, y-.05, y+.05, SILL+.03, RAIL-.03, 1)
                w, h, gap = (b-a-.06)/2+.022, RAIL-SILL-.062, y > 0 and i % 6 == 1
                for k, (px, yy) in enumerate(((a+.03+w/2, y+.021), (b-.03-w/2, y-.021))):
                    F = Mesh(); F.box(-w/2, w/2, -.015, .015, 0, e, 0); F.box(-w/2, w/2, -.015, .015, h-e, h, 0); F.box(-w/2, -w/2+e, -.015, .015, e, h-e, 0); F.box(w/2-e, w/2, -.015, .015, e, h-e, 0); F.box(-w/2+e-.006, w/2-e+.006, -.003, .003, e-.006, h-e+.006, 1)
                    o = F.object(f"WS_{'北' if y > 0 else '南'}墙推拉窗_{i//2+1:02d}_{'外' if k == 0 else '内'}扇", [white, glass], C['门窗扇'], SEEN+'；'+INSIDE+'：下排隔一个开间是一组白框推拉窗', '中高', '哪几扇开着为推定；南墙按北墙做'); o.location = (px-(.72*w if gap and k else 0), yy, SILL+.031); o['开法'] = '沿 X 平移，最多一扇宽'
            else:
                S.box(c-.02, c+.02, y-.02, y+.02, SILL, RAIL); pane('x', y, a, c-.02, SILL, RAIL); pane('x', y, c+.02, b, SILL, RAIL)
    d0, d1, dz = DOOR[0]-DOOR[1], DOOR[0]+DOOR[1], DOOR[2]
    for x in (-HX, HX):
        east = x > 0; posts = [-3.2, -2.15, -1.05, 0., 1.05, 2.15, 3.2]
        if east:                                               # 门洞两侧立柱代替原来的竖挺
            posts = [-3.2, -2.15, -1.3, d0-.03, d1+.03, 2.15, 3.2]
        ys = [-HY]+posts+[HY]
        for y in posts:
            S.box(x-.03, x+.03, y-.03, y+.03, 0, EAVE-.09)
        S.box(x-.03, x+.03, -HY+.03, HY-.03, EAVE-.09, EAVE-.012)
        for p, q in zip(ys, ys[1:]):
            a, b = p+.03, q-.03; gate = east and abs((a+b)/2-DOOR[0]) < .1; r = dz if gate else RAIL
            if not gate:
                S.box(x-.025, x+.025, a, b, 0, SILL, 1); pane('y', x, a, b, SILL, RAIL)
            S.box(x-.025, x+.025, a, b, r, r+.05, 1); pane('y', x, a, b, r+.05, EAVE-.09)
        for y0 in (-SPAN, 0):                                  # 山墙弧形部分
            s = arch(y0, 25); s = s[1:-1]
            for (ya, za), (yb, zb) in zip(s, s[1:]):
                G.quad([(x, ya, EAVE+.0), (x, yb, EAVE+.0), (x, yb, zb-.015), (x, ya, za-.015)])
            for y in [q for q in posts if y0+.3 < q < y0+SPAN-.3]:      # 山墙竖挺对着下面的立柱
                S.box(x-.018, x+.018, y-.018, y+.018, EAVE-.0, top(y)-.01, 1)
    for x0 in (-HX, HX-BAY):                                  # 两端开间的交叉钢索，照片里看得到
        for y in (-HY+.034, HY-.034):
            for p, q in ((0, 1), (1, 0)):
                S.rod([(x0+.02+p*(BAY-.04), y-math.copysign(.009*p, y), .20), (x0+.02+q*(BAY-.04), y-math.copysign(.009*p, y), EAVE-.14)], .004, 0, 6)
    # ---- 弧顶：一整张薄板，两头各出 3 cm
    for y0 in (-SPAN, 0):
        o, u = arch(y0, 25, .034), arch(y0, 25, .028); xs = [-HX-.03]+bays[1:-1]+[HX+.03]
        for x0, x1 in zip(xs, xs[1:]):
            for i in range(1, 23):
                A.quad([(x0, *o[i]), (x1, *o[i]), (x1, *o[i+1]), (x0, *o[i+1])], 0, True)
        for i in (1, 23):                                      # 下边的压条，连到檐沟
            y, z = o[i]; S.box(-HX-.03, HX+.03, y-.012, y+.012, z-.04, z+.006, 1)
    for x in bays:                                             # 压膜线，在拱外面
        for y0 in (-SPAN, 0):
            S.rod([(x, y, z) for y, z in arch(y0, 17, .040)[1:-1]], .006, 1, 5)
    S.object('WS_骨架', [steel, white], C['骨架'], f'{SEEN}：两跨弧顶、24 个开间；{INSIDE}：镀锌立柱、横档、格构桁架、交叉钢索', '中高', '檐口 3.1 m、横档 1.7 m、矢高 0.85 m 由照片反算，误差约 0.15 m；杆件粗细、中柱间距为推定')
    D.object('WS_遮阳帘', [cloth, steel], C['遮阳帘'], INSIDE+'：桁架两边收拢的白色遮阳帘', '中高', '帘子的收放机构没有做'); V.object('WS_屋脊天窗', [film, white], C['弧顶'], SEEN+'：每跨南坡贴着屋脊一条通长天窗', '中高', '抬高量为推定，做成关着的')
    G.object('WS_四面玻璃', [glass], C['玻璃'], INSIDE+'；用户 2026-12-31 定四面玻璃', '中高', '两端山墙的分格为推定')
    A.object('WS_弧顶板', [film], C['弧顶'], SEEN+'；用户 2026-12-31 定半透明', '中高', '航拍里有不规则的反光皱纹，像塑料薄膜，没有近照确认')
    # ---- 推拉门：挂在外侧轨道上
    ctl = bpy.data.objects.new('WS_门_控制', None); ctl.empty_display_size = .3; ctl.location = (HX+.3, DOOR[0], dz+.3); C['门窗扇'].objects.link(ctl); ctl['开度'] = 0.; ctl.id_properties_ui('开度').update(min=0., max=1., description='0 关，1 全开'); T = Mesh(); xd = HX+.062
    T.box(HX+.03, HX+.10, d0-DOOR[1]-.05, d1+DOOR[1]+.05, dz+.005, dz+.06, 0); T.box(HX+.03, HX+.05, d0-DOOR[1]-.05, d1+DOOR[1]+.05, dz-.045, dz+.005, 0); T.object('WS_门_上轨', [white], C['骨架'], '推定', '低', '门没有拍到，形式为推定')
    for k, sg in (('南扇', -1), ('北扇', 1)):
        F = Mesh(); w, e, h = DOOR[1], .045, dz-.02; F.box(-.016, .016, -w/2, w/2, 0, .12, 0); F.box(-.016, .016, -w/2, w/2, h-e, h-.005, 0)
        for y in (-w/2, w/2-e):
            F.box(-.016, .016, y, y+e, .12, h-e, 0)
        F.box(-.016, .016, -w/2+e, w/2-e, 1.0, 1.0+e, 0); F.box(-.003, .003, -w/2+e-.006, w/2-e+.006, .12-.006, 1.006, 1); F.box(-.003, .003, -w/2+e-.006, w/2-e+.006, 1.0+e-.006, h-e+.006, 1)
        y = -sg*(w/2-e/2); F.box(.016, .036, y-.012, y+.012, .92, .94, 2); F.box(.016, .036, y-.012, y+.012, 1.16, 1.18, 2); F.box(.036, .050, y-.012, y+.012, .90, 1.20, 2)
        for y in (-w/2+.12, w/2-.12):                          # 吊轮，挂进上轨
            F.box(-.008, .008, y-.03, y+.03, h-.005, h+.035, 2)
        o = F.object('WS_门_'+k, [white, glass, steel], C['门窗扇'], SEEN+'：东端有一块红垫子，推测门在这里；用户 2026-12-31 同意', '低', '门没有拍到，位置和形式为推定'); base = DOOR[0]+sg*w/2; o.location = (xd+.012, base, .012); o['开法'] = '沿 Y 平移；改 WS_门_控制 的“开度”'
        dr = o.driver_add('location', 1).driver; v = dr.variables.new(); v.name = 'k'; v.targets[0].id, v.targets[0].data_path = ctl, '["开度"]'; dr.expression = f'{base:.4f}+k*{sg*(w-.03):.4f}'
    # ---- 地面
    B = Mesh(); B.box(-HX+.05, HX-.05, -HY+.05, HY-.05, -.10, 0, 0); r = .12
    for q in ((-HX-r, HX+r, -HY-r, -HY+.05), (-HX-r, HX+r, HY-.05, HY+r), (-HX-r, -HX+.05, -HY+.05, HY-.05), (HX-.05, HX+r, -HY+.05, HY-.05)):
        B.box(*q, -.10, -.0, 1)
    B.object('WS_地面', [green, concrete], C['地面'], INSIDE+'：浅绿色地坪', '高', '地坪厚度和四周基座为推定'); P = Mesh(); P.box(HX+.16, HX+.76, DOOR[0]-.75, DOOR[0]+.75, -.10, -.085, 0); P.object('WS_门垫', [red], C['地面'], SEEN, '中高', '像红色地垫，没有近照')
    # ---- 草莓架
    with bpy.data.libraries.load(str(ROOT/'models/crops/assets/StrawberryRack.blend'), link=False) as (a, b):
        b.collections = ['NZ_草莓架_LOD0', 'NZ_草莓架_LOD1']
    caps = []
    for c in b.collections:                                    # 端盖只留在每排两头，另外摆
        c.asset_clear(); o = next(o for o in c.objects if o.name.endswith('端盖')); c.objects.unlink(o); caps.append(o.data); bpy.data.objects.remove(o)
    for lod, k in enumerate(('草莓架_近景', '草莓架_远景')):
        me = caps[lod]; V3 = np.array([v.co for v in me.vertices]); E = Mesh()
        for r, x in enumerate(RACKS):
            for i in range(LONG):
                o = bpy.data.objects.new(f'WS_草莓架_{r+1:02d}排_{i+1}_LOD{lod}', None); o.instance_type, o.instance_collection, o.empty_display_size = 'COLLECTION', b.collections[lod], .1; o.location, o.rotation_euler = (x, 2*(i-(LONG-1)/2), 0), (0, 0, math.pi/2+math.pi*((i+r) % 2)); C[k].objects.link(o)
                o['依据'], o['可信度'], o['未核实'] = INSIDE+'：架子朝着长边的墙横着摆', '中高', '排数、每排长度为推定；实景里还种芹菜、生菜、番茄等，按用户要求都摆草莓'
            for p in me.polygons:                              # 端盖：把 ±1 m 处的移到一排的两头，再转 90 度
                q = V3[list(p.vertices)].copy(); q[:, 0] += np.sign(q[:, 0].mean())*(LONG-1); E.quad(np.stack([x-q[:, 1], q[:, 0], q[:, 2]], 1))
        E.object(f'WS_草莓架_端盖_LOD{lod}', [plastic], C[k], INSIDE+'：种植槽两头有白色端盖和排水嘴', '高', '排水管没有做')
    for l in list(bpy.data.libraries):
        bpy.data.libraries.remove(l)
    vl = bpy.context.view_layer.layer_collection.children['温室'].children; vl['温室_草莓架_近景'].exclude = True
    sc['版本'], sc['放置'] = '温室 0.1.1', json.dumps(PLACE, ensure_ascii=False); root.asset_mark(); root.asset_data.description = '教学楼南楼屋顶温室，48 × 8.6 m；草莓架默认显示远景版'
    bpy.data.orphans_purge(do_recursive=True); PACK.mkdir(parents=True, exist_ok=True); path = PACK/'Greenhouse_0_1_1.blend'; bpy.ops.wm.save_as_mainfile(filepath=str(path), compress=True)
    bpy.ops.object.select_all(action='DESELECT'); shell = [o for k in ('骨架', '玻璃', '弧顶', '遮阳帘', '门窗扇', '地面') for o in C[k].objects]
    for o in shell:
        o.select_set(True)
    bpy.ops.export_scene.gltf(filepath=str(PACK/'Greenhouse_Shell.glb'), use_selection=True, export_extras=True, export_animations=False)
    (PACK/'placement.json').write_text(json.dumps({'放置': PLACE, '草莓架': [[round(v, 3) for v in o.location]+[round(o.rotation_euler.z, 4)] for o in C['草莓架_远景'].objects if o.type == 'EMPTY']}, ensure_ascii=False, indent=1)+'\n', encoding='utf-8')
    print('SAVED', path.name, round(path.stat().st_size/1e6, 2), 'MB；外壳', len(shell), '个对象', sum(sum(len(p.vertices)-2 for p in o.data.polygons) for o in shell if o.type == 'MESH'), '三角面；草莓架', len(RACKS)*LONG, '段')


if __name__ == '__main__':
    build()
