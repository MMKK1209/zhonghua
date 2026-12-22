"""Repeat the whole-building survey on V6.8.9 and V6.9 in one run and list every result that differs.

Read-only. Arguments after '--' pick the parts, so they can run side by side: stairs doors columns other rails.
'rails' repeats the V6.8.9 stair measurements and compares them with the stored report. Writes previews/V6_9/survey_<part>.json.
"""
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import audit_v6_8_7 as survey
import audit_v6_8_9 as steps
from stream_v6_8_1 import read
from stream_v6_9 import NEW, OLD, OUT, ROOT
from survey_v6_8_9 import Scene, results
from tidy_v6_9 import legacy


def rails():
    sc = steps.Near(read('STREAM', NEW))
    groups = {}
    for f in (1, 2, 3):
        for c in steps.components(steps.bpy.context.scene.objects[steps.STAIR.format(f)]):
            groups.setdefault((f, steps.core_of(c)), []).append(c)
    all_ = {k: steps.Storey(*k, v) for k, v in groups.items()}
    return dict(stairs=[steps.storey(sc, all_[k]) for k in sorted(all_)], partitions=steps.partitions(sc, all_))


def main(part):
    legacy()
    if part == 'rails':
        a = json.loads((ROOT/'previews'/OLD/'audit_STREAM.json').read_text(encoding='utf8'))
        b = json.loads(json.dumps(rails()))
        a = {k: a[k] for k in b}
    else:
        a, b = (json.loads(json.dumps(results(Scene(read('STREAM', v)), part), default=str)) for v in (OLD, NEW))
    rows = []
    for k, v in b.items():
        for where, x, y in survey.differences(a[k], v, k):
            item = where[len(k):].lstrip('[').split(']')[0]
            row = v[int(item)] if item.isdigit() and isinstance(v, list) and len(v) == len(a[k]) else {}
            rows.append(dict(where=where, item=row.get('door') or row.get('core') or '', old=x, new=y))
    states = {k: [sum(r.get('state') == s for r in v) for s in ('已核正常', '待核')] for k, v in b.items()
              if isinstance(v, list) and v and isinstance(v[0], dict) and 'state' in v[0]}
    (OUT/f'survey_{part}.json').write_text(json.dumps(dict(normal_pending=states, differences=rows), ensure_ascii=False, indent=1)+'\n', encoding='utf8')
    print('SURVEY', part, {k: len(v) for k, v in b.items() if isinstance(v, (list, dict))}, states, len(rows), 'differences', flush=True)
    for r in rows[:30]:
        print('  ', r, flush=True)


if __name__ == '__main__':
    main(sys.argv[-1])
