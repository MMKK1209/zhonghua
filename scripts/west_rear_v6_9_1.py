"""V6.9.1, second part: rear door of the west stepped classroom on 1F. Called by stream_v6_9_1.py.

The first-floor plate draws a double door, a lobby and four steps in the south-east corner of that room, like the pair on the
east side. The model had closed the corridor wall there. Plan pixels (507-550, 734-766), read with
x = .48+(px-394.5)*9.6/130.4, y = 20.70+(938.5-py)*9.6/130.4. Wall thickness, finishes, door and heights follow the east room.
"""
from math import pi
from pathlib import Path
import sys

import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stream_v6 import TURN
from stream_v6_8_1 import unfold
from stream_v6_8_7 import Boxes, reproject
from stream_v6_8_9 import Parts

Z = 4.162                                                     # finished floor of 1F
LOW, HIGH = 33.568, 35.54                                     # lobby between these wall faces, y
BACK = 35.73                                                  # classroom face of the new cross wall
ROOM, LOBBY, HALL = 8.80, 8.99, 11.876                        # door wall faces and corridor wall face, x
INNER = 11.686                                                # classroom face of the corridor wall
RISERS = [10.395, 10.69, 10.985, 11.28]                       # x of the four risers, 0.12 m each
DOOR, HALF = 34.585, .589                                     # door centre and half opening, y
HEAD, TOP = 7.01, 8.79                                        # wall opening head and slab
WALL, PAINT, METAL = 'ST_涂料_墙体', 'ST_涂料_白色平整饰面', 'ST_涂料_白色喷涂铝'
BASE, GAP, TILE = 'ST_石材_炭灰石材踢脚', 'ST_专项_内凹阴缝', 'ST_石材_灰色横贴墙砖'
FLOOR = 'ST_水磨石_中庭细粒地坪'
SOURCE = '一层平面 zhzx_yuhua_stream.jpg：西侧阶梯教室东南角画双开门、前室和四级台阶'
SURE, OPEN = '位置按平面，做法照东侧阶梯教室后门', '踏步尺寸、饰面、门型和顶面高度没有照片'
KEY = 'ST_1F_D168'
LAMP = 'ST_1F_W阶梯教室_长条灯_04'


def remove(name, tag, picks, note):
    """Cut plan rectangles out of boxes. picks: (test on lo and hi, rectangle), each must hit something."""
    e = Boxes(bpy.data.objects[name])
    total = 0
    for test, rect in picks:
        hit = 0
        for c in e.boxes():
            if test(c['lo'], c['hi']):
                assert c['box'], (name, tuple(c['lo']))
                hit += e.cut(c, rect) is not None
        assert hit, (name, rect)
        total += hit
    e.bm.normal_update()
    assert all(k.is_manifold and k.is_contiguous for k in e.bm.edges), name
    e.bm.to_mesh(e.m)
    e.bm.free()
    reproject(e.m)
    e.m.calc_loop_triangles()
    unfold(e.m)
    e.m.update()
    o = e.o
    o[tag] = '；'.join(filter(None, (o.get(tag), note)))
    return [name, total]


def make(P, name, near, tag):
    col = bpy.data.objects[near].users_collection[0]
    o = P.make(name, col, (10.3, 34.6, Z), SURE, OPEN, SOURCE)
    del o['V6.8.9 复核']
    o[tag] = '新建'
    o.data.name = 'ME_'+name[3:]
    o['旧名'] = 'GEO-V6.7 1F '+name[6:].replace('_', ' | ')          # earlier style, so that the inherited checks include it
    return name


def coat(P, layers, along, face, side, a, b, floor, top, corner=0.):
    """One straight strip of wall finish. along 0: runs in x at y = face. side: +1 or -1, the way it faces."""
    for mat, t, u, v, reach in layers:
        w = sorted((face, face+side*t))
        z0, z1 = floor+u, top if v is None else floor+v
        r = (a, b+corner*reach, *w) if along == 0 else (*w, a, b)
        P.box(mat, *r, z0, z1)


