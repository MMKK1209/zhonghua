"""V6.9, second part. One naming scheme, no empty material slots, light meshes for distant views. Writes the two models.

blender -b ... -P scripts/tidy_v6_9.py -- STREAM          build STREAM_V6_9 and previews/V6_9/names.csv
blender -b ... -P scripts/tidy_v6_9.py -- Zhonghua_Yuhua  same steps, checked against that table

Scheme: ST_<floor or place>_<room, door or element>_<part>[_number]. Materials ST_<class>_<name>, meshes ME_<asset>.
Every renamed block keeps its earlier name in the property 「旧名」. legacy() puts those names back in memory, so all
earlier check scripts keep working on V6.9 files.
"""
import csv
import json
from pathlib import Path
import re
import sys

import bpy
from bpy.app.handlers import persistent
import numpy as np
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stream_v6_8_1 import data, path
from stream_v6_9 import FFL, NEW, OLD, OUT, STEMS, TAG, dress, read

ROOTS = {'05 | STREAM · 学习中心': '学习中心', '05.0 | 既有外观 · 局部估算': '外立面', '05.1 | 用户指定 · 三层落地玻璃': '外立面_三层落地玻璃',
         '05.2 | 1F 主楼白模 · +0.00': '1F', '05.3 | 2F 主楼白模 · +5.00': '2F', '05.4 | 3F 主楼白模 · +9.50': '3F',
         '05.5 | 4F 主楼白模 · +14.00': '4F', '05.6 | 平面底图 · 正交叠合': '平面底图', '05.7 | 核图剖切外缘 · 仅分层': '核图外缘'}
KINDS = 'collections', 'objects', 'meshes', 'materials'
KEY = '旧名'


def base(name):
    """Drop prefixes, version stamps and study-stage wording. One separator."""
    n = re.sub(r'\.\d{3}$', '', name)
    n = re.sub(r'^(GEO|SM|ME|REF|CTRL|MAT|ST)[-_ ]+', '', n)
    n = re.sub(r'^STREAM[ _]·?\s*', '', n)
    n = re.sub(r'(^|[ _])V\d+(\.\d+)*(?=[ _|]|$)[ _|]*', r'\1', n)
    n = re.sub(r'\s*[|·]\s*', '_', n)
    n = n.replace('待核_', '').replace('_白模', '').replace('主楼白模', '主楼').replace('（', '(').replace('）', ')')
    n = re.sub(r'([A-Za-z0-9])\s+(?=[A-Za-z0-9])|(?<=\d)\s+|(?<=\d[AB])\s+', lambda m: (m[1] or '')+'_', n)  # D312A L -> D312A_L
    n = re.sub(r'[\s、，]+', '' if re.search('[\u4e00-\u9fff]', n) else '_', n)
    parts = [q for q in re.split('_+', n) if q]
    return '_'.join(q for i, q in enumerate(parts) if i == 0 or q != parts[i-1]).strip('-')


def place(o, inside):
    """Floor code from the name, then the collection, then the height."""
    r = re.search(r'(?<![A-Za-z0-9])([1-4])F(?![A-Za-z0-9])', o.name.replace('_', ' '))
    if r:
        return r[1]+'F'
    if '外立面' in inside or re.search('立面|山墙|屋面|北面|南面|斜挑厅 \\|', o.name):
        return '外立面'
    for c in inside:
        r = re.search(r'([1-4])F', c)
        if r:
            return r[1]+'F'
    z = (o.matrix_world@Vector([sum(v[i] for v in o.bound_box)/8 for i in range(3)])).z if o.type == 'MESH' else o.matrix_world.translation.z
    return f'{max((f for f, h in FFL.items() if h < z+.4), default=1)}F'


def tree(root):
    """Collections below the building root with the chain of names above each."""
    out = {}
    def walk(c, chain):
        out[c] = chain
        for k in c.children:
            walk(k, chain+[k.name])
    walk(root, [root.name])
    return out


def unique(names):
    """Number repeats _02, _03. Existing trailing numbers stay as they are."""
    seen, out = {}, {}
    for k, n in names:
        seen[n] = seen.get(n, 0)+1
        out[k] = n if seen[n] == 1 else f'{n}_{seen[n]:02}'
    assert len(set(out.values())) == len(out), [v for v in out.values() if list(out.values()).count(v) > 1][:5]
    return out


