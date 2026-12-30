"""教学楼 0.2.6 的饮水机房间，也能渲染 0.2.5 作对照。用法同 preview_teaching_0_1_0.py：输出目录 前缀 [draft] [镜头名...]。模型不保存。

内景在筒灯的位置加了面光源，只影响预览。名字以 Plan 开头的是剖切俯看：藏起吊顶和上面的楼层。
"""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import preview_teaching_0_1_0 as Q
from mathutils import Matrix, Vector
import teaching_0_2_0 as W
import teaching_water_0_2_6 as L

bpy = Q.P.bpy
F, G = 1.15, 5.45                                             # 一层、二层楼面
SHOTS = {'Gallery': ((-15.80, 53.90, G+1.62), (-14.05, 54.85, G+.92), 17), 'GalleryDoor': ((-18.5, 55.70, G+1.6), (-14.2, 54.72, G+1.05), 28),
         'South': ((-35.10, 10.15, F+1.95), (-34.42, 13.3, F+1.25), 18), 'SouthDoor': ((-34.75, 6.6, F+1.65), (-34.55, 12., F+1.45), 24)}
PLANS = {'PlanGallery': ((-14.9, 54.6, G+9.), (-14.9, 54.7, G), 60), 'PlanSouth': ((-34.5, 11.6, F+10.), (-34.5, 11.7, F), 42)}
DOORS = {'GalleryDoor': 'JX_2F_长廊_M03_门扇', 'SouthDoor': 'JX_1F_南楼_M17_门扇'}


def lamps():
    for name, r in L.ROOMS.items():
        z = (F if name == '南饮' else G)+r['rise']+L.CEIL-.03
        for x, y in r['lamps']:
            l = bpy.data.lights.new('预览灯', 'AREA')
            l.size, l.energy = .35, 26
            o = bpy.data.objects.new('预览灯', l)
            o.matrix_world = W.WORLD@Matrix.Translation(Vector((x, y, z)))
            o.visible_camera = o.visible_glossy = False
            bpy.context.scene.collection.objects.link(o)


if __name__ == '__main__':
    a = sys.argv[sys.argv.index('--')+1:]
    plan = any(v in PLANS for v in a)
    Q.P.SHOTS = PLANS if plan else SHOTS
    if plan:
        up = '2345' if 'PlanSouth' in a else '345'
        for o in bpy.data.objects:
            if o.type == 'MESH' and (o.name[3:4] in up or any(q in o.name for q in ('吊顶', '平顶', '筒灯', '边梁')) or o.name.startswith(('JX_屋', 'JX_东墙'))):
                o.hide_render = True
    else:
        for n, d in DOORS.items():                             # 对着门看时把门扇藏起来
            if n in a:
                bpy.data.objects[d].hide_render = True
        Q.LIFTED.update({k: 3. if k == 'GalleryDoor' else 1.2 if 'Door' in k else .2 for k in SHOTS})
        old = Q.P.sky
        Q.P.sky = lambda s: (old(s), lamps())
    Q.P.main()
