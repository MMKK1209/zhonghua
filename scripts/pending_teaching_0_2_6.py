"""写教学楼 0.2.6 的待核清单：在 0.2.5 的 65 项上更新 3 项，新增 2 项。普通 Python：python scripts/pending_teaching_0_2_6.py"""
import csv

import pending_teaching_0_1_0 as P


def main():
    with (P.ROOT/'previews/Teaching_0_2_5/pending.csv').open(encoding='utf-8-sig', newline='') as f:
        rows = [r[1:] for r in list(csv.reader(f))[1:]]
    def swap(i, j, a, b):
        assert rows[i][j].count(a) == 1, (i, j, a)
        rows[i][j] = rows[i][j].replace(a, b)
    assert len(rows) == 65
    swap(29, 3, '饮水设备、', '')
    swap(50, 4, '；饮水设备没有做', '；0.2.6 放了一台饮水机并做了装修，见 J66、J67')
    swap(52, 4, '没有找坡', '没有找坡，饮水机间的地漏也只是放在地面上')
    rows += [('饮水机的台数、位置和水管', -13.8, 54.7, '没有这两类房间的照片。机型 A.O. 史密斯 BZR800-T6H 由用户确认，尺寸按厂家参数页',
              '长廊饮水机间每层一台，靠东墙居中；南楼一层饮水间一台，靠北墙居中；由用户 2026-12-30 看图选定。五层相同；前置滤芯、软管、排水管的样式和走向为推定，没有画插座', '任意一间饮水机房间的照片'),
             ('饮水机房间的装修', -14.9, 54.7, '没有照片', '照厕所做：白墙砖贴到吊顶，吊顶离地 2.70 m，圆形筒灯和地漏；用户 2026-12-30 同意', '同上')]
    P.write(P.ROOT/'previews/Teaching_0_2_6/pending.csv', P.HEAD, [(f'J{i:02}', *r) for i, r in enumerate(rows, 1)])
    print('教学楼', len(rows), '项')


if __name__ == '__main__':
    main()
