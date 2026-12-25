"""教学楼单体 0.2.2：从 0.2.1 增量，样板间桌椅北移，南楼一层饮水间门前加两级台阶、室内地面抬高，全楼的米灰水磨石地面改成样板间样式。

blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P scripts/teaching_0_2_2.py [-- 输出.blend]

用户 2026-12-25 要求并同意的计划：
1 高三(4)班靠南窗的第 4 组往北移，让最南一列的桌椅有三分之二到四分之三不被前门墙角挡住；第 2、3 组匀开，第 1 组不动。
2 南楼一层厕所西侧朝南的房间实际是饮水间，门前有两级台阶，进门再高一点。只改一层这一间，室内留空。台阶和门槛贴白色瓷砖。
4 各层卫生间、清洁间、饮水机间和这间饮水间的室内地面用灰色地砖。
3 同一种米灰水磨石的地面全部改成样板间的浅灰水磨石加 1 m 分格。格线画在材质里，与样板间的分格缝对齐；楼梯踏步只换材质，不画格线。栏杆边的深色边带不变。
没有拍到这扇门的照片，台阶尺寸和材质都是推定。尺寸在 teaching_plan_0_2_2.py。
"""
import json
from pathlib import Path
import sys

import bpy
import numpy as np
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
import teaching_0_2_1 as Y
import teaching_plan_0_2_2 as Q
from stream_v6_9_2 import Build

W, N, B, R, D = Y.W, Y.N, Y.B, Y.R, Q.D
T, F, PRE = B.T, B.F, W.PRE
ROOT = Path(__file__).resolve().parents[1]
BASE, OUT = Y.OUT, ROOT/'models/blender/Teaching_0_2_2.blend'
PREV = ROOT/'previews/Teaching_0_2_2'
VERSION, REVIEW = '0.2.2', '教学楼 0.2.2 复核'
TAG = '教学楼 '+VERSION
N.REVIEW, W.REVIEW, B.TAG, W.TAG = REVIEW, REVIEW, TAG, TAG

SAID = '用户 2026-12-25 现场说明'
WALLS = [f'JX_1F_南楼_{n}' for n in ('外廊墙砖与涂料', '墙体与柱')]
LEAVES = [f'JX_1F_{Q.DOOR}_{n}' for n in ('门扇', '门框')]
FLOOR = 'JX_1F_南楼_饮水间_台阶与地面'
MOVED = [f'{PRE}{k}_{g}{r}{s}' for g in (2, 3, 4) for k in ('课桌', '课椅') for r in range(1, 7) for s in (1, 2)]
GRID = 'JX_水磨石_浅灰_1米分格'                                   # 样板间水磨石加格线
WHITETILE, GREYTILE = 'JX_瓷砖_台阶白', 'JX_瓷砖_卫生间灰'
WET = [f'JX_{f}_{b}_卫生间等_灰色地砖' for f in B.FLOORS for b in Q.WET]
FLATS = [f'JX_{f}_楼板与地面' for f in B.FLOORS]+['JX_东墙_灰砖与镂空砖', 'JX_东墙_藕红阳台与室外斜梯', 'JX_屋面_中楼_楼梯1出屋面', 'JX_屋面_中楼_楼梯2出屋面']
STAIRS = [f'JX_{n}_梯段' for n in T.STAIRS]
STAY = [f'{PRE}{k}_1{r}{s}' for k in ('课桌', '课椅') for r in range(1, 7) for s in (1, 2)]


def seats():
    turn = W.WORLD.to_3x3()
    for name in MOVED+STAY:
        o = bpy.data.objects[name]
        o['未核实'] = f'前后间距 0.84 m 和过道 {Q.AISLE:.2f} m 按房间尺寸排'
        if name in STAY:
            continue
        g = int(name[-3])
        assert not o.parent
        o.location += turn@Vector((0, Q.GROUPS[g-1]-R.GROUPS[g-1], 0))
        o['依据'] = f'{SAID}；'+o['依据']
        o['版本'], o[REVIEW] = TAG, '第 4 组北移 0.36 m，让最南一列避开前门墙角；第 2、3 组跟着匀开'