def plan_names(s):
    root = bpy.data.collections['05 | STREAM · 学习中心']
    cols = tree(root)
    table = {k: {} for k in KINDS}
    rows = []
    for c, chain in sorted(cols.items(), key=lambda t: t[0].name):
        if c.name.startswith('ST_'):
            continue
        n = ROOTS.get(c.name)
        if n is None:
            n = base(c.name)
            r = re.search(r'([1-4])F_?', n)
            f = r[0].strip('_') if r else next((q[1] for q in (re.search(r'([1-4]F)', k) for k in reversed(chain)) if q), '')
            n = '_'.join(q for q in (f, n.replace(r[0], '', 1).strip('_') if r else n) if q)
            stamp = re.match(r'V\d+(\.\d+)*', c.name)         # two campaigns may use one heading
        rows.append((c.name, 'ST_'+n))
    table['collections'] = unique(rows)

    objects = {}
    for c, chain in cols.items():
        for o in c.objects:
            objects.setdefault(o, [ROOTS.get(k, k) for k in chain])
    rows = []
    for o, inside in sorted(objects.items(), key=lambda t: t[0].name):
        if o.name.startswith('ST_'):
            continue
        n = base(o.name)
        if o.type in ('CAMERA', 'LIGHT'):
            n = ('镜头_' if o.type == 'CAMERA' else '灯光_')+n
        elif o.type == 'EMPTY' and o.name.startswith('REF'):
            n = '底图_'+n
        elif o.name.startswith('CTRL'):
            n = '控制_'+n
        else:
            f = place(o, inside)
            n = f+'_'+re.sub(r'(?<![A-Za-z0-9])[1-4]F_?', '', n, count=1).strip('_')
            n = re.sub(r'^(外立面)_(STREAM_)?', r'\1_', n)
        rows.append((o.name, 'ST_'+n))
    table['objects'] = unique(rows)

    meshes = sorted({o.data for o in objects if o.type == 'MESH'}, key=lambda m: m.name)
    rows = []
    for m in meshes:
        if m.name.startswith('ME_') and not re.match(r'ME_V\d', m.name):
            continue
        rows.append((m.name, 'ME_'+base(m.name)))
    table['meshes'] = unique(rows)

    rows = []
    for m in sorted({q for x in meshes for q in x.materials if q}, key=lambda m: m.name):
        if m.name.startswith('ST_'):
            continue
        kind = m.get('V681 类别', '专项')
        n = base(m.name)
        rows.append((m.name, f'ST_{kind}_{n}' if not n.startswith(kind+'_') else 'ST_'+n))
    table['materials'] = unique(rows)
    return table, objects


def rename(table):
    """Two passes, so that no new name collides with one still in use."""
    for kind in KINDS:
        blocks = getattr(bpy.data, kind)
        todo = [(blocks[a], a, b) for a, b in table[kind].items()]
        for i, (x, a, b) in enumerate(todo):
            x[KEY] = a
            x.name = f'~{i}'
        for x, a, b in todo:
            x.name = b
            assert x.name == b, (kind, a, b, x.name)


def restore():
    """Earlier names back, in memory only."""
    n = 0
    for kind in KINDS:
        todo = [(x, x[KEY]) for x in getattr(bpy.data, kind) if KEY in x.keys() and not x.library]
        for i, (x, a) in enumerate(todo):
            x.name = f'~{i}'
        for x, a in todo:
            x.name = a
            assert x.name == a, (kind, a, x.name)
        n += len(todo)
    return n


@persistent
def _on_load(*_):
    restore()


def legacy():
    """Call once at the top of an earlier script: from then on every opened V6.9 file shows its earlier names."""
    if _on_load not in bpy.app.handlers.load_post:
        bpy.app.handlers.load_post.append(_on_load)


def empty_slots(objects):
    """Remove material slots no face uses. The faces keep their materials."""
    n = 0
    for m in {o.data for o in objects if o.type == 'MESH'}:
        idx = data(m.polygons, 'material_index').ravel()
        used = sorted(set(idx.tolist()))
        if len(used) == len(m.materials):
            continue
        keep = [m.materials[i] for i in used]
        n += len(m.materials)-len(used)
        m.materials.clear()
        for q in keep:
            m.materials.append(q)
        m.polygons.foreach_set('material_index', np.searchsorted(used, idx).astype(np.int32))
        m.update()
    return n


def build(stem):
    s = read(stem, OLD)
    log = dress(s)
    table, objects = plan_names(s)
    file = OUT/'names.csv'
    rows = [(k, a, b) for k in KINDS for a, b in table[k].items()]
    if stem == 'STREAM':
        with file.open('w', encoding='utf-8-sig', newline='') as f:
            w = csv.writer(f, lineterminator='\n')
            w.writerow(['类型', '旧名', '新名'])
            w.writerows(rows)
        found = {k: v for k, v in (r for r in log if len(r) == 2 and r[0] in ('placed', 'left out'))}
        (OUT/'fittings.json').write_text(json.dumps(dict(placed=found['placed'], left_out=found['left out'],
            no_plate=[[r[1], r[2]] for r in log if r[0] == 'door without plate']), ensure_ascii=False, indent=1)+'\n', encoding='utf8')
    else:
        with file.open(encoding='utf-8-sig', newline='') as f:
            first = [tuple(r) for r in csv.reader(f)][1:]
        a = {r[:2]: r[2] for r in first}
        b = {r[:2]: r[2] for r in rows}
        odd = {k for k in a.keys() | b.keys() if a.get(k) != b.get(k)}
        assert not odd, sorted(odd)[:10]
    log.append(('empty slots removed', empty_slots(objects)))
    rename(table)
    log.append(('renamed', {k: len(v) for k, v in table.items()}))
    s.name = stem+' V6.9'
    s['版本'] = 'V6.9 | 四层交界收尾、实景陈设与标识、统一命名'
    t = bpy.data.texts.new('关于模型 | V6.9')
    t.write('命名：ST_层或部位_房间或构件_部件。原名保存在属性「旧名」，对照表见 previews/V6_9/names.csv。\n'
            '教室陈设、门牌和疏散标志的依据写在各对象属性中。房间编号和各室是否一致未核实。\n')
    s.render.filepath = '//../../previews/V6_9/'+stem+'_custom.png'
    bpy.context.view_layer.update()
    bpy.ops.outliner.orphans_purge(do_recursive=True)
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(path(stem, NEW)), compress=True)
    for row in log:
        print('EDIT', stem, row, flush=True)


if __name__ == '__main__':
    assert bpy.app.background
    build(next(k for k in STEMS if k in sys.argv))
