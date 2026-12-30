"""教学楼 0.2.5 的厕所，也能渲染 0.2.4 作对照。用法同 preview_teaching_0_1_0.py：输出目录 前缀 [draft] [镜头名...]。模型不保存。

内景在二层筒灯的位置加了面光源，只影响预览。名字以 Plan 开头的是剖切俯看：藏起吊顶和上面的楼层。
"""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import preview_teaching_0_1_0 as Q
from mathutils import Matrix, Vector
import teaching_0_2_0 as W
import teaching_restroom_0_2_5 as L

bpy = Q.P.bpy
Z = 5.45                                                      # 二层楼面
SHOTS = {
    'SouthWomen': ((-32.9, 15.55, Z+1.55), (-28.2, 15.9, Z+.95), 18), 'SouthMen': ((-28.3, 12.0, Z+1.6), (-32.6, 10.0, Z+.75), 18), 'SouthWash': ((-27.4, 15.2, Z+1.55), (-25.9, 16.9, Z+1.05), 18),
    'MiddleWomen': ((-29.1, 59.7, Z+1.55), (-26.0, 60.6, Z+.9), 18), 'MiddleMen': ((-29.1, 55.6, Z+1.6), (-26.2, 53.6, Z+.7), 18), 'NorthMen': ((-29.0, 92.6, Z+1.6), (-26.6, 90.8, Z+.7), 18),
    'GalleryWomen': ((-13.1, 59.0, Z+1.6), (-14.1, 61.2, Z+.8), 18), 'GalleryMen': ((-14.4, 58.2, Z+1.6), (-13.3, 56.3, Z+.8), 18), 'Stall': ((-30.25, 15.2, Z+1.7), (-30.23, 17.3, Z+.5), 18),
    'Clean': ((-25.8, 12.9, Z+1.6), (-27.4, 13.4, Z+.6), 18), 'Entry': ((-22.6, 14.6, Z+1.6), (-25.2, 16.0, Z+1.35), 26)}
PLANS = {'PlanSouth': ((-29.2, 13.3, Z+13.), (-29.2, 13.4, Z), 25), 'PlanMiddle': ((-28.5, 57.4, Z+13.), (-28.5, 57.5, Z), 26), 'PlanNorth': ((-28.6, 94.7, Z+13.), (-28.6, 94.8, Z), 26), 'PlanGallery': ((-14.4, 58.8, Z+13.), (-14.4, 58.9, Z), 36)}

def lamps():
    for room, ps in {**L.LAMPS, **{q: [(p[0]+(.7 if q == '南洁' else -.4), p[1])] for q, p in L.CLEAN.items()}}.items():
        for x, y in ps:
            l = bpy.data.lights.new('预览灯', 'AREA')
            l.size, l.energy = .35, 22
            o = bpy.data.objects.new('预览灯', l)
            o.matrix_world = W.WORLD@Matrix.Translation(Vector((x, y, Z+L.CEIL-.03)))
            o.visible_camera = o.visible_glossy = False
            bpy.context.scene.collection.objects.link(o)


if __name__ == '__main__':
    a = sys.argv[sys.argv.index('--')+1:]
    plan = any(v in PLANS for v in a)
    Q.P.SHOTS = PLANS if plan else SHOTS
    if plan:
        for o in bpy.data.objects:
            if o.type == 'MESH' and (o.name[3:4] in '345' or '吊顶' in o.name or '平顶' in o.name or '筒灯' in o.name or '边梁' in o.name or o.name.startswith(('JX_屋', 'JX_东墙'))):
                o.hide_render = True
    else:
        Q.LIFTED.update({k: 2.2 if k == 'Entry' else .2 for k in SHOTS})
        old = Q.P.sky
        Q.P.sky = lambda s: (old(s), lamps())              # 公用函数会藏起原有的灯，所以放在它后面
    Q.P.main()
