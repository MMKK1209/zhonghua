"""广场雕塑“花开中华”的几何数据。只用 numpy，不依赖 Blender。

局部坐标：原点在四条中心的地面，x 向东，y 向北，z 向上。拟合时用的是 (a, d, z)：a 向南，d 向东，所以 x = d，y = -a。
只描一条缎带：内外两条长边各 9 个控制点，走自然三次样条；六片板沿法线叠起来。其余三条绕 z 轴每 90° 转一份。
下面的尺寸是按比例缩放前的。控制点由四张照片（西、北、东北、西南）联合反算，见 photo_cameras_sculpture_0_1_0.py。
"""
import numpy as np

HEIGHT = 10.0                                                 # 总高，改这一个数整座按比例缩放。用户 2026-12-28 定；照片反算 9.5 至 10.7，与西大门联合核算为 9.5
WIDE, THICK = 0.7933, 0.4063                                  # 一条的宽（柱脚）、六片的总厚
PLATES, PLATE = 6, .020                                       # 片数照照片，单片厚为推定
STEP = (THICK-PLATE)/(PLATES-1)                               # 板中心距约 0.078
FOOT = (0.8153, -0.5499)                                      # 柱脚外侧长边在地面的 a、d
BURY = .30                                                    # 往地下多伸
STAGGER, SAG = 0.1444, 0.0588                                 # 末端内侧板比外侧板长多少；斜切口中间下凹（ds02、ds04c）
CORE, TIP = .18, 6                                            # 板槽里的芯：离两条长边 0.18 m，末端退 6 段（约 0.35 m）。照片里板槽后面不透光，深度为推定
OUTER = np.array([[1.355, -0.534, 6.978], [1.377, -0.592, 7.450], [1.242, -0.893, 7.819], [0.929, -1.189, 8.151], [0.483, -1.380, 8.477], [-0.033, -1.409, 8.795], [-0.547, -1.226, 9.093], [-0.992, -0.844, 9.333], [-1.327, -0.340, 9.564]])
INNER = np.array([[0.564, -0.549, 6.978], [0.546, -0.590, 7.477], [0.364, -0.666, 7.923], [0.058, -0.689, 8.302], [-0.235, -0.665, 8.612], [-0.450, -0.488, 8.870], [-0.595, -0.221, 9.116], [-0.740, 0.066, 9.331], [-0.801, 0.332, 9.569]])
RAW = 9.983                                                   # 控制点本身的总高
NS, NW, NLEG = 72, 6, 10                                      # 弯曲段、宽度方向、直段的分段


def natural(m, t):
    """自然三次样条的取样矩阵，结点等距。"""
    H, R, E = np.zeros((m, m)), np.zeros((m, m)), np.eye(m)
    H[0, 0] = H[-1, -1] = 1
    for i in range(1, m-1):
        H[i, i-1:i+2], R[i, i-1:i+2] = (1, 4, 1), (6, -12, 6)
    M = np.linalg.solve(H, R)
    i = np.minimum(t.astype(int), m-2)
    u = (t-i)[:, None]
    return E[i]*(1-u)+E[i+1]*u+((1-u)**3-(1-u))/6*M[i]+(u**3-u)/6*M[i+1]


unit = lambda v: v/np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)


def surface(h, a=0., b=1.):
    """离外板外面 h 处的一张面，[沿长, 沿宽, xyz]。a、b 是宽度方向取的一段，0 为外侧长边。"""
    t = np.linspace(0, 1, NS+1)
    B = natural(len(OUTER), t*(len(OUTER)-1))
    P, Q = B@OUTER, B@INNER
    T = unit(np.gradient(P+Q, axis=0))
    N = unit(np.cross(unit(Q-P), T))
    v = np.linspace(a, b, NW+1)[None, :, None]
    late = lambda a: np.clip((t-a)/(1-a), 0, 1)[:, None, None]**2
    S = P[:, None]*(1-v)+Q[:, None]*v+h*N[:, None]
    S = S+late(.6)*STAGGER*(h/THICK)*T[:, None]-late(.7)*SAG*4*v*(1-v)*N[:, None]
    foot = np.array([FOOT[0], FOOT[1]+h, 0.])-v[0]*np.array([WIDE, 0, 0])
    run = S[0]-foot
    k = np.linspace(-BURY/run[:, 2].mean(), 1, NLEG+1)[:-1, None, None]
    S = np.concatenate([foot+k*run, S])
    return np.stack([S[..., 1], -S[..., 0], S[..., 2]], -1)*HEIGHT/RAW


def plate(k):
    """第 k 片，0 在最外。"""
    return solid(surface(k*STEP), surface(k*STEP+PLATE), PLATE)


def core():
    """板槽里的芯，一整块，两面埋在头尾两片板里。"""
    c = CORE/WIDE
    return solid(*[surface(h, c, 1-c)[:-TIP] for h in (PLATE/2, THICK-PLATE/2)], THICK-PLATE)


def solid(A, B, thick):
    """两张面之间的实体：顶点、面、每个面角的米制 UV、要保持锐利的边。"""
    n, m = A.shape[:2]
    V = np.concatenate([A.reshape(-1, 3), B.reshape(-1, 3)])
    i = lambda s, a, b: s*n*m+a*m+b
    F, UV, sharp = [], [], []
    L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(A[:, m//2], axis=0), axis=1))])
    W = np.linspace(0, WIDE, m)
    for a in range(n-1):
        for b in range(m-1):
            q = [(a, b), (a, b+1), (a+1, b+1), (a+1, b)]
            for s, r in ((0, q[::-1]), (1, q)):
                F.append([i(s, *c) for c in r])
                UV.append([(W[c[1]], L[c[0]]) for c in r])
        for b, d in ((0, 1), (m-1, -1)):                      # 两条长边
            q = [(0, a), (1, a), (1, a+1), (0, a+1)][::d]
            F.append([i(s, c, b) for s, c in q])
            UV.append([(s*thick, L[c]) for s, c in q])
            sharp += [(i(s, a, b), i(s, a+1, b)) for s in (0, 1)]
    for a, d in ((0, -1), (n-1, 1)):                          # 两头
        for b in range(m-1):
            q = [(0, b), (1, b), (1, b+1), (0, b+1)][::d]
            F.append([i(s, a, c) for s, c in q])
            UV.append([(W[c], s*thick) for s, c in q])
            sharp += [(i(s, a, b), i(s, a, b+1)) for s in (0, 1)]
        sharp += [(i(0, a, b), i(1, a, b)) for b in (0, m-1)]
    return V, F, UV, sharp


def top():
    return max(plate(k)[0][:, 2].max() for k in range(PLATES))
