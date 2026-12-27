"""食堂东车行口、北门的道闸和铁门，两条地库坡道标线的尺寸，由 campus_0_8_1.py 和检查脚本共用。纯 Python，坐标是全校局部坐标（米）。

量自有方项目页 1920 像素原图（侯博文摄，约 2022），机位沿用 ref_00、ref_17，再用围墙柱顶的已知位置校正，残差 0.1 至 0.6 m。
放大图在 references/校门入口/ 的 rk07 至 rk11。西门没有现状照片，等用户提供（用户 2026-12-27），这里不做。
"""
from math import hypot

# ---------------------------------------------------------------- 道闸：两台机箱对开，中间相接
AXIS, DROP = 1.00, .72                                        # 上杆轴心离地、上下杆中距。照片：下杆离地约 0.28，机箱高 1.0 至 1.15
CASE = (.34, .26, 1.02)                                       # 机箱：顺杆、进深、高
SIDE = .22                                                    # 杆面离机箱中心（在校内一侧）
RAIL, PICKET, PITCH = (.050, .060), (.009, .016), .125        # 上下杆厚、高；竖杆宽、厚；竖杆间距
JOINT = .08                                                   # 两根闸杆头之间的缝
STRIPE = (.25, .25)                                           # 下杆红白条：红长、白长
OPEN = 85.                                                    # 开度 1 时抬起的角度。上下杆合拢，竖杆始终竖直
# 每处：两台机箱的中心、校内方向、地面从哪里取高
BARRIERS = {
    '食堂东': dict(a=('南', 92.10, -93.17), b=('北', 92.10, -85.60), inward=(-1, 0)),
    '北门': dict(a=('西', .35, 102.70), b=('东', 7.65, 102.70), inward=(0, -1)),
}
POST = dict(at=(91.45, -85.42), r=.06, h=1.18)                # 食堂东北端的识别立柱
HANDRAIL = dict(a=(91.45, -85.42), b=(90.50, -84.13), h=.92, pitch=.12)      # 立柱到围墙柱的矮栏杆

# ---------------------------------------------------------------- 院内两道铁门：对开，垂直于围墙
GATES = {'食堂东南侧': dict(y=-98.80, swing=-1), '食堂东北侧': dict(y=-79.15, swing=1)}      # swing：往 y 的哪一边开（推定）
GX = (85.80, 89.60)                                           # 门洞两边（门柱内沿）
LEAF_H, LEAF_LOW, LEAF_T = 1.92, .09, .05                     # 门扇顶、离地、厚
LEAF_PITCH = .15                                              # 照片里每扇约 12 根
PILLAR = dict(tube=.10, width=.42, h=2.45)                    # 门柱：两根方管夹短栏片
LEAF_OPEN = 90.

# ---------------------------------------------------------------- 坡道
SLOPE_N = (104., 3.05, (3.05+1.40)/28.5)                      # 坡口 y、坡口 z、坡度；与 campus_0_1_0 的坡道面相同
SLOPE_W = (-28., -.50, 2.40/16.)
RAMP_N = [(0, 104), (0, 81), (5.5, 75.5), (8, 81), (8, 104)]
RAMP_W = [(-92.7, -28), (-85.8, -28), (-85.8, -12), (-92.7, -12)]
PAINT, LINE = .005, .004                                      # 绿色涂层厚、线再高出
EDGE = .03                                                    # 涂层离墙
# 斜纹：每条的范围 x0、x1，间距、宽，往东每米下去多少
HATCH_N = dict(flat=(.08, 5.40), east=(5.40, 7.92), pitch=.97, width=.30, fall=.38, y=(75.6, 103.3))      # 横贯全宽，靠东墙一段往南斜（抖音雨核南京 78.3 秒，2022-04）
HATCH_W = dict(east=(-88.25, -85.95), pitch=.53, width=.17, fall=.36, y=(-27.3, -12.2))
CENTRE_N = (4.00, .10)                                        # 中间细黄线：x、宽
CENTRE_W, WHITE_W, KERB_W, START_W = (-90.44, .15), (-88.42, .12), (-85.88, .10), (-27.72, .15)      # 黄线、白线、墙边黄线、坡口横线
DRAIN = dict(x=(.02, 7.98), y=(104.03, 104.33), h=.014)       # 坡口截水沟

