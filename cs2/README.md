# CS2 导入

把 STREAM 学习中心 V6.9 导入 CS2，插件目录为 `after_the_bell`。

| 地图 | 内容 |
| --- | --- |
| `atb_stream` | STREAM 整楼四层，含家具、灯具和外立面 |
| `atb_metric` | 尺度标定场，核对单位、台阶、净高、门宽和构件尺寸 |
| `atb_gb01` | 早期的虚构双包点灰盒，已停止迭代 |

## 进游戏

```powershell
& 'C:\steam\steamapps\common\Counter-Strike Global Offensive\game\bin\win64\cs2.exe' -perfectworld -insecure -tools -addon after_the_bell +map_workshop after_the_bell atb_stream
```

必须带 `-tools`，否则本地插件里的地图包挂载不上。`-insecure` 时不能进 VAC 服务器，正常打游戏请从 Steam 启动。

## 从 V6.9 重建

在仓库根目录的 Git Bash 里执行。`$LIGHT` 是远景版临时文件，不入库。

```bash
B=/d/SteamLibrary/steamapps/common/Blender/blender.exe; F="--factory-startup --disable-autoexec --python-exit-code 1"
$B -b $F -P scripts/lod_v6_9.py -- light "$LIGHT"
$B -b $F "$LIGHT" -P cs2/export_stream.py -- cells          # 墙、楼板、外立面切块
$B -b $F "$LIGHT" -P cs2/export_stream.py -- parts          # 重复构件与摆放表
$B -b $F models/blender/STREAM_V6_9.blend -P cs2/export_stream.py -- route
$B -b $F -P cs2/export_kit.py                               # 标定构件；室外地面也用这组网格材质
python cs2/assets.py && bash cs2/build.sh kit
python cs2/assets_stream.py && python cs2/map_stream.py
bash cs2/build.sh stream
NONAV=1 LMRES=4096 VRADQ=1 LIMIT=900 bash cs2/build.sh map atb_stream
```

编译时别让游戏开着同一张图，否则地图包写不进去，而编译器仍报 OK。

## 约定

- **单位。** 1 m = 39.37 单位。原点在楼中心，首层完成面为 Z = 0，已去掉 15° 转角。
- **轴向。** FBX 导入后会绕 Z 轴转 +90°，导出脚本已预先抵消。
- **碰撞。** 墙、楼板、楼梯、栏杆逐面碰撞，课桌椅和讲台用凸包，灯具和门扇不碰撞。
- **光照。** 主体用光照贴图，格栅条、扶手和重复构件用光照探针。灯具按 4.3 m 一组合并成点光源，楼梯间没有灯具对象，另加补光。

## 实机测试

`driver.py` 通过 `game/csgo/cfg/atb` 里的脚本轮询下命令，从控制台日志读结果，不开网络端口。需要临时文件 `game/csgo/cfg/gamemode_competitive_server.cfg`，内容为 `exec_async atb/loop`，测完删除。

落点卡进几何体时 CS2 会自动打开穿墙，之后的坐标全部无效。`test_stream.py` 遇到这种情况会标出「穿墙污染」。
