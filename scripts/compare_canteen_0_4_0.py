"""写食堂 0.4.0 的对照页。普通 Python：python scripts/compare_canteen_0_4_0.py。只用渲染图，照片不入库。"""
from pathlib import Path

import compare_teaching_0_2_4 as C

OUT = Path(__file__).resolve().parents[1]/'previews/Canteen_0_4_0'
PAIRS = [('PhotoGymS', '羽毛球馆南区，朝东南', '与 2026-09 照片同机位。原来只有木地板，现在是 9、10、11 号场。'), ('GymWest', '羽毛球馆，从西北角看', '近处是新加的 7 号场，看台收起。'), ('GymBasket', '篮球场', '往右移，宽度改成 15 m。')]
AFTER = [('GymTop', '羽毛球馆俯看', ''), ('GymStandIn', '收起的看台', '样式为推定。'), ('Kitchen2', '热加工间', '按用户要求设备留空。'), ('BackHall', '后厨走道', ''), ('Toilet2', '南卫生间', '洁具留空。'), ('Teacher2', '教师餐厅', '桌椅为推定。'), ('Plant2', '新风机房', '设备是示意。'), ('Plant4', '四层空调机房', '设备是示意。'),
         ('Changing', '羽毛球馆更衣室', '空的。'), ('Facade', '羽毛球馆下面的门面', '门面不变，白门开着。'), ('Under1', '工程部', '空的。'), ('Under3', '清洁部', '空的。')]


def main():
    h = f'<!doctype html><html lang="zh-CN"><meta charset="utf-8"><title>食堂体育馆 0.4.0</title><style>{C.STYLE}</style><h1>食堂体育馆 0.4.0：羽毛球馆改布置，补完其余房间</h1><p>前三组左为 0.3.0，右为 0.4.0，机位相同。</p>'
    for k, name, note in PAIRS:
        pics = [(f'{t}_{k}.jpg', v) for t, v in (('before', '0.3.0'), ('after', '0.4.0'))]
        assert all((OUT/p).exists() for p, _ in pics), k
        h += f'<h2>{name}</h2><p>{note}</p><div class="p">'+''.join(f'<img src="{p}" alt="{name}，{v}">' for p, v in pics)+'</div>'
    for k, name, note in AFTER:
        assert (OUT/f'after_{k}.jpg').exists(), k
        h += f'<h2>{name}</h2><p>{note}</p><img src="after_{k}.jpg" alt="{name}">'
    (OUT/'compare.html').write_text(h+'</html>\n', encoding='utf-8')
    print(len(PAIRS)+len(AFTER))


if __name__ == '__main__':
    main()
