"""V6.9.1. Faults found by walking the model at eye level: narrow double doors, a raised strip in front of two stepped
classrooms, blotchy concrete, and the missing rear door of the west stepped classroom (west_rear_v6_9_1.py).

blender -b ... -P scripts/stream_v6_9_1.py -- STREAM | Zhonghua_Yuhua [dry]

Incremental: reads the V6.9 pair, writes only V6_9_1. Names stay as in V6.9. Metres throughout.
Doors: openings had been read off the plates in whole pixels (74 mm) between the inner edges of the wall lines, which comes
out one line width short. Measured between line centres the usual classroom door is about 1.18 m, so 1.20 m nominal.
Each opening grows only into free wall. Columns, crossing walls, windows and wall fittings stay where they are.
"""
from collections import defaultdict
import json
from pathlib import Path
import re
import sys

import bpy
import numpy as np
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from check_v6_3_1 import local
from stream_v6_8_1 import PITCH, UV, path, read
from stream_v6_8_7 import ROOT, reproject
import west_rear_v6_9_1

OLD, NEW = 'V6_9', 'V6_9_1'
STEMS = 'STREAM', 'Zhonghua_Yuhua'
OUT = ROOT/'previews'/NEW
TAG = 'V6.9.1 复核'
TARGET, LIMIT = 1.20, 1.15                 # nominal opening; doors below LIMIT are widened
CASING = .044                              # the casing reaches this far past the opening on each side
MARGIN = .012                              # free wall kept beside the casing
CONCRETE = dict(period=.014, detail=4., depth=.35e-3, dark=.455, light=.525)
WALLS = re.compile(r'隔墙$|补墙与墙端封口$|墙面与踢脚$|墙面与墙裙$|墙面深色踢脚与顶缝$|图书馆_墙体$|图书馆_走廊侧墙面$|转角与移位门洞$')
IGNORE = re.compile(r'课椅|课桌|联排椅|图示|外立面|实验台|地面|地坪|水磨石与嵌条|吊顶|板底饰面|顶面|主楼板|长条灯|楼梯|双跑梯|风口|筒灯|底图|摄影台')


def points(o):
    m = np.array(o.matrix_world)
    c = np.empty(len(o.data.vertices)*3)
    o.data.vertices.foreach_get('co', c)
    return c.reshape(-1, 3)@m[:3, :3].T+m[:3, 3]


def pieces(mesh):
    """Connected component of every vertex."""
    e = np.empty(len(mesh.edges)*2, int)
    mesh.edges.foreach_get('vertices', e)
    e = e.reshape(-1, 2)
    label = np.arange(len(mesh.vertices))
    while True:
        low = label[e].min(1)
        new = label.copy()
        np.minimum.at(new, e.ravel(), np.repeat(low, 2))
        new = new[new]
        if (new == label).all():
            return label
        label = new


def metric(mesh, moved):
    """Refresh the metric UV layer on faces that touch a moved vertex, leave all other faces bit for bit."""
    layer = mesh.uv_layers[UV]
    old = np.empty(len(mesh.loops)*2, np.float32)
    layer.data.foreach_get('uv', old)
    mesh.update()
    reproject(mesh)
    new = np.empty_like(old)
    mesh.uv_layers[UV].data.foreach_get('uv', new)
    start, total = (np.empty(len(mesh.polygons), int) for _ in range(2))
    mesh.polygons.foreach_get('loop_start', start)
    mesh.polygons.foreach_get('loop_total', total)
    verts = np.empty(len(mesh.loops), int)
    mesh.loops.foreach_get('vertex_index', verts)
    face = np.repeat(np.arange(len(start)), total)
    hit = np.zeros(len(start), bool)
    np.logical_or.at(hit, face, moved[verts])
    out = np.where(np.repeat(hit[face], 2), new, old)
    mesh.uv_layers[UV].data.foreach_set('uv', out)
    mesh.update()


