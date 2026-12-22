"""V6.8.8. Library on the second floor: the north-east trapezoid wing and the bay south of it.

Incremental: reads the V6.8.7 pair, writes only STREAM_V6_8_8 and Zhonghua_Yuhua_V6_8_8.
Space only: walls, columns, floor, ceiling and openings. No furniture, lamps or services.
All plan positions are in the building frame, metres, read off stream_68.jpg with
x = .48+(px-394.5)*9.6/130.4, y = 20.70+(938.5-py)*9.6/130.4.
"""
from math import pi
from pathlib import Path
import sys

import bmesh
import bpy
from mathutils import Matrix, Vector
from mathutils.geometry import tessellate_polygon

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stream_v6_8_1 import UV, path, project, read, unfold
from stream_v6_8_7 import NEW as OLD, ROOT, STEMS, Boxes, reproject
from stream_v6 import TURN

NEW = 'V6_8_8'
OUT = ROOT/'previews'/NEW
TAG = 'V6.8.8 复核'
GROUP = 'V6.8.8 | 2F 图书馆'
LIB = 'GEO-V6.8.8 2F 图书馆 | '
OFFICE = 'GEO-V6.8.8 2F 图书馆内室 | '
SLAB, FFL, CEIL, TOP, WING = 9.15, 9.162, 12.653, 13.29, 13.10
SOURCE = ('二层平面 stream_68.jpg。马进等《教育模式与空间类型的突破》，时代建筑 2024 年第 6 期：图 10 轴测图把二层东北角'
          '标为「资料室」，正文称二层设「封闭的集中藏书和教师阅览区」。https://www.sohu.com/a/887468126_121124716')
UNKNOWN = '没有室内照片。顶面高度沿用同层辅助房间 3.491 m，墙地面材质、窗台与门头高度、内室用途均为推定。未建家具、灯具和设备'
PAINT, TERRAZZO, FIELD = 'MAT_V64_白色平整饰面', 'V6.1 | 米灰水磨石', 'MAT_V64_中庭细粒地坪'
BASE, GAP = 'V6.1 | 炭灰石材踢脚', 'V6.1 | 内凹阴缝'
GLASS, FRAME = 'V6.2 | 透明玻璃', '学习中心 | 窗框'
ROOM_COAT = [(BASE, .018, FFL, 9.263), (GAP, .006, 9.263, 9.27), (PAINT, .009, 9.27, CEIL)]
HALL_COAT = [(BASE, .016, FFL, 9.264), (GAP, .005, 9.264, 9.272), (PAINT, .003, 9.272, 13.267), (GAP, .005, 13.267, 13.288)]
DOOR_HEAD, SILL, HEAD = 11.567, FFL+.9, 11.53

# Slanted west wall of the wing: centre line and the inner face 175 mm off it.
A, B = Vector((48.2, 59.17)), Vector((56.08, 77.83))
U = (B-A).normalized()
N = Vector((U.y, -U.x))
C = .265
COL_M, COL_N = Vector((52.15, 67.61)), Vector((55.14, 74.50))-U*.10
FREE = [Vector(p) for p in ((58.09, 67.61), (67.64, 67.61), (58.09, 74.50), (67.64, 74.50))]
EAST = [Vector((77.28, 67.61)), Vector((77.28, 74.50))]
PANE = 74.795  # room side of the north glazing


def on_wall(c, s):
    """Point where the side of a turned column meets the inner face of the slanted wall."""
    return c+U*C*s+N*(.175-(c-A).dot(N))


def slant_x(y):
    p = A+N*.175
    return p.x+(y-p.y)*U.x/U.y


