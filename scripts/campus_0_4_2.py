"""全校 0.4.2：从 0.4.1 增量改操场。STREAM V6.9.4、行政楼 0.2.1、教学楼 0.2.4 不变。

blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P scripts/campus_0_4_2.py [-- 输出.blend]

改动：跑道往南 1.0 m，外缘补红边和路缘；六片篮球场改成 27.4 x 15.1 m，篮球架和球场灯跟着移；西侧高杆灯改位置，西北角补一座。
做法与 0.4.1 相同：操场地面整张重算，算出来没变的对象换回旧的。
"""
import csv
import json
from math import atan2, pi
from pathlib import Path
import sys

import bpy
from mathutils import Matrix

sys.path.insert(0, str(Path(__file__).resolve().parent))
import campus_0_4_1 as Q
import field_plan_0_4_2 as F
from campus_0_3_0 import I, M, MODEL, ROOT

P = Q.P
BASE, OUT = MODEL/'Zhonghua_Yuhua_0_4_1.blend', MODEL/'Zhonghua_Yuhua_0_4_2.blend'
PREV = ROOT/'previews/Campus_0_4_2'
VERSION, REVIEW = '0.4.2', '全校 0.4.2 复核'
VIDEO = Q.VIDEO
SAT = 'Esri 卫星影像 2025-06-05'
for m in (P, Q):
    m.F, m.VERSION, m.REVIEW = F, VERSION, REVIEW

MOVED_LAMPS = [f'CC_球场灯_{i+1:02d}' for i in range(len(F.LAMPS))]
TRACK = '形状按总平面；位置由卫星影像和四帧航拍定，比总平面靠南 1.0 m，误差约 0.4 m'
Q.INFO.update({'跑道与红色塑胶': (P.SITE+'；'+VIDEO+'；'+SAT, TRACK+'；外缘红边宽 1.1 m 由影像和航拍量', '其他起终点和分道标记没有做；路缘宽 0.15 m 为推定；北半圆的球场线误差约 1 m'),
               '篮球场': (VIDEO+'；用户 2026-12-26 同意改长', '长 27.4、宽 15.1 m 由四帧航拍平差，误差约 0.3 m；北三片只拍到一部分，照南三片', '三分线按距边线 0.9 m、半径 6.75 m 画，没有近照'),
               '铺装': (P.SITE+'；'+P.SAT, '范围按影像描，树池按总平面；与跑道的交界跟着跑道往南移', '铺装样式；树没有建'),
               '足球场': (P.SAT+'；'+P.PHOTO, '草坪和场线由影像量，照片反算核对过北边和东边；四角跟着跑道内圈收', '小场地的细线没有做'),
               '坡地': (P.SITE+'；'+Q.SAT, '无标高，按四周地面顺接推定', '南边红线离跑道红边只有约 1 m，坡因此偏陡，实际绿地宽得多；绿化没有建'),
               '挡墙': (P.SITE+'；'+VIDEO, '高差由两侧地面定；台阶踢面按推定级数', '球场东南角与南环路之间的矮挡墙，航拍里能看到有高差，看不清做法')})


