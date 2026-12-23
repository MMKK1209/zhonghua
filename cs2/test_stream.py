"""沿 V6.9 四层漫游路线实机走一遍：中庭大阶梯 → 二层 → 北梯 → 三层斜桥 → 西梯 → 四层斜桥。
用法: test_stream.py 第几份/共几份。逐段传送到起点再走，误差不累积。"""
import json
import math
import sys

import driver
from vmaplib import HERE

SPEED, SEG = 250, 40      # SEG 为路线采样点数，每点 0.1 m


def segments():
    pts = json.loads((HERE / "stream_route.json").read_text())
    out, i = [], 0
    while i < len(pts) - 1:
        j = min(i + SEG, len(pts) - 1)
        # 弯道缩短段长，保证直线与原路线偏差不超过 0.12 m
        while j > i + 3:
            a, b = pts[i], pts[j]
            d = math.dist(a[:2], b[:2]) or 1
            off = max(abs((b[0] - a[0]) * (p[1] - a[1]) - (b[1] - a[1]) * (p[0] - a[0])) / d for p in pts[i:j + 1])
            if off < 4.7:
                break
            j -= 1
        out.append((pts[i], pts[j]))
        i = j
    return out


def main(k, n):
    segs = segments()
    mine = list(enumerate(segs))[len(segs) * k // n:len(segs) * (k + 1) // n]
    lines = ["slot3", "sleep 100"]  # 调用前须已过冻结时间
    for i, (a, b) in mine:
        d = math.dist(a[:2], b[:2])
        yaw = math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))
        lines += [f"setpos_exact {a[0]} {a[1]} {a[2] + 15}", f"setang_exact 0 {yaw:.3f} 0", "sleep 330", "+forward",
                  f"sleep {int(1000 * (d / SPEED + .16))}", driver.mark(f"P_s{i}"), "getpos_exact", "-forward", "sleep 250"]
    text = driver.run("walk", lines, 100)
    pos, bad, rows = driver.positions(text), [], []
    for i, (a, b) in mine:
        d, p = math.dist(a[:2], b[:2]), pos.get(f"s{i}")
        went = ((p[0] - a[0]) * (b[0] - a[0]) + (p[1] - a[1]) * (b[1] - a[1])) / d if p else 0
        ok = bool(p) and d - 18 < went < d + 80 and abs(p[2] - b[2]) < 32
        rows.append({"seg": i, "from": a, "to": b, "end": p and p[:3], "ok": ok})
        if not ok:
            print("BAD", i, [round(v) for v in a], "->", [round(v) for v in b], "走", round(went), "/", round(d), "停在", p and [round(v) for v in p[:3]])
    dirty = "noclip ON" in text or "setpos into world" in text
    print(f"第 {k + 1}/{n} 份: {sum(r['ok'] for r in rows)}/{len(rows)} 段走通，穿墙污染 {dirty}")
    (HERE / f"result_stream_{k}.json").write_text(json.dumps({"dirty": dirty, "rows": rows}, ensure_ascii=False), encoding="utf-8")


if __name__ == "__main__":
    k, n = map(int, sys.argv[1].split("/"))
    main(k - 1, n)