def doorway():
    """门洞上下沿抬高，墙和饰面重做；门的网格不变，整樘上移。"""
    i = [n for n, o in enumerate(T.OPEN) if o[0] == '南楼' and o[3] == Q.RECT]
    assert len(i) == 1 and T.OPEN[i[0]][1] == 'wc'
    b, _, *rest = T.OPEN[i[0]]
    T.OPEN[i[0]] = (b, Q.KIND, *rest)
    old = B.sill

    def core(kind, k):                                        # 墙体砌到门槛石面层以下
        lo, hi = Q.sill(kind, k, old)
        return (lo-Q.PLATE, hi) if kind == Q.KIND and k == 0 else (lo, hi)
    B.sill = core
    N.WHY['now'] = '饮水间门洞随室内地面抬高 0.35 m'
    B.walls(0, {})
    B.sill = lambda kind, k: Q.sill(kind, k, old)
    assert sorted(N.CHANGED) == sorted(WALLS) and not N.ADDED and not N.REMOVED, (N.CHANGED, N.ADDED, N.REMOVED)
    for name in LEAVES:
        o = bpy.data.objects[name]
        assert not o.parent
        o.location.z += Q.RISE
        o['依据'] = f'{SAID}；'+o['依据']
        o['未核实'] = '没有照片，样式照同类门推；门随地面抬高 0.35 m，高度为推定；五金为简化件'
        o['版本'], o[REVIEW] = TAG, '饮水间门整樘抬高 0.35 m，样式、大小和开向不变'


def square(name, a, b, mortar, rough, note):
    """照外廊墙砖的节点，换成白色方砖。"""
    m = bpy.data.materials[B.TILE].copy()
    m.name = name
    assert m.name == name
    q = next(n for n in m.node_tree.nodes if n.type == 'TEX_BRICK')
    for k, v in (('Brick Width', Q.TILE), ('Row Height', Q.TILE), ('Mortar Size', Q.GROUT/2), ('Color1', (*a, 1)), ('Color2', (*b, 1)), ('Mortar', (*mortar, 1))):
        q.inputs[k].default_value = v
    next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED').inputs['Roughness'].default_value = rough
    m.diffuse_color, m.roughness = (*a, 1), rough
    m['依据'], m['未核实'] = note, '砖 0.30 × 0.30 m、缝宽、深浅和光泽为推定，没有引擎贴图'


def lay(o, x0, x1):
    """瓷砖排版：左右居中，踏面从第一级外沿起，踢面从每级上沿往下。"""
    me, A = o.data, W.WORLD.inverted()@o.matrix_world
    uv, k = me.uv_layers[B.V.UV].data, [m.name for m in me.materials].index(WHITETILE)
    turn = A.to_3x3()
    for f in me.polygons:
        if f.material_index != k:
            continue
        n, top = turn@f.normal, max((A@me.vertices[i].co).z for i in f.vertices)
        for l in f.loop_indices:
            q = A@me.vertices[me.loops[l].vertex_index].co
            s = q.y-Q.FOOT if abs(n.x) > .9 else q.x-(x0+x1)/2+Q.TILE/2
            uv[l].uv = s/B.V.PITCH, (q.y-Q.FOOT if abs(n.z) > .9 else q.z-top)/B.V.PITCH


def steps():
    (y0, z1), (y1, z2) = Q.STEPS
    x0, x1, d0, d1 = Q.RECT
    a, b = D.trims(Q.RECT, 'x', -1)
    low, high = (*Q.RECESS[:2], y0, y1), (*Q.RECESS[:2], y1, d0)
    g = B.Grid(0, [low, high, Q.ROOM])
    ring = g.mask([g.grow(r) for r in g.walls+g.cols+g.ext+g.open]) & (g.own == 0)           # 墙砖和涂料占去的一圈
    square(WHITETILE, (.80, .80, .79), (.77, .77, .765), (.42, .42, .41), .22, '用户 2026-12-25 指定白色瓷砖')
    square(GREYTILE, (.30, .30, .305), (.28, .28, .285), (.13, .13, .13), .45, '用户 2026-12-25 指定灰色地砖')
    P, span = Build(), []
    for area, top in ((low, z1), (high, z2)):
        for r in g.rects(g.mask([area]) & g.out & ~ring):
            P.box(WHITETILE, *r, F[0], F[0]+top)
            if top == z1:
                span += r[:2]
    for r in g.rects(g.mask([Q.ROOM]) & g.room):
        P.box(GREYTILE, *r, F[0], F[0]+Q.RISE)
    face = d0-B.SKIN
    P.box(WHITETILE, x0-a, x1+b, face-.022, face, F[0]+z2, F[0]+Q.RISE)                        # 门槛，宽度同黑框
    P.box(WHITETILE, x0, x1, face, round(d1, 4), F[0]+Q.RISE-Q.PLATE, F[0]+Q.RISE)
    N.WHY['now'] = '新增，门前两级台阶、门槛和抬高的室内地面'
    o = B.make(P, FLOOR, '楼板', (-34.5, 10., F[0]), '两级台阶、室内比外廊高、用途是饮水间，由用户说明；进门再高一点的做法和白色瓷砖由用户选定',
               '没有照片：每级高 0.15 m、下级踏面 0.30 m、门槛高 0.05 m 和瓷砖规格都是推定；图纸画的是无障碍厕所；室内饮水设备没有做', f'{SAID}；{B.PLAN}')
    o['类别'] = '饮水间'
    lay(o, min(span), max(span))
    plan(o)


