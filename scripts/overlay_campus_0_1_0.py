"""把 0.1.0 的分区边线叠到总平面上。blender -b --factory-startup -P scripts/overlay_campus_0_1_0.py -- 总平面.jpg 输出.jpg
总平面图片在仓库外的 references/，权利归原作者。输出含原图，只供本机核对，不要写进仓库。"""
import sys, bpy, numpy as np
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent)); import campus_0_1_0 as C
src = bpy.data.images.load(sys.argv[-2]); W, H = src.size
a = np.array(src.pixels[:], 'f').reshape(H, W, 4)[::-1]; k = 2; a = a.repeat(k, 0).repeat(k, 1); a[..., :3] = .45+.55*a[..., :3]
def px(x, y):
    u, v = x/C.MPP, -y/C.MPP; c, s = np.cos(C.TURN), np.sin(C.TURN); return (C.OX+u*c-v*s)*k, (C.OY+u*s+v*c)*k
col = {'台阶': (.85, .1, .1), '预留': (.9, .45, 0), '道路': (.1, .3, .85), '铺装': (0, .55, .35), '坡道': (.6, 0, .7), '挡墙平台': (.5, .3, .1), '运动场': (.6, .2, .2), '坡地': (.45, .5, .1), '基座': (.2, .2, .2)}
for z in C.ZONES:
    for (x, y), (u, v) in zip(z['poly'], z['poly'][1:]+z['poly'][:1]):
        n = int(max(2, np.hypot(x-u, y-v)*8)); t = np.linspace(0, 1, n); X, Y = px(x+(u-x)*t, y+(v-y)*t); X, Y = X.astype(int), Y.astype(int)
        ok = (X >= 0) & (Y >= 0) & (X < W*k-1) & (Y < H*k-1)
        for d in (0, 1): a[Y[ok]+d, X[ok], :3] = col[z['kind']]; a[Y[ok], X[ok]+d, :3] = col[z['kind']]
a = a[180*k:1010*k, 130*k:1250*k]; h, w = a.shape[:2]
im = bpy.data.images.new('overlay', w, h); im.pixels = a[::-1].ravel(); im.filepath_raw = sys.argv[-1]; im.file_format = 'JPEG'; im.save()