JAMB = COL_N+N*C+U*C
ROOM = [
    ((48.317, 47.777), ''), ((52.24, 47.777), ''), ((52.24, 48.292), ''), ((52.653, 48.292), 'door'),
    ((53.847, 48.292), ''), ((54.26, 48.292), ''), ((54.26, 47.777), ''), ((57.992, 47.777), ''),
    ((57.992, 49.21), ''), ((57.44, 49.21), ''), ((57.44, 51.55), ''), ((57.992, 51.55), ''),
    ((57.992, 58.85), ''), ((57.815, 58.85), ''), ((57.815, 59.405), ''), ((62.452, 59.405), ''),
    ((62.452, 54.402), ''), ((62.828, 54.402), 'door'), ((64.537, 54.402), ''), ((65.44, 54.402), 'door'),
    ((66.56, 54.402), ''), ((66.63, 54.402), ''), ((66.63, 55.09), 'window'), ((66.63, 56.93), ''),
    ((66.63, 57.39), ''), ((65.43, 57.39), ''), ((65.43, 59.405), ''), ((77.53, 59.405), ''),
    ((77.53, 67.345), ''), ((77.015, 67.345), ''), ((77.015, 67.875), ''), ((77.53, 67.875), ''),
    ((77.53, 74.235), ''), ((77.015, 74.235), ''), ((77.015, PANE), 'open'), ((JAMB.x, PANE), ''),
    (JAMB, ''), (COL_N+N*C-U*C, ''), (on_wall(COL_N, -1), ''), (on_wall(COL_M, 1), ''), (COL_M+N*C+U*C, ''),
    (COL_M+N*C-U*C, ''), (on_wall(COL_M, -1), ''), ((slant_x(59.38), 59.38), ''), ((48.745, 59.38), ''),
    ((48.745, 58.85), ''), ((48.317, 58.85), ''), ((48.317, 49.78), ''), ((48.745, 49.78), ''),
    ((48.745, 49.25), ''), ((48.317, 49.25), '')]
INNER = [
    ((65.103, 51.899), ''), ((73.821, 51.899), ''), ((73.821, 59.16), ''), ((70.14, 59.16), ''), ((70.14, 57.39), ''),
    ((66.82, 57.39), ''), ((66.82, 56.93), 'window'), ((66.82, 55.09), ''), ((66.82, 54.212), ''),
    ((66.56, 54.212), 'door'), ((65.44, 54.212), ''), ((65.103, 54.212), '')]
# Listed east to west, so that the finish (left of the chain) is on the corridor side.
HALL = [[((58.182, 48.102), ''), ((58.182, 47.587), ''), ((53.90, 47.587), ''), ((53.90, 48.102), ''),
         ((53.847, 48.102), 'door'), ((52.653, 48.102), ''), ((52.60, 48.102), ''), ((52.60, 47.587), ''),
         ((48.127, 47.587), ''), ((48.127, 48.102), 'end')]]


