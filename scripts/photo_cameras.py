"""由照片反算出的相机，用来量尺寸和渲染同机位对照图。照片在仓库外的 references/，含人像的只在本地用，渲染图可以入库，照片拼图不要入库。

量尺寸（普通 Python，要 numpy）：
    import photo_cameras as C
    C.project('白天', (-75.05, -45.40, 17.35))        # 局部坐标 → 像素
    C.ray('白天', 380, 470, 'y', -45.40)               # 像素 → 指定平面上的点
同机位渲染（模型不保存）：
    blender -b 模型.blend --factory-startup --disable-autoexec -P scripts/photo_cameras.py -- 输出目录 前缀 [镜头名...]

坐标是全校局部坐标（米，x 向东、y 向北，z=0 即 25.60）。单体和全校文件里的对象都已带同一个 -15° 旋转和平移，两种文件都能用。
「夜景」是左右镜像的自拍，像素按翻正后的画面计（u' = 1440-u）。
"""
from pathlib import Path
import sys

import numpy as np

# 照片文件、画面宽高（像素按这个尺寸计）、位置、yaw、pitch、roll（弧度）、焦距和主点（像素）、渲染时的裁切框、核对方法
CAMERAS = {
    'Day': dict(name='白天', file='xhs_回忆录2_07.jpg', size=(1440, 1080), eye=(-126.511, -199.073, 1.496), angle=(7.23004, 0.03185, 0.0067), f=1203.7, centre=(720, 540), crop=(270, 425, 650, 600),
                note='一层门窗、凹槽和檐口共 24 个控制点。南面竖片与夜景互相核对，21 根差值不超过 0.21 m'),
    'Night': dict(name='夜景', file='xhs_雨花奇妙夜_05.jpg', mirrored=True, size=(1440, 1080), eye=(-59.393, -92.31, 1.511), angle=(1.5539, -0.14787, 0.00973), f=1030.43, centre=(720, 540), crop=(335, 0, 1440, 460),
                  note='先左右翻正。白框四角、一层两扇窗和 21 根竖片，残差多在 4 像素内，最大 8.5 像素'),
    'Air': dict(name='航拍', file='微信图片_20261224174537_90_16.jpg', size=(2360, 1572), eye=(-100.259, -119.907, 110.333), angle=(1.04627, -0.47611, 0.01792), f=1851.63, centre=(1180, 786), crop=(740, 1080, 1900, 1572),
                note='18 根竖片、5 扇一层窗和西面凹槽，南面残差多在 1 像素左右；西面有 4 至 10 像素的系统偏差，量西面要先平移改正'),
    'Under': dict(name='架空层', file='微信图片_20261224174535_89_16.jpg', size=(1700, 1104), eye=(-40.037, -61.291, 1.369), angle=(0.06289, 0.02193, 7e-05), f=1605.09, centre=(865.98, 716.49), crop=(0, 100, 1000, 1104),
                  note='照片缩到宽 1700。11 个柱脚角点、平台挡板东端两点和休息平台折点，残差多在 5 像素内；取代 0.1.0 之后只用 4 个地面点的拟合')}


def camera(key):
    return CAMERAS.get(key) or next(c for c in CAMERAS.values() if c['name'] == key)


def basis(c):
    yaw, pit, roll = c['angle']
    fw = np.array([np.cos(pit)*np.cos(yaw), np.cos(pit)*np.sin(yaw), np.sin(pit)])
    rt = np.cross(fw, [0, 0, 1])
    rt /= np.linalg.norm(rt)
    up = np.cross(rt, fw)
    return fw, rt*np.cos(roll)+up*np.sin(roll), up*np.cos(roll)-rt*np.sin(roll)


def project(key, p):
    c = camera(key)
    fw, rt, up = basis(c)
    d = np.array(p, float)-c['eye']
    z = d@fw
    return c['centre'][0]+c['f']*(d@rt)/z, c['centre'][1]-c['f']*(d@up)/z


def ray(key, u, v, axis, value):
    c = camera(key)
    fw, rt, up = basis(c)
    r = fw+(u-c['centre'][0])/c['f']*rt-(v-c['centre'][1])/c['f']*up
    k = 'xyz'.index(axis)
    return np.array(c['eye'])+(value-c['eye'][k])/r[k]*r


def render():
    import bpy
    from mathutils import Matrix, Vector
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import preview_campus_0_2_0 as P
    args = sys.argv[sys.argv.index('--')+1:]
    out, tag = Path(args[0]).resolve(), args[1]
    out.mkdir(parents=True, exist_ok=True)
    s = bpy.context.scene
    r = s.render
    r.engine = 'CYCLES'
    p = bpy.context.preferences.addons['cycles'].preferences
    for kind in ('OPTIX', 'CUDA', 'HIP', 'ONEAPI'):
        try:
            p.compute_device_type = kind
        except TypeError:
            continue
        p.get_devices()
        if any(d.type == kind for d in p.devices):
            for d in p.devices:
                d.use = d.type == kind
            s.cycles.device = 'GPU'
            break
    P.sky(s)
    s.cycles.samples, s.cycles.use_denoising, s.cycles.max_bounces = 48, True, 6
    r.use_persistent_data = True
    s.view_settings.view_transform, s.view_settings.exposure = 'AgX', -.1
    r.image_settings.file_format, r.image_settings.quality = 'JPEG', 90
    for key in [a for a in args[2:] if a in CAMERAS] or CAMERAS:
        c = CAMERAS[key]
        w, h = c['size']
        fw, rt, up = basis(c)
        d = bpy.data.cameras.new('照片_'+key)
        d.sensor_width, d.sensor_fit, d.lens, d.clip_end = 36, 'HORIZONTAL', c['f']*36/w, 2000
        d.shift_x, d.shift_y = (w/2-c['centre'][0])/w, (c['centre'][1]-h/2)/w
        o = bpy.data.objects.new(d.name, d)
        s.collection.objects.link(o)
        turn = Matrix(((rt[0], up[0], -fw[0]), (rt[1], up[1], -fw[1]), (rt[2], up[2], -fw[2]))).to_4x4()
        o.matrix_world = P.M@Matrix.Translation(Vector(c['eye']))@turn
        x0, y0, x1, y1 = c['crop']
        r.resolution_x, r.resolution_y = w, h
        r.resolution_percentage = round(100*1500/(x1-x0))            # 裁切后宽约 1500 像素
        r.use_border, r.use_crop_to_border = True, True
        r.border_min_x, r.border_max_x, r.border_min_y, r.border_max_y = x0/w, x1/w, 1-y1/h, 1-y0/h
        s.camera, r.filepath = o, str(out/f'{tag}_Photo{key}.jpg')
        bpy.ops.render.render(write_still=True)
        print('DONE', key, flush=True)


if __name__ == '__main__':
    render()
