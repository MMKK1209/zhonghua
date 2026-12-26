"""食堂体育馆照片的机位，用来量尺寸和渲染同机位对照图。渲染图可以入库，照片和拼图不要入库。

    import photo_cameras_canteen_0_1_0 as C;  C.project('CAir', (x, y, z));  C.ray('CAir', u, v, 'x', 74.4)
    blender -b 模型.blend --factory-startup --disable-autoexec -P scripts/photo_cameras_canteen_0_1_0.py -- 输出目录 前缀 [镜头名...]

CAir、CExt、CNorthWest、CSouth 四张一起平差，公共未知数是白框前后沿和各处高度，已知点取自二层平面的尺寸和全校 0.4.2 已建的走道、楼梯。
总高按总平面 H = 22.9 固定为 23.05；不固定时解出 23.11。上部西边线取平面虚线 x = 18.7，取 20.5 时总残差大一半。
CCourtS 单独反算，用训练馆西墙的窗边和走道的标高；CCourtN 焦距短、控制点少，只用来看样式。
aspect：照片后期做过竖向校正，画面竖向 = 真实竖向 / aspect。
"""
from pathlib import Path
import sys

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import photo_cameras as base

F = '食堂体育馆/'
CAMERAS = {
    'CAir': dict(name='东北角航拍', file='微信图片_20261224174539_92_16.jpg', size=(2360, 1837), eye=(139.54772, .29052, 47.48117), angle=(-2.36162, -.08111, .00542), f=1833.228, centre=(1180, 918.5), crop=(350, 1000, 1860, 1760),
                 note='七个凸窗 28 点、两扇长窗、屋顶四角，残差多在 3 像素内；1 像素约 5 至 9 cm'),
    'CExt': dict(name='西北外观', file='微信图片_20261224174538_91_16.jpg', size=(2360, 1842), eye=(-12.42676, -26.34129, 7.50279), angle=(-.9832, .0037, -.00667), f=1146.677, centre=(1484.069, 1213.426), aspect=.94496, crop=(620, 760, 1960, 1400),
                 note='白框、砖盒、大楼梯和走道柱，多数残差 8 像素内'),
    'CNorthWest': dict(name='西北角底层', file=F+'ex08_食堂西北角底层_有方_2022.jpg', size=(2801, 1819), eye=(-45.65455, -62.09549, 1.56528), angle=(-.03164, -.00008, -.01117), f=3091.837, centre=(1763.143, 1227.875), aspect=1.05743, crop=(1250, 200, 2801, 1400),
                       note='几乎正对西面，台阶折点残差最大 12 像素，其余 3 像素内；1 像素约 2 cm'),
    'CSouth': dict(name='南面全景', file=F+'ex07_南面全景_有方_2022.jpg', size=(2355, 1972), eye=(97.46966, -565.14767, 198.30867), angle=(1.62693, -.16569, -.00647), f=1882.22, centre=(1177.5, 986), crop=(840, 1270, 1230, 1640),
                   note='八个角点，残差 5 像素内；1 像素约 0.27 m'),
    'CCourtS': dict(name='球场看训练馆', file=F+'ex01_球场侧立面_抖音篮球联赛_2026-05.jpg', size=(1280, 720), eye=(-8.14814, -148.61708, 1.23196), angle=(-.56674, .08298, -.04143), f=1147.329, centre=(640, 360), crop=(0, 0, 1280, 640),
                    note='窗边残差 5 像素内')}


def project(key, p):
    c = CAMERAS[key]
    fw, rt, up = base.basis(c)
    d = np.array(p, float)-c['eye']
    z = d@fw
    return c['centre'][0]+c['f']*(d@rt)/z, c['centre'][1]-c['f']*(d@up)/z/c.get('aspect', 1)


def ray(key, u, v, axis, value):
    c = CAMERAS[key]
    fw, rt, up = base.basis(c)
    r = fw+(u-c['centre'][0])/c['f']*rt-(v-c['centre'][1])*c.get('aspect', 1)/c['f']*up
    k = 'xyz'.index(axis)
    return np.array(c['eye'])+(value-c['eye'][k])/r[k]*r


def render():
    """aspect 用换算后的画面高度渲染，再把图压回照片的比例。"""
    import bpy
    args = sys.argv[sys.argv.index('--')+1:]
    keys = [a for a in args[2:] if a in CAMERAS] or list(CAMERAS)
    for k in keys:
        c = dict(CAMERAS[k])
        a = c.pop('aspect', 1)
        w, h = c['size']
        x0, y0, x1, y1 = c['crop']
        c.update(size=(w, round(h*a)), centre=(c['centre'][0], c['centre'][1]*a), crop=(x0, y0*a, x1, y1*a))
        base.CAMERAS[k] = c
    sys.argv = [*sys.argv[:sys.argv.index('--')+3], *keys]
    base.render()
    for k in keys:
        a = CAMERAS[k].get('aspect', 1)
        if abs(a-1) < .002:
            continue
        f = Path(args[0]).resolve()/f'{args[1]}_Photo{k}.jpg'
        im = bpy.data.images.load(str(f))
        im.scale(im.size[0], round(im.size[1]/a))
        im.save(filepath=str(f), quality=90)


if __name__ == '__main__':
    render()
