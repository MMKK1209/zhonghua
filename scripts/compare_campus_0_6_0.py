"""写全校 0.6.0 的前后对照页。普通 Python：python scripts/compare_campus_0_6_0.py。只用渲染图，照片和视频截图不入库。"""
from pathlib import Path

import compare_teaching_0_2_4 as C

OUT = Path(__file__).resolve().parents[1]/'previews/Campus_0_6_0'
SHOTS = [('GardenTop', '花园俯看', '水池、桥、三处平台、小路和亭子。深色是种植土，植物没有建。'), ('PhotoGAir', '与俯拍帧同机位', '教学楼五层外阳台往东看。桥的折点、平台和亭子的位置由这一帧和卫星影像核对。'), ('PhotoGNorth', '亭子北面，与 A10 同机位', '匾、楹联、美人靠和檐口按照片；字用系统字库代替。'),
         ('PhotoGWest', '亭上向西，与 A11 同机位', ''), ('PhotoGPond', '大池和桥，与 A06 同机位', '桥的木栏杆按 2026 年照片。近处的机位误差约 2 m，所以岸边比照片远。'), ('PhotoGFront', '亭子南面，与 C03 同机位', ''), ('Falls', '跌水', '水帘是静止的，喷雾按用户意见不做。'),
         ('Pavilion', '从架空层露台看亭子', ''), ('PavilionIn', '石台上看亭内', ''), ('StepsNW', '西北踏步', '级数按高差推定。'), ('StepsSE', '东南踏步', '级数按高差推定。'), ('Slabs', '天然石板路', '从亭子西面往南，跨过两个水池之间。'), ('Bridge', '木桥', ''), ('BridgeRail', '桥栏花板', '花纹照 A07、A08 描。'), ('BridgeOn', '桥上向西北', ''),
         ('NorthDeck', '北岸木平台', ''), ('WestDeck', '西侧木平台', '没有近照。'), ('Quay', '桥头小方石平台', '不是木平台，照片里是小方石铺地加木桩。'), ('Shelter', '人防工程出入口', '位置误差约 2 m。'), ('Lane', 'STREAM 北侧车道', '加了路缘石。'), ('Lounge', '架空层木地板露台', '')]


def main():
    h = f'<!doctype html><html lang="zh-CN"><meta charset="utf-8"><title>全校：0.5.1 与 0.6.0</title><style>{C.STYLE}</style><h1>全校：0.5.1 与 0.6.0 劳劳亭花园</h1><p>左为 0.5.1，右为 0.6.0，机位相同。</p>'
    for k, name, note in SHOTS:
        pics = [(f'{t}_{k}.jpg', v) for t, v in (('before', '0.5.1'), ('after', '0.6.0'))]
        assert all((OUT/p).exists() for p, _ in pics), k
        h += f'<h2>{name}</h2><p>{note}</p><div class="p">'+''.join(f'<img src="{p}" alt="{name}，{v}">' for p, v in pics)+'</div>'
    (OUT/'compare.html').write_text(h+'</html>\n', encoding='utf-8')
    print(len(SHOTS), '组')


if __name__ == '__main__':
    main()
