"""One continuous walk through all four storeys of V6.9.

Atrium, big stair, second-floor gallery, north stair up, bridge on the third floor, west stair up, bridge on the fourth.
Options after --: check | sample | part K/N [resume] | gpu. Frames go to ../build/walk69. The model is not saved.
The eye follows the floor found by rays, doors on the way open as the walker comes near.
"""
from math import atan2, ceil, cos, pi, sin
from pathlib import Path
import sys

import bpy
from mathutils import Vector
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from check_v6_3_1 import local
from stream_v6 import world
from stream_v6_4 import daylight, render_setup
from stream_v6_8_1 import read
from stream_v6_9 import NEW, ROOT
from sweep_v6_9 import gather
from walk_v6_3_2 import edge

FPS, SPEED, EYE = 15, 2.5, 1.62
FRAMES = ROOT.parent/'build'/'walk69'
a, b = edge(0, .12, 0), edge(1, .12, 0)
# Way points in the building frame, metres. The number after a point starts a new storey for the ground search.
WAY = [(35.2, 21.5), (36.4, 25.0), (a[0]-.55, a[1]-1.5), a[:2], b[:2], (42.4, 41.6), (41.0, 44.6), (37.5, 45.7), (32.4, 46.2), (31.55, 47.8),
       (31.55, 50.6), (30.45, 52.2), (30.45, 57.9), (31.0, 58.7), (32.0, 58.7), (32.55, 57.9), (32.55, 52.2), (31.55, 50.6), (31.55, 47.8),   # north stair to 3F
       (33.2, 45.8), (38.0, 45.2), (39.9, 43.0), (40.0, 40.2), (31.9, 21.6), (31.0, 19.2), (28.5, 18.5), (15.0, 18.5), (13.1, 19.6),           # bridge, south gallery
       (13.1, 21.4), (12.2, 22.6), (10.4, 22.6), (8.4, 21.75), (2.6, 21.75), (1.5, 22.3), (1.5, 23.6), (2.6, 24.15), (8.4, 24.15), (10.4, 22.9),
       (12.2, 22.6), (13.1, 21.4), (13.4, 19.6), (15.2, 18.5), (37.5, 18.5), (39.8, 19.4), (40.0, 21.6), (33.5, 40.0), (33.4, 42.2), (35.0, 44.6)]   # west stair to 4F, bridge


def smooth(v, sigma, step):
    n = int(ceil(3*sigma/step))
    k = np.exp(-.5*(np.arange(-n, n+1)*step/sigma)**2)
    k /= k.sum()
    return np.convolve(np.pad(v, n, mode='reflect', reflect_type='odd'), k, 'valid')


class Route:
    def __init__(self):
        self.tree, self.who = gather(('摄影台', '图示', '门扇', '滑块', '连杆', '闭门器', '门牌'))
        step = .05
        pts = np.array([p[:2] for p in WAY], float)
        seg = np.linalg.norm(np.diff(pts, axis=0), axis=1)
        d = np.concatenate([[0], np.cumsum(seg)])
        t = np.arange(0, d[-1], step)
        x, y = (smooth(np.interp(t, d, pts[:, i]), .32, step) for i in (0, 1))
        ground, z = [], 4.162
        for q, r in zip(x, y):
            hit, n, i, dist = self.tree.ray_cast(Vector((q, r, z+.9)), Vector((0, 0, -1)), 2.2)
            assert hit is not None and abs(hit.z-z) < .4, ('no floor', round(q, 2), round(r, 2), round(z, 2), hit)
            z = hit.z
            ground.append(z)
        self.ground = np.array(ground)
        z = smooth(self.ground, .45, step)
        keep = np.concatenate([[0], np.cumsum(np.sqrt(np.diff(x)**2+np.diff(y)**2))])
        n = int(keep[-1]/SPEED*FPS)
        u = np.linspace(0, keep[-1], n)
        self.p = np.stack([np.interp(u, keep, v) for v in (x, y, z)], 1)
        self.g = np.interp(u, keep, self.ground)
        # Look 2.4 m ahead along the path, softened, with a little of the slope.
        ahead = np.stack([np.interp(np.minimum(u+2.4, keep[-1]), keep, v) for v in (x, y, z)], 1)
        yaw = np.unwrap(np.arctan2(ahead[:, 1]-self.p[:, 1], ahead[:, 0]-self.p[:, 0]))
        last = np.searchsorted(u, keep[-1]-2.5)
        yaw[last:] = yaw[last]
        self.yaw = smooth(yaw, .45, 1/FPS)
        rise = np.clip((ahead[:, 2]-self.p[:, 2])/2.4, -.6, .6)
        rise[last:] = rise[last]
        self.pitch = smooth(rise*.42-.03, .5, 1/FPS)
        self.n = n

    def eye(self, i):
        p = Vector(self.p[i])+Vector((0, 0, EYE))
        return p, p+Vector((cos(self.yaw[i]), sin(self.yaw[i]), self.pitch[i]))

    def check(self):
        worst = [9, 0]
        for i in range(1, self.n):
            p, q = (Vector(self.p[k]) for k in (i-1, i))
            d = q-p
            side = Vector((-d.y, d.x, 0)).normalized()
            assert d.length < .2, (i, d.length)
            for h in (.45, 1.0, 1.4, EYE, 1.78):
                for w in (-.22, 0, .22):
                    s = p+side*w+Vector((0, 0, h))
                    hit, _, k, _ = self.tree.ray_cast(s, d.normalized(), d.length)
                    assert hit is None, ('blocked', i, [round(v, 2) for v in s], self.who[k])
            gap = self.p[i][2]+EYE-self.g[i]
            worst = [min(worst[0], gap), max(worst[1], gap)]
        assert 1.45 < worst[0] and worst[1] < 1.82, worst
        print('PASS walk', self.n, 'frames', round(self.n/FPS, 1), 's; eye above floor', [round(v, 2) for v in worst], '; floors', sorted({int(f) for f in np.digitize(self.g, [9, 13.5, 18])+1}), flush=True)


