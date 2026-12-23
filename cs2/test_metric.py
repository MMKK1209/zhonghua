"""实机跑 atb_metric 的每条跑道，比较实际通过与预期。"""
import json
import sys

import driver
from map_metric import END, LANES, START, lane_y
from vmaplib import HERE

EXTRA = [  # 名称, 跑道, 说明, 期望通过, 起步 x, 前置命令, 行进中命令
    ("rail42_jump", "rail42", "RAIL 42 + 跳", True, -90, [], ["+jump", "sleep 60", "-jump"]),
    ("cover64_cjump", "cover64", "COVER 64 + 蹲跳", True, -70, [], ["+jump", "sleep 30", "+duck", "sleep 500", "-jump", "-duck"]),
    ("cover64_jump", "cover64", "COVER 64 + 跳", False, -70, [], ["+jump", "sleep 60", "-jump"]),
    ("head70_duck", "head70", "HEAD 70 + 蹲", True, -120, ["+duck", "sleep 300"], []),
    ("door_use", "door", "DOOR 按 E 后通过", True, -60, ["+use", "sleep 80", "-use", "sleep 900"], []),
]


def lane_script(name, y, x, before=(), during=()):
    return [f"setpos_exact {x} {y} 1", "setang_exact 0 0 0", "sleep 220", *before, "+forward", *during,
            f"sleep {2350 if x == START else 1900}", "-forward", "-duck", driver.mark(f"P_{name}"), "getpos_exact", "sleep 60"]


def main(setup):
    if setup:
        t = driver.run("setup", [*driver.SETUP, "jointeam 2 1", "sleep 1500", "mp_restartgame 1", "sleep 2500",
                                 "slot3", "sleep 300", driver.mark("P_spawn"), "getpos_exact"], 25)
        print("出生:", driver.positions(t))
    idx = {n: i for i, (n, _, _) in enumerate(LANES)}
    lines = []
    for n, _, _ in LANES:
        lines += lane_script(n, lane_y(idx[n]), START)
    for n, lane, _, _, x, before, during in EXTRA:
        lines += lane_script(n, lane_y(idx[lane]), x, before, during)
    pos = driver.positions(driver.run("lanes", lines, 75))
    expect = {n: (label, ok) for n, label, ok in LANES} | {n: (label, ok) for n, _, label, ok, *_ in EXTRA}
    rows = []
    for n, (label, ok) in expect.items():
        p = pos.get(n)
        passed = None if p is None else p[0] > 110
        rows.append({"lane": n, "label": label, "expect": ok, "passed": passed, "end": p and p[:3]})
        print(f"{'OK ' if passed == ok else 'BAD'} {n:14} 预期{'通过' if ok else '挡住'} 实际"
              f"{'?' if passed is None else '通过' if passed else '挡住'} 终点 {p and [round(v, 1) for v in p[:3]]}")
    (HERE / "result_metric.json").write_text(json.dumps(rows, ensure_ascii=False, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main("nosetup" not in sys.argv)
