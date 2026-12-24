"""全校模型 0.1.1：地面与 0.1.0 相同，STREAM 换成 V6.9.3。

blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P scripts/campus_0_1_1.py

地面分区、台阶、挡墙和预留位置都取自 campus_0_1_0.py，不另存一份。
"""
from pathlib import Path
import csv, sys
import bpy
sys.path.insert(0, str(Path(__file__).resolve().parent))
import campus_0_1_0 as C

VERSION, STREAM = '0.1.1', 'V6.9.3'
C.SRC = C.ROOT/'models/blender/STREAM_V6_9_3.blend'
C.OUT = C.ROOT/'models/blender/Zhonghua_Yuhua_0_1_1.blend'
C.PREV = C.ROOT/'previews/Campus_0_1_1'
C.VERSION = VERSION

def pending():
    """0.1.0 的待核清单去掉已解决的 G12、G13，加上新的。"""
    with open(C.ROOT/'previews/Campus_0_1_0/pending.csv', encoding='utf-8-sig', newline='') as f: rows = list(csv.reader(f))
    keep = [r for r in rows if r[0] not in ('G12', 'G13')]
    keep.append(['G15', 'STREAM 西侧大楼梯下的 31.05 平台', '-1.4', '-15.9', '报告厅屋面还没建，平台四边敞开；图上花槽在平台上继续向南', '保留 0.1.0 的板和两根柱', '有平面和照片，建报告厅时一并做'])
    with open(C.PREV/'pending.csv', 'w', encoding='utf-8-sig', newline='') as f: csv.writer(f).writerows(keep)

if __name__ == '__main__':
    C.main()
    sc = bpy.context.scene
    sc['STREAM版本'] = STREAM
    sc['范围'] = f'地面、地面上的台阶、挡墙、各楼预留位置和 STREAM {STREAM}。其他楼、天桥、树和场地小品未建。'
    bpy.ops.wm.save_as_mainfile(filepath=str(C.OUT), compress=True)
    pending()
    print('SAVED', VERSION, 'STREAM', STREAM)
