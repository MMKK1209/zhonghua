"""Check the V6.8.7 viewer, render pairs and the floor-by-floor records (Pillow, no Blender)."""
import csv
import json
import re
from pathlib import Path

from PIL import Image, ImageChops, ImageStat

OUT = Path(__file__).resolve().parents[1]/'previews/V6_8_7'
doc = (OUT/'compare.html').read_text(encoding='utf8')
keys = re.findall(r'^ \["(\w+)"', doc, re.M)
assert keys == ['W1', 'W2', 'W3', 'E1', 'N1'], keys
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
report = json.loads((OUT/'audit.json').read_text(encoding='utf8'))
for version in ('V6_8_6', 'V6_8_7'):
    assert report[version]['pair'].startswith('Zhonghua_Yuhua'), version


def rows(name):
    with (OUT/name).open(encoding='utf-8-sig') as f:
        return list(csv.DictReader(f))


old, new = rows('stairs_6_8_6.csv'), rows('stairs_6_8_7.csv')
assert len(old) == len(new) == 12
assert all(r['orientation'] == 'mirrored' for r in old) and all(r['orientation'] == 'plan' for r in new)
assert all(r['state'] in ('待核', '已核正常') and r['problems'] == '[]' for r in new), [r['problems'] for r in new]
assert min(float(r['head_landing_min']) for r in old) < 2 <= min(float(r['head_landing_min']) for r in new)
for name in ('doors_6_8_6.csv', 'doors_6_8_7.csv'):
    assert len(rows(name)) == 241
for name in ('columns_6_8_6.csv', 'columns_6_8_7.csv'):
    assert len(rows(name)) == 209
diff = json.loads((OUT/'diff.json').read_text(encoding='utf8'))
assert len(diff['STREAM']['changed']) == 46
assert set(diff['Zhonghua_Yuhua']['changed'])-set(diff['STREAM']['changed']) == {'GEO-教学区 | 办公长廊及短桥'}
for path in re.findall(r'href="([^"#:]+)"', doc):
    assert (OUT/path).exists(), path
print('PASS 10 PNGs, five pairs, 12 stair records per version, 241 doorways, 209 posts, 46 + 1 changed objects')
