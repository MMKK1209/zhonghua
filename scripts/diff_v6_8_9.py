"""Reopen V6.8.8 and V6.8.9. Only objects tagged 'V6.8.9 复核' may be new or different, nothing may move or go.

Run once per file: STREAM first, then Zhonghua_Yuhua, which is compared with STREAM object for object.
"""
import json
from hashlib import sha256
from pathlib import Path
import sys

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent))
import audit_v6_8_1 as audit
from stream_v6_8_9 import NEW, OLD, OUT, STEMS, TAG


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
    assert not gone and not [k for k in changed if a[k][2] != b[k][2]]
    assert all(k.startswith('GEO-V6.8.9 ') for k in added) and len(added) == 9, added
    assert tagged == changed | set(added), (changed-tagged, tagged-changed-set(added))
    looks = [{n: {k: v for k, v in m.items() if k != 'slots'} for n, m in r['materials'].items()} for r in (before, after)]
    assert before['images'] == after['images'] and looks[0] == looks[1]    # 'slots' only counts users
    for key in ('duplicates', 'duplicate_placements'):
        assert not after['scope'][key], (stem, key, after['scope'][key])
    digest = [{k: sha256(repr(v).encode()).hexdigest()[:16] for k, v in p.items()} for p in (old, new)]
    if pairs:
        assert digest == pairs, [k for i in (0, 1) for k in pairs[i] if digest[i].get(k) != pairs[i][k]][:10]
    report['pair'] = digest
    report[stem] = dict(added=added, edited=sorted(changed), faces=[before['counts']['faces'], after['counts']['faces']],
                        objects=after['counts']['objects'])
    if pairs:
        report.pop('pair')
    file.write_text(json.dumps(report, ensure_ascii=False, indent=1)+'\n', encoding='utf8')
    print('PASS', stem, len(added), 'added', len(changed), 'edited; faces', before['counts']['faces'], '->', after['counts']['faces'],
          '; matches STREAM' if pairs else '', flush=True)


if __name__ == '__main__':
    main(next((k for k in STEMS if k in sys.argv), 'STREAM'))
