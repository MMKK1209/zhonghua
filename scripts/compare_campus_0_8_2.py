"""写全校 0.8.2 的前后对照页。普通 Python：python scripts/compare_campus_0_8_2.py。只用渲染图，照片不入库。"""
from pathlib import Path

import compare_teaching_0_2_4 as C

OUT = Path(__file__).resolve().parents[1]/'previews/Campus_0_8_2'
SHOTS = [('StreetWest', '从育群路上方看', '坡道三面有矮墙，东西两侧接上围墙。'), ('AirSouth', '从停车场上方看', '只有坡口开着。最北一根柱到小屋之间照片里没有栏杆，留空。'), ('NorthWest', '从西北看', '北墙和西墙是用户标红的两道。'), ('Mouth', '坡口', ''),
         ('Portal', '车库洞口', '里面只做 3.1 m 深，尽头封黑。'), ('EastFence', '坡道东侧围墙', ''), ('House', '坡道北头的小屋', '用途没有核实，像通风井。'), ('WestFence', '坡道西侧围墙', '基座和柱照片看得到，栏杆为推定。'), ('RingGate', '内部环路口', '有没有门看不清，留空。'),
         ('Corner', '坡道西北角', ''), ('Top', '俯看', '斜纹横贯全宽，折成 W 形；坡道往北延长 3.9 m。'), ('PhotoRAir', '与约 2022 年南面航拍同机位', '照片在这一带比模型偏东约 0.2 m。'), ('PhotoRNorth', '与约 2022 年北面航拍同机位', '这副机位在这一带偏 0.5 至 1 m，只比样子。')]


def main():
    h = f'<!doctype html><html lang="zh-CN"><meta charset="utf-8"><title>全校：0.8.1 与 0.8.2</title><style>{C.STYLE}</style><h1>全校：0.8.1 与 0.8.2 西地库坡道四周的围墙</h1><p>左为 0.8.1，右为 0.8.2，机位相同。</p>'
    for k, name, note in SHOTS:
        pics = [(f'{t}_{k}.jpg', v) for t, v in (('before', '0.8.1'), ('after', '0.8.2'))]
        assert all((OUT/p).exists() for p, _ in pics), k
        h += f'<h2>{name}</h2><p>{note}</p><div class="p">'+''.join(f'<img src="{p}" alt="{name}，{v}">' for p, v in pics)+'</div>'
    (OUT/'compare.html').write_text(h+'</html>\n', encoding='utf-8')
    print(len(SHOTS), '组')


if __name__ == '__main__':
    main()