class Shell:
    """Closed prisms in the building frame, one bmesh, material by name."""

    def __init__(self):
        self.bm, self.names = bmesh.new(), []

    def prism(self, mat, ring, z0, z1):
        ring = [Vector(p).to_2d() for p in ring]
        if len(ring) > 4:  # points that only mark an opening would give zero-area triangles
            ring = [q for p, q, r in zip(ring[-1:]+ring[:-1], ring, ring[1:]+ring[:1])
                    if abs((q-p).normalized().cross((r-q).normalized())) > 1e-6]
        area = sum(p.x*q.y-q.x*p.y for p, q in zip(ring, ring[1:]+ring[:1]))
        if area < 0:
            ring.reverse()
        assert abs(area) > 1e-7 and z1-z0 > 1e-4, (mat, ring, z0, z1)
        if mat not in self.names:
            self.names.append(mat)
        slot = self.names.index(mat)
        lo = [self.bm.verts.new((p.x, p.y, z0)) for p in ring]
        hi = [self.bm.verts.new((p.x, p.y, z1)) for p in ring]
        n = len(ring)
        tris = [(0, 1, 2, 3)] if n == 4 else tessellate_polygon([[p.to_3d() for p in ring]])
        faces = [self.bm.faces.new([hi[i] for i in t]) for t in tris]
        faces += [self.bm.faces.new([lo[i] for i in reversed(t)]) for t in tris]
        faces += [self.bm.faces.new((lo[i], lo[(i+1) % n], hi[(i+1) % n], hi[i])) for i in range(n)]
        for f in faces:
            f.material_index = slot

    def box(self, mat, x0, x1, y0, y1, z0, z1):
        self.prism(mat, [(x0, y0), (x1, y0), (x1, y1), (x0, y1)], z0, z1)

    def coat(self, chain, layers, closed=True):
        """Finish on the left of a chain of wall faces, mitred at corners, broken at openings."""
        pts = [Vector(p) for p, _ in chain]
        kinds = [k for _, k in chain]
        n = len(pts)
        for mat, t, z0, z1 in layers:
            normal = []
            for i in range(n):
                d = (pts[(i+1) % n]-pts[i]).normalized()
                normal.append(Vector((-d.y, d.x)))
            def corner(i):
                """Offset of point i shared by the edges before and after it."""
                p, q = normal[i-1], normal[i]
                return pts[i]+(p+q)*t/(1+p.dot(q))
            for i in range(n if closed else n-1):
                kind = kinds[i]
                if kind == 'open':
                    continue
                spans = [(z0, z1)]
                if kind == 'door':
                    spans = [(max(z0, DOOR_HEAD), z1)]
                elif kind == 'window':
                    spans = [(z0, min(z1, SILL)), (max(z0, HEAD), z1)]
                j = (i+1) % n
                a = pts[i]+normal[i]*t if kinds[i-1] == 'open' or not closed and i == 0 else corner(i)
                b = pts[j]+normal[i]*t if kinds[j] in ('open', 'end') else corner(j)
                for u, v in spans:
                    if v-u > .001:
                        self.prism(mat, [pts[i], pts[j], b, a], u, v)

    def make(self, name, col, confidence, unknown=UNKNOWN):
        bm = self.bm
        origin = Vector((63, 57, FFL))
        for v in bm.verts:
            v.co -= origin
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        bm.normal_update()
        assert all(e.is_manifold and e.is_contiguous for e in bm.edges), name
        assert bm.calc_volume(signed=True) > 0, name
        m = bpy.data.meshes.new(name)
        bm.to_mesh(m)
        bm.free()
        for q in self.names:
            m.materials.append(bpy.data.materials[q])
        project(m)
        m.calc_loop_triangles()
        unfold(m)
        o = bpy.data.objects.new(name, m)
        o.matrix_world = TURN.to_4x4() @ Matrix.Translation(Vector((-70, 50, 0))+origin)
        col.objects.link(o)
        o['依据'], o['可信度'], o['未核实'], o[TAG] = SOURCE, confidence, unknown, '新建'
        return o


class Edit(Boxes):
    def pick(self, lo, hi, count=1):
        """Boxes that equal the given bounds within 3 mm. None matches any value."""
        out = [c for c in self.boxes() if all(
            (a is None or abs(c['lo'][i]-a) < .003) and (b is None or abs(c['hi'][i]-b) < .003)
            for i, (a, b) in enumerate(zip(lo, hi)))]
        assert len(out) == count, (self.o.name, lo, hi, [(tuple(c['lo']), tuple(c['hi'])) for c in out])
        return out

    def inside(self, lo, hi, count):
        out = [c for c in self.boxes() if all(c['lo'][i] > lo[i]-.002 and c['hi'][i] < hi[i]+.002 for i in range(3))]
        assert len(out) == count, (self.o.name, lo, hi, len(out), [(tuple(round(v, 3) for v in c['lo']),
                                   tuple(round(v, 3) for v in c['hi'])) for c in out])
        return out

    def drop(self, comps):
        for c in comps:
            self.kill(c)

    def finish(self, note):
        bm = self.bm
        bm.normal_update()
        assert all(e.is_manifold and e.is_contiguous for e in bm.edges), self.o.name
        bm.to_mesh(self.m)
        bm.free()
        reproject(self.m)
        self.m.calc_loop_triangles()
        unfold(self.m)
        self.m.update()
        self.o[TAG] = note