class Doors:
    def __init__(self, s):
        self.s = s
        self.walls, self.other = {}, {}
        inside = set(bpy.data.collections['ST_学习中心'].all_objects)
        for o in s.objects:
            if o.type != 'MESH' or o not in inside or not len(o.data.polygons):
                continue
            if WALLS.search(o.name):
                p = points(o)
                self.walls[o] = dict(p=p, lo=p.min(0), hi=p.max(0), part=pieces(o.data), move=np.zeros((len(p), 3)))
            elif not IGNORE.search(o.name):
                p = points(o)
                self.other[o] = dict(p=p, lo=p.min(0), hi=p.max(0))
        self.meshes = {}

    def narrow(self):
        for o in sorted(self.s.objects, key=lambda o: o.name):
            if o.type == 'MESH' and re.fullmatch(r'ST_\dF_[A-Z]\d+[AB]?_门套', o.name):
                key = o.name[:-3]
                w = 2*(max(v.co.x for v in o.data.vertices)-CASING)
                if w < LIMIT and all(f'{key}_{k}门扇' in self.s.objects for k in 'LR'):
                    yield key, o, w

    def side(self, key, o, w, s):
        """Free wall on side s, and the wall vertices that form this jamb."""
        inv = np.linalg.inv(np.array(o.matrix_world))
        c = np.array(o.matrix_world)[:3, 3]
        a, b = w/2-.03, w/2+CASING+.018
        free, why, sets = 9., '', []
        top = 4.8 if key[3] == '1' else 4.3                   # stay below the next storey
        def frame(p):
            q = p@inv[:3, :3].T+inv[:3, 3]
            q[:, 0] *= s
            return q
        for group in (self.walls, self.other):
            for q, r in group.items():
                if q.name.startswith(key+'_') or (r['lo'] > c+[1.7, 1.7, 5]).any() or (r['hi'] < c-[1.7, 1.7, .3]).any():
                    continue
                p = frame(r['p'])
                deep = 1.1 if group is self.walls else .24
                near = (abs(p[:, 1]) < deep) & (p[:, 2] > -.05) & (p[:, 2] < top)
                jamb = near & (p[:, 0] > a) & (p[:, 0] < b)
                if group is self.walls:
                    touch = near & (abs(p[:, 1]) < .24)
                    for k in np.unique(r['part'][jamb & touch]):
                        own = r['part'] == k
                        plane = own & (p[:, 0] > a) & (p[:, 0] < b)
                        if (plane & ~near).any():          # part of a long crossing wall
                            free, why = 0., q.name+' 横墙'
                            continue
                        sets.append((q, np.flatnonzero(plane & jamb)))
                        rest = p[own & ~plane & (p[:, 0] > b)]
                        if len(rest) and rest[:, 0].min()-b+.018 < free:
                            free, why = rest[:, 0].min()-w/2-CASING, q.name
                    loose = touch & (p[:, 0] >= b) & (p[:, 2] < 2.45)
                else:
                    loose = near & (p[:, 2] < 2.45) & (p[:, 0] > a)
                if loose.any():
                    d = p[loose][:, 0].min()-w/2-CASING
                    if d < free:
                        free, why = d, q.name
        return max(0., free-MARGIN), why, sets

    def stretch(self, mesh, grow, kind):
        """Copy of a door mesh, each half wider by grow. Cached, so equal doors keep sharing one mesh."""
        k = mesh, round(grow, 5)
        if k in self.meshes:
            return self.meshes[k]
        m = mesh.copy()
        m.name = f'{mesh.name}_加宽{self.width:.3f}'
        assert m.name.endswith(f'{self.width:.3f}'), m.name
        if '旧名' in m.keys():                                # legacy() needs one earlier name per block
            m['旧名'] = f"{m['旧名']} 加宽{self.width:.3f}"
        x = np.array([v.co.x for v in m.vertices])
        if kind == 'leaf':                                    # hinge edge stays, the meeting edge moves
            sign = 1 if x.max() > -x.min() else -1
            u = np.unique(np.round(x*sign, 5))
            u = u[(u > .1) & (u < u.max()-.02)] if ((u > .1) & (u < u.max()-.02)).sum() > 1 else u
            i = int(np.argmax(np.diff(u)))
            cut = (u[i]+u[i+1])/2
            shift = np.where(x*sign > cut, grow*sign, 0.)
        else:                                                 # casing, stops, seals: both halves outwards
            shift = np.where(x > 1e-4, grow, np.where(x < -1e-4, -grow, 0.))
        for v, d in zip(m.vertices, shift):
            v.co.x += d
        metric(m, shift != 0)
        self.meshes[k] = m
        return m

    def widen(self, key, o, w, left, right):
        """left and right: how far the two jambs move, along local -x and +x."""
        left, right = float(left), float(right)               # plain floats: the driver text is built from them
        grow, self.width = (left+right)/2, w+left+right
        axis = o.matrix_world.to_3x3()@Vector((1, 0, 0))
        parts = [q for q in self.s.objects if q.name.startswith(key+'_')]
        move = axis*(right-left)/2
        for q in parts:
            if q.parent is None:
                q.matrix_world.translation = q.matrix_world.translation+move
        for q in parts:
            t = q.name[len(key)+1:]
            sign = -1 if t[0] == 'L' else 1
            if t in ('门套', '门头止口与密封条', '缝隙填充与过门条'):
                q.data = self.stretch(q.data, grow, 'frame')
            elif t in ('L门扇', 'R门扇'):
                q.location.x += sign*grow
                q.data = self.stretch(q.data, grow, 'leaf')
            elif t.endswith('闭门器导轨'):
                q.location.x += sign*grow
            elif t.endswith('滑块'):
                q.location.x += sign*grow
                d = q.animation_data.drivers[0].driver
                r = re.match(r'-?\d+\.\d+', d.expression)
                d.expression = f'{float(r[0])+sign*grow!r}'+d.expression[r.end():]
            else:
                assert '连杆' in t or '门牌' in t or '标志' in t, q.name
                continue
            q[TAG] = f'门洞由 {w:.3f} m 加宽到 {self.width:.3f} m，平面墙端线心距约 1.18 m，按名义 1.20 m'

    def run(self, log):
        for key, o, w in list(self.narrow()):
            need = TARGET-w
            (fl, wl, sl), (fr, wr, sr) = (self.side(key, o, w, k) for k in (-1, 1))
            total = min(need, fl+fr)
            left = min(fl, max(total-fr, total*fl/(fl+fr))) if total else 0.
            right = total-left
            if total < .03:
                log['kept'].append([key, round(w, 3), round(float(fl), 3), wl, round(float(fr), 3), wr])
                continue
            axis = np.array(o.matrix_world.to_3x3()@Vector((1, 0, 0)))
            for d, sets, sign in ((left, sl, -1), (right, sr, 1)):
                for q, idx in sets:
                    self.walls[q]['move'][idx] = axis*sign*d
            self.widen(key, o, w, left, right)
            log['doors'].append([key, *(round(float(v), 4) for v in (w, w+total, left, right))])
        for q, r in self.walls.items():
            hit = (r['move'] != 0).any(1)
            if not hit.any():
                continue
            assert q.data.users == 1, q.name
            back = np.array(q.matrix_world.to_3x3().inverted())
            step = r['move']@back.T
            for i in np.flatnonzero(hit):
                q.data.vertices[int(i)].co += Vector(step[i])
            metric(q.data, hit)
            q[TAG] = '；'.join(filter(None, (q.get(TAG), '门洞两侧墙端和饰面随双开门加宽后退')))
            log['walls'].append([q.name, int(hit.sum())])


