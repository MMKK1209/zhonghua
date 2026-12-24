"""给 photo_cameras.py 加上三个录屏机位。用法相同，录屏有人像，只在本地用；渲染图可以入库，录屏画面和拼图不要入库。

blender -b 模型.blend --factory-startup --disable-autoexec -P scripts/photo_cameras_0_1_2.py -- 输出目录 前缀 [noscreen] [镜头名...]
noscreen：渲染时隐藏东面大屏，用来对照大屏安装以前的录屏。模型不保存。
像素按 1280×592 的录屏画面计，主点取画面中心。镜头参数和位置都由控制点拟合，录屏没有原始参数。
"""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import photo_cameras as C

SIZE, MID = (1280, 592), (640, 296)
C.CAMERAS.update({
    'VideoWest': dict(name='录屏西面', file='2b32abaf3bc0a2ceb00571b605224a42.mp4', size=SIZE, eye=(-169.1171, -79.10479, 120.09908), angle=(-.01474, -.61435, -.00446), f=800.36286, centre=MID,
                      crop=(240, 450, 430, 560), note='第一段约 9.5 秒。8 个控制点，凹槽按中线，残差最大 1.4 像素，合 0.25 m'),
    'VideoEast': dict(name='录屏东面', file='2b32abaf3bc0a2ceb00571b605224a42.mp4', size=SIZE, eye=(-16.6675, -40.7444, 7.2636), angle=(2.9741, .0089, -.0064), f=394.725, centre=MID,
                      crop=(560, 0, 1160, 400), note='第一段约 0.15 秒。墙角、地面线和雨篷四角共 8 点，均方残差 6.4 像素，约 0.25 m。当时大屏还没装'),
    'VideoSouth': dict(name='录屏南面', file='c67aab2a8bb2c07679a97b24b09d9768.mp4', size=SIZE, eye=(-17.32666, -55.64368, 6.73789), angle=(2.88642, .07488, .01272), f=540.65, centre=MID,
                       crop=(560, 0, 1160, 420), note='第二段约 9.5 秒。6 根竖片的上下端和白色带、墙角共 16 点，均方残差 3.2 像素，最大 9 像素')})

if __name__ == '__main__':
    if 'noscreen' in sys.argv:
        import bpy
        bpy.data.objects['XZ_外立面_东面_大屏幕'].hide_render = True
    C.render()
