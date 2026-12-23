"""开关测试用的 CS2。start 先备份用户 cfg 再启动；stop 退出游戏、还原 cfg、删掉临时文件。
用法: session.py start <地图名> [插件名] | stop"""
import json
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

import driver

STEAM = driver.GAME.parents[3]
SERVER = driver.GAME / "csgo/cfg/gamemode_competitive_server.cfg"
STATE = Path(__file__).resolve().parent / "logs/session"      # logs/ 不入库


def users():
    return sorted(p for p in STEAM.glob("userdata/*/730/local/cfg") if p.is_dir())


def running():
    out = subprocess.run(["tasklist", "/FI", "IMAGENAME eq cs2.exe", "/FO", "CSV", "/NH"], capture_output=True).stdout
    return [int(v) for v in re.findall(rb'"cs2\.exe","(\d+)"', out)]


def start(name, addon="after_the_bell"):
    assert not running(), "CS2 已在运行，先由用户关闭"
    assert not STATE.exists(), "上次的备份还没还原，先 stop"
    assert not SERVER.exists(), f"{SERVER} 已存在，不是本脚本建的"
    for i, d in enumerate(users()):
        shutil.copytree(d, STATE / f"cfg{i}")
    driver.install()
    SERVER.write_text("exec_async atb/loop\n")
    old = {p: p.stat().st_size for p in driver.LOGS if p.exists()}
    p = subprocess.Popen([str(driver.GAME / "bin/win64/cs2.exe"), "-perfectworld", "-insecure", "-tools", "-addon", addon,
                          "-condebug", "-windowed", "-w", "1600", "-h", "900", "-novid",
                          "+game_type", "0", "+game_mode", "1", "+map_workshop", addon, name], cwd=driver.GAME / "bin/win64")
    (STATE / "pid.json").write_text(json.dumps(p.pid))
    end = time.time() + 100
    while time.time() < end:
        for q in driver.LOGS:
            if q.exists() and q.stat().st_size != old.get(q):
                text = q.read_bytes()[old.get(q, 0) if q.stat().st_size > old.get(q, 0) else 0:].decode("utf-8", "replace")
                if "execing atb/next" in text or "atb/next" in text:
                    print("READY", name, q)
                    return
        assert p.poll() is None or running(), "游戏启动后退出"
        time.sleep(.5)
    print("TIMEOUT：游戏已启动，但没等到脚本轮询")


def stop():
    if running():
        try:
            driver.run("bye", ["quit"], 6)
        except TimeoutError:
            pass
        end = time.time() + 25
        while running() and time.time() < end:
            time.sleep(.5)
        pid = json.loads((STATE / "pid.json").read_text())
        if pid in running():                       # 只结束自己启动的那一个
            subprocess.run(["taskkill", "/PID", str(pid), "/F"], capture_output=True)
            time.sleep(2)
    assert not running(), "CS2 还在运行，cfg 没有还原"
    for i, d in enumerate(users()):
        kept = STATE / f"cfg{i}"
        for f in kept.iterdir():
            if f.is_file():
                shutil.copy2(f, d / f.name)
        for f in d.iterdir():                      # 测试期间新生成的文件只列出，不删
            if not (kept / f.name).exists():
                print("新增", f)
    SERVER.unlink(missing_ok=True)
    shutil.rmtree(driver.CFG, ignore_errors=True)
    shutil.rmtree(STATE)
    print("STOPPED，cfg 已还原")


if __name__ == "__main__":
    start(*sys.argv[2:]) if sys.argv[1] == "start" else stop()
