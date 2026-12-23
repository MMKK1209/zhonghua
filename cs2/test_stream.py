"""沿 V6.9 四层漫游路线实机走一遍：中庭大阶梯 → 二层 → 北梯 → 三层斜桥 → 西梯 → 四层斜桥。
用法: test_stream.py 第几份/共几份 [play]。加 play 改走两层试玩版的巡检路线。
test_stream.py retry play 只重跑上次没过的段，结果并回原文件。逐段传送到起点再走，误差不累积。"""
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


def main(k, n, play):
    segs = json.loads((HERE / "play_route.json").read_text()) if play else segments()
    files = sorted(HERE.glob(f"result_{'play' if play else 'stream'}_[0-9].json"))
    if n:
        mine = list(enumerate(segs))[len(segs) * k // n:len(segs) * (k + 1) // n]
    else:
        old = {f: json.loads(f.read_text(encoding="utf-8")) for f in files}
        redo = {r["seg"] for d in old.values() for r in d["rows"] if not r["ok"]}
        mine = [(i, s) for i, s in enumerate(segs) if i in redo]
    lines = ["slot3", "sleep 100"]  # 调用前须已过冻结时间
    for i, (a, b) in mine:
        d = math.dist(a[:2], b[:2])
        yaw = math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))
        lines += ["noclip 0", f"setpos_exact {a[0]} {a[1]} {a[2] + 20}", f"setang_exact 0 {yaw:.3f} 0", "sleep 330", f"setpos_exact {a[0]} {a[1]} {a[2] + 20}", "sleep 280", "+forward",
                  f"sleep {int(1000 * (d / SPEED + .16))}", driver.mark(f"P_s{i}"), "getpos_exact", "-forward", "sleep 250"]
    text = driver.run("walk", lines, 112)
    pos, bad, rows = driver.positions(text), [], []
    for i, (a, b) in mine:
        d, p = math.dist(a[:2], b[:2]), pos.get(f"s{i}")
        went = ((p[0] - a[0]) * (b[0] - a[0]) + (p[1] - a[1]) * (b[1] - a[1])) / d if p else 0
        ok = bool(p) and d - 18 < went < d + 80 and abs(p[2] - b[2]) < 32
        rows.append({"seg": i, "from": a, "to": b, "end": p and p[:3], "ok": ok})
        if not ok:
            print("BAD", i, [round(v) for v in a], "->", [round(v) for v in b], "走", round(went), "/", round(d), "停在", p and [round(v) for v in p[:3]])
    # 穿墙时速度约为正常的 4 倍
    dirty = "noclip ON" in text or "setpos into world" in text or any(
        r["end"] and math.dist(r["from"][:2], r["end"][:2]) > 1.6 * math.dist(r["from"][:2], r["to"][:2]) + 90 for r in rows)
    if not n:
        new = {r["seg"]: r | {"retried": True} for r in rows}
        for f, d in old.items():
            d["rows"] = [new.get(r["seg"], r) for r in d["rows"]]
            d["dirty"] = dirty and any(r["seg"] in new for r in d["rows"])
            f.write_text(json.dumps(d, ensure_ascii=False), encoding="utf-8")
        print(f"重跑 {sum(r['ok'] for r in rows)}/{len(rows)} 段走通，合计 {sum(r['ok'] for d in old.values() for r in d['rows'])}/{len(segs)}，穿墙污染 {dirty}")
        return
    print(f"第 {k + 1}/{n} 份: {sum(r['ok'] for r in rows)}/{len(rows)} 段走通，穿墙污染 {dirty}")
    (HERE / f"result_{'play' if play else 'stream'}_{k}.json").write_text(json.dumps({"dirty": dirty, "rows": rows}, ensure_ascii=False), encoding="utf-8")


if __name__ == "__main__":
    k, n = (1, 0) if sys.argv[1] == "retry" else map(int, sys.argv[1].split("/"))
    main(k - 1, n, sys.argv[2:] == ["play"])
