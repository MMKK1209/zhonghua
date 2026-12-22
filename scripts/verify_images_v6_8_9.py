"""Check the V6.8.9 viewer, its render pairs and the stair records (Pillow, no Blender)."""
import json
import re
from pathlib import Path

from PIL import Image, ImageChops, ImageStat

OUT = Path(__file__).resolve().parents[1]/'previews/V6_8_9'
load = lambda name: json.loads((OUT/name).read_text(encoding='utf8'))
doc = (OUT/'compare.html').read_text(encoding='utf8')
keys = re.findall(r'^ \["(\w+)"', doc, re.M)
assert keys == ['Soffit', 'Entry', 'Floor2', 'Landing', 'Guard', 'North', 'East'], keys
for key in keys:
    pair = []
    for state in ('before', 'after'):
        with Image.open(OUT/f'{key}_{state}.png') as im:
            assert im.format == 'PNG' and im.size == (1440, 900)
            pair.append(im.convert('L'))
    change = ImageStat.Stat(ImageChops.difference(*pair)).mean[0]
    assert change > 2, (key, change)
    print(key, 'mean absolute grayscale change', round(change, 2))
assert not list(OUT.glob('draft_*.png'))
assert (OUT/'audit_STREAM.json').read_bytes() == (OUT/'audit_Zhonghua_Yuhua.json').read_bytes()
stairs = load('audit_STREAM.json')['stairs']
assert len(stairs) == 12
# Figures quoted in the viewer.
assert max(max(r['underside_flatness_mm']) for r in stairs) <= .01
assert max(max(r['bar_gap']+r['turn_gap']) for r in stairs) <= .096
assert max(r.get('guard_gap', 0) for r in stairs) <= .104
assert not any(r['landing_drops'] for r in stairs)
extras = load('audit_extras.json')
assert [k for k, v in extras['door_seams'].items() if v['open']] == ['D107']
assert extras['column_head']['sight_lines_to_open_faces'] == 0
diff = load('diff.json')
assert diff['STREAM']['edited'] == diff['Zhonghua_Yuhua']['edited'] and diff['STREAM']['added'] == diff['Zhonghua_Yuhua']['added']
for path in re.findall(r'href="([^"#:]+)"', doc):
    assert (OUT/path).exists(), path
print('PASS', 2*len(keys), 'PNGs, 12 stairs,', len(diff['STREAM']['edited']), 'edited and', len(diff['STREAM']['added']), 'new objects')