LOBBY_COAT = [(BASE, .016, 0., .102, .016), (GAP, .005, .102, .11, .005), (PAINT, .003, .11, None, .003)]
ROOM_COAT = [(TILE, .012, 0., 1.3, 0.), (PAINT, .009, 1.3, None, 0.)]


def fabric(tag, log):
    up = Z+.48
    lobby = ((ROOM, LOW), (INNER, BACK))
    band = lambda lo, hi: lo.y < LOW+.02 and hi.y > BACK
    log += [
        remove('ST_1F_补墙与墙端封口', tag, [(lambda lo, hi: abs(lo.x-INNER) < .003 and abs(hi.x-HALL) < .003 and band(lo, hi),
               ((INNER-.05, LOW), (HALL+.05, HIGH)))], '西侧阶梯教室后门前室开口'),
        remove('ST_1F_公共走廊_墙面与踢脚', tag, [(lambda lo, hi: abs(lo.x-HALL) < .003 and hi.x < HALL+.03 and band(lo, hi),
               ((HALL-.05, LOW), (HALL+.05, HIGH)))], '西侧阶梯教室后门前室开口'),
        remove('ST_1F_W阶梯教室_墙面与墙裙', tag, [
            (lambda lo, hi: abs(hi.x-INNER) < .003 and hi.x-lo.x < .02 and band(lo, hi), ((INNER-.05, LOW-.05), (INNER+.05, BACK))),
            (lambda lo, hi: abs(lo.y-LOW) < .003 and hi.y-lo.y < .02 and hi.x > INNER-.01, ((ROOM, LOW-.05), (INNER+.05, LOW+.05)))],
            '前室范围内的旧饰面移除'),
        remove('ST_1F_W阶梯教室_地面', tag, [(lambda lo, hi: hi.x > INNER-.01 and band(lo, hi), lobby)], '前室范围改为台阶'),
        remove('ST_1F_W阶梯教室_板底饰面', tag, [(lambda lo, hi: hi.x > INNER-.01 and band(lo, hi), lobby)], '前室范围改用走廊板底'),
        remove('ST_1F_W阶梯教室_白色格栅吊顶', tag, [
            (lambda lo, hi: hi.x-lo.x < .06 and hi.x > ROOM and hi.x < INNER and lo.y < LOW+.02, ((ROOM-.02, LOW-.05), (INNER, BACK+.012))),
            (lambda lo, hi: hi.y-lo.y < .05 and LOW < lo.y < BACK and hi.x > ROOM, ((ROOM-.03, LOW), (INNER, BACK)))],
            '格栅止于前室墙面')]

    P = Parts()
    P.box(WALL, ROOM, INNER, HIGH, BACK, Z-.012, TOP)
    P.box(WALL, ROOM, LOBBY, LOW, DOOR-HALF, Z-.012, TOP)
    P.box(WALL, ROOM, LOBBY, DOOR+HALF, HIGH, Z-.012, TOP)
    P.box(WALL, ROOM, LOBBY, DOOR-HALF, DOOR+HALF, HEAD, TOP)
    new = [make(P, 'ST_1F_W阶梯教室后门_墙体', 'ST_1F_西侧及西内区隔墙', tag)]

    P = Parts()
    x = [LOBBY, *RISERS, HALL]
    for i, (a, b) in enumerate(zip(x, x[1:])):
        P.box(FLOOR, a, b, LOW, HIGH, Z-.012, up-.12*i)
    new.append(make(P, 'ST_1F_W阶梯教室后门_地面与台阶', 'ST_1F_公共走廊_地面', tag))

    P = Parts()
    top = 8.768
    for face, side in ((LOW, 1), (HIGH, -1)):
        for i, (a, b) in enumerate(zip(x, x[1:])):
            coat(P, LOBBY_COAT, 0, face, side, a, b, up-.12*i, top, corner=i == 4)
    a, b = DOOR-HALF-.045, DOOR+HALF+.045                     # finishes stop behind the casing, as in the east room
    coat(P, LOBBY_COAT, 1, LOBBY, 1, LOW, a, up, top)
    coat(P, LOBBY_COAT, 1, LOBBY, 1, b, HIGH, up, top)
    P.box(PAINT, LOBBY, LOBBY+.003, a, b, HEAD+.037, top)
    new.append(make(P, 'ST_1F_W阶梯教室后门_前室墙面与踢脚', 'ST_1F_公共走廊_墙面与踢脚', tag))

    P = Parts()
    coat(P, ROOM_COAT, 1, ROOM, -1, LOW, a, up, top)
    coat(P, ROOM_COAT, 1, ROOM, -1, b, BACK, up, top)
    P.box(PAINT, ROOM-.009, ROOM, a, b, HEAD+.037, top)
    for mat, t, u, v, _ in ROOM_COAT:
        P.box(mat, ROOM-t, INNER, BACK, BACK+t, up+u, top if v is None else up+v)
    new.append(make(P, 'ST_1F_W阶梯教室后门_教室侧墙面与墙裙', 'ST_1F_W阶梯教室_墙面与墙裙', tag))

    P = Parts()                                               # corridor boards, joints on the corridor's 2.4 x 1.2 m grid
    P.box(PAINT, LOBBY, HALL, LOW, HIGH, 8.772, TOP)
    for a, b in ((LOBBY, 9.598), (9.602, HALL)):
        for c, d in ((LOW, 33.598), (33.602, 34.798), (34.802, HIGH)):
            P.box(METAL, a, b, c, d, 8.768, 8.772)
    new.append(make(P, 'ST_1F_W阶梯教室后门_前室板底', 'ST_1F_公共走廊_板底饰面', tag))

    bpy.data.objects.remove(bpy.data.objects[LAMP])           # hung where the lobby now is
    return new


