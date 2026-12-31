"""写教学楼 0.3.2 的前后对照页。普通 Python：python scripts/compare_teaching_0_3_2.py。只用渲染图，照片不入库。"""
from pathlib import Path

from compare_teaching_0_2_4 import STYLE

OUT = Path(__file__).resolve().parents[1]/'previews/Teaching_0_3_2'
SHOTS = [('RoomFront', '从讲台看全班', '48 张课桌的桌角都有书。'), ('RoomAisle', '从后墙看中间过道和讲台', '中间这条是过道②，只有一侧挂包。'), ('AisleBags', '过道①', '第 1 组靠南一列的包挂在侧钩上。'),
         ('DeskClose', '桌面和桌斗', '摊开的书、散卷和桌角书堆。'), ('BackRow', '最后一排', '第 6 排椅背上的包，后面地上不放。'), ('Lectern', '讲桌', '没有设备的一半放书和试卷。')]


def main():
    h = f'<!doctype html><html lang="zh-CN"><meta charset="utf-8"><title>教学楼：0.3.1 与 0.3.2</title><style>{STYLE}</style><h1>教学楼：0.3.1 与 0.3.2 高三(4)班的书本和书包</h1><p>左为 0.3.1，右为 0.3.2，机位和灯光相同。灯光只为预览加的。</p>'
    for k, name, note in SHOTS:
        h += f'<h2>{name}</h2><p>{note}</p><div class="p">'
        for t, v in (('before', '0.3.1'), ('after', '0.3.2')):
            assert (OUT/f'{t}_{k}.jpg').exists(), (t, k)
            h += f'<img src="{t}_{k}.jpg" alt="{name}，{v}">'
        h += '</div>'
    (OUT/'compare.html').write_text(h+'</html>\n', encoding='utf-8')
    print(len(SHOTS), '组')


if __name__ == '__main__':
    main()
