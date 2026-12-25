"""教学楼照片的机位，用来量尺寸和渲染同机位对照图。用法同 photo_cameras.py，渲染图可以入库，照片和拼图不要入库。

    import photo_cameras_teaching_0_1_0 as C;  C.project('SW', (x, y, z));  C.ray('SW', u, v, 'y', 5.55)
    blender -b 模型.blend --factory-startup --disable-autoexec -P scripts/photo_cameras_teaching_0_1_0.py -- 输出目录 前缀 [镜头名...]

层高的来历：'Air' 只用平面上的水平尺寸定比例，层高当未知数，37 个点得 3.92 ± 0.02 m，竖横比放开仍是 0.9998；西北鸟瞰得 3.95 至 4.02；
剖面按 80 m 楼长重定比例得 3.83；东侧照片里连桥间距与 STREAM 层高 4.50 m 相比得 3.83。用户 2026-12-25 定为 3.90。下面的机位都按 3.90 重新拟合。
aspect：照片后期做过竖向校正，竖向被压缩的倍数（画面竖向 = 真实竖向 / aspect）。
"""
from pathlib import Path
import sys

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import photo_cameras as base

CAMERAS = {
    'TAir': dict(name='南面鸟瞰', file='微信图片_20261224174537_90_16.jpg', size=(2360, 1572), eye=(-96.91491, -118.46759, 114.09489), angle=(1.0643, -.50667, .01114), f=1852.34, centre=(1180, 786), crop=(370, 520, 1350, 1380),
                 note='三栋楼四处转角的边梁下沿和栏板顶共 37 点，均方残差 0.9 像素，最大 2.3；1 像素约合 0.09 m'),
    'TNorthWest': dict(name='西北鸟瞰', file='ref_17.jpg', size=(1700, 1484), eye=(-150.18005, 215.26052, 82.00309), angle=(-.84714, -.10192, .00296), f=1237.15, centre=(850, 742), crop=(630, 860, 1440, 1400),
                       note='北楼北面 19 点均方残差 0.8 像素，西山墙两条竖边差 4 至 6 像素'),
    'TSouthWest': dict(name='西南角', file='20230106205819youfang38.jpg', size=(1546, 2140), eye=(-101.46631, -7.19064, 1.29723), angle=(.9526, -.00447, .00134), f=1064.69, centre=(765.3, 1493.3), aspect=1.1318, crop=(280, 160, 1546, 1640),
                       note='西山墙六道水平缝、首层门窗和两个白框，角点残差约 1 像素，门窗约 4 像素'),
    'TYard': dict(name='南院', file='20230106205821youfang64.jpg', size=(1839, 2500), eye=(-46.69264, 18.47945, 2.35186), angle=(.97918, .00648, .00003), f=1184.38, centre=(920.4, 1600.3), aspect=.9937, crop=(0, 560, 1839, 1960),
                  note='中楼两个白框、长廊三根柱共 13 点，残差多在 1 像素内，最大 2.7'),
    'TEast': dict(name='东侧', file='20230106205824youfang51.jpg', size=(1920, 1302), eye=(-4.23505, 97.60819, 4.65055), angle=(-2.41517, .0053, -.00321), f=756.28, centre=(960, 900.76), aspect=.9695, crop=(0, 0, 1920, 1302),
                  note='阳台 12 个角、三道金属缝和一根桥柱，残差多在 1.5 像素内，中间一道金属缝差 4 像素。砖面放在 x = -12.42（平面外轮廓）；若放在 -12.65，南段的 y 会小 0.2 至 0.4 m')}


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
