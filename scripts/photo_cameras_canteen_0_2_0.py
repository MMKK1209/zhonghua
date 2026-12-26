"""食堂 0.2.0 和全校 0.5.1 新用的两个照片机位。用法同 photo_cameras_canteen_0_1_0.py；渲染图可以入库，照片不要入库。

    blender -b 全校.blend --factory-startup --disable-autoexec -P scripts/photo_cameras_canteen_0_2_0.py -- 输出目录 前缀 [CRun CFront]

CRun 是电梯唯一的依据：走道西南角、藕红盒四角、砖盒、白框边和藕红窗框共 12 个点一起解，残差中位 1.4 像素，最大 7 像素；1 像素约 4 cm。
CFront 用训练馆窗边、门套和走道挡板解，球场线和篮筐只作参考；近处的东西比图上标高大约 9%，原因没有查清，量楼梯时按标高差收回。
"""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import photo_cameras as base
import photo_cameras_canteen_0_1_0 as old

F = '食堂体育馆/'
NEW = {
    'CRun': dict(name='跑操视频', file=F+'el01_新电梯_小红书跑操_2026-11.jpg', size=(1280, 720), eye=(-38.924, -72.325, 1.913), angle=(.071, -.037, -.012), f=1130.443, centre=(640, 360), crop=(120, 0, 860, 370), note='见文件开头'),
    'CFront': dict(name='红色楼梯正面', file=F+'hl01_红色楼梯正面_小红书_2026-05.jpg', size=(1280, 720), eye=(-1.783, -197.1439, 2.1503), angle=(.5141, -.0302, -.0104), f=1217.131, centre=(640, 360), crop=(300, 100, 1180, 620), note='见文件开头')}
old.CAMERAS.clear()
old.CAMERAS.update(NEW)
base.CAMERAS.clear()
project, ray = old.project, old.ray

if __name__ == '__main__':
    old.render()
