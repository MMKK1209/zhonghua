"""通过 game/csgo/cfg/atb 里的 cfg 轮询给本机 CS2 下命令，从 console.log 读结果。不开网络端口。
游戏须以 -condebug +exec_async atb/loop 启动。"""
import re
import time
from pathlib import Path

GAME = Path("C:/steam/steamapps/common/Counter-Strike Global Offensive/game")
CFG = GAME / "csgo/cfg/atb"
LOGS = [GAME / "csgo/console.log", GAME / "csgo_addons/after_the_bell/console.log"]
POS = re.compile(r"setpos(?:_exact)? ([-\d.]+) ([-\d.]+) ([-\d.]+);\s*setang(?:_exact)? ([-\d.]+) ([-\d.]+)")


def mark(name):
    """echo 不进日志；exec 不存在的文件会留下带名字的一行。"""
    return f"exec atb/{name}"


def install():
    CFG.mkdir(exist_ok=True)
    (CFG / "next.cfg").write_text("\n")
    (CFG / "loop.cfg").write_text("exec atb/next\nsleep 700\nexec_async atb/loop\n")


def log_path():
    return max((p for p in LOGS if p.exists()), key=lambda p: p.stat().st_mtime)


def run(name, lines, timeout):
    """执行一段带 sleep 的脚本，返回这段时间的控制台输出。"""
    tag = f"{name}_{int(time.time())}"
    (CFG / f"job_{name}.cfg").write_text("\n".join([mark(f"BEGIN_{tag}"), *lines, mark(f"END_{tag}")]) + "\n")
    path = log_path()
    start = path.stat().st_size
    (CFG / "next.cfg").write_text(f"exec_async atb/job_{name}\n")
    armed, end = True, time.time() + timeout
    while time.time() < end:
        with path.open("rb") as f:
            f.seek(start)
            text = f.read().decode("utf-8", "replace")
        if armed and f"BEGIN_{tag}" in text:
            (CFG / "next.cfg").write_text("\n")
            armed = False
        if f"END_{tag}" in text:
            return text
        time.sleep(0.03)
    (CFG / "next.cfg").write_text("\n")
    raise TimeoutError(f"{name}: 已开始={not armed}\n{text[-1500:]}")


def positions(text):
    """按 mark("P_名称") 标记取出其后的 getpos_exact 坐标。"""
    out = {}
    for part in text.split("atb/P_")[1:]:
        key = re.match(r"\w+", part).group()
        m = POS.search(part)
        if m and key not in out:
            out[key] = tuple(map(float, m.groups()))
    return out


SETUP = ["sv_cheats 1", "mp_warmup_end", "bot_kick", "mp_freezetime 0", "mp_autoteambalance 0", "mp_limitteams 0",
         "mp_ignore_round_win_conditions 1", "mp_roundtime 60", "mp_roundtime_defuse 60", "sv_infinite_ammo 1"]