def plan(o):
    """灰砖朝上的面按楼的坐标铺，砖缝在整 0.30 m 处。"""
    me, A = o.data, W.WORLD.inverted()@o.matrix_world
    uv, k = me.uv_layers[B.V.UV].data, [m.name for m in me.materials].index(GREYTILE)
    for f in me.polygons:
        if f.material_index == k and f.normal.z > .9:
            for l in f.loop_indices:
                q = A@me.vertices[me.loops[l].vertex_index].co
                uv[l].uv = q.x/B.V.PITCH, q.y/B.V.PITCH


def wet():
    """从每间门内的一点漫开，碰到墙、柱和门洞为止。"""
    N.WHY['now'] = '新增，地面改用灰色地砖'
    area = {}
    for k in range(5):
        g = B.Grid(k)
        for b, rooms in Q.WET.items():
            P, seen = Build(), np.zeros_like(g.room)
            for name, at in rooms.items():
                m = np.zeros_like(g.room)
                m[g.cell(*at)] = True
                assert (m & g.room).any() and not (m & seen).any(), (k, b, name)
                while True:
                    q = m.copy()
                    q[1:] |= m[:-1]
                    q[:-1] |= m[1:]
                    q[:, 1:] |= m[:, :-1]
                    q[:, :-1] |= m[:, 1:]
                    q &= g.room
                    if (q == m).all():
                        break
                    m = q
                seen |= m
                area[f'{k+1}F {b} {name}'] = round(float((np.outer(np.diff(g.xs), np.diff(g.ys))*m).sum()), 2)
            for r in g.rects(seen):
                P.box(GREYTILE, *r, F[k], F[k]+Q.WET_T)
            o = B.make(P, f'JX_{B.FLOORS[k]}_{b}_卫生间等_灰色地砖', '楼板', (*B.ZONES[b], F[k]), '用户 2026-12-25 指定灰色地砖；房间位置按一层平面'+('' if k == 0 else '，各层照搬'),
                       '没有照片：砖 0.30 × 0.30 m 和深浅为推定；没有做地漏、找坡和洁具；面层厚 4 mm 是为了盖在原楼板上', f'用户 2026-12-25 要求；{B.PLAN}')
            o['类别'] = '、'.join(rooms)
            plan(o)
    return area


