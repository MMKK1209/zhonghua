"""写全校 0.8.5 的前后对照页。普通 Python：python scripts/compare_campus_0_8_5.py。只用渲染图，照片不入库。"""
from pathlib import Path

import compare_teaching_0_2_4 as C

OUT = Path(__file__).resolve().parents[1]/'previews/Campus_0_8_5'
SHOTS = [('FromGate', '进西大门往里看', ''), ('FromSteps', '从大台阶往西大门看', ''), ('Air', '西南俯看', '')]
AFTER = [('Lawn', '草坪上仰看', ''), ('Top', '顶部', '四条缎带互相搭着但不相碰；内侧怎么连接没有照片。'), ('Under', '站在柱脚旁仰看', '这个角度没有照片可以对。'), ('Foot', '柱脚', '板直接入土，没有底座。植被不在全校文件里。'),
         ('PhotoSWest', '与 2026-12 西面照片同机位', ''), ('PhotoSNear', '与 2025-05 东北近照同机位', ''), ('PhotoSNorth', '与 2025-05 北面照片同机位', '前后位置定不下来，只用来看雕塑。'), ('PhotoSDiag', '与 2025-04 西南侧照片同机位', ''), ('PhotoSEast', '与 2024-06 校门外照片同机位', '')]


def main():
    h = f'<!doctype html><html lang="zh-CN"><meta charset="utf-8"><title>全校：0.8.4 与 0.8.5</title><style>{C.STYLE}</style><h1>全校：0.8.4 与 0.8.5 广场雕塑</h1><p>左为 0.8.4，右为 0.8.5，机位相同。原有对象没有改动。</p>'
    for k, name, note in SHOTS:
        pics = [(f'{t}_{k}.jpg', v) for t, v in (('before', '0.8.4'), ('after', '0.8.5'))]
        assert all((OUT/p).exists() for p, _ in pics), k
        h += f'<h2>{name}</h2><p>{note}</p><div class="p">'+''.join(f'<img src="{p}" alt="{name}，{v}">' for p, v in pics)+'</div>'
    for k, name, note in AFTER:
        assert (OUT/f'after_{k}.jpg').exists(), k
        h += f'<h2>{name}</h2><p>{note}</p><img src="after_{k}.jpg" alt="{name}">'
    (OUT/'compare.html').write_text(h+'</html>\n', encoding='utf-8')
    print(len(SHOTS)+len(AFTER), '组')


if __name__ == '__main__':
    main()
