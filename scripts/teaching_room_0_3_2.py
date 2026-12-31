"""教学楼 0.3.2：高三(4)班样板间的书本和书包摆在哪里。普通 Python 也能导入。

座位号是“组 排 列”：第 1 组靠北墙，第 4 组靠南窗；第 1 排靠讲台；列 1 在北、列 2 在南。
坐标用课桌坐标：原点是课桌落地中心，+Y 朝讲台，+X 朝南，桌面高 0.730。
"""
import math
import random

DESK_Z = .730
SEATS = [f'{g}{r}{s}' for g in range(1, 5) for r in range(1, 7) for s in (1, 2)]
outer = lambda k: -1 if k[2] == '1' else 1                 # 并排两桌靠外的一侧
pair = lambda k: k[:2]

STACKS = ('书堆_整齐', '书堆_长尾夹', '书堆_铺卷', '书堆_凌乱')
SIZE = {'书堆_整齐': (.225, .306), '书堆_长尾夹': (.249, .312), '书堆_铺卷': (.325, .439), '书堆_凌乱': (.273, .327), '书堆_竖放': (.197, .212),
        '摊开的书': (.412, .286), '散卷和文件袋': (.385, .348), '课本': (.210, .297), '厚教辅': (.210, .285), '练习册': (.210, .285),
        '词典': (.150, .210), '练习本': (.185, .260), '试卷': (.215, .300), '文件袋': (.330, .249)}
FLAT = [f'课本_{n}' for n in ('语文', '数学', '英语', '物理', '化学', '生物', '历史', '政治')]+[f'厚教辅_{n}' for n in '红黄紫']+['词典', '练习本_蓝', '练习本_牛皮']
TOPS = [f'练习册_{n}' for n in '蓝青绿']+['试卷', '文件袋']           # 卷边或带夹子的只放最上面
THICK = {'课本': .012, '厚教辅': .025, '词典': .050, '练习本': .005}
# 48 张桌子各是什么样子
PLAN = ['空'] * 7 + ['只有桌斗'] * 5 + ['一两本'] * 11 + ['书堆'] * 9 + ['书堆加单本'] * 8 + ['摊开'] * 4 + ['竖放'] * 3 + ['散卷'] * 1
assert len(PLAN) == 48
kind_of = lambda n: n if n in SIZE else n.split('_')[0]


def extent(name, a):
    w, d = SIZE[kind_of(name)]
    c, s = abs(math.cos(math.radians(a))), abs(math.sin(math.radians(a)))
    return (w*c+d*s)/2, (w*s+d*c)/2


def place(rng, name, taken, turn, xs=(-.30, .30), ys=(-.215, .200)):
    """在桌面上随机找一处放得下、不压别的东西的地方；找不到返回 None。"""
    for _ in range(300):
        a = rng.uniform(-turn, turn)
        hx, hy = extent(name, a)
        x0, x1 = xs[0]+hx, xs[1]-hx
        y0, y1 = ys[0]+hy, ys[1]-hy
        x = rng.uniform(x0, x1) if x1 > x0 else (xs[0]+xs[1])/2
        y = rng.uniform(y0, y1) if y1 > y0 else (ys[0]+ys[1])/2
        if all(abs(x-u) > hx+p+.006 or abs(y-v) > hy+q+.006 for u, v, p, q in taken):
            taken.append((x, y, hx, hy))
            return x, y, a


def books():
    """返回 [(类别, 座位, 资产名, x, y, z, 绕 Z 度数)]；桌斗书的 z 由构建脚本按斗底算。"""
    rng = random.Random(20261232)
    plan = dict(zip(SEATS, rng.sample(PLAN, len(PLAN))))
    filled = [k for k in SEATS if plan[k] not in ('空', '只有桌斗')]
    drawer = set(rng.sample(filled, 17)) | {k for k in SEATS if plan[k] == '只有桌斗'}
    out = []

    def singles(k, taken, n):
        put = 0
        for _ in range(n*4):
            if put == n:
                break
            name = rng.choice(FLAT+TOPS)
            q = place(rng, name, taken, 22)
            if not q:
                continue
            x, y, a = q
            out.append(('单本书', k, name, x, y, DESK_Z, a))
            put += 1
            if name in FLAT and rng.random() < .35:           # 上面再压一本小一点或一样大的
                w, d = SIZE[kind_of(name)]
                top = [m for m in FLAT+TOPS if SIZE[kind_of(m)][0] <= w and SIZE[kind_of(m)][1] <= d]
                out.append(('单本书', k, rng.choice(top), x+rng.uniform(-.008, .008), y+rng.uniform(-.008, .008), DESK_Z+THICK[kind_of(name)]+.0006, a+rng.uniform(-6, 6)))
    for k in SEATS:
        what, taken = plan[k], []
        if k in drawer:
            out.append(('桌斗书', k, '书堆_桌斗', 0, 0, 0, 0))
        side = outer(k) if rng.random() < .75 else -outer(k)      # 书堆多数在靠外的一角，少数在里侧
        span = (-.30, .30)
        if what in ('书堆', '书堆加单本'):
            name = rng.choice(STACKS)
            a = rng.uniform(-7, 7)
            x = side*(.150 if name == '书堆_铺卷' else rng.uniform(.165, .180))
            y = rng.uniform(.000, .024)
            taken.append((x, y, *extent(name, a)))
            out.append(('桌角书堆', k, name, x, y, DESK_Z, a))
            if what == '书堆加单本':
                singles(k, taken, rng.choice((1, 1, 2)))
        elif what == '一两本':
            singles(k, taken, rng.choice((1, 1, 2, 2, 3)))
        elif what in ('摊开', '散卷'):
            name = '摊开的书' if what == '摊开' else '散卷和文件袋'
            x, y, a = place(rng, name, taken, 5, span, (-.215, .200) if what == '摊开' else (-.200, .185))
            out.append(('摊开书' if what == '摊开' else '散卷', k, name, x, y, DESK_Z, a))
        elif what == '竖放':
            x, y, a = side*rng.uniform(.170, .192), rng.uniform(.070, .082), rng.uniform(-4, 4)+rng.choice((0, 180))
            taken.append((x, y, *extent('书堆_竖放', a)))
            out.append(('竖放书', k, '书堆_竖放', x, y, DESK_Z, a))
            singles(k, taken, rng.choice((0, 1, 1)))
    return out


# 讲桌缩小到 0.9 倍。台面离地 0.833，x -0.65 到 -0.30 这一半没有设备。坐标是讲桌对象自己的
LECTERN_Z = .8338/.9                                       # 按讲桌自己的坐标
LECTERN = [('厚教辅_红', -.480, .160, 0, 3), ('课本_语文', -.478, .162, 1, -4), ('词典', -.482, .160, 2, 6), ('试卷', -.470, -.175, 0, 87)]

# 挂侧钩：第 1 至 3 组靠南的一列，各挂进自己南边那条过道。18 个座位挂 15 个
HOOKS = {'112': '经典款_黑', '122': '手提袋_橙', '132': '运动款_米', '152': '方形款_灰', '162': '经典款_酒红',
         '212': '斜挎包_咖', '222': '经典款_深蓝', '242': '束口袋_黄', '252': '运动款_黑', '262': '手提袋_米白',
         '312': '经典款_灰', '332': '运动款_薄荷', '342': '手提袋_黑', '352': '经典款_军绿', '362': '方形款_深蓝'}
# 挂椅背：只有第 6 排后面是空地
CHAIRS = {'161': '经典款_粉', '261': '撞色款_蓝黄', '361': '运动款_粉', '461': '经典款_黑', '462': '撞色款_绿米'}
