"""比较编译后的 vmdl_c 与清单尺寸，推出轴向，并核对材质槽。"""
import itertools
import json
import re
import subprocess
from concurrent.futures import ThreadPoolExecutor

from vmaplib import HERE

GAME = "C:/steam/steamapps/common/Counter-Strike Global Offensive/game"
U = 39.37007874
kit = json.loads((HERE / "kit.json").read_text(encoding="utf-8"))


def dump(name):
    return subprocess.run([f"{GAME}/bin/win64/resourceinfo.exe", "-i",
                           f"{GAME}/csgo_addons/after_the_bell/models/atb_kit/{name}.vmdl_c", "-all"],
                          capture_output=True, text=True, encoding="utf-8", errors="replace").stdout


def bounds(text, key):
    return [float(v) for v in re.search(key + r" = \[([^\]]+)\]", text).group(1).split(",")]


with ThreadPoolExecutor(8) as pool:
    dumps = dict(zip(kit, pool.map(dump, kit)))
fits = {}
for perm in ((0, 1, 2), (1, 0, 2)):
    for sx, sy in itertools.product((1, -1), repeat=2):
        worst = 0
        for name, info in kit.items():
            got = bounds(dumps[name], "m_vMinBounds"), bounds(dumps[name], "m_vMaxBounds")
            for axis, (src, sign) in enumerate(zip(perm, (sx, sy, 1))):
                a, b = sorted(sign * info[k][src] * U for k in ("min_m", "max_m"))
                worst = max(worst, abs(a - got[0][axis]), abs(b - got[1][axis]))
        fits[f"X={'+-'[sx < 0]}{'xy'[perm[0]]} Y={'+-'[sy < 0]}{'xy'[perm[1]]}"] = round(worst, 3)
best = min(fits, key=fits.get)
print("各轴向假设的最大误差(单位):", fits)
print("轴向:", best, "| 误差", fits[best])
ok = fits[best] < 0.1
for name, info in kit.items():
    used = set(re.findall(r"materials/atb_kit/([\w]+)\.vmat", dumps[name]))
    want = {m["slot"] for m in info["materials"]}
    other = set(re.findall(r"materials/(?!atb_kit)[\w/]+\.vmat", dumps[name]))
    size = [round(b - a, 2) for a, b in zip(bounds(dumps[name], "m_vMinBounds"), bounds(dumps[name], "m_vMaxBounds"))]
    print(f"{name:11} {size} 材质 {len(used & want)}/{len(want)} 缺 {sorted(want - used)} 其他 {sorted(other)}")
    ok &= used == want
print("KIT", "PASS" if ok else "FAIL")
