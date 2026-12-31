"""教学楼单体 0.3.2：从 0.3.1 增量，高三(4)班样板间摆书本和书包。原有对象一个不动。

blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P scripts/teaching_0_3_2.py [-- 输出.blend]

用户 2026-12-31 按编号俯视图同意全部建议。摆法在 teaching_room_0_3_2.py，网格取自 models/books 和 models/bags 的近景版。
"""
import json
import math
from pathlib import Path
import re
import sys

import bpy
from mathutils import Matrix, Vector

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'scripts'))
import teaching_room_0_3_2 as R

BASE, OUT = ROOT/'models/blender/Teaching_0_3_1.blend', ROOT/'models/blender/Teaching_0_3_2.blend'
PREV = ROOT/'previews/Teaching_0_3_2'
VERSION, REVIEW = '0.3.2', '教学楼 0.3.2 复核'
TAG = '教学楼 '+VERSION
ROOM = 'JX_2F_高三4班_'
SAID = '用户 2026-12-31 按编号俯视图选定摆法（课间状态，桌上堆满，20 个书包，后面地上不放）'
BOOKS = {'书堆_整齐': 'StackNeat', '书堆_长尾夹': 'StackClip', '书堆_铺卷': 'StackSpread', '书堆_凌乱': 'StackMessy', '书堆_桌斗': 'StackDrawer',
         '书堆_竖放': 'RowUpright', '摊开的书': 'OpenBook', '散卷和文件袋': 'LoosePapers', '词典': 'Dictionary', '试卷': 'ExamPapers', '文件袋': 'FileBag',
         **{f'课本_{n}': 'Textbook' for n in ('语文', '数学', '英语', '物理', '化学', '生物', '历史', '政治')},
         **{f'厚教辅_{n}': 'StudyGuide' for n in '红黄紫'}, **{f'练习册_{n}': 'Workbook' for n in '蓝青绿'}, **{f'练习本_{n}': 'Notebook' for n in ('蓝', '牛皮')}}
BAGS = {'经典款': 'BagClassic', '圆顶款': 'BagDome', '运动款': 'BagSport', '户外款': 'BagOutdoor', '手提袋': 'ToteBag', '翻盖款': 'BagFlap',
        '方形款': 'BagBox', '撞色款': 'BagTwoTone', '斜挎包': 'Satchel', '束口袋': 'DrawstringBag'}
BIN = Matrix.Translation((0, -.020, .5672))@Matrix.Rotation(math.atan(.004/.313), 4, 'X')      # 与 books.py 相同
HOOK = Matrix.Translation((.2482, .028, .6051))@Matrix.Rotation(math.pi/2, 4, 'Z')             # 与 bags.py 的右钩相同


def load(kind, files):
    """{资产名: 对象}，一个文件一次载入，同一造型的几种颜色共用网格。"""
    want = {}
    for file, name in files:
        want.setdefault(file, set()).add(f'SM_{"书包_" if kind == "bags" else ""}{name}_LOD0')
    got = {}
    for file, names in sorted(want.items()):
        with bpy.data.libraries.load(str(ROOT/f'models/{kind}/assets/{file}.blend'), link=False) as (src, dst):
            assert names <= set(src.objects), (file, names-set(src.objects))
            dst.objects = sorted(names)
        for o in dst.objects:
            got[o.name.split('.')[0][len('SM_书包_' if kind == 'bags' else 'SM_'):-len('_LOD0')]] = o
    return got


def tidy(objs, kind, tag):
    """同名的材质和贴图只留一份，改成本项目的名字。"""
    mats, imgs, meshes = {}, {}, {}

    def keep(m):
        if m in mats.values():
            return m
        new = 'JX_'+re.sub(r'\.\d{3}$', '', m.name).replace(' | ', '_').replace(' ', '_').replace('(可换色)', '').replace('(可换图)', '')
        if new not in mats:
            mats[new] = m
            m.name = new
            assert m.name == new, new
            m['依据'], m['未核实'] = f'{kind}资产 models/{tag}', '颜色和贴图是设计的，不是实物'
            for n in m.node_tree.nodes:
                if n.type == 'TEX_IMAGE':
                    n.image = imgs.setdefault(re.sub(r'\.\d{3}$', '', n.image.name), n.image)
        return mats[new]
    for o in objs:
        if o.data not in meshes:
            meshes[o.data] = 'ME_'+re.sub(r'^ME_|_LOD0$|_LOD0\.\d{3}$', '', o.data.name)
            for i, m in enumerate(o.data.materials):           # 网格槽和对象槽都指向留下的那份
                o.data.materials[i] = keep(m)
        for slot in o.material_slots:
            if slot.link == 'OBJECT':
                slot.material = keep(slot.material)
    for me, name in meshes.items():
        me.name = name