def door(tag):
    """The east rear door, turned half round. Meshes stay shared, drivers follow the new casing."""
    old = 'ST_1F_D161'
    assert not [o for o in bpy.data.objects if o.name.startswith(KEY)], KEY
    parts = [o for o in bpy.data.objects if o.name.startswith(old+'_')]
    home = bpy.data.objects[old+'_门套'].users_collection[0]
    above = next(c for c in bpy.data.collections if home.name in c.children)
    col = bpy.data.collections.new(home.name.replace('D161', 'D168'))
    above.children.link(col)
    twin = {}
    for o in parts:
        q = twin[o] = o.copy()
        q.name = o.name.replace(old, KEY)
        assert q.name == o.name.replace(old, KEY)
        if 'V6.9 复核' in q.keys():
            del q['V6.9 复核']
        if '旧名' in q.keys():
            q['旧名'] = q['旧名'].replace('D161', 'D168')
            assert 'D168' in q['旧名'], q.name
        q['依据'], q['可信度'], q['未核实'], q[tag] = SOURCE, SURE, '开启方向按平面，五金和门型未核实', '新建'
        col.objects.link(q)
    frame = TURN.to_4x4()@Matrix.Translation((-70, 50, 0))
    centre = bpy.data.objects[old+'_门套'].matrix_world.translation
    c = frame.inverted()@centre
    move = frame@Matrix.Translation(((ROOM+LOBBY)/2, DOOR, 0))@Matrix.Rotation(pi, 4, 'Z')@Matrix.Translation((-67.658, -c.y, 0))@frame.inverted()
    for o, q in twin.items():
        if o.parent in twin:
            q.parent = twin[o.parent]
            q.matrix_parent_inverse = o.matrix_parent_inverse.copy()
        else:
            assert o.parent is None, o.name
            q.matrix_world = move@o.matrix_world
        for d in q.animation_data.drivers if q.animation_data else ():
            for v in d.driver.variables:
                for t in v.targets:
                    if t.id in twin:
                        t.id = twin[t.id]
            d.driver.expression = d.driver.expression
    return [q.name for q in twin.values()]


def build(tag):
    cuts = []
    new = fabric(tag, cuts)
    new += door(tag)
    bpy.context.view_layer.update()
    return dict(cut=cuts, new=new, removed=[LAMP])
