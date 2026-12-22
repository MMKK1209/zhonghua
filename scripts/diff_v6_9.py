"""Reopen V6.8.9 and V6.9 under the same names. Nothing may move, go missing or change shape or finish except what is tagged.

STREAM first, then Zhonghua_Yuhua, which must match STREAM object for object.
Slot numbers shift when empty slots go, so finishes are compared face by face through the material name.
"""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import sys

import bpy
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import audit_v6_8_1 as audit
from stream_v6_8_1 import data, read, signature
from stream_v6_9 import NEW, OLD, OUT, STEMS, TAG
from tidy_v6_9 import KINDS, legacy

FINISH = {'GEO-V4 2F | 主楼板与留洞', 'GEO-V4 3F | 主楼板与留洞', 'GEO-V4 4F | 主楼板与留洞', 'GEO-V5 3F | 斜桥 · 箱梁与面层', 'GEO-V5 4F | 斜桥 · 箱梁与面层'}


def snapshot(stem, version, only=None):
    s = read(stem, version)
    shape, look, stats, notes = {}, {}, Counter(), {}
    objects = [o for o in bpy.data.objects if o.type == 'MESH' and (only is None or o.name in only)]
    for m in {o.data for o in objects}:
        shape[m] = sha256(repr(signature(m, True)).encode()).hexdigest()[:16]
        names = np.array([q.name if q else '' for q in m.materials] or [''])
        look[m] = sha256('|'.join(names[data(m.polygons, 'material_index').ravel()]).encode()).hexdigest()[:16]
        if version == NEW and not any(o.name.startswith('GEO-摄影台') for o in objects if o.data == m):
            audit.metrics(m, stats, notes)
    state = {o.name: [shape[o.data], look[o.data], sha256(repr(audit.transform(o)).encode()).hexdigest()[:12], o.parent.name if o.parent else '',
                      [q.type for q in o.modifiers], o.hide_render, sorted(c.name for c in o.users_collection)] for o in objects}
    values = lambda m: {k: v for k, v in m.items() if k not in ('slots', 'asset')}
    looks = {k: values(v) for k, v in audit.materials().items()}
    tris = sum(len(o.data.loops)-2*len(o.data.polygons) for o in objects)
    return state, looks, audit.images(), dict(objects=len(objects), triangles=tris), stats, notes


def main(stem):
    legacy()
    file = OUT/'diff.json'
    report = json.loads(file.read_text(encoding='utf8')) if stem != 'STREAM' else {}
    pair = report.pop('pair', None)
    a, looks_a, images_a, count_a, _, _ = snapshot(stem, OLD)
    b, looks_b, images_b, count_b, stats, notes = snapshot(stem, NEW, None if stem == 'STREAM' else None)
    gone, added = sorted(a.keys()-b.keys()), sorted(b.keys()-a.keys())
    changed = {k: [i for i in range(7) if a[k][i] != b[k][i]] for k in a.keys() & b.keys() if a[k] != b[k]}
    tagged = {o.name for o in bpy.data.objects if o.type == 'MESH' and TAG in o.keys()}
    assert not gone, gone[:5]
    assert set(changed) == FINISH and all(v == [1] for v in changed.values()), list(changed.items())[:8]
    assert all(k.startswith('ST_') for k in added) and tagged == FINISH | set(added), tagged ^ (FINISH | set(added))
    assert all(looks_b[k] == v for k, v in looks_a.items() if k in looks_b), 'a kept material changed'
    assert all(images_b[k] == v for k, v in images_a.items() if k in images_b) and not images_a.keys()-images_b.keys()
    for key in ('UV_outliers', 'missing_UV', 'loose', 'multiple', 'winding', 'zero', 'negative_volume'):
        assert not stats[key] or stem != 'STREAM', (key, stats[key], [n for n, v in notes.items() if key in v][:5])
    renamed = {k: sum('旧名' in x.keys() for x in getattr(bpy.data, k)) for k in KINDS}
    digest = {k: v[:3] for k, v in b.items()}
    if pair:
        assert all(digest.get(k) == v for k, v in pair.items() if '摄影台' not in k), [k for k, v in pair.items() if digest.get(k) != v][:8]
    else:
        report['pair'] = digest
    report[stem] = dict(added=len(added), added_by_kind=Counter(k.rsplit('_', 1)[-1].rstrip('0123456789') for k in added), finish_changed=sorted(changed),
                        materials_added=sorted(looks_b.keys()-looks_a.keys()), materials_dropped=sorted(looks_a.keys()-looks_b.keys()),
                        renamed=renamed, before=count_a, after=count_b, topology={k: v for k, v in stats.items() if v})
    file.write_text(json.dumps(report, ensure_ascii=False, indent=1 if pair else None)+'\n', encoding='utf8')
    print('PASS', stem, len(added), 'added;', len(changed), 'finish changes; nothing moved or removed;', count_a, '->', count_b, '; matches STREAM' if pair else '', flush=True)


if __name__ == '__main__':
    main(next((k for k in STEMS if k in sys.argv), 'STREAM'))
