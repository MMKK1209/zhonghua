"""Reopen both pairs. Only the objects tagged 'V6.8.7 复核' may differ from V6.8.6.

Checks shape, material assignment, transform, parent and modifiers for every object, the
metric UV layer, loose or zero faces, windings and volumes on every STREAM mesh, material
parameters and packed image bytes, and that Zhonghua_Yuhua matches STREAM object for object.
"""
import json
from pathlib import Path
import sys

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent))
import audit_v6_8_1 as audit
from stream_v6_8_7 import OLD, NEW, OUT, STEMS


def main():
    ref, report = None, {}
    for stem in STEMS:
        audit.NEW = OLD
        before, a, old_pair = audit.snapshot(stem, OLD, ref)
        audit.NEW = NEW
        after, b, pair = audit.snapshot(stem, NEW, ref)
        tagged = sorted(o.name for o in bpy.data.objects if 'V6.8.7 复核' in o.keys())
        changed = sorted(k for k in a if a[k] != b.get(k))
        assert a.keys() == b.keys(), set(a) ^ set(b)
        assert changed == tagged, (set(changed) ^ set(tagged))
        # Transforms, parents and modifiers stay; only shape, slots and UVs of tagged meshes change.
        assert all(a[k][2:] == b[k][2:] for k in changed), [k for k in changed if a[k][2:] != b[k][2:]]
        assert before['images'] == after['images'] and before['materials'] == after['materials']
        for key in ('duplicates', 'duplicate_placements'):
            assert not after['scope'][key], (stem, key, after['scope'][key])
        # The pair covers STREAM's own objects. The campus link trimmed in the whole-campus file is outside it.
        assert {k for k in pair if pair[k] != old_pair.get(k)} == set(changed) & set(pair)
        if ref is None:
            ref = pair
        else:
            assert pair == ref, [k for k in ref if pair.get(k) != ref[k]][:10]
        report[stem] = dict(changed=changed, faces=[before['counts']['faces'], after['counts']['faces']],
                            objects=after['counts']['objects'], images=len(after['images']),
                            materials=len(after['materials']), scope=after['scope'])
        print('PASS', stem, len(changed), 'objects changed, all tagged; faces',
              before['counts']['faces'], '->', after['counts']['faces'], flush=True)
    (OUT/'diff.json').write_text(json.dumps(report, ensure_ascii=False, indent=1)+'\n', encoding='utf8')
    print('PASS V6.8.7 change set, transforms, materials, packed images and STREAM / Zhonghua_Yuhua match', flush=True)


if __name__ == '__main__':
    main()