def doors_on(route, s):
    """Frames the walker passes, with the frame index of the passage."""
    out = []
    for o in s.objects:
        if o.type == 'MESH' and o.name.endswith('门套') and '开度' in o.keys() and '电梯' not in o.name:
            c = local(o.matrix_world.translation)
            d = np.linalg.norm(route.p-np.array(c), axis=1)
            for i in range(len(d)):
                if d[i] < .75 and d[i] == d[max(0, i-20):i+20].min():
                    out.append((o, i))
    return out


def main():
    s = read('STREAM', NEW)
    r = Route()
    r.check()
    gates = doors_on(r, s)
    print('doors', [(o.name, i) for o, i in gates], flush=True)
    if 'check' in sys.argv:
        return
    FRAMES.mkdir(parents=True, exist_ok=True)
    s.render.engine = 'CYCLES'
    render_setup(s)
    daylight(s, True)
    s.view_settings.exposure = .55
    s.cycles.samples, s.cycles.max_bounces, s.cycles.diffuse_bounces = 8, 6, 4
    s.render.resolution_x, s.render.resolution_y, s.render.resolution_percentage = 960, 540, 100
    s.render.image_settings.file_format = 'PNG'
    s.render.image_settings.compression = 15
    for k in range(0, r.n, int(5.5/SPEED*FPS)):               # weak ceiling light along the way, not written to the model
        up, _, _, h = r.tree.ray_cast(Vector(r.p[k])+Vector((0, 0, 1.7)), Vector((0, 0, 1)), 30)
        d = bpy.data.lights.new('walk', 'AREA')
        d.energy, d.size = 42, 1.6
        o = bpy.data.objects.new('walk', d)
        s.collection.objects.link(o)
        o.location = world(Vector(r.p[k])+Vector((0, 0, 1.7+min((h or 3)-.12, 2.6))))
        o.visible_camera = False
    cam = bpy.data.objects.new('walk', bpy.data.cameras.new('walk'))
    s.collection.objects.link(cam)
    s.camera, cam.data.lens, cam.data.clip_start = cam, 19, .03
    todo = range(r.n)
    if 'sample' in sys.argv:
        todo = range(12, r.n, max(1, r.n//15))
    elif 'part' in sys.argv:
        k, n = (int(v) for v in sys.argv[sys.argv.index('part')+1].split('/'))
        todo = range(r.n*k//n, r.n*(k+1)//n)
    for i in todo:
        file = FRAMES/f'{i:04}.png'
        if 'resume' in sys.argv and file.exists():
            continue
        for o in {o for o, _ in gates}:
            t = max(min(1., max(0., 1.55-abs(i-j+4)/FPS*.8)) for q, j in gates if q == o)
            v = t*t*(3-2*t)
            if abs(o['开度']-v) > 1e-4:
                o['开度'] = float(v)
                o.update_tag()
        p, q = r.eye(i)
        cam.location = world(p)
        cam.rotation_euler = (world(q)-world(p)).to_track_quat('-Z', 'Y').to_euler()
        s.render.filepath = str(file)
        bpy.ops.render.render(write_still=True)
    print('FRAMES', len(todo), 'of', r.n, flush=True)


if __name__ == '__main__':
    main()
