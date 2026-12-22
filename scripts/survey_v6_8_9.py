"""Repeat the V6.8.7 survey on STREAM V6.8.9 and list every result that differs from the stored V6.8.7 report.

Read-only on both the model and previews/V6_8_7. Arguments after '--' pick the parts (default all), so parts
can run side by side: stairs doors columns other. Each writes previews/V6_8_9/survey_<part>.json.
"""
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import audit_v6_8_7 as survey
from stream_v6_8_7 import STAIR
from stream_v6_8_9 import NEW, OUT, ROOT, read

OLD = "V6_8_7"

PARTS = ('stairs', 'doors', 'columns', 'other')


class Scene(survey.Scene):
    """The small corner pieces of the landings are kept with the sloped undersides. Read them as landing."""

    def cast(self, p, d, dist, skip=()):
        name, q, i, o = super().cast(p, d, dist, skip)
        if name and name.endswith('梯段斜底面'):
            name = STAIR.format(name[len('GEO-V6.8.9 ')])
        return name, q, i, o


def results(sc, part):
    if part == 'stairs':
        return dict(zip(('stairs', 'top'), survey.stairs(sc)))
    if part == 'other':
        bridges, walls = survey.junctions(sc)
        return dict(atrium=survey.atrium(sc), d167=survey.d167(sc), outdoor=survey.outdoor(sc), bridges=bridges, short_walls=walls)
    return {part: getattr(survey, part)(sc)}


if __name__ == '__main__':
    old = json.loads((ROOT/'previews'/OLD/'audit.json').read_text(encoding='utf8'))[OLD]['result']
    sc = Scene(read('STREAM', NEW))
    for part in [p for p in PARTS if p in sys.argv] or PARTS:
        new = json.loads(json.dumps(results(sc, part), default=str))
        rows = []
        for k, v in new.items():
            for where, a, b in survey.differences(old[k], v, k):
                item = where[len(k):].lstrip('[').split(']')[0]
                row = v[int(item)] if item.isdigit() and isinstance(v, list) and len(v) == len(old[k]) else {}
                rows.append(dict(where=where, item=row.get('door') or row.get('core') or '', old=a, new=b))
        states = {k: [sum(r.get('state') == s for r in v) for s in ('已核正常', '待核')] for k, v in new.items()
                  if isinstance(v, list) and v and 'state' in v[0]}
        (OUT/f'survey_{part}.json').write_text(json.dumps(dict(normal_pending=states, differences=rows),
                                                          ensure_ascii=False, indent=1)+'\n', encoding='utf8')
        print('SURVEY', part, {k: len(v) for k, v in new.items() if isinstance(v, list)}, states, len(rows), 'differences', flush=True)
        for r in rows[:40]:
            print('  ', r, flush=True)
