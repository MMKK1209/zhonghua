"""教学楼 0.1.1 新增的三个机位，连同 0.1.0 的五个一起用。用法同 photo_cameras_teaching_0_1_0.py。渲染图可以入库，照片和拼图（有人像）不要入库。

    blender -b 模型.blend --factory-startup --disable-autoexec -P scripts/photo_cameras_teaching_0_1_1.py -- 输出目录 前缀 [镜头名...]

SnowS  2026-12-25 用户放入的雪景视频，1 秒处。28 个角点（长廊两跨、三至五层栏板上下沿）加 6 条水平线，均方残差 0.7 像素。
       不给院子，机位自己落在中楼二层南外廊；按北院拟合，残差 1.9 像素，机位落进教室，所以拍的是南院。同一角度的 jx04 也是南院，来源索引写成北院，有误。
SnowN  jx24。14 个角点，均方残差 0.9 像素，机位落在中楼二层北外廊东端，拍的是北院。
Group  合影背景里的长廊和南院电梯。焦距按相机记录的 45 mm（7500 像素）固定，17 个角点均方残差 3.9 像素；机位在南楼三层北外廊。女儿墙顶量得比模型低 0.25 m，电梯井顶按与女儿墙的相对高度取。

斜柱不能只用一张照片加“柱脚在 26.60”去求：0.1.0 就是这样把转角平台的柱脚算偏了 1.5 m。SnowS 与 TYard 交会，再加“边梁下半截与斜柱同在一个斜面”，两张照片的柱边相差不到 0.4 m。
clip：渲染时裁掉机位前几米内的东西。视频是贴着栏板拍的，机位差 0.2 m 就会被栏板或柱子挡住。
"""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import photo_cameras as base
import photo_cameras_teaching_0_1_0 as old

NEW = {
    'SnowS': dict(name='南院雪景', file='export_1798181436318.MP4', size=(1280, 720), eye=(-64.5468, 50.70538, 6.88931), angle=(-1.00574, -.1158, .00209), f=823.48, centre=(640, 360), crop=(0, 0, 1280, 720), clip=6., note='视频第 1 秒'),
    'SnowN': dict(name='北院雪景', file='教学楼/jx24_北院水池与北楼斜柱平台_2026-12.jpg', size=(1148, 646), eye=(-21.7777, 63.47311, 6.90471), angle=(2.57645, -.02823, .01172), f=1291.08, centre=(574, 323), crop=(0, 0, 1028, 641), clip=4., note='截图是整帧左侧 1028 像素'),
    'Group': dict(name='南院电梯', file='148F07F602893B5BE22C11AA196A0A43.png', size=(4000, 6000), eye=(-80.3436, 18.98595, 10.86391), angle=(.36594, -.14463, .00295), f=7500.08, centre=(2000, 3000), crop=(900, 300, 3900, 2000), clip=6., note='只看背景')}
CAMERAS = old.CAMERAS
CAMERAS.update(NEW)
project, ray = old.project, old.ray


def render():
    import bpy

    def clip(*_):
        c = bpy.context.scene.camera
        k = c.name.split('_', 1)[1].split('.')[0]
        c.data.clip_start = NEW.get(k, {}).get('clip', .05)
    bpy.app.handlers.render_init.append(clip)
    old.render()


if __name__ == '__main__':
    render()
