"""写食堂 0.3.0 的对照页。普通 Python：python scripts/compare_canteen_0_3_0.py。只用渲染图，照片不入库。"""
from pathlib import Path

import compare_teaching_0_2_4 as C

OUT = Path(__file__).resolve().parents[1]/'previews/Canteen_0_3_0'
PAIRS = [('PhotoArena', '风雨操场，朝南', '与 2025-04 全景照片同机位。原来只有外墙和屋面。'), ('PhotoGymE', '羽毛球馆，朝东南', '与 2026-05 照片同机位。原来只有楼板和柱子。'), ('PhotoPP', '四层乒乓球室，朝北', '与 2026-09 照片同机位。')]
AFTER = [('PhotoArena22', '风雨操场，朝西', '与约 2022 年照片同机位；那时还没有木墙板。北墙的木墙板为推定。'), ('ArenaNorth', '风雨操场，从大屏下往北看', '北墙三扇高窗后面是四层过厅。'), ('PhotoGymW', '羽毛球馆，朝西南', '与 2026-05 照片同机位。'), ('GymWood', '羽毛球馆东边的篮球场', ''), ('GymStand', '羽毛球馆的看台', ''),
         ('Lobby2', '羽毛球馆门厅', '照约 2022 年照片。'), ('PPnorth', '乒乓球室北头', '过厅的玻璃朝 STREAM。'), ('PPwest', '乒乓球室西墙', '矮窗对着外立面藕红窗框的上排窗，其余白墙。'), ('Track', '三层蓝色跑道', '没有照片，六道为推定。'), ('Lobby3', '三层过厅', '没有照片。'), ('Hallway', '三层南走道', '照片从门里只看到蓝墙和橙色墙裙。'),
         ('Gym3', '健身房', '按用户要求留空。'), ('Stair4', '西北楼梯到四层', '')]


def main():
    h = f'<!doctype html><html lang="zh-CN"><meta charset="utf-8"><title>食堂体育馆 0.3.0</title><style>{C.STYLE}</style><h1>食堂体育馆 0.3.0：羽毛球馆、风雨操场、三层和四层</h1><p>前三组左为 0.2.1，右为 0.3.0，机位相同，机位由照片反算。单体里没有场地，窗外是空的。</p>'
    for k, name, note in PAIRS:
        pics = [(f'{t}_{k}.jpg', v) for t, v in (('before', '0.2.1'), ('after', '0.3.0'))]
        assert all((OUT/p).exists() for p, _ in pics), k
        h += f'<h2>{name}</h2><p>{note}</p><div class="p">'+''.join(f'<img src="{p}" alt="{name}，{v}">' for p, v in pics)+'</div>'
    for k, name, note in AFTER:
        assert (OUT/f'after_{k}.jpg').exists(), k
        h += f'<h2>{name}</h2><p>{note}</p><img src="after_{k}.jpg" alt="{name}">'
    (OUT/'compare.html').write_text(h+'</html>\n', encoding='utf-8')
    print(len(PAIRS)+len(AFTER))


if __name__ == '__main__':
    main()
