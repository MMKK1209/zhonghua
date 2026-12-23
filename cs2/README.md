# CS2 导入

把 STREAM 学习中心 V6.9.1 导入 CS2，插件目录为 `after_the_bell`。

| 地图 | 内容 |
| --- | --- |
| `atb_stream` | STREAM 整楼四层，含家具、灯具和外立面 |
| `atb_play` | 两层试玩版 0.1.0：只开放一、二层，中庭当中路。只有出生点，没有包点、购买区和掩体 |
| `atb_normal` | 法线贴图方向测试 |
| `atb_metric` | 尺度标定场，核对单位、台阶、净高、门宽和构件尺寸 |
| `atb_gb01` | 早期的虚构双包点灰盒，已停止迭代 |

## 进游戏

```powershell
& 'C:\steam\steamapps\common\Counter-Strike Global Offensive\game\bin\win64\cs2.exe' -perfectworld -insecure -tools -addon after_the_bell +map_workshop after_the_bell atb_play
```

必须带 `-tools`，否则本地插件里的地图包挂载不上。`-insecure` 时不能进 VAC 服务器，正常打游戏请从 Steam 启动。

看整楼四层时，把最后的 `atb_play` 换成 `atb_stream`。

## 从 V6.9.1 重建

在仓库根目录的 Git Bash 里执行。`$LIGHT` 是远景版临时文件，`$SOUP` 是几何缓存（`.npz`），`$OUT` 是检查结果（`.npz`），都不入库。

```bash
B=/d/SteamLibrary/steamapps/common/Blender/blender.exe; F="--factory-startup --disable-autoexec --python-exit-code 1"
$B -b $F -P scripts/lod_v6_9.py -- light V6_9_1 "$LIGHT"
$B -b $F "$LIGHT" -P cs2/export_stream.py -- cells          # 墙、楼板、外立面切块
$B -b $F "$LIGHT" -P cs2/export_stream.py -- parts          # 重复构件、所有门扇和摆放表
$B -b $F "$LIGHT" -P cs2/light_stream.py -- soup "$SOUP"    # 抽几何
$B -b $F -P cs2/light_stream.py -- lights "$SOUP"           # 布光、探针分区
$B -b $F -P cs2/check_play.py -- tour "$SOUP" "$OUT"        # 查试玩版漏口，生成巡检路线
$B -b $F -P cs2/export_kit.py                               # 标定构件；室外地面也用这组网格材质
python cs2/assets.py && bash cs2/build.sh kit
python cs2/assets_stream.py && LIMIT=500 bash cs2/build.sh stream
python cs2/map_stream.py && python cs2/map_stream.py play
NONAV=1 LMRES=4096 VRADQ=1 LIMIT=1500 bash cs2/build.sh map atb_stream
LMRES=4096 VRADQ=1 LIMIT=1500 bash cs2/build.sh map atb_play
```

`stream_route.json` 沿用 V6.9 的四层漫游路线。光照贴图至少用 4096：1024 时顶棚和墙面会一块偏绿一块偏粉。`VRADQ=0` 只适合看布局，墙上会有云斑。

编译时别让游戏开着同一张图，否则地图包写不进去，而编译器仍报 OK。

## 两层试玩版

分区数据都在 `play_area.py`：开哪些门、封板、隔断、掩体、出生点和巡检点。改完重跑 `check_play.py` 和 `map_stream.py play`。

- **封区。** 不在 `OPEN` 里的门全部关上，室外出口和图书馆也靠关门封住。四部楼梯从二层往三层的梯段用墙板封死。
- **阶梯教室过道。** 原过道只有 0.4–0.7 m，玩家走不过去。一层西侧和二层东侧各拆一列联排椅，共 15 把，位置见 `AISLES`。整楼版不拆。
- **掩体。** 按用户要求全部去掉，包括中庭的木箱、展板和走廊隔断，所以长走廊仍有约 77 m 的直线视野。`USE_COVER` 改成 `True` 可恢复。
- **包点。** 用户还没定。二层东侧阶梯教室、一层西侧空教室和一层西侧阶梯教室都开着门，供试走。

## 上传创意工坊

