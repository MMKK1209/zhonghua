"""教学楼 0.3.2 的待核清单：在 0.3.1 上加书本和书包两项。普通 Python：python scripts/pending_teaching_0_3_2.py"""
import csv
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
with (ROOT/'previews/Teaching_0_3_1/pending.csv').open(encoding='utf-8-sig', newline='') as f:
    rows = list(csv.reader(f))
rows += [['J74', '高三(4)班课桌和讲桌上的书', '-76', '13.4', '每个座位实际放什么书、放多少', '桌角书堆 48 摞、桌斗 32 处、竖放 12 排、摊开和散卷 16 处、讲桌 4 件，种类按固定随机种子分配', '本班或同年级教室课间的全景照片'],
         ['J75', '高三(4)班的书包', '-76', '13.4', '学生实际用什么书包、放在哪里；挂椅背没有照片', '20 个：侧钩 15、椅背 5', '本校教室里带书包的照片']]
assert len({r[0] for r in rows}) == len(rows)
out = ROOT/'previews/Teaching_0_3_2/pending.csv'
with out.open('w', encoding='utf-8-sig', newline='') as f:
    csv.writer(f).writerows(rows)
print(len(rows)-1, '项')
