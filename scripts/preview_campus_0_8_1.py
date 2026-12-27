"""全校 0.8.1 的道闸、铁门和坡道，也能渲染 0.8.0 作对照。用法同 preview_campus_0_6_0.py：输出目录 前缀 [draft] [镜头名...]。模型不保存。

名字以 Open 结尾的镜头先把所有“开度”设为 1 再渲染；与别的镜头分开跑。
"""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import preview_campus_0_2_0 as P

P.SHOTS = {'CanteenGate': ((101.0, -97.0, 5.4), (91.6, -88.0, 4.0), 26), 'CanteenBarrier': ((97.2, -91.4, 4.9), (91.9, -89.2, 3.7), 26), 'CanteenAir': ((109, -72, 17), (89, -89.5, 3.2), 32), 'CanteenGateS': ((86.2, -91.0, 4.8), (88.0, -98.8, 3.9), 26),
           'CanteenGateN': ((87.2, -86.6, 5.0), (87.9, -79.1, 4.3), 26), 'Case': ((94.0, -91.6, 4.3), (92.0, -93.2, 3.6), 32), 'GateNorth': ((3.5, 119.0, 5.4), (5.0, 103, 4.0), 26), 'NorthAir': ((-6, 121, 21), (4, 93, 1.0), 30),
           'NorthBarrier': ((6.6, 109.2, 4.9), (3.2, 102.5, 3.4), 26), 'RampNorth': ((4.0, 101.2, 5.6), (4.0, 88, .7), 22), 'RampWest': ((-89.3, -33.5, 2.6), (-89.3, -20, -1.6), 26), 'WestAir': ((-103, -38, 13), (-89, -21, -1.5), 30),
           'RingAir': ((19, 61, 19), (3.6, 88, 1.8), 28), 'RingSouth': ((11.8, 71.6, 5.6), (4.4, 78.5, 3.9), 24), 'RingWest': ((-7.5, 76.5, 5.0), (1.5, 81.5, 3.2), 24),
           'Drain': ((3.0, 106.2, 4.6), (3.6, 103.9, 3.0), 30), 'CanteenOpen': ((109, -72, 17), (89, -89.5, 3.2), 32), 'BarrierOpen': ((97.2, -91.4, 4.9), (91.9, -89.2, 4.6), 22), 'NorthOpen': ((3.5, 113.0, 5.2), (4.2, 102, 4.6), 26)}

if __name__ == '__main__':
    names = [a for a in sys.argv[sys.argv.index('--')+3:] if a != 'draft']
    if names and all(n.endswith('Open') for n in names):
        import bpy
        for o in bpy.data.objects:
            if o.name.startswith('CC_入口_') and '开度' in o.keys():
                o['开度'] = 1.
                o.update_tag()
        bpy.context.view_layer.update()
    P.main()
