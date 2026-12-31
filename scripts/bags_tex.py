"""书包资产的两张小贴图:布纹法线(一格 4 cm)和网布透明图(一格 2 cm)。系统 Python 加 Pillow、numpy。

python scripts/bags_tex.py
"""
from pathlib import Path

HOME = Path(__file__).resolve().parents[1]/'models/bags/textures'
FABRIC, NET = HOME/'Fabric_Normal.png', HOME/'Net_Alpha.png'


def main():
    import numpy as np
    from PIL import Image
    n, k = 512, 32                         # k 根纱
    y, x = np.mgrid[0:n, 0:n]/n*k
    u, v = x % 1-.5, y % 1-.5
    over = (np.floor(x)+np.floor(y)) % 2 == 0
    warp, weft = np.sqrt(np.clip(1-(u*2.05)**2, 0, 1)), np.sqrt(np.clip(1-(v*2.05)**2, 0, 1))
    h = np.where(over, warp*(.75+.25*np.cos(v*np.pi)), weft*(.75+.25*np.cos(u*np.pi)))
    r = np.random.default_rng(7).normal(0, .05, (k, k))
    h = h+r[np.floor(y).astype(int), np.floor(x).astype(int)]
    gx, gy = (np.roll(h, -1, 1)-np.roll(h, 1, 1))*1.5, (np.roll(h, 1, 0)-np.roll(h, -1, 0))*1.5
    q = np.stack([-gx, -gy, np.ones_like(h)], -1)
    q /= np.linalg.norm(q, axis=-1, keepdims=True)
    HOME.mkdir(parents=True, exist_ok=True)
    Image.fromarray(((q*.5+.5)*255).round().astype('uint8')).save(FABRIC, optimize=True)
    m = 256
    y, x = np.mgrid[0:m, 0:m]/m*8
    y = y*1.0
    d = np.hypot(x % 1-.5, y % 1-.5)
    e = np.hypot((x+.5) % 1-.5, (y+.5) % 1-.5)
    a = np.clip((np.minimum(d, e)-.27)/.05, 0, 1)
    rgb = np.full((m, m, 4), 255, 'uint8')
    rgb[..., 3] = (a*255).astype('uint8')
    Image.fromarray(rgb).save(NET, optimize=True)
    print(FABRIC.stat().st_size, NET.stat().st_size)


if __name__ == '__main__':
    main()
