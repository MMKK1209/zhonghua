"""写全校 0.8.4 和食堂 0.2.1 的前后对照页。普通 Python：python scripts/compare_campus_0_8_4.py。只用渲染图，照片不入库。"""
from pathlib import Path

import compare_teaching_0_2_4 as C

OUT = Path(__file__).resolve().parents[1]/'previews/Campus_0_8_4'
SHOTS = [('Passage', '从西边进走道', '原来到入口广场就是一面实墙。'), ('Corner', '走道拐向平台', '0.8.3 的机位在走道里，右边原来是墙。'), ('EastVoid', '东边挑空往回看', '从平台能走到东北楼梯和东边挑空。'), ('Inside', '一层餐厅往北看入口', '原来门廊下也是餐厅。'), ('North1', '一层北窗', '东边一扇改成落地玻璃。'), ('North2', '二层北窗', '三扇按约 2022 年照片放宽。'), ('Hall2North', '二层餐厅往北看', ''),
         ('PhotoCNorthWest', '与约 2022 年西北角底层照片同机位', '电梯和灯杆是后来加的，挡住一部分。'), ('PhotoCExt', '与约 2022 年外观照片同机位', '')]
AFTER = [('Entry1', '一层北入口', '四樘双开门照二层，为推定。'), ('Platform', '门前平台往东看', '灯的样式和间距为推定。')]


def main():
    h = f'<!doctype html><html lang="zh-CN"><meta charset="utf-8"><title>全校：0.8.3 与 0.8.4</title><style>{C.STYLE}</style><h1>全校：0.8.3 与 0.8.4 食堂北走道和一层北入口</h1><p>左为 0.8.3，右为 0.8.4，机位相同。食堂单体由 0.2.0 换成 0.2.1。平台下面的镜头调亮了曝光。</p>'
    for k, name, note in SHOTS:
        pics = [(f'{t}_{k}.jpg', v) for t, v in (('before', '0.8.3'), ('after', '0.8.4'))]
        assert all((OUT/p).exists() for p, _ in pics), k
        h += f'<h2>{name}</h2><p>{note}</p><div class="p">'+''.join(f'<img src="{p}" alt="{name}，{v}">' for p, v in pics)+'</div>'
    for k, name, note in AFTER:
        assert (OUT/f'after_{k}.jpg').exists(), k
        h += f'<h2>{name}</h2><p>{note}原来是实体，没有对照。</p><img src="after_{k}.jpg" alt="{name}">'
    (OUT/'compare.html').write_text(h+'</html>\n', encoding='utf-8')
    print(len(SHOTS)+len(AFTER), '组')


if __name__ == '__main__':
    main()
