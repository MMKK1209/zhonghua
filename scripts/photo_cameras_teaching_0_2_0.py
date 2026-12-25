"""教学楼 0.2.0 样板间的两个照片机位。用法同 photo_cameras_teaching_0_1_1.py。渲染图可以入库，照片和拼图不要入库。

    blender -b 模型.blend --factory-startup --disable-autoexec -P scripts/photo_cameras_teaching_0_2_0.py -- 输出目录 前缀 [RoomFront RoomBack]

照片是同型的另一间教室，多半在一层，机位换算到二层样板间：平面位置不变，高度从二层楼面算。所以格栅、灯和窗顶会比照片低，桌椅的排法也不同。
RoomFront  IMG_7455。墙角、北窗窗台、前门洞共 7 点，墙裙高和门洞高一起求：墙裙 1.28 m，门洞顶 2.79 m。均方残差约 3 像素，最大 8 像素。
           用它量讲台一侧的所有物件。白板宽 5.07 m、讲桌宽 1.23 m，讲桌与平面上的 1.26 m 相符。
RoomBack   IMG_7454。北墙门窗、墙角和讲桌共 17 点。北墙上的点残差多在 4 像素内，后门一带 11 像素；机位落在前门外，渲染时裁掉前 2 m 的门和墙。
           近处的讲桌脚差 90 像素，讲台远角差 40 像素，没有查清原因，所以只用它量北墙、后墙、灯和空调，不量近处。
"""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import photo_cameras_teaching_0_1_1 as last
from teaching_plan import F

FLOOR = F[1]
SIZE = dict(size=(2556, 1179), centre=(1278, 589.5), crop=(230, 0, 2326, 1179))
NEW = {
    'RoomFront': dict(name='样板间讲台', file='IMG_7455.PNG', eye=(-79.101, 14.356, FLOOR+1.319), angle=(-.051, -.091, .004), f=1221.7, clip=.3, note='7 点', **SIZE),
    'RoomBack': dict(name='样板间后墙', file='IMG_7454.PNG', eye=(-72.4179, 8.6014, FLOOR+1.2668), angle=(2.1014, -.1173, .0024), f=1143.79, clip=2.0, note='17 点，近处不准', **SIZE)}
last.NEW.update(NEW)
CAMERAS = last.CAMERAS
CAMERAS.update(NEW)
project, ray = last.project, last.ray


def render():
    import bpy

    def light(*_):
        v = bpy.context.scene.view_settings
        k = bpy.context.scene.camera.name.split('_', 1)[1].split('.')[0]
        v.exposure = {'RoomFront': 1.5, 'RoomBack': 1.3}.get(k, -.1)      # 只影响预览
    bpy.app.handlers.render_init.append(light)
    if not [a for a in sys.argv[sys.argv.index('--')+3:] if a in CAMERAS]:
        sys.argv += list(NEW)
    o = bpy.data.objects.get('JX_2F_南楼_M04_门框')           # 前门按照片打开
    if o:
        o['开度'] = .97
        o.update_tag()
        bpy.context.view_layer.update()
    last.render()


if __name__ == '__main__':
    render()