def openings(s):
    """Clear the saved scene: glazing that crossed the room, the classroom-style south wall and its finishes."""
    F = lambda n: Edit(s.objects[n])
    e = F('GEO-STREAM · 北面 · 斜向挑窗与垂直百叶')
    e.drop(e.inside((48.3, 59.16, 9.14), (77.6, 59.36, 13.66), 22))        # mullions
    e.drop(e.pick((48.222, 59.195, 9.15), (77.5, 59.325, 13.65)))          # glass
    for z in (9.35, 10.13, 12.84, 13.59):
        e.move(e.pick((.1, None, z), (77.5, None, z+.06))[0], 0, True, 48.222)
    e.move(e.pick((.1, None, 9.15), (77.65, None, 9.9))[0], 0, True, 48.222)
    e.finish('二层玻璃、窗框和窗下墙止于图书馆斜墙。平面在此以东为室内实墙，或与图书馆连通。三、四层与一层未改。')

    e = F('GEO-STREAM · 北面 · 架空梯形翼与采光带')
    e.drop(e.inside((55.0, 74.5, 9.14), (77.8, 74.73, 13.17), 23))
    e.finish('北侧玻璃按平面移至柱外侧（内面 y=74.795 m，原中线 74.63 m），改用透明玻璃并加出阳台的单扇门，见图书馆北窗。')

    e = F('GEO-V4 2F | 北侧隔墙')
    e.drop(e.inside((48.2, 47.58, 9.14), (58.1, 48.293, 13.3), 9))
    e.finish('图书馆南墙按二层平面改为平直墙，中部一樘双开门。原两侧凹口套用了教室样板，已移除。')
    e = F('GEO-V6.7 2F 补墙与墙端封口')
    e.drop(e.inside((49.8, 47.58, 9.14), (56.35, 48.293, 13.3), 7))
    e.move(e.pick((64.913, 51.804, None), (65.103, 54.528, None))[0], 1, True, 54.402)
    e.finish('随图书馆南墙和颈部入口隔墙移除或收短墙端封口。')

    # Corridor finishes that ran into the two former door recesses.
    e = F('GEO-V6.6 各翼 | 墙面、深色踢脚与顶缝')
    e.drop(e.inside((49.8, 47.56, 9.15), (58.1, 48.11, 13.3), 18))
    e.finish('随图书馆南墙改为平直墙，原凹口饰面移除，新饰面见图书馆走廊侧墙面。')
    e = F('GEO-V6.7 2F 公共走廊 | 墙面与踢脚')
    e.drop(e.inside((48.6, 47.56, 9.15), (56.4, 48.11, 13.3), 13))
    e.drop(e.pick((58.087, None, None), (None, 48.102, None), 3))
    e.finish('随图书馆南墙改为平直墙，原凹口饰面移除。')
    e = F('GEO-V6.3 北廊 | 展示橱窗与墙脚')
    for c in e.pick((47.678, None, None), (48.664, 48.102, None), 3):
        e.move(c, 0, True, 48.127)
    e.finish('图书馆南墙前移，北侧墙面饰面止于新墙端。')
    e = F('GEO-V6.3.1 北廊 | 墙顶阴缝')
    e.move(e.pick((46.477, None, None), (48.2, 48.099, None))[0], 0, True, 48.127)
    e.drop(e.inside((48.24, 47.57, 13.26), (54.21, 48.11, 13.3), 4))
    e.finish('图书馆南墙前移，阴缝止于新墙端。新墙顶缝见图书馆走廊侧墙面。')
    e = F('GEO-V6.7 2F 公共走廊 | 板底饰面')
    e.move(e.pick((46.477, 47.587, None), (49.821, 48.102, None))[0], 0, True, 48.127)
    for y in (47.587, 48.002):
        e.move(e.pick((48.002, y, None), (49.821, None, None))[0], 0, True, 48.127)
    e.move(e.pick((56.342, 47.587, None), (62.452, 48.102, None))[0], 0, False, 58.182)
    for y in (47.587, 48.002):
        e.drop(e.pick((56.342, y, None), (57.598, None, None)))
        e.move(e.pick((57.602, y, None), (59.998, None, None))[0], 0, False, 58.182)
    e.finish('原门洞凹口归入图书馆，走廊板底饰面收至新墙。')
    e = F('GEO-V6.6 各翼 | 回廊地坪')
    e.drop(e.inside((48.12, 47.58, 9.14), (58.19, 48.11, 9.17), 2))
    e.finish('原门洞凹口归入图书馆，走廊地坪止于新墙。')

    # Rooms along the new solid wall: the window board goes, paint continues to the ceiling.
    for n, x0, x1, z in (('楼梯间 16 | 墙面与踢脚', 58.345, 62.262, 13.268), ('辅助房间 23 | 墙面与踢脚', 74.011, 77.015, 12.653)):
        e = F('GEO-V6.7 2F '+n)
        e.drop(e.pick((x0, 59.121, 9.9), (x1, 59.195, 9.93)))
        e.drop([c for c in e.boxes() if c['lo'].y > 59.155 and c['lo'].z > 9.89])
        e.move(e.pick((x0, None, None), (x1, 59.16, 9.9))[0], 2, True, z)
        e.finish('北侧按平面为图书馆实墙。移除窗台板，墙面补至顶。')

    for o in [o for o in s.objects if o.name.startswith(('GEO-V6.7 2F 辅助房间 11 |', 'SM_V67_2F_辅助房间 11_', 'GEO-V6.7 2F 辅助房间 17 |'))
              or o.name in {f'SM_V67_2F_辅助房间 17_平板灯_{i:02}' for i in (1, 2, 4, 5, 8)}]:
        m = o.data
        bpy.data.objects.remove(o, do_unlink=True)
        if not m.users:
            bpy.data.meshes.remove(m)