def objects(log):
    def note(o, sure, todo, what, basis=VIDEO):
        o['全校版本'], o['依据'], o['可信度'], o['未核实'], o[REVIEW] = VERSION, basis, sure, todo, what

    def move(o, x, y, z=0.0, turn=0.0):
        o.matrix_world = M@Matrix.Translation((x, y, z))@Matrix.Rotation(turn, 4, 'Z')
    ob = bpy.data.objects
    for n, y in F.HOOPS_Y.items():
        o = ob[f'CC_篮球架_{n}_东']
        move(o, F.COURT[1]+.25, y, 0, pi)
        o[REVIEW], o['全校版本'], o['未核实'] = '跟着东端线往东移 2.7 m', VERSION, '柱上的字看不清，没有做'
        if n[0] == '南':
            o = ob[f'CC_篮球架_{n}_西']
            move(o, F.COURT[0]-F.POST, y)
            o[REVIEW], o['全校版本'] = '场地加宽后中心略移，跟着移', VERSION
    for i, (x, y) in enumerate(F.LAMPS):
        o = ob[MOVED_LAMPS[i]]
        move(o, x, y)
        note(o, '柱脚由 dy06 反算，误差约 0.3 m，立在两片球场之间' if y < -150 else '照南三片推定', '北三片的灯位' if y > -150 else '无', '按航拍改位置，原来的 x 是 -5.2 和 9.7')
    for k, D in (('排球网', F.VOLLEY), ('羽毛球网', F.BADMINTON)):
        for n, (x, y) in D.items():
            o = ob[f'CC_{k}_{n}']
            move(o, x, y)
            o[REVIEW], o['全校版本'] = '场地线跟着跑道往南，网跟着移', VERSION
    x, y = F.MASTS['西']
    o = ob['CC_高杆灯_西']
    move(o, x, y, P.HEIGHT(x, y), atan2(F.CY-y, F.CX-x))
    note(o, '柱脚由 dy08、dy09 两帧反算，与 2025-11 照片里的方位相符，误差约 1 m', '高 20 m 由照片估；灯具细部', '改位置，原来在 (-115, -190)')
    me = o.data
    x, y = F.MASTS['西北']
    o = ob.new('CC_高杆灯_西北', me)
    move(o, x, y, P.HEIGHT(x, y), atan2(F.CY-y, F.CX-x))
    bpy.data.collections['操场_灯'].objects.link(o)
    note(o, '柱脚由 dy01 反算，误差约 0.3 m；画面里只看到柱子下段', '高度和灯具照另外三座', '新建')
    keep, F.R_OUT = F.R_OUT, F.R_RED+F.KERB-.08              # 边石原来收在道线外 0.10 m，现在收在路缘外 0.02 m
    for k, d in (('北', -1), ('南', 1)):
        o = ob['CC_花园_台阶边石_'+k]
        me, name = o.data, o.data.name
        me.name = '旧'
        o.data = Q.cheek(d).mesh('CC_花园_台阶边石_'+k)
        assert o.data.name == name
        o[REVIEW], o['全校版本'] = '跑道外缘加红边，边石收短', VERSION
    F.R_OUT = keep
    log['灯脚调整'] = {}
    for o in bpy.data.collections['操场_灯'].objects:             # 坡地重算后，坡上的灯脚跟着调
        if '高杆灯' in o.name:
            q = I@o.matrix_world
            z = P.HEIGHT(q.translation.x, q.translation.y)
            if abs(z-q.translation.z) > .02:
                log['灯脚调整'][o.name] = [round(q.translation.z, 3), round(z, 3)]
                q.translation.z = z
                o.matrix_world = M@q
                o[REVIEW] = '坡地重算，灯脚标高跟着调'


def pending():
    with (ROOT/'previews/Campus_0_4_1/pending.csv').open(encoding='utf-8-sig', newline='') as f:
        rows = list(csv.reader(f))
    by = {r[0]: r for r in rows}
    by['G37'][1:] = ['高杆灯', '-107', '-68', '四座。西侧、西北两座由航拍反算；东北那座柱脚被挡，位置误差约 5 m', '四座同一样式，高 20 m', '东北那座和灯具的近照']
    by['G41'][1:] = ['篮球场', '0', '-140', '六片已改成 27.4 × 15.1 m；北三片航拍只拍到一部分；场地东边的矮墙、绿篱和食堂外的走道没有建', '北三片照南三片；东端线外留 1.5 m 红色塑胶', '北三片俯拍；建食堂时一并做矮墙']
    by['G42'][1:] = ['跑道南侧绿地', '-50', '-228', '总平面的红线离跑道红边只有约 1 m，航拍里绿地还有十来米宽，围栏在更外面', '红线没有动，坡在 1 m 内落下去', '南侧围栏的实际位置']
    by['G43'][1:] = ['跑道位置', '-64', '-141', '形状与总平面相符，位置比总平面靠南约 1.0 m（卫星影像 0.6、航拍 1.5 左右）', '取 1.0 m，误差约 0.4 m', '跑道竣工图或实测']
    PREV.mkdir(parents=True, exist_ok=True)
    with (PREV/'pending.csv').open('w', encoding='utf-8-sig', newline='') as f:
        csv.writer(f).writerows(rows)
    return len(rows)-1


def main():
    args = sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
    out = Path(args[0]).resolve() if args else OUT
    bpy.ops.wm.open_mainfile(filepath=str(BASE))
    log = {}
    Q.ground(log)
    for n in log['改边的场地']:
        bpy.data.objects[n][REVIEW] = '操场范围往东、往南扩，边上改接「场地_操场_…」'
    bpy.context.view_layer.update()
    objects(log)
    s = bpy.context.scene
    s.name = f'南京市中华中学 · 雨花校区 {VERSION}'
    s['全校版本'], s['操场版本'] = VERSION, VERSION
    dup = [m.name for m in bpy.data.materials if m.name[-4:-3] == '.' and m.name[-3:].isdigit()]
    assert not dup, dup
    log['待核'] = pending()
    print('LOG', json.dumps(log, ensure_ascii=False), flush=True)
    bpy.data.orphans_purge(do_local_ids=True, do_linked_ids=True, do_recursive=True)
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(out), compress=not args)
    print('SAVED', out, flush=True)


if __name__ == '__main__':
    main()
