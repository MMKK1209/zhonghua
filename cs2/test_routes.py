"""在 atb_gb01 里逐段实走 routes.json 的路线，核对能否走通和用时。"""
import json
import math
import sys

import driver
from map_gb01 import SITES
from vmaplib import HERE

SPEED = 250


def main(names, routes=None):
    routes = routes or json.loads((HERE / "routes.json").read_text(encoding="utf-8"))
    lines, segs, seen = [], [], set()
    for r in names:
        for k, (a, b) in enumerate(zip(routes[r], routes[r][1:])):
            key = (tuple(a), tuple(b))
            d = math.dist(a[:2], b[:2])
            if key in seen or d < 1:
                continue
            seen.add(key)
            yaw = math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))
            n = f"s{len(segs)}"
            segs.append((n, r, k, a, b, d))
            lines += [f"setpos_exact {a[0]} {a[1]} {a[2] + (10 if a[2] % 160 else 2)}", f"setang_exact 0 {yaw:.3f} 0", "sleep 260", "+forward",
                      f"sleep {int(1000 * (d / SPEED + 0.22))}", driver.mark("P_" + n), "getpos_exact", "-forward", "sleep 400"]
    text = driver.run("routes", ["slot3", "sleep 100", *lines], 90)
    pos = driver.positions(text)
    # setpos 卡进几何体时 CS2 会自动打开 noclip，之后的结果全部无效
    dirty = "noclip ON" in text or "setpos into world" in text
    out = []
    for n, r, k, a, b, d in segs:
        p = pos.get(n)
        ux, uy = (b[0] - a[0]) / d, (b[1] - a[1]) / d
        went = (p[0] - a[0]) * ux + (p[1] - a[1]) * uy if p else 0
        # 上限按 250 单位/秒加余量；终点须落地，且高度与路线相差不超过一段冲过头的台阶
        over = went > d + 0.22 * SPEED + 40
        on_site = p and any(lo[0] - 16 < p[0] < hi[0] + 16 and lo[1] - 16 < p[1] < hi[1] + 16 for lo, hi in SITES.values())
        z = p[2] - 1 if p and on_site and abs(p[2] - 1) < 0.1 else p and p[2]  # 包点色板厚 1 单位
        floating = p is None or abs(z - round(z / 8) * 8) > 0.6
        ok = not dirty and went > d - 20 and not over and not floating
        out.append({"route": r, "seg": k, "from": a, "to": b, "dist": round(d), "went": round(went), "ok": ok, "end": p and p[:3]})
        if not ok:
            print("BAD", r, k, a, "->", b, "走了", round(went), "/", round(d), "停在", p and [round(v) for v in p[:3]])
    print("noclip 污染:", dirty)
    print(f"{sum(o['ok'] for o in out)}/{len(out)} 段走通")
    return out


if __name__ == "__main__":
    part = int(sys.argv[1])
    groups = [["T->A", "T->B", "T->mid"], ["T->upper", "upper->B", "CT->A"], ["CT->B", "CT->mid", "CT->upper"]]
    res = main(groups[part])
    (HERE / f"result_routes_{part}.json").write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
