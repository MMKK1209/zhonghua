"""atb_normal：核对法线贴图的绿色通道方向。左板用 OpenGL（+Y）原图，右板翻转绿色通道，阳光从上方来。
凸点上亮下暗的一块方向正确。"""
import numpy as np
from PIL import Image

from vmaplib import HERE, Map

G = "materials/atb_grey/{}.vmat".format


def bumps(n=512, k=4):
    y, x = np.mgrid[0:n, 0:n]
    c = n // k
    u, v = ((x % c) - c / 2 + .5) / (c * .36), -((y % c) - c / 2 + .5) / (c * .36)   # v 向上
    r2 = u * u + v * v
    inside = r2 < 1
    nz = np.sqrt(np.clip(1 - .75 * r2, 0, 1))
    a = np.where(inside[..., None], np.stack([u * .866, v * .866, nz], -1), [0., 0., 1.])
    return np.round((a * .5 + .5) * 255).astype(np.uint8)


def build():
    out = HERE / "content/materials/atb_grey"
    gl = bumps()
    dx = gl.copy()
    dx[..., 1] = 255 - dx[..., 1]
    for name, im in (("bump_gl", gl), ("bump_dx", dx)):
        Image.fromarray(im).save(out / f"{name}_normal.png")
        (out / f"{name}.vmat").write_text('Layer0\n{\n\tshader "csgo_complex.vfx"\n\tTextureColor "materials/atb_grey/wall_color.tga"\n'
                                          f'\tTextureNormal "materials/atb_grey/{name}_normal.png"\n}}\n')
    m = Map()
    m.box((-512, -512, -16), (512, 512, 0), G("floor"))
    m.box((-140, 100, 0), (-12, 116, 128), G("bump_gl"))
    m.box((12, 100, 0), (140, 116, 128), G("bump_dx"))
    for i in range(5):
        m.entity(19, (-128 + 64 * i, -400, 4), (0, 90, 0))
        m.entity(5, (-128 + 64 * i, 400, 4), (0, -90, 0))
    m.entity(122, (0, -200, 4), (0, 90, 0))
    m.entity(86, (0, -200, 16))
    m.shell((-512, -512, -16), (512, 512, 512), 500)
    return m


if __name__ == "__main__":
    build().write(HERE / "content/maps/atb_normal.vmap", (0, -300, 100), (0, 100, 64))
    print("NORMAL_OK")
