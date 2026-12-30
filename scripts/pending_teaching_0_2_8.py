"""写教学楼 0.2.8 的待核清单：在 0.2.7 的 68 项上更新 1 项，新增 1 项。普通 Python：python scripts/pending_teaching_0_2_8.py"""
import csv

import pending_teaching_0_1_0 as P


def main():
    with (P.ROOT/'previews/Teaching_0_2_7/pending.csv').open(encoding='utf-8-sig', newline='') as f:
        rows = [r[1:] for r in list(csv.reader(f))[1:]]
    assert len(rows) == 68 and rows[67][0] == '两教室之间的储物间' and rows[67][4].count('储物柜还没有做，') == 1
    rows[67][4] = rows[67][4].replace('储物柜还没有做，', '')
    rows += [('储物间的储物柜', -82.0, 13.4, '2024-11 实景（references/储物柜 cw01、cw02、cw05、cw10）：一侧四组并排、隔开再一组，对面四组并排、近处另有一组只拍到边；都是上下两组叠放。用户 2026-12-30 看图 3 选定 30 间照此摆',
              '每间 20 组 120 门，西墙四组加近北门一组，东墙四组加近南门一组。位置由照片反算，误差约 0.1 至 0.3 m；近南门一组的位置、柜背贴墙垛、看不清的几组蓝白排列为推定；只拍到一间，其余照做。桌椅和水杯架按用户决定没有放', '储物间南端的照片，其他楼层储物间的照片；2024-11 以后有没有更换')]
    P.write(P.ROOT/'previews/Teaching_0_2_8/pending.csv', P.HEAD, [(f'J{i:02}', *r) for i, r in enumerate(rows, 1)])
    print('教学楼', len(rows), '项')


if __name__ == '__main__':
    main()
