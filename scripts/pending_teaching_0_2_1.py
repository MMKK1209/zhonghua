"""写教学楼 0.2.1 的待核清单：在 0.2.0 的 48 项上更新 2 项，新增 2 项。普通 Python：python scripts/pending_teaching_0_2_1.py"""
import csv

import pending_teaching_0_1_0 as P

NEW = {
    30: ('没做的内容', -50, 50, '洁具、指示牌、消火栓箱、海报、红色标牌、雨水管、管线、平台上的遮阳伞；墙报和圆牌上的文字图案；除高三(4)班外的教室内饰', '用户 2026-12-25 定：先做一间样板，认可后铺到其余 64 间；墙报只做板块不做内容；两教室之间的小房间不动，中楼东头那间留空', ''),
    48: ('室内小件', -76.3, 13.4, '第三排灯、南面空调和吊杆没有拍全；墙上白箱用途不明；后墙两只小音箱在 IMG_7454 里离地约 2.4 m，但有墙报的两间教室没有拍到它们', '按对称和同样间距推定，外形简化；后墙小音箱为让开墙报移到 2.84 m', '有墙报的教室的后墙全景')}
MORE = [
    ('墙报板宽度和左侧装饰', -80.47, 12.8, 'jx06 只拍到右半，jx29 画质低。宽 4.0 m 由 jx29 的透视推算，可能差几十厘米；左侧五角星和弧线目测', '板 4.0 × 1.22 m，右端由照片定', '后墙正面照片'),
    ('高三教室后墙的新布置', -80.47, 13.4, '2025-03 官方号视频约第 4 秒，一间高三教室的后墙有红横幅，左右两边都有圆牌，画面是两个镜头叠在一起，看不出有没有墙报板', '按 2024-04 两间教室的布置做，用户 2026-12-25 同意', '2025 年以后的高三教室后墙照片，或该视频的清楚画面')]


def main():
    with (P.ROOT/'previews/Teaching_0_2_0/pending.csv').open(encoding='utf-8-sig', newline='') as f:
        rows = [r[1:] for r in list(csv.reader(f))[1:]]
    assert len(rows) == 48
    rows = [NEW.get(i, r) for i, r in enumerate(rows, 1)]+MORE
    P.write(P.ROOT/'previews/Teaching_0_2_1/pending.csv', P.HEAD, [(f'J{i:02}', *r) for i, r in enumerate(rows, 1)])
    print('教学楼', len(rows), '项')


if __name__ == '__main__':
    main()
