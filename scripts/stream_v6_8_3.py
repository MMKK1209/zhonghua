"""V6.8.3: resolve verified door finish conflicts without changing room layouts."""
from pathlib import Path
import sys

import bmesh
import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stream_v6_8_2 import ROOT, STEMS, NEW as OLD, path, read, solid
from classroom_layouts import CLASSROOMS, HALLS

NEW = 'V6_8_3'
OUT = ROOT/'previews'/NEW
ARTICLE = 'https://www.sohu.com/a/887468126_121124716'
CASE = 'https://www.chinaiol.com/News/Content/202211/21_41226.html'
USES = {1:'科学、实验及合班教学',2:'科学、实验及合班教学',3:'计算机与多媒体教学',4:'绘画、音乐等艺术教学'}
CORRIDOR = 'GEO-V6.7 2F 公共走廊 | 墙面与踢脚'
FRAME = 'GEO-V6.6 东南退台 | 门侧固定窗与上亮'
# Original zero-based polygon starts, six polygons per independent box.
# D03: a reversed run from the atrium finish boundary to the left jamb.
DROP = {'GEO-V6.1 1F | '+k:v for k,v in {
    '矿物涂料墙面':[60], '墙脚阴缝':[60], '炭灰踢脚线':[60], '踢脚压条':[60],
    '石材墙裙':[132], '墙裙压顶':[60], '墙裙护角':[120,126]}.items()}
# Retain the existing V6.7 end infills or V6.6 full wall skins.
DROP[CORRIDOR] = [2184,2226,2244,2286,2304,2346,2400,2442,270,252,168,1590,3234]
# (moving solid, adjoining solid, axis, moving end: 0=min or 1=max).
TRIM = {f'GEO-V6.7 2F {label} | 墙面与{finish}':runs for label,finish,runs in [
    ('N3','墙裙',[(192,186,0,0),(222,216,0,0)]),
    ('S2','墙裙',[(162,168,0,1)]),
    ('楼梯间 19','踢脚',[(18,36,1,1)]),
    ('W1','墙裙',[(270,264,0,0)]),
    ('W2','墙裙',[(144,138,1,0)]),
    ('公共走廊','踢脚',[(1482,1476,1,0),(774,768,1,0)]),
    ('辅助房间 13','踢脚',[(48,36,1,0)]),
    ('辅助房间 03','踢脚',[(96,84,0,0),(96,120,0,1)]),
    ('辅助房间 05','踢脚',[(36,24,1,0)]),
    ('辅助房间 04','踢脚',[(24,48,1,1)]),
    ('卫生间 21','墙裙',[(18,36,1,1)])]}
CHANGED = set(DROP) | set(TRIM) | {FRAME}


def move_end(bm, verts, axis, end, value):
    """Crop an axis-aligned prism, interpolating the existing mappings along its edges."""
    lo, hi = sorted({v.co[axis] for v in verts})
    assert lo < value < hi
    u = (value-lo)/(hi-lo)
    changed = [v for v in verts if v.co[axis]==(lo,hi)[end]]
    assert len(changed)==4
    for v in changed:
        for loop in v.link_loops:
            others = [a for a in loop.face.loops if a.vert.co[axis]!=v.co[axis]
                      and all(a.vert.co[k]==v.co[k] for k in range(3) if k!=axis)]
            if others:
                other, = others
                for layer in bm.loops.layers.uv.values():
                    loop[layer].uv = loop[layer].uv.lerp(other[layer].uv,u if end==0 else 1-u)
    for v in changed:
        v.co[axis] = value


def edit(o):
    assert o.data.users==1
    bm = bmesh.new()
    bm.from_mesh(o.data)
    bm.faces.ensure_lookup_table()
    def box(i):
        return solid(bm,i)[:2]
    for i,j,axis,end in TRIM.get(o.name,[]):
        verts,b = box(i)
        _,adjacent = box(j)
        value = adjacent[axis][1-end]
        assert .0001 < abs(b[axis][end]-value) < .045
        move_end(bm,verts,axis,end,value)
    if o.name==CORRIDOR:
        # D50: the sliver is useful only below the lintel and beyond the older wall.
        verts,_ = box(2802)
        ref = bpy.data.objects['GEO-V6.6 各翼 | 墙面、深色踢脚与顶缝'].data
        head = [ref.vertices[v].co for p in ref.polygons[972:978] for v in p.vertices]
        move_end(bm,verts,0,0,min(v.x for v in head))
        move_end(bm,verts,2,1,min(v.z for v in head))
    if o.name==FRAME:
        # S23/24 share a transom. Split at the continuous mullion, retaining both end caps.
        verts,b = box(78)
        _,post = box(66)
        assert b[1]==post[1]
        geom = list(verts)+list({e for v in verts for e in v.link_edges})+list({f for v in verts for f in v.link_faces})
        right = {v for v in bmesh.ops.duplicate(bm,geom=geom)['geom'] if isinstance(v,bmesh.types.BMVert)}
        move_end(bm,verts,0,1,post[0][0])
        move_end(bm,right,0,0,post[0][1])
    remove = []
    for i in DROP.get(o.name,[]):
        verts,b = box(i)
        if o.name==CORRIDOR:
            assert abs(b[2][0]-.11)<.0001 and abs(b[2][1]-4.106)<.0001
        else:
            assert b[0][1]-b[0][0]<.307
        remove.extend(verts)
    if remove:
        bmesh.ops.delete(bm,geom=remove,context='VERTS')
    bm.normal_update()
    bm.to_mesh(o.data)
    bm.free()
    o.data.update()
    o['V6.8.3'] = ('移除 D03 洞内反向生成的旧饰面' if 'V6.1' in o.name else
                   '横框在中柱两侧分别收口' if o.name==FRAME else '门头与邻墙涂层对接，原门框和结构墙不变')


def label_rooms(s):
    count = 0
    for floor in USES:
        for name,*_ in CLASSROOMS[floor]+HALLS[floor]:
            key = f'GEO-V6.7 {floor}F {name} | 墙面与墙裙'
            wall = s.objects[key]
            wall['V6.8.3 楼层用途'] = USES[floor]+'。设计分区，不能确定单间的科目和现用状态。'+ARTICLE
            wall['V6.8.3 实景边界'] = '校区实验室有格栅和四向嵌顶机的案例。墙裙、灯列、设备及本室位置未获逐间照片确认。'+CASE
            count += 1
    return count


def build(stem):
    s = read(stem, OLD)
    for key in sorted(CHANGED):
        edit(s.objects[key])
    count = label_rooms(s)
    print('Edited',len(CHANGED),'meshes, documented',count,'rooms',flush=True)
    s.name = stem+' V6.8.3'
    s['版本'] = 'V6.8.3 | 教室依据、自然采光和门头饰面复核'
    bpy.data.texts.new('关于模型 | V6.8.3').write(
        '设计分区见《时代建筑》2024 年第 6 期，马进、彭妍、叶凯威。'+ARTICLE+'\n'
        '校区实验室顶面设备参考 '+CASE+'。未按楼层用途推定某间教室的实际设备。\n'
        'D03 洞口旧墙面清除，二层门头和转角涂层对接，东南上亮横框止于中柱。\n'
        '灯光对照仅用于观察模型，未改变源灯具和玻璃。D167 外壳与梯下净高仍待详图。')
    s.render.filepath = '//../../previews/V6_8_3/'+stem+'_custom.png'
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(path(stem, NEW)), compress=True)


if __name__ == '__main__':
    assert bpy.app.background
    OUT.mkdir(exist_ok=True, parents=True)
    for stem in STEMS:
        build(stem)