def strip(log):
    """The floor under the wall line before the four steps had taken the height of the landing behind them."""
    for f, z in ((1, 4.162), (2, 9.162)):
        o = bpy.data.objects[f'ST_{f}F_公共走廊_地面']
        part = pieces(o.data)
        p = np.array([local(Vector(v)) for v in points(o)])
        hit = np.zeros(len(p), bool)
        found = 0
        for k in np.unique(part[(abs(p[:, 0]-65.008) < .003) & (abs(p[:, 2]-z-.48) < .003)]):
            own = part == k
            if abs(p[own][:, 0].max()-65.228) < .003 and own.sum() == 8:
                hit |= own & (p[:, 2] > z+.4)
                found += 1
        assert found == 1 and hit.sum() == 4, (o.name, found, hit.sum())
        for i in np.flatnonzero(hit):
            v = o.data.vertices[int(i)]
            v.co = o.matrix_world.inverted()@(o.matrix_world@v.co-Vector((0, 0, .48)))
        metric(o.data, hit)
        o[TAG] = '阶梯教室后门台阶前，墙线位置的地面由 +0.48 m 改回楼面。平面该处第一级踏步在墙线以内'
        log['strips'].append([o.name, 4])
        # Skirting, shadow gap and paint on both cheeks of that strip had been set out from the same wrong level.
        o = bpy.data.objects[f'ST_{f}F_公共走廊_墙面与踢脚']
        part = pieces(o.data)
        p = np.array([local(Vector(v)) for v in points(o)])
        hit = np.zeros(len(p), bool)
        for k in np.unique(part[(abs(p[:, 0]-65.008) < .003) & (p[:, 1] > 44.3) & (p[:, 1] < 46.28) & (p[:, 2] > z+.47) & (p[:, 2] < z+.6)]):
            own = part == k
            if abs(p[own][:, 0].min()-65.008) < .003 and abs(p[own][:, 0].max()-65.228) < .003:
                hit |= own & (p[:, 2] < z+1)
        assert hit.sum() == 40, (o.name, hit.sum())
        for i in np.flatnonzero(hit):
            v = o.data.vertices[int(i)]
            v.co = o.matrix_world.inverted()@(o.matrix_world@v.co-Vector((0, 0, .48)))
        metric(o.data, hit)
        o[TAG] = '阶梯教室后门台阶前的踢脚随地面降回楼面'
        log['strips'].append([o.name, 40])


