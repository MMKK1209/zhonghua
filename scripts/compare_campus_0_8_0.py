"""写全校 0.8.0 的前后对照页。普通 Python：python scripts/compare_campus_0_8_0.py。只用渲染图，照片不入库。"""
from pathlib import Path

import compare_teaching_0_2_4 as C

OUT = Path(__file__).resolve().parents[1]/'previews/Campus_0_8_0'
SHOTS = [('FenceAirSW', '西南上方俯看', ''), ('FenceAirNE', '东北上方俯看', '东校区没有做围墙。'), ('StreetWest', '育群路，操场西侧', '墙底与人行道齐平，墙外原来的斜坡削平。'), ('StreetWestLow', '小花园外', '这里原来的地比人行道高约 0.5 m，现在由基座挡住。'), ('FieldWest', '操场里看西侧围墙', '墙内地面没有动。'), ('StreetSouth', '龙翔路', '每 5 跨一根宽柱，宽柱旁边一块圆徽。'),
         ('CornerSW', '西南角', ''), ('CornerNW', '西北角', '柱位照 ref_17，有一跨约 7 m。'), ('GateWest', '西门', '只留开口，不做门。'), ('ParkingFence', '停车场和操场之间', '圆徽位置照 dy01。'), ('GateNorth', '北门和坡道两侧', ''), ('GardenFence', '劳劳亭花园外', '叠石伸到红线外，围墙从外侧绕过。'),
         ('CornerNE', '东北角', ''), ('StreetEast', '经九路北段', '没有近照，柱位为推定。'), ('GateSouthFence', '西大门南墩到经九路', '天桥没有建。'), ('GuardFence', '门卫北侧', '没有照片，照南墩一侧对称推定。'), ('CanteenGate', '食堂东车行口', ''), ('StepClose', '错台近看', '每跨水平，在柱子处错台。'),
         ('PhotoFDy01', '与 dy01（2024-12 航拍）同机位', ''), ('PhotoFDy04', '与 dy04（2024-12 航拍）同机位', ''), ('PhotoFDy05', '与 dy05（2024-12 航拍）同机位', ''), ('PhotoFDy07', '与 dy07（2024-12 航拍）同机位', ''), ('PhotoFDy09', '与 dy09（2024-12 航拍）同机位', ''), ('PhotoFNorth', '与 ref_17（约 2022 航拍）同机位', ''),
         ('PhotoFWestGate', '与 ref_17 同机位，西门', ''), ('PhotoFEast', '与 ref_00（约 2022 航拍）同机位', '这张机位往南越远偏得越多，只看近处。'), ('PhotoFCorner', '与 jx05（2024-10）同机位', '这张只比左右，高低定不准。')]


def main():
    h = f'<!doctype html><html lang="zh-CN"><meta charset="utf-8"><title>全校：0.7.0 与 0.8.0</title><style>{C.STYLE}</style><h1>全校：0.7.0 与 0.8.0 西校区围墙</h1><p>左为 0.7.0，右为 0.8.0，机位相同。</p>'
    for k, name, note in SHOTS:
        pics = [(f'{t}_{k}.jpg', v) for t, v in (('before', '0.7.0'), ('after', '0.8.0'))]
        assert all((OUT/p).exists() for p, _ in pics), k
        h += f'<h2>{name}</h2><p>{note}</p><div class="p">'+''.join(f'<img src="{p}" alt="{name}，{v}">' for p, v in pics)+'</div>'
    (OUT/'compare.html').write_text(h+'</html>\n', encoding='utf-8')
    print(len(SHOTS), '组')


if __name__ == '__main__':
    main()