```bash
python cs2/pack_play.py                          # 整理成只含试玩版的插件 atb_play
python cs2/session.py start atb_play atb_play    # 只挂这个插件进游戏，核对贴图
python cs2/session.py stop
```

- 不要直接传 `after_the_bell`，里面还有整楼版和测试图，工具可能选错地图。也不要单发 `atb_play.vpk`，材质不在包里。
- 封面和说明文字在 `workshop/`。版本号在 `play_area.py` 的 `VERSION`，发新版时与说明文字一起改。
- 核对完再运行一次 `pack_play.py`，清掉进游戏时生成的缓存。
- 上传是公开发布，由用户自己操作。

## 约定

- **单位。** 1 m = 39.37 单位。原点在楼中心，首层完成面为 Z = 0，已去掉 15° 转角。
- **轴向。** FBX 导入后会绕 Z 轴转 +90°，导出脚本已预先抵消。
- **碰撞。** 墙、楼板、楼梯、栏杆逐面碰撞，课桌椅和讲台用凸包，灯具不碰撞。
- **门。** 门套、止口和缝隙填充只有外观，没有碰撞；电梯门套除外。每扇门靠墙一侧有 12 mm 厚的碰撞板，打开时常见双开门约剩 41.6 单位净宽。摆放表同时记开、关两种姿态。
- **法线贴图。** 用 OpenGL（+Y）原图，不翻转绿色通道。
- **光照。** `light_stream.py` 按房间把灯具分组，再按地面直射照度统一算流明，整体亮度改 `LUX`。看不到天空的成片暗区自动补光。
- **光照贴图。** 用 `-lightmapCompressionDisabled` 关掉压缩，否则梁边等窄条面会偏绿偏粉。
- **探针和曝光。** 室内每层一个连续的探针体积，上下边界藏在楼板里，另有一个室外体积。层内不要再切开，否则走廊地面会在边界上露出暗缝。曝光由 `post_processing_volume` 固定为 1。

## 实机测试

`driver.py` 通过 `game/csgo/cfg/atb` 里的脚本轮询下命令，从控制台日志读结果，不开网络端口。

```bash
python cs2/session.py start atb_play     # 备份用户 cfg，再启动游戏
python cs2/test_doors.py 1/1 play        # 开着的门：直走，再撞门扇
python cs2/test_stream.py 1/3 play       # 巡检路线，分三份依次跑，不能同时跑
python cs2/session.py stop               # 退出游戏，还原 cfg，删除临时文件
```

不加 `play` 时测整楼版。`session.py` 会还原分辨率、准星等设置，中途出错也要跑一次 `stop`。

落点卡进几何体时 CS2 会自动打开穿墙，之后的坐标全部无效。测试脚本每次传送前先关穿墙，并按移动速度判断，遇到会标出「穿墙污染」，该份结果作废。传送会保留惯性，起点要求准时得停稳再放一次。

有几段没过时，用 `python cs2/test_stream.py retry [play]` 只重跑这几段。

### 2026-12-23 结果

| 项目 | `atb_play` | `atb_stream` |
| --- | --- | --- |
| 路线 | 149 段过 144 段，其余 5 段改为连续走后通过 | 四层漫游 70/70 段 |
| 门 | 60 项过 58 项 | 88 项过 85 项 |
| 封三层 | 四块墙板正面走、跳都挡住 | — |
| 画面 | 24 个机位无色块、云斑、暗缝 | 22 个机位无色块、云斑、暗缝 |

门没过的都是单开门偏离正中 3 单位：一层 D112、D113，四层 D401。正中直走都能过。

没有测：机器人对局、多人联机、帧率、子弹打门扇、踩人叠高翻越墙板。

### 要回 `main` 修的模型问题

- 南门厅前段缺顶棚饰面，直接露出上层平台底面的铺地石材（约 x 4.4、y −22 m）。
- 一层西侧阶梯教室讲台上方，格栅吊顶有一块用了黑色密封条材质（y 约 18 m 以北，标高 4.02 m）。
- 一层西侧空教室的单开门 D112、D113 净宽偏窄，若用作包点建议加宽。