def concrete(log):
    """Finer grain and less contrast. The old noise was 52 mm wide and read as dark patches at arm's length."""
    for m in bpy.data.materials:
        if m.get('V681 类别') != '混凝土' or not m.node_tree:
            continue
        nodes = m.node_tree.nodes
        noise = [n for n in nodes if n.type == 'TEX_NOISE' and n.noise_dimensions == '2D']
        ramp = [n for n in nodes if n.type == 'VALTORGB']
        bump = [n for n in nodes if n.type == 'BUMP']
        if len(noise) != 1 or len(ramp) != 1 or len(bump) != 1:
            log['materials'].append([m.name, 'unchanged'])
            continue
        noise[0].inputs['Scale'].default_value = PITCH/CONCRETE['period']
        noise[0].inputs['Detail'].default_value = CONCRETE['detail']
        for e, c in zip(ramp[0].color_ramp.elements, (CONCRETE['dark'], CONCRETE['light'])):
            e.color = (c, c*.985, c*.96, 1)
        bump[0].inputs['Distance'].default_value = CONCRETE['depth']
        m[TAG] = '颗粒由 52 mm 改为 14 mm，明暗差减小，平均明度不变'
        log['materials'].append([m.name, 'finer grain'])


def build(stem, dry=False):
    s = read(stem, OLD)
    log = defaultdict(list)
    strip(log)
    Doors(s).run(log)
    concrete(log)
    log['west'] = west_rear_v6_9_1.build(TAG)
    print('DOORS', len(log['doors']), 'widened', len(log['kept']), 'kept; walls', len(log['walls']), log['strips'], log['materials'], flush=True)
    print('WEST', log['west'], flush=True)
    for r in log['kept']:
        print('KEPT', r, flush=True)
    print('SHORT', [r for r in log['doors'] if r[2] < TARGET-.001], flush=True)
    OUT.mkdir(parents=True, exist_ok=True)
    file = OUT/f'changes_{stem}.json'
    if dry:
        return s, log
    file.write_text(json.dumps(log, ensure_ascii=False, indent=1)+'\n', encoding='utf8')
    s.name = stem+' V6.9.1'
    s['版本'] = 'V6.9.1 | 双开门洞加宽、东侧阶梯教室后门地面、西侧阶梯教室后门、混凝土纹理'
    t = bpy.data.texts.new('关于模型 | V6.9.1')
    t.write('命名沿用 V6.9。改动对象带「V6.9.1 复核」属性，清单见 previews/V6_9_1。\n门洞宽按平面墙端线心量取后归到名义 1.20 m，未见门窗表。\n')
    s.render.filepath = '//../../previews/V6_9_1/'+stem+'_custom.png'
    bpy.context.view_layer.update()
    bpy.ops.outliner.orphans_purge(do_recursive=True)
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(path(stem, NEW)), compress=True)
    print('SAVED', stem, flush=True)


if __name__ == '__main__':
    assert bpy.app.background
    build(next(k for k in STEMS if k in sys.argv), 'dry' in sys.argv)
