"""实机测门：正对门洞直走（居中、左右各偏 3 单位），再从侧面撞打开的门扇。
用法: test_doors.py 第几份/共几份 [play]。加 play 只测两层试玩版开着的门。门的位置取自 stream_parts.json 里每扇门打开时的姿态。"""
import json
import math
import sys
from collections import defaultdict

import driver
import play_area
from vmaplib import HERE

U, SPEED, RUN = 39.37007874, 250, 60          # RUN 为门洞两侧各走多远
# 必测：东侧一、二层与西侧阶梯教室后门，两层试玩版要开的门，其余每层抽样加宽过的双开门
MUST = ["1F_D161", "2F_D251", "1F_D168", "1F_D103", "1F_D112", "1F_D113", "2F_D58", "2F_D57", "1F_D05", "1F_D146", "1F_D111",
        "1F_D158", "2F_D47", "2F_D61", "2F_D48", "2F_D49", "1F_D101", "1F_D106", "2F_D31", "2F_D41", "3F_D301", "4F_D401"]


def doors():
    """门名 → 中心、沿墙方向、开启方向（建筑坐标，游戏单位）、门扇数。"""
    parts = json.loads((HERE / "stream_parts.json").read_text(encoding="utf-8"))
    leaf = {m["model"]: m["plate"] for m in parts["models"] if m.get("plate")}
    found = defaultdict(list)
    for name, x, y, z, pitch, yaw, roll, *door in parts["props"]:
        if name in leaf:
            lo, hi = leaf[name]
            side = 1 if hi[0] > -lo[0] else -1                 # 门板从铰链往 +x 还是 −x 伸出
            closed = math.radians(door[1][4])
            along = (math.cos(closed) * side, math.sin(closed) * side)
            swing = (math.cos(math.radians(yaw)) * side, math.sin(math.radians(yaw)) * side)
            found[door[0][3:]].append((x, y, z, along, swing, max(hi[0], -lo[0]) * U))
    out = {}
    for name, ls in found.items():
        x, y, z, along, swing, width = ls[0]
        if len(ls) == 2:
            c = ((ls[0][0] + ls[1][0]) / 2, (ls[0][1] + ls[1][1]) / 2)
        else:
            c = (x + along[0] * width / 2, y + along[1] * width / 2)
        out[name] = (*c, z, along, swing, width, ls)
    return out


def cases(play=False):
    out = []
    ds = doors()
    for name in MUST:
        if play and "ST_" + name not in play_area.OPEN:
            continue
        if name not in ds:
            print("没有这扇门", name)
            continue
        x, y, z, along, swing, width, ls = ds[name]
        for off in (0, 3, -3):
            a = [x + along[i] * off - swing[i] * RUN if i == 0 else y + along[i] * off - swing[i] * RUN for i in (0, 1)]
            out.append((f"{name}_{'c' if not off else 'p' if off > 0 else 'n'}", a, swing, 2 * RUN, z, True))
        # 站在门洞外两扇门之间，往铰链一侧走：离门扇碰撞板约 5–35 单位就该停住，走穿说明没有碰撞
        hx, hy, *_ = ls[0]
        mid = (x - hx) * along[0] + (y - hy) * along[1]
        a = [x + swing[0] * width * .6, y + swing[1] * width * .6]
        out.append((f"{name}_leaf", a, (-along[0], -along[1]), mid - 16, z, False))
    return out


def main(k, n, play):
    rows, lines = [], ["slot3", "sleep 100"]
    mine = [c for i, c in enumerate(cases(play)) if i % n == k]
    for name, a, d, dist, z, want in mine:      # 传送保留惯性，停稳后再放一次
        yaw = math.degrees(math.atan2(d[1], d[0]))
        lines += ["noclip 0", f"setpos_exact {a[0]:.2f} {a[1]:.2f} {z + 12:.2f}", f"setang_exact 0 {yaw:.3f} 0", "sleep 650",
                  f"setpos_exact {a[0]:.2f} {a[1]:.2f} {z + 3:.2f}", "sleep 110", driver.mark(f"P_A{name}"), "getpos_exact",
                  "+forward", f"sleep {int(1000 * ((dist if want else 70) / SPEED + .16))}", driver.mark(f"P_B{name}"), "getpos_exact", "-forward", "sleep 60"]
    text = driver.run("doors", lines, 115)
    pos = driver.positions(text)
    for name, a, d, dist, z, want in mine:
        p, q = pos.get("A" + name), pos.get("B" + name)
        went = (q[0] - p[0]) * d[0] + (q[1] - p[1]) * d[1] if p and q else None
        ok = went is not None and (went > dist - 18 if want else dist - 6 < went < dist + 4)
        rows.append({"case": name, "went": went and round(went, 1), "of": dist, "start": p and [round(v, 1) for v in p[:3]], "ok": ok})
        if not ok:
            print("BAD", name, "走", went and round(went, 1), "/", dist, "起点", p and [round(v) for v in p[:3]], "应到", [round(v) for v in a])
    dirty = "noclip ON" in text or "setpos into world" in text or any(r["went"] and r["went"] > 200 for r in rows)
    print(f"第 {k + 1}/{n} 份: {sum(r['ok'] for r in rows)}/{len(rows)} 项通过，穿墙污染 {dirty}")
    (HERE / f"result_doors{'_play' if play else ''}_{k}.json").write_text(json.dumps({"dirty": dirty, "rows": rows}, ensure_ascii=False), encoding="utf-8")


if __name__ == "__main__":
    k, n = map(int, sys.argv[1].split("/"))
    main(k - 1, n, sys.argv[2:] == ["play"])
