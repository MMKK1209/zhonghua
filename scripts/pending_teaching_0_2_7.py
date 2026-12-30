"""写教学楼 0.2.7 的待核清单：在 0.2.6 的 67 项上更新 1 项，新增 1 项。普通 Python：python scripts/pending_teaching_0_2_7.py"""
import csv

import pending_teaching_0_1_0 as P


def main():
    with (P.ROOT/'previews/Teaching_0_2_6/pending.csv').open(encoding='utf-8-sig', newline='') as f:
        rows = [r[1:] for r in list(csv.reader(f))[1:]]
    assert len(rows) == 67 and rows[35][0] == '楼梯间北侧双开门'
    rows[35][3] = '一层平面有门；二至五层由用户 2026-12-30 说明，门和门边的墙已拆，没有照片'
    rows[35][4] = '二至五层整个打开，拆除处的墙砖、涂料和吊顶照旁边接上；一层按用户决定不动，门保留在 0.1.1 的位置，样式和颜色照教室门推定'
    rows += [('两教室之间的储物间', -82.0, 13.4, '用户 2026-12-30 说明后期改造把中间隔墙打通，用作储物间；2024-11 实景（references/储物柜 cw01、cw02）证实隔墙整道拆除，地面有一条灰色拆墙痕迹，墙面下部有灰墙砖，有长条灯和空调',
              '五层共 30 道隔墙整道拆除，南北门保留，30 间照实景做同一套内饰：拆墙处水泥和深色边带、1.30 m 灰墙砖、3.03 m 平顶、两盏长条灯、两台壁挂空调。只拍到一间；沿两侧墙的边带、南半的灯和空调在哪面墙为推定；储物柜还没有做，检修口没有做，门锁与实景不同没有改', '其他楼层储物间的照片，或能认出朝向的一张')]
    P.write(P.ROOT/'previews/Teaching_0_2_7/pending.csv', P.HEAD, [(f'J{i:02}', *r) for i, r in enumerate(rows, 1)])
    print('教学楼', len(rows), '项')


if __name__ == '__main__':
    main()
