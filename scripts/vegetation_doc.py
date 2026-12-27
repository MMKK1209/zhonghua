"""Write models/vegetation/plants/植物说明.md from index.json. Run after adding or changing a plant: python scripts/vegetation_doc.py"""
import json
from pathlib import Path

PACK = Path(__file__).resolve().parents[1]/'models/vegetation'
rows = json.loads((PACK/'index.json').read_text(encoding='utf-8'))
kinds = list(dict.fromkeys(r['name'].split('_')[0] for r in rows))
out = ['# 植物说明', '',
       f'{len(rows)} 种，一种一个 `.blend`，都在本文件夹。用法、拼接和重建方法见 [资产包说明](../README.md)。本文件由 `scripts/vegetation_doc.py` 按 [index.json](../index.json) 生成，不要手改。', '',
       '**树种、花种都没有核实。** 名称按照片里的样子起。尺寸为近景版的宽 × 深 × 高，单位米；三角面为近景版 LOD0 / 远景版 LOD1。照片编号对应仓库外的 `references/`。', '']
for k in kinds:
    out += [f'## {k}', '', '| 植物 | 文件 | 来源 | 尺寸 | 三角面 | 照片依据 | 可信度 | 未核实 |', '| --- | --- | --- | --- | --- | --- | --- | --- |']
    for r in rows:
        if r['name'].split('_')[0] == k:
            a, b = r['lods']; w, d, h = a['size']
            out.append(f"| [{r['name'].split('_', 1)[1]}](../../../previews/Vegetation_Assets/{r['file']}.jpg) | [{r['file']}.blend]({r['file']}.blend) | {r['origin'].split('，')[0].split(' ')[0]}{'，花自建' if '花自建' in r['origin'] else ''} | {w:.1f} × {d:.1f} × {h:.2f} | {a['triangles']:,} / {b['triangles']:,} | {r['basis']} | {r['confidence']} | {r['unverified']} |")
    out.append('')
(PACK/'plants/植物说明.md').write_text('\n'.join(out), encoding='utf-8'); print(len(rows), '种', len(kinds), '类')
