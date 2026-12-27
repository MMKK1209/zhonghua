"""写全校 0.7.0 的前后对照页。普通 Python：python scripts/compare_campus_0_7_0.py。只用渲染图，照片不入库。"""
from pathlib import Path

import compare_teaching_0_2_4 as C

OUT = Path(__file__).resolve().parents[1]/'previews/Campus_0_7_0'
SHOTS = [('GateFront', '正面', '从街对面看。花池只有土面，植物没有建。'), ('PhotoGFront', '与 IMG_7453 同机位', '门、字、校徽和门卫窗的位置由这张和下面三张一起反算。'), ('PhotoGTop', '与 xd01（2024-09）同机位', '照片里没有防撞柱，花池种满了灌木。'), ('PhotoGSouth', '与 xd02（2025-06）同机位', '横幅、遮阳棚、花箱和塑料栅栏按用户意见不做。'),
         ('PhotoGNorthEye', '与 xd03（约 2022）同机位', ''), ('PhotoGAir', '与航拍 ref_00 同机位', '顶面往中间凹，谷底一道排水缝。'), ('GateAir', '东北上方俯看', ''), ('Roof', '顶面', '两边高、中间低约 0.36 m。'), ('GateBack', '背面，从广场看', '南墩背面的红字内容不明，留空。'), ('GateBackAir', '西南上方俯看', ''),
         ('Motto', '北墩背面', '“物”“理”照照片描，其余六个字按校训推定。'), ('Name', '校名', '四个字照放大照片描。'), ('Badge', '校徽', '图案照照片描，一圈小字用字体代替。'), ('Throat', '南墩和格栅', ''), ('Guard', '门卫', '东面和北面没有照片。'), ('GuardDoor', '门卫朝校内的门', '标识牌的字看不清，只做牌子。'),
         ('Turnstile', '闸机', '玻璃翼收着，三条通道都能走。'), ('Folding', '伸缩门', '关着，伸进矮墙的收纳口。'), ('Stone', '景石', '顶边照照片，浪纹是程序纹理。'), ('StoneBack', '矮墙和景石背面', '背面没有照片。'), ('Lane', '慢行道和路缘石', '路面没有改。'), ('LaneEnd', '慢行道南头', '两头 4.4 m 放坡接回原标高。')]


def main():
    h = f'<!doctype html><html lang="zh-CN"><meta charset="utf-8"><title>全校：0.6.0 与 0.7.0</title><style>{C.STYLE}</style><h1>全校：0.6.0 与 0.7.0 西大门</h1><p>左为 0.6.0，右为 0.7.0，机位相同。</p>'
    for k, name, note in SHOTS:
        pics = [(f'{t}_{k}.jpg', v) for t, v in (('before', '0.6.0'), ('after', '0.7.0'))]
        assert all((OUT/p).exists() for p, _ in pics), k
        h += f'<h2>{name}</h2><p>{note}</p><div class="p">'+''.join(f'<img src="{p}" alt="{name}，{v}">' for p, v in pics)+'</div>'
    (OUT/'compare.html').write_text(h+'</html>\n', encoding='utf-8')
    print(len(SHOTS), '组')


if __name__ == '__main__':
    main()
