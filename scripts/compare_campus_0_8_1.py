"""写全校 0.8.1 的前后对照页。普通 Python：python scripts/compare_campus_0_8_1.py。只用渲染图，照片不入库。"""
from pathlib import Path

import compare_teaching_0_2_4 as C

OUT = Path(__file__).resolve().parents[1]/'previews/Campus_0_8_1'
SHOTS = [('CanteenGate', '食堂东车行口，从街上看', '两台机箱对开，闸杆在中间相接。'), ('CanteenBarrier', '食堂东道闸近看', '每副跟着自己脚下的地面定高，接头处北边高一点，照片里也是这样。'), ('CanteenAir', '食堂东车行口俯看', '院内南北各一道铁门。照片里铁门西头接花坛，模型里还没有，人能绕过去。'),
         ('CanteenGateS', '南侧铁门', '东头被挡住一部分，按北侧推定。'), ('CanteenGateN', '北侧铁门', ''), ('Case', '机箱近看', '细部为推定。'), ('GateNorth', '北门', '西边一副按东边对称，照片里看得到它抬起的闸杆。'), ('NorthAir', '北门俯看', ''), ('NorthBarrier', '北门道闸近看', ''),
         ('RingAir', '北门坡道围墙，从南面俯看', '用户说明把坡道所在的矩形地块整个围起来，只有坡口开着。南头柱位为推定。'), ('RingSouth', '坡道南头', ''), ('RingWest', '坡道西南角', ''),
         ('Drain', '坡口截水沟', '盖板样式为推定。'), ('RampNorth', '北门地库坡道', '是地面标线，不是顶棚。斜纹横贯全宽，照 2022-04 航拍描。'), ('RampWest', '西地库坡道', ''), ('WestAir', '西地库坡道俯看', '标线按坡道宽度比例放。'),
         ('PhotoECanteen', '与约 2022 年航拍同机位，食堂东车行口', ''), ('PhotoENorth', '与约 2022 年航拍同机位，北门', '照片里西边那副抬着。'), ('PhotoEWest', '与约 2022 年航拍同机位，西地库坡道', '')]
OPEN = [('CanteenOpen', '食堂东，全部打开'), ('BarrierOpen', '食堂东道闸抬起'), ('NorthOpen', '北门道闸抬起')]


def main():
    h = f'<!doctype html><html lang="zh-CN"><meta charset="utf-8"><title>全校：0.8.0 与 0.8.1</title><style>{C.STYLE}</style><h1>全校：0.8.0 与 0.8.1 北门和食堂东车行口</h1><p>左为 0.8.0，右为 0.8.1，机位相同。西门仍只留开口，等照片。</p>'
    for k, name, note in SHOTS:
        pics = [(f'{t}_{k}.jpg', v) for t, v in (('before', '0.8.0'), ('after', '0.8.1'))]
        assert all((OUT/p).exists() for p, _ in pics), k
        h += f'<h2>{name}</h2><p>{note}</p><div class="p">'+''.join(f'<img src="{p}" alt="{name}，{v}">' for p, v in pics)+'</div>'
    h += '<h2>打开的样子</h2><p>机箱或门柱的“开度”设为 1。模型里默认都关着。</p><div class="p">'
    for k, name in OPEN:
        assert (OUT/f'after_{k}.jpg').exists(), k
        h += f'<img src="after_{k}.jpg" alt="{name}">'
    (OUT/'compare.html').write_text(h+'</div></html>\n', encoding='utf-8')
    print(len(SHOTS), '组，另有打开的样子', len(OPEN), '张')


if __name__ == '__main__':
    main()
