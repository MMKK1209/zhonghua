"""教学楼楼顶农场的平面数据，教学楼 0.3.1、全校和植被的脚本共用。单位米，教学楼平面坐标（X 朝东，Y 朝北）。

量法：航拍 nc01（现代快报 2025-03-20 报道）用教学楼八个楼角校正，误差 0.35 m 以内，图和脚本在仓库外 references/农场/。
每垄种什么由用户 2026-12-31 按图 2 确认，季节 11 月下旬，没有实景。
与图 2 不同的两处：长廊中段东边收 0.95 m，让开原有风口；中楼东段东边收 1.2 m，给楼梯间 2 的门留出通道。
"""
Z = 21.05                                                      # 屋面
SOIL, WALK_TOP, KERB_TOP, KERB = .10, .14, .17, .12            # 土面、砖面、压边的高度和宽度
RIDGE = .065                                                   # 土垄面高出土面多少
ZONES = {'B': ('南楼东段', -38.7, -15.0, 8.35, 18.4, 'x', 8), 'C': ('长廊南段', -19.15, -13.9, 21.6, 49.4, 'y', 9), 'D': ('长廊中段', -18.55, -14.45, 52.0, 62.4, 'y', 3), 'E': ('长廊北段', -19.15, -14.0, 64.7, 86.5, 'y', 7),
         'F': ('中楼西段', -84.1, -66.9, 52.25, 62.5, 'x', 6), 'G': ('中楼东段', -58.6, -27.0, 52.25, 62.5, 'x', 11), 'H': ('北楼西段', -80.8, -47.9, 89.65, 99.9, 'x', 11), 'I': ('北楼东段', -46.5, -14.2, 89.55, 99.7, 'x', 11)}
WALKS = [(-38.7, -14.1, 7.2, 8.2), (-14.85, -14.1, 8.35, 17.0), (-20.1, -19.3, 21.4, 49.8), (-19.6, -18.7, 51.0, 63.4), (-20.1, -19.3, 64.6, 87.0), (-84.1, -65.3, 51.1, 52.1), (-58.6, -25.2, 51.1, 52.1), (-80.8, -47.9, 88.6, 89.5), (-46.5, -14.1, 88.5, 89.4)]
GEAR = [('太阳能板', -25.4, -20.9, 10.0, 16.6), ('空调外机', -36.4, -17.9, 16.6, 18.4), ('太阳能板', -33.2, -26.0, 56.1, 61.6), ('空调外机', -42.1, -25.7, 61.4, 62.8), ('太阳能板', -37.6, -32.9, 92.7, 99.8), ('空调外机', -33.2, -16.0, 98.4, 100.0)]
PLAN = {'B': '青菜 青菜 青菜 青菜 青菜 青菜 空 空', 'C': '菜苗 菜苗 菜苗 菜苗 菜苗 菜苗 空 空 空', 'D': '空 空 空', 'E': '空 空 甘蓝 甘蓝 甘蓝 甘蓝 甘蓝', 'F': '小葱 小葱 菜苗 菜苗 空 空', 'G': '空 甘蓝 甘蓝 青菜 青菜 青菜 生菜 生菜 小葱 空 空',
        'H': '紫叶生菜 紫叶生菜 紫叶生菜 紫叶生菜 生菜 生菜 生菜 生菜 生菜 生菜 生菜', 'I': '生菜 生菜 生菜 青菜 青菜 青菜 菜苗 菜苗 菜苗 空 空'}
STEPS = {'B': (), 'C': range(1, 9), 'D': (1, 2), 'E': range(1, 7), 'F': (), 'G': (1, 3, 5, 7), 'H': (), 'I': range(1, 11)}      # 哪几条垄间铺踏步砖
GAP = .6                                                       # 垄间窄道
HOUSE = (-65.0, 13.4, Z+.14)                                   # 温室地面中心和地面标高
NOTE = '航拍 nc01（现代快报 2025-03-20 报道，references/农场/），用八个楼角校正'
SAID = '用户 2026-12-31 看图 1、图 2 同意'


def beds():
    """(垄号, 区名, 作物, 长向, 矩形)"""
    for z, (name, x0, x1, y0, y1, ax, n) in ZONES.items():
        c = PLAN[z].split()
        assert len(c) == n, z
        for i in range(n):
            w = ((x1-x0) if ax == 'x' else (y1-y0))/n
            r = (x0+i*w+GAP/2, x0+(i+1)*w-GAP/2, y0+.12, y1-.12) if ax == 'x' else (x0+.12, x1-.12, y0+i*w+GAP/2, y0+(i+1)*w-GAP/2)
            yield f'{z}{i+1:02d}', name, c[i], 'y' if ax == 'x' else 'x', r


def clear(r, m=.2):
    """垄让开设备占地，返回剩下的矩形。"""
    out = [r]
    for _, a, b, c, d in GEAR:
        a, b, c, d, new = a-m, b+m, c-m, d+m, []
        for x0, x1, y0, y1 in out:
            if a >= x1 or b <= x0 or c >= y1 or d <= y0:
                new.append((x0, x1, y0, y1))
            elif min(x1, b)-max(x0, a) > .5*(x1-x0):
                new += [q for q in ((x0, x1, y0, min(y1, c)), (x0, x1, max(y0, d), y1)) if q[3]-q[2] > 1.]
            else:
                new += [q for q in ((x0, min(x1, a), y0, y1), (max(x0, b), x1, y0, y1)) if q[1]-q[0] > .8]
        out = new
    return out


def minus(rects, holes):
    """矩形减矩形，结果互不重叠。"""
    out = list(rects)
    for a, b, c, d in holes:
        new = []
        for x0, x1, y0, y1 in out:
            if a >= x1-1e-9 or b <= x0+1e-9 or c >= y1-1e-9 or d <= y0+1e-9:
                new.append((x0, x1, y0, y1))
                continue
            p, q = max(y0, c), min(y1, d)
            new += [r for r in ((x0, x1, y0, p), (x0, x1, q, y1), (x0, max(x0, a), p, q), (min(x1, b), x1, p, q)) if r[1]-r[0] > 1e-6 and r[3]-r[2] > 1e-6]
        out = new
    return out


def union(rects):
    out = []
    for r in rects:
        out += minus([r], out)
    return out


def bricks():
    """走道砖和踏步砖：0.45 m 方砖，缝 8 mm。"""
    s, g = .45, .004
    for x0, x1, y0, y1 in WALKS:
        nx, ny = max(1, round((x1-x0)/s)), max(1, round((y1-y0)/s))
        dx, dy = (x1-x0)/nx, (y1-y0)/ny
        for i in range(nx):
            for j in range(ny):
                yield x0+i*dx+g, x0+(i+1)*dx-g, y0+j*dy+g, y0+(j+1)*dy-g, WALK_TOP
    for z, (_, x0, x1, y0, y1, ax, n) in ZONES.items():
        for k in STEPS[z]:
            a, b, L = (y0, y1, x0+(x1-x0)*k/n) if ax == 'x' else (x0, x1, y0+(y1-y0)*k/n)
            m = int((b-a-.4)/.78)
            for i in range(m):
                c = a+.45+(b-a-.9)*i/(m-1)
                r = (L-.2, L+.2, c-.2, c+.2) if ax == 'x' else (c-.2, c+.2, L-.2, L+.2)
                if not any(r[0] < p[2] and r[1] > p[1] and r[2] < p[4] and r[3] > p[3] for p in GEAR):
                    yield *r, SOIL+.02
