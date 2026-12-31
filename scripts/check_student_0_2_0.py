"""Blender --factory-startup -b -P scripts/check_student_0_2_0.py -- [render]"""
from pathlib import Path
import sys
import bpy, math
from mathutils import Vector as V
sys.path.insert(0,str(Path(__file__).resolve().parent))
import student_0_2_0 as st

bpy.ops.wm.open_mainfile(filepath=str(st.path))
s=bpy.context.scene
ar,=[o for o in s.objects if o.type=='ARMATURE']
objs=[o for o in s.objects if o.type=='MESH' and o.parent==ar]
report=[]
def check(label,ok,detail=''):
    report.append(('通过 ' if ok else '失败 ')+label+' '+str(detail))
    print(report[-1],flush=True)
check('单位',s.unit_settings.system=='METRIC' and s.unit_settings.scale_length==1)
ref=st.old.skeleton()
bones=ar.data.bones
check('与工程 Manny Simple 骨名差集为空',set(ref)==set(bones.keys()),len(bones))
check('父级一致',all((b.parent.name if b.parent else None)==ref[b.name][0] for b in bones))
d=max((b.head_local*100-ref[b.name][1].translation).length for b in bones)
check('参考关节最大偏差，毫米',d<.001,d*10)
err=max(abs(b.matrix_local[i][j]-ref[b.name][1][i][j]) for b in bones for i in range(3) for j in range(3))
check('坐标换算后参考旋转矩阵最大分量误差',err<.0001,err)
check('只有一个根', [b.name for b in bones if not b.parent]==['root'])
images=[im for im in bpy.data.images if im.source=='FILE' and im.users>0]
check('内嵌贴图',len(images)>=5 and all(im.packed_file and im.size[0]>0 for im in images),[im.name for im in images])
check('没有未打包的依赖',not bpy.utils.blend_paths(absolute=True,packed=False),bpy.utils.blend_paths(absolute=True,packed=False))
check('面部和手部有 UV',all(o.data.uv_layers.active for o in objs if any(k in o.name for k in ['头颈','手掌','眼球','眉毛','睫毛','黑色短发'])))
def sig(o):
    import hashlib, numpy as np
    xyz=np.empty(len(o.data.vertices)*3,dtype=np.float32)
    o.data.vertices.foreach_get('co',xyz)
    return hashlib.sha256(xyz.tobytes()).hexdigest(),len(o.data.polygons),tuple(o.matrix_world.translation)
base={o.name:sig(o) for o in objs}
def rest(ar):
    return {b.name:tuple(b.matrix_local[i][j] for i in range(4) for j in range(4)) for b in ar.data.bones}
arm0=rest(ar)

check('复核属性',all(all(k in o for k in ['依据','可信度','未核实']) for o in objs+[ar]))
check('角色网格全部参与变形',len(objs)==len([o for o in s.objects if o.type=='MESH'])-1 and all(o.modifiers[-1].object==ar for o in objs),len(objs))
check('顶点组属于参考骨架',all(g.name in bones for o in objs for g in o.vertex_groups))
weights=[[v.weight for v in pt.groups] for o in objs for pt in o.data.vertices]
check('归一化、无漏绑、最多四个权重',all(1<=len(w)<=4 and abs(sum(w)-1)<.00001 for w in weights),f'{len(weights)} 点，最多 {max(map(len,weights))} 个权重')
check('无零面积面',[o.name for o in objs if any(p.area<1e-15 for p in o.data.polygons)]==[],[o.name for o in objs if any(p.area<1e-15 for p in o.data.polygons)])
def sample():
    deps=bpy.context.evaluated_depsgraph_get()
    return {o.name:[v.co.copy() for v in o.evaluated_get(deps).data.vertices] for o in objs}
saved=sample()
for mode in ['bind','test','stand']:
    st.old.pose(ar,mode)
    data=sample()
    zs=[p.z for ps in data.values() for p in ps]
    check(mode+' 高度与有限坐标',1.76<max(zs)<1.91 and abs(min(zs))<.003 and all(math.isfinite(p.length) for ps in data.values() for p in ps),f'{min(zs):.5f} ~ {max(zs):.5f} m')
    if mode=='test':
        for name in ['手掌_l','跑鞋_底_l','秋装_双条袖_l','秋装_长裤_l','秋装_衣身','头颈']:
            key='ST_学生_'+name
            move=max((a-b).length for a,b in zip(data[key],saved[key]))
            check('屈肘抬腿的最大位移 '+name,move>.09 if name.endswith('_l') else (.01<move<.12 if name=='秋装_衣身' else move<1e-4),round(move,4))
    elif mode=='stand':
        worst=max((a-b).length for k in data for a,b in zip(data[k],saved[k]))
        check('恢复站姿与保存时差异，米',worst<1e-5,worst)
bpy.ops.wm.open_mainfile(filepath=str(st.old.path))
ar0=next(o for o in bpy.context.scene.objects if o.type=='ARMATURE')
check('与 0.1.0 骨架参考矩阵一致',arm0==rest(ar0))
unchanged=[];unexpected=[]
for o in bpy.context.scene.objects:
    if o.type!='MESH' or o.parent!=ar0 or o.users_collection[0].name.startswith('01 '):continue
    if base.get(o.name)==sig(o):
        unchanged.append(o.name)
    elif not any(k in o.name for k in ['衣身','门襟','扣芯','暗扣','口袋','左胸','长裤','裤侧缝','双条袖']):
        unexpected.append(o.name)
check('服装鞋履计划外顶点差异',not unexpected,f'保持一致 {len(unchanged)} 件，计划外 {unexpected}')
(st.prev/'check.txt').write_text('\n'.join(report)+'\n',encoding='utf8')
if 'render' in sys.argv:
    bpy.ops.wm.open_mainfile(filepath=str(st.path))
    for k in ('portrait','front','test','detail','bind','back','side'):
        st.render(k,100)
assert all(r.startswith('通过') for r in report)
