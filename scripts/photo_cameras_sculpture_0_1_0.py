"""广场雕塑的照片机位，用法同 photo_cameras_gate_0_7_0.py，对全校文件用。渲染图可以入库，照片和拼图不要入库。

    blender -b 全校.blend --factory-startup --disable-autoexec -P scripts/photo_cameras_sculpture_0_1_0.py -- 输出目录 前缀 [镜头名...]

四张照片和雕塑形状联合反算：同一条缎带转 90° 出现四次，从四张照片读336 个板边点。视高按常识约束，三张站着拍。北面那张前后位置定不下来（远近都一样准），假定站在 STREAM 室外红楼梯上，y = -12。
板边平均偏差 4 至 5 cm，最大约 15 cm。机位只用雕塑本身定，背景里的西大门没有参与，拿来核对过位置（见 references/广场雕塑/反算脚本/）。
SEast 借用西大门正面照的机位。
"""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import photo_cameras as old
import photo_cameras_gate_0_7_0 as gate

W, AT = '广场雕塑/', (49.5, -31., 4.)
at = lambda a, d, z: (AT[0]+d, AT[1]-a, AT[2]+z)
CAMERAS = old.CAMERAS
KEYS = {
    'SWest': dict(name='西面正视', file=W+'ds02_西面正视_初雪_小红书_2026-12.jpg', size=(1080, 1440), eye=at(-.230, -34.682, 1.454), angle=(-.01066, .12873, .00200), f=3498.1, centre=(540, 720), crop=(0, 240, 1080, 1440)),
    'SNorth': dict(name='北面', file=W+'ds04_近照和北面_拼图_小红书_2025-05.jpg（下半）', size=(1080, 1621), eye=(44.182, -11.998, 12.484), angle=(5.04739, -.06657, -.00062), f=1623.2, centre=(540, 1215), crop=(300, 900, 980, 1440)),
    'SNear': dict(name='东北近看', file=W+'ds04_近照和北面_拼图_小红书_2025-05.jpg（上半）', size=(1080, 1621), turn=2, eye=at(7.910, -12.910, 1.522), angle=(.57334, .22544, -.00477), f=1117.8, centre=(540, 405), crop=(200, 0, 900, 810)),
    'SDiag': dict(name='西南侧', file=W+'ds05_西南侧全景_小红书_2025-04.jpg', size=(1080, 1440), eye=at(12.770, -28.473, 1.349), angle=(.29322, -.04035, .00206), f=1010.8, centre=(540, 720), crop=(150, 300, 1080, 900)),
}
from math import cos, pi, sin
for c in KEYS.values():                                       # 拟合时每张都按“从西往东看”放，实际从别的方向拍的转回去
    k = c.pop('turn', 0)*pi/2
    x, y = c['eye'][0]-AT[0], c['eye'][1]-AT[1]
    c['eye'] = (AT[0]+x*cos(k)-y*sin(k), AT[1]+x*sin(k)+y*cos(k), c['eye'][2])
    c['angle'] = (c['angle'][0]+k, *c['angle'][1:])
KEYS['SEast'] = dict(gate.KEYS['GFront'], name='东面，校门外', crop=(800, 860, 1300, 1160))
CAMERAS.clear()
CAMERAS.update(KEYS)
project, ray, render = old.project, old.ray, old.render

if __name__ == '__main__':
    render()
