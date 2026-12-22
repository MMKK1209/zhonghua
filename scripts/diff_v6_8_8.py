"""Reopen V6.8.7 and V6.8.8. Only objects tagged 'V6.8.8 复核' may be new or different.

Run once per file: STREAM first, then Zhonghua_Yuhua, which is compared with STREAM object for object.
"""
import json
from hashlib import sha256
from pathlib import Path
import sys

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent))
import audit_v6_8_1 as audit
from stream_v6_8_8 import OLD, NEW, OUT, STEMS, TAG

GONE = ('GEO-V6.7 2F 辅助房间 11 |', 'GEO-V6.7 2F 辅助房间 17 |', 'SM_V67_2F_辅助房间 11_平板灯_', 'SM_V67_2F_辅助房间 17_平板灯_')


def main(stem):
    file = OUT/'diff.json'
    report = json.loads(file.read_text(encoding='utf8')) if stem != 'STREAM' else {}
    pairs = report.get('pair')
    names = set(pairs[0]) | set(pairs[1]) if pairs else None
    audit.NEW = OLD
    before, a, old = audit.snapshot(stem, OLD, names)
    audit.NEW = NEW
    after, b, new = audit.snapshot(stem, NEW, names)
    tagged = {o.name for o in bpy.data.objects if o.type == 'MESH' and TAG in o.keys()}
    gone, added = sorted(a.keys()-b.keys()), sorted(b.keys()-a.keys())
    changed = {k for k in a.keys() & b.keys() if a[k] != b[k]}
    moved = {k for k in changed if a[k][2] != b[k][2]}
    assert all(k.startswith(GONE) for k in gone) and len(gone) == 27, gone
    assert all(k.startswith('GEO-V6.8.8 ') for k in added) and set(added) <= tagged
    carried = {k for k in moved if ' D35 ' in k or ' D36 ' in k}
    assert moved == carried and changed-carried <= tagged and tagged <= changed | set(added), \
        (moved-carried, changed-carried-tagged, tagged-changed-set(added))
    looks = [{n: {k: v for k, v in m.items() if k != 'slots'} for n, m in r['materials'].items()} for r in (before, after)]
    assert before['images'] == after['images']  # 'slots' only counts users
    assert looks[0] == looks[1], [n for n in looks[0].keys() | looks[1].keys() if looks[0].get(n) != looks[1].get(n)]
    for key in ('duplicates', 'duplicate_placements'):
        assert not after['scope'][key], (stem, key, after['scope'][key])
    digest = [{k: sha256(repr(v).encode()).hexdigest()[:16] for k, v in p.items()} for p in (old, new)]
    if pairs:
        assert digest == pairs, [k for i in (0, 1) for k in pairs[i] if digest[i].get(k) != pairs[i][k]][:10]
    report['pair'] = digest
    report[stem] = dict(removed=gone, added=added, moved=sorted(moved), edited=sorted(changed-moved),
                        faces=[before['counts']['faces'], after['counts']['faces']], objects=after['counts']['objects'])
    if pairs:
        report.pop('pair')
    file.write_text(json.dumps(report, ensure_ascii=False, indent=1)+'\n', encoding='utf8')
    print('PASS', stem, len(gone), 'removed', len(added), 'added', len(moved), 'moved', len(changed-moved), 'edited; faces',
          before['counts']['faces'], '->', after['counts']['faces'], '; matches STREAM' if pairs else '', flush=True)


if __name__ == '__main__':
    main(next((k for k in STEMS if k in sys.argv), 'STREAM'))