def terrazzo():
    """样板间的水磨石加格线：贴图坐标按米算，离整数不到 2 mm 的地方是缝。"""
    m = bpy.data.materials[W.TERRAZZO].copy()
    m.name = GRID
    assert m.name == GRID
    nt = m.node_tree
    new, link = nt.nodes.new, nt.links.new
    p = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
    scale = next(n for n in nt.nodes if n.type == 'MAPPING')
    was = p.inputs['Base Color'].links[0].from_socket
    xyz = new('ShaderNodeSeparateXYZ')
    link(scale.outputs[0], xyz.inputs[0])
    line = []
    for i in (0, 1):
        d, near = new('ShaderNodeMath'), new('ShaderNodeMath')
        d.operation, near.operation = 'PINGPONG', 'LESS_THAN'
        d.inputs[1].default_value, near.inputs[1].default_value = R.JOINT/2, .002
        link(xyz.outputs[i], d.inputs[0])
        link(d.outputs[0], near.inputs[0])
        line.append(near)
    both, mix, rough = new('ShaderNodeMath'), new('ShaderNodeMixRGB'), new('ShaderNodeMath')
    both.operation, rough.operation = 'MAXIMUM', 'MULTIPLY_ADD'
    link(line[0].outputs[0], both.inputs[0])
    link(line[1].outputs[0], both.inputs[1])
    link(both.outputs[0], mix.inputs[0])
    link(was, mix.inputs[1])
    mix.inputs[2].default_value = bpy.data.materials[W.JOINT].diffuse_color
    link(mix.outputs[0], p.inputs['Base Color'])
    r = p.inputs['Roughness'].default_value
    link(both.outputs[0], rough.inputs[0])
    rough.inputs[1].default_value, rough.inputs[2].default_value = .7-r, r
    link(rough.outputs[0], p.inputs['Roughness'])
    m['依据'], m['未核实'] = f'{W.NEWS}；用户 2026-12-25 要求全楼同材质地面用样板间样式', '石子、颜色和 1 m 分格照样板间；程序纹理，没有引擎贴图'
    return m


def align(o):
    """朝上的面按楼的坐标铺贴图，格线与样板间的分格缝接上。"""
    me, A = o.data, W.WORLD.inverted()@o.matrix_world
    uv = me.uv_layers[B.V.UV].data
    k = [i for i, m in enumerate(me.materials) if m.name == GRID]
    for f in me.polygons:
        if f.material_index in k and f.normal.z > .9:
            for l in f.loop_indices:
                q = A@me.vertices[me.loops[l].vertex_index].co
                uv[l].uv = (q.x-R.JOINT0[0])/B.V.PITCH, (q.y-R.JOINT0[1])/B.V.PITCH


def floors():
    grid, plain, old = terrazzo(), bpy.data.materials[W.TERRAZZO], bpy.data.materials[B.FLOOR]
    for names, mat, how in ((FLATS, grid, '1 m 分格与样板间对齐'), (STAIRS, plain, '踏步和梯间平台不画格线')):
        for name in names:
            o = bpy.data.objects[name]
            me = o.data
            i = [n for n, m in enumerate(me.materials) if m == old]
            assert len(i) == 1 and me.users == 1, name
            me.materials[i[0]] = mat
            if mat is grid:
                align(o)
            o['未核实'] = f'{o["未核实"]}；地面样式由用户 2026-12-25 指定，照样板间，{how}，没有逐处核对照片'
            o['版本'], o[REVIEW] = TAG, '米灰水磨石改成样板间的浅灰水磨石，'+how
    assert not old.users, old.users


def main():
    args = sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
    out = Path(args[0]).resolve() if args else OUT
    bpy.ops.wm.open_mainfile(filepath=str(BASE))
    for c in bpy.data.collections['教学楼'].children:
        B.COLL[c.name[3:]] = c
    before = {o.name for o in bpy.data.objects if o.type == 'MESH'}
    seats()
    doorway()
    steps()
    floors()
    area = wet()
    bpy.context.view_layer.update()
    now = {o.name for o in bpy.data.objects if o.type == 'MESH'}
    assert now-before == {FLOOR, *WET} and before <= now, (now-before, before-now)
    log = dict(移动=MOVED+LEAVES, 重做=sorted(WALLS), 换地面=FLATS+STAIRS, 新增=[FLOOR, *WET], 灰色地砖面积=area, 只改说明=STAY, 重算后相同=len(N.SAME), 各组南沿=Q.GROUPS, 过道=Q.AISLE)
    s = bpy.context.scene
    s.name = f'教学楼 {VERSION}'
    assert '0.2.1 |' in s['版本']
    s['版本'] = s['版本'].replace('0.2.1 |', VERSION+' |')+'；南楼一层饮水间台阶；地面改为浅灰水磨石，卫生间等用灰色地砖'
    print('LOG', json.dumps({k: len(v) if isinstance(v, list) else v for k, v in log.items()}, ensure_ascii=False), flush=True)
    if out == OUT:
        PREV.mkdir(parents=True, exist_ok=True)
        (PREV/'changes.json').write_text(json.dumps(log, ensure_ascii=False, indent=1)+'\n', encoding='utf-8')
    bpy.data.orphans_purge(do_recursive=True)
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(out), compress=True)
    print('SAVED', out, flush=True)


if __name__ == '__main__':
    main()
