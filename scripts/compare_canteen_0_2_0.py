"""写食堂 0.2.0 的对照页。普通 Python：python scripts/compare_canteen_0_2_0.py。只用渲染图，照片不入库。0.1.0 里室内是空的，只给几张作对照。"""
from pathlib import Path

import compare_teaching_0_2_4 as C

OUT = Path(__file__).resolve().parents[1]/'previews/Canteen_0_2_0'
PAIRS = [('Hall1Dine', '一层餐厅，从西北往东看', '原来只有楼板和柱子。'), ('Hall2South', '二层餐厅，往南看', '二层只有一张照片，拍到的都是灰椅。'), ('WestDoor1', '一层北边西门', '原来做成窗，柱间有坐凳。'), ('RedStair', '走道南端的红色楼梯', '原来是实心板。脚下的石台和挡墙在全校文件里。'), ('StairH3', '东北楼梯', '原来只有踏步。')]
AFTER = [('Hall1South', '一层餐厅，往南看', '红椅为主，北边几排灰椅。'), ('Hall1West', '一层餐厅，往西看', ''), ('ServeRow', '打饭窗口', '28 个窗口，从北往南排号。'), ('Serve1', '打饭窗口近景', '号牌、点餐机、菜单屏和上面的格片。画面不做。'), ('Kitchen1', '窗口里面', '工作台的位置按平面。'),
         ('Plant1', '新风机房朝餐厅的门', '按 2026-10-30 照片。'), ('Set1', '桌椅近景', '每组四座，椅子连在横梁上。'), ('Hall2North', '二层北窗', ''), ('Hall2East', '二层往东看', ''), ('Entry2', '二层主入口', ''), ('Corridor2', '教师餐厅前的过道', ''), ('Teacher2', '教师餐厅', '没有照片，空的。'),
         ('StairH1', '西北楼梯', '样式为推定。'), ('StairH2', '西南楼梯', ''), ('StairH4', '后勤楼梯', '只做到二层。'), ('RedStairTop', '红色楼梯，从走道往下看', '')]


def main():
    h = f'<!doctype html><html lang="zh-CN"><meta charset="utf-8"><title>食堂体育馆 0.2.0</title><style>{C.STYLE}</style><h1>食堂体育馆 0.2.0：餐厅室内、楼梯和红色楼梯</h1><p>前五组左为 0.1.0，右为 0.2.0，机位相同。放进全校以后的对照见 <a href="../Campus_0_5_1/compare.html">全校 0.5.1</a>。</p>'
    for k, name, note in PAIRS:
        pics = [(f'{t}_{k}.jpg', v) for t, v in (('before', '0.1.0'), ('after', '0.2.0'))]
        assert all((OUT/p).exists() for p, _ in pics), k
        h += f'<h2>{name}</h2><p>{note}</p><div class="p">'+''.join(f'<img src="{p}" alt="{name}，{v}">' for p, v in pics)+'</div>'
    for k, name, note in AFTER:
        assert (OUT/f'after_{k}.jpg').exists(), k
        h += f'<h2>{name}</h2><p>{note}</p><img src="after_{k}.jpg" alt="{name}">'
    (OUT/'compare.html').write_text(h+'</html>\n', encoding='utf-8')
    print(len(PAIRS)+len(AFTER), '组')


if __name__ == '__main__':
    main()