# ---------------------------------------------------------------- 北门坡道所在的矩形地块，整块围起来：接在 0.8.0 的两头，西面往南、南面沿 STREAM 北面车道、东面回到原来的柱
# 用户 2026-12-27 指出要围一圈，看图后又定为围住整块矩形，不沿坡道尖角走。(8.5, 83.5) 由 2022-04 航拍和花园俯拍帧里的柱灯定；其余没有照片，柱位推定
RING = [(-.75, 94.), (-.75, 89.), (-.75, 84.), (-.75, 79.55), (-.75, 75.10), (3.875, 75.10), (8.50, 75.10), (8.50, 79.30), (8.50, 83.50), (8.50, 88.50)]
RING_ENDS = ('CC_围墙_北线_西_049_标准柱', 'CC_围墙_北线_东_000_标准柱')

UNIT = lambda a, b: ((b[0]-a[0])/hypot(b[0]-a[0], b[1]-a[1]), (b[1]-a[1])/hypot(b[0]-a[0], b[1]-a[1]))


def ramp_z(which, y):
    y0, z0, k = SLOPE_N if which == 'N' else SLOPE_W
    return z0-(y0-y)*k if which == 'N' else z0-(y-y0)*k


def clip(poly, a, b, c):
    """保留 a*x+b*y <= c 的一侧。"""
    out = []
    for p, q in zip(poly, poly[1:]+poly[:1]):
        s, t = a*p[0]+b*p[1]-c, a*q[0]+b*q[1]-c
        if s <= 0:
            out.append(p)
        if s*t < 0:
            k = s/(s-t)
            out.append((p[0]+(q[0]-p[0])*k, p[1]+(q[1]-p[1])*k))
    return out


def inside(poly, ring, d):
    """把凸多边形裁进坡道轮廓（往里缩 d）。"""
    s = sum(p[0]*q[1]-q[0]*p[1] for p, q in zip(ring, ring[1:]+ring[:1]))
    ring = ring if s > 0 else ring[::-1]
    for p, q in zip(ring, ring[1:]+ring[:1]):
        u = UNIT(p, q)
        n = (u[1], -u[0])                                     # 朝外
        poly = clip(poly, *n, n[0]*p[0]+n[1]*p[1]-d)
        if len(poly) < 3:
            return []
    return poly


def bands(h, x):
    """斜纹：平行四边形，再裁到范围的 y。"""
    x0, x1 = x
    y0, y1 = h['y']
    out, y, w, f = [], y0-(x1-x0)*h['fall'], h['width'], h['fall']
    while y < y1+(x1-x0)*f:
        p = [(x0, y+(x1-x0)*f), (x1, y), (x1, y+w), (x0, y+w+(x1-x0)*f)]
        p = clip(clip(p, 0, -1, -y0), 0, 1, y1)
        if len(p) > 2:
            out.append(p)
        y += h['pitch']
    return out


def bent(h):
    """横贯全宽的斜纹：西边一段横着，东边一段往南斜，每条拆成两块。"""
    (a, b), (_, c), w, f = h['flat'], h['east'], h['width'], h['fall']
    y0, y1 = h['y']
    out, y = [], y0
    while y+w <= y1:
        d = (c-b)*f
        out += [[(a, y), (b, y), (b, y+w), (a, y+w)], [(b, y), (c, y-d), (c, y+w-d), (b, y+w)]]
        y += h['pitch']
    return out


def marks(which):
    """[(材质, 多边形)]，已裁进坡道。"""
    if which == 'N':
        ring, c = RAMP_N, CENTRE_N
        out = [('黄', q) for q in bent(HATCH_N)]
        out.append(('黄', [(c[0]-c[1]/2, 76.), (c[0]+c[1]/2, 76.), (c[0]+c[1]/2, 103.6), (c[0]-c[1]/2, 103.6)]))
    else:
        ring, y0, y1 = RAMP_W, -27.55, -12.1
        out = [('黄', q) for q in bands(HATCH_W, HATCH_W['east'])]
        for m, (x, w) in (('黄', CENTRE_W), ('白', WHITE_W), ('黄', KERB_W)):
            out.append((m, [(x-w/2, y0), (x+w/2, y0), (x+w/2, y1), (x-w/2, y1)]))
        y, w = START_W
        out.append(('黄', [(-92.6, y-w/2), (-85.9, y-w/2), (-85.9, y+w/2), (-92.6, y+w/2)]))
    return [(m, r) for m, r in ((m, inside(q, ring, EDGE+.005)) for m, q in out) if r]
