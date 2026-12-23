"""把两层试玩版单独整理成一个插件，供创意工坊工具上传。只复制用得到的文件，不改 after_the_bell。
用法: pack_play.py [插件名]，默认 atb_play。再次运行会重建自己建过的那个插件；不是它建的同名目录一律不碰。"""
import json
import shutil
import sys
from pathlib import Path

from play_area import VERSION

HERE = Path(__file__).resolve().parent
CS2 = Path("C:/steam/steamapps/common/Counter-Strike Global Offensive")
SRC, MARK = "after_the_bell", "packed_by_pack_play.txt"


def wanted():
    """源文件相对路径（不含扩展名）：地图、模型、材质、后期、声音。"""
    cells = json.loads((HERE / "stream_cells.json").read_text(encoding="utf-8"))["cells"]
    parts = json.loads((HERE / "stream_parts.json").read_text(encoding="utf-8"))["models"]
    names = [f"models/stream/{m['model']}" for m in cells + parts]
    names += [f"models/stream/{m['model']}_phys" for m in cells + parts if m["physics"] == "door"]
    return {"maps/atb_play", "postprocess/after_the_bell", "soundevents/soundevents_addon", *names}


def main(name):
    keep = wanted()
    roots = {side: CS2 / side / "csgo_addons" for side in ("content", "game")}
    for root in roots.values():
        dst = root / name
        assert not dst.exists() or (dst / MARK).exists(), f"{dst} 已存在，且不是本脚本建的"
    total = {}
    for side, root in roots.items():
        src, dst = root / SRC, root / name
        if dst.exists():
            shutil.rmtree(dst)
        files = []
        for f in src.rglob("*"):
            if not f.is_file():
                continue
            rel = f.relative_to(src).as_posix()
            stem = rel.rsplit(".", 1)[0]
            if stem in keep or rel.startswith(("materials/stream/", "materials/atb_grey/floor", "sounds/")) or rel == "addoninfo.txt":
                (dst / rel).parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(f, dst / rel)
                files.append(f.stat().st_size)
        (dst / MARK).write_text(f"atb_play {VERSION}，由 cs2/pack_play.py 生成，可以重建\n", encoding="utf-8")
        total[side] = f"{len(files)} 个文件 {sum(files) / 1e6:.0f} MB"
        have = {p.relative_to(dst).as_posix().rsplit(".", 1)[0] for p in dst.rglob("*") if p.is_file()}
        miss = sorted(k for k in keep if k not in have and not (side == "game" and k.endswith("_phys")))
        assert not miss, (side, "缺文件", miss[:5])
        assert [p.name for p in dst.glob("maps/*") if p.suffix in (".vpk", ".vmap")] == [f"atb_play.{'vpk' if side == 'game' else 'vmap'}"]
    assert VERSION in (HERE / "workshop/description.txt").read_text(encoding="utf-8"), "说明文字里的版本号没同步"
    print("PACK_OK", name, VERSION, total)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "atb_play")