def doors(s):
    """Both former recess doors are reused, so the building keeps 241 door frames."""
    for key, x, y, turn, note in (
            ('D35', 53.25, 48.197, 0, '移至图书馆南墙正中。二层平面此处为双开门，朝走廊凹口开。'),
            ('D36', 66.0, 54.307, pi, '移至图书馆颈部入口东侧，通内室，朝图书馆开。平面为单扇，暂用同宽双扇门。')):
        o = s.objects[f'GEO-V6.6 {key} 门套']
        o.location = TURN @ Vector((x-70, y+50, o.location.z))
        o.rotation_euler.z += turn
        o[TAG] = note


def build(stem):
    s = read(stem, OLD)
    openings(s)
    doors(s)
    col = bpy.data.collections.new(GROUP)
    bpy.data.collections['V5 | 2F 中庭实景细化'].children.link(col)
    ceilings = bpy.data.collections['V6.7 | 2F 吊顶与灯具']  # hidden in the per-floor study views
    plan = '位置按二层平面，高度与做法推定'

    k = Shell()
    k.box(PAINT, 48.127, 52.24, 47.587, 47.777, SLAB, TOP)
    k.box(PAINT, 48.127, 48.317, 47.777, 48.10, SLAB, TOP)
    k.box(PAINT, 54.26, 58.182, 47.587, 47.777, SLAB, TOP)
    k.box(PAINT, 57.992, 58.182, 47.777, 48.10, SLAB, TOP)
    for a, b, c, d in ((52.24, 52.60, 52.60, 52.698), (53.90, 54.26, 53.802, 53.90)):
        k.box(PAINT, a, b, 47.587, 48.292, SLAB, TOP)
        k.box(PAINT, c, d, 48.102, 48.292, SLAB, TOP)
    k.box(PAINT, 52.698, 53.802, 48.102, 48.292, 11.53, TOP)
    k.box(PAINT, 57.44, 57.992, 49.21, 51.55, SLAB, TOP)                   # riser
    k.box(PAINT, 57.815, 62.452, 59.16, 59.405, SLAB, TOP)                 # stair
    k.box(PAINT, 65.43, 77.60, 59.16, 59.405, SLAB, TOP)                   # risers and inner rooms
    k.box(PAINT, 65.43, 65.55, 57.39, 59.16, SLAB, TOP)
    k.box(PAINT, 70.02, 70.14, 57.39, 59.16, SLAB, TOP)
    k.box(PAINT, 65.55, 70.02, 57.39, 57.51, SLAB, TOP)
    k.box(PAINT, 65.103, 65.485, 54.212, 54.402, SLAB, TOP)
    k.box(PAINT, 65.485, 66.515, 54.212, 54.402, 11.53, TOP)
    k.box(PAINT, 66.515, 66.63, 54.212, 54.402, SLAB, TOP)
    k.box(PAINT, 66.63, 66.82, 54.212, 55.09, SLAB, TOP)
    k.box(PAINT, 66.63, 66.82, 56.93, 57.39, SLAB, TOP)
    k.box(PAINT, 66.63, 66.82, 55.09, 56.93, SLAB, SILL)
    k.box(PAINT, 66.63, 66.82, 55.09, 56.93, HEAD, TOP)
    x = A.x+(74.95-A.y)*U.x/U.y                                            # north-west pier, inside the slanted wall
    k.prism(PAINT, [COL_N-N*C+U*C, JAMB, (JAMB.x, 74.95), (x, 74.95)], SLAB, WING)
    k.box(PAINT, 77.015, 77.60, 74.765, 74.95, SLAB, WING)
    k.box(PAINT, slant_x(74.40), 77.56, 74.40, 74.77, 12.225, CEIL+.03)    # lining of the rose band over the window
    k.make(LIB+'墙体', col, plan)

    k = Shell()
    for c in FREE+EAST:
        k.box(PAINT, c.x-C, c.x+C, c.y-C, c.y+C, SLAB, WING)
    for c in (COL_M, COL_N):
        k.prism(PAINT, [c-U*C-N*C, c-U*C+N*C, c+U*C+N*C, c+U*C-N*C], SLAB, WING)
    k.make(LIB+'柱', col, '柱位按二层平面，截面 530 mm 沿用主楼柱网', UNKNOWN+'。首层圆柱与二层方柱的实际连接未核实')

    k = Shell()
    k.coat(ROOM, ROOM_COAT)
    for c in FREE:
        k.coat([((c.x+a*C, c.y+b*C), '') for a, b in ((-1, -1), (-1, 1), (1, 1), (1, -1))], ROOM_COAT)
    k.make(LIB+'墙面与踢脚', col, plan)

    k = Shell()
    k.prism(TERRAZZO, [p for p, _ in ROOM], SLAB, FFL)
    k.make(LIB+'地面', col, '范围按二层平面，材质推定')
    k = Shell()
    k.prism(PAINT, [p for p, _ in ROOM], CEIL, CEIL+.018)
    k.make(LIB+'平顶', ceilings, '范围按二层平面，标高推定。航拍可见该翼屋面为空调外机，按无天窗处理')

    k = Shell()
    door = (64.88, 66.09)
    y0, y1, end = 74.77, 74.95, 77.015
    def bar(a, b, z0, z1, half=.0675):
        k.box(FRAME, a, b, 74.86-half, 74.86+half, z0, z1)
    posts = [(JAMB.x, JAMB.x+.09, .09)]
    major = {59.112, 63.085, 67.057, 71.029, 75.002}
    for c in (56.464, 57.789, 59.112, 60.436, 61.761, 63.085, 64.409, 67.057, 68.381, 69.706, 71.029, 72.354, 73.678, 75.002, 76.326):
        half = .09 if c in major else .0675
        posts.append((c-half, c+half, half))
    posts += [(door[0]-.09, door[0], .09), (door[1], door[1]+.09, .09), (end-.09, end, .09)]
    for a, b, half in sorted(posts):
        bar(a, b, FFL, WING-.01, half)
    for (_, a, _), (b, _, _) in zip(sorted(posts), sorted(posts)[1:]):
        at_door = abs(a-door[0]) < .001
        rows = [(FFL, 9.222), (10.13, 10.19), (12.18, 12.24), (WING-.07, WING-.01)]
        if at_door:
            rows = [(11.56, 11.62)]+rows[2:]
        for z0, z1 in rows:
            bar(a, b, z0, z1)
        for (_, z0), (z1, _) in zip(rows, rows[1:]):
            k.box(GLASS, a, b, 74.848, 74.872, z0, z1)
    a, b = door[0]+.006, door[1]-.006                                      # single leaf, closed
    for c, d, z0, z1 in ((a, a+.09, FFL+.008, 11.554), (b-.09, b, FFL+.008, 11.554),
                         (a+.09, b-.09, FFL+.008, FFL+.15), (a+.09, b-.09, 11.464, 11.554)):
        k.box(FRAME, c, d, 74.835, 74.885, z0, z1)
    k.box(GLASS, a+.09, b-.09, 74.848, 74.872, FFL+.15, 11.464)
    k.make(LIB+'北窗与阳台门', col, '窗面、门位按二层平面，分格沿用旧外观', UNKNOWN+'。实景可见上部开启扇，未建开启状态')

    k = Shell()                                                            # borrowed light to the inner room
    for a, b, z0, z1 in ((55.09, 55.14, SILL, HEAD), (56.88, 56.93, SILL, HEAD), (55.14, 56.88, SILL, SILL+.05), (55.14, 56.88, HEAD-.05, HEAD)):
        k.box(FRAME, 66.616, 66.834, a, b, z0, z1)
    k.box(GLASS, 66.715, 66.735, 55.14, 56.88, SILL+.05, HEAD-.05)
    k.make(LIB+'内室观察窗', col, plan)

    k = Shell()
    k.coat(INNER, ROOM_COAT)
    k.make(OFFICE+'墙面与踢脚', col, plan)
    k = Shell()
    k.prism(TERRAZZO, [p for p, _ in INNER], SLAB, FFL)
    k.make(OFFICE+'地面', col, '范围按二层平面，材质推定')
    k = Shell()
    k.prism(PAINT, [p for p, _ in INNER], CEIL, CEIL+.018)
    k.make(OFFICE+'平顶', ceilings, '范围按二层平面，标高推定')

    k = Shell()
    for chain in HALL:
        k.coat(chain, HALL_COAT, closed=False)
    k.box(PAINT, 52.60, 53.90, 47.587, 48.102, 13.268, TOP)
    k.box(FIELD, 52.60, 53.90, 47.587, 48.102, SLAB, FFL)
    k.make(LIB+'走廊侧墙面', col, plan)

    s.name = stem+' V6.8.8'
    s['版本'] = 'V6.8.8 | 二层东北角图书馆内部空间'
    bpy.data.texts.new('关于模型 | V6.8.8').write(SOURCE+'\n'+UNKNOWN+'\n检查范围见 previews/V6_8_8。')
    s.render.filepath = '//../../previews/V6_8_8/'+stem+'_custom.png'
    bpy.context.view_layer.update()
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(path(stem, NEW)), compress=True)
    print('SAVED', stem, len(col.objects), 'objects in', GROUP, flush=True)


if __name__ == '__main__':
    assert bpy.app.background
    OUT.mkdir(parents=True, exist_ok=True)
    for stem in [k for k in STEMS if k in sys.argv] or STEMS:
        build(stem)