def main():
    args = sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
    out = Path(args[0]).resolve() if args else OUT
    assert args or not out.exists(), f'不覆盖已有文件 {out}'
    bpy.ops.wm.open_mainfile(filepath=str(BASE))
    bpy.context.view_layer.update()
    before = {o.name for o in bpy.data.objects}
    D = bpy.data.objects
    top = {}
    for name in ('JX_书本', 'JX_书包'):
        top[name] = c = bpy.data.collections.new(name)
        assert c.name == name
        bpy.data.collections['教学楼'].children.link(c)

    layout = R.books()
    books = load('books', [(BOOKS[n], n) for n in [q[2] for q in layout]+[q[0] for q in R.LECTERN]])
    bag_names = [(k, v, '挂侧钩右') for k, v in R.HOOKS.items()]+[(k, v, '挂椅背') for k, v in R.CHAIRS.items()]
    full = lambda v, pose: f'{v.rsplit("_", 1)[0]}_{pose}_{v.rsplit("_", 1)[1]}'
    bags = load('bags', [(BAGS[v.split('_')[0]], full(v, p)) for _, v, p in bag_names])
    tidy(books.values(), '书本', 'books')
    tidy(bags.values(), '书包', 'bags')
    dup = [(m.name, m.users) for m in bpy.data.materials if re.search(r"\.\d{3}$", m.name) and m.name.startswith(("书", "JX_书")) and m.users]
    assert not dup, dup[:8]
    made = []

    def put(coll, name, src, M, sure, unknown, text):
        o = bpy.data.objects.new(name, src.data)
        assert o.name == name, name
        top[coll].objects.link(o)
        for a, q in zip(o.material_slots, src.material_slots):
            if q.link == 'OBJECT':
                a.link, a.material = 'OBJECT', q.material
        o.matrix_world = M
        o['依据'], o['可信度'], o['未核实'], o['版本'], o['说明'], o[REVIEW] = f'{SAID}；{src["依据"]}', sure, unknown, TAG, text, '新增，'+coll[3:]
        made.append(name)

    desk = lambda k: D[ROOM+'课桌_'+k].matrix_world.copy()
    seen = {}
    for cat, k, n, x, y, z, a in layout:
        seen[cat, k] = i = seen.get((cat, k), 0)+1
        if cat == '单本书':
            if z > R.DESK_Z:                                     # 压在上一本上：高度按那本的实际厚度算
                z = below+.0006
            below = z+max(v.co.z for v in books[n].data.vertices)
        M = desk(k)@(BIN if cat == '桌斗书' else Matrix.Translation((x, y, z))@Matrix.Rotation(math.radians(a), 4, 'Z'))
        put('JX_书本', f'{ROOM}{cat}_{k}'+(f'_{i}' if cat == '单本书' else ''), books[n], M, '放法照本校高三教室实景；每桌放哪种是分配的', '真实书目、每个学生桌上实际有多少书', n)
    lectern = D[ROOM+'讲桌_围板与柜体'].matrix_world.copy()
    base = lectern@Matrix.Translation((0, 0, R.LECTERN_Z))      # 讲桌缩小到 0.9 倍，书只借它的位置和朝向，不能跟着缩
    z, turn = 0, lectern.to_euler().z
    for i, (n, x, y, level, a) in enumerate(R.LECTERN, 1):
        if level == 0:
            z = base.translation.z
        p = lectern@Vector((x, y, R.LECTERN_Z))
        put('JX_书本', f'{ROOM}讲桌书_{i}', books[n], Matrix.Translation((p.x, p.y, z))@Matrix.Rotation(turn+math.radians(a), 4, 'Z'),
            '讲桌上有厚书见实景 sb09；放哪几本和位置是设计', '讲桌上实际放什么', n)
        z += max(v.co.z for v in books[n].data.vertices)+.0006
    for k, v, pose in bag_names:
        src = bags[full(v, pose)]
        if pose == '挂侧钩右':
            put('JX_书包', f'{ROOM}书包侧钩_{k}', src, desk(k)@HOOK, '挂课桌侧钩照本校高三视频；哪个座位挂哪款是分配的', '本校学生实际用什么书包', full(v, pose))
        else:
            put('JX_书包', f'{ROOM}书包椅背_{k}', src, D[ROOM+'课椅_'+k].matrix_world.copy(), '挂椅背是用户要求，没有照片', '本校学生是否这样挂、用什么书包', full(v, pose))
    for o in [*books.values(), *bags.values()]:
        bpy.data.objects.remove(o, do_unlink=True)
    bpy.context.view_layer.update()
    now = {o.name for o in D}
    assert before <= now and now-before == set(made), len(now-before)
    count = {}
    for n in made:
        key = n[len(ROOM):].split('_')[0]
        count[key] = count.get(key, 0)+1
    for o in (D[n] for n in made):
        o.data.calc_loop_triangles()
    tris = sum(len(D[n].data.loop_triangles) for n in made)
    log = dict(新增=len(made), 分类=count, 三角面=tris)
    s = bpy.context.scene
    s.name = f'教学楼 {VERSION}'
    assert '0.3.1 |' in s['版本'], s['版本']
    s['版本'] = s['版本'].replace('0.3.1 |', VERSION+' |')+'；高三(4)班样板间摆书本和书包'
    print('LOG', json.dumps(log, ensure_ascii=False), flush=True)
    if out == OUT:
        PREV.mkdir(parents=True, exist_ok=True)
        (PREV/'changes.json').write_text(json.dumps(log, ensure_ascii=False, indent=1)+'\n', encoding='utf-8')
    bpy.data.orphans_purge(do_recursive=True)
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(out), compress=True)
    print('SAVED', out, out.stat().st_size, flush=True)


if __name__ == '__main__':
    main()
