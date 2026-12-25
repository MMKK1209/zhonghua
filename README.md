# 中华中学雨花校区 · 三维模型

地图模型在 `main` 分支上持续开发。该分支维护可供多个引擎复用的 Blender 源模型、贴图、预览和构建脚本。沿用米制、既有场地原点和楼层标高。全校模型从 0.1.0 起独立编号，引用最新的 STREAM 单体；没有改动 STREAM 时不出新单体。推测构件在对象属性中标注依据和未核实项。

**当前进度**　STREAM 单体是 V6.9.3，行政楼单体是 0.2.0，全校是 0.2.3。STREAM 四层和通用资产已完成，全校已建好地面、行政楼外观和一层室内、31.05 平台、STREAM 前广场和食堂前走道。STREAM 待核的 43 项见[待核清单](previews/V6_9_3/pending.csv)。下一步见 [进度与计划](AGENT_HANDOFF_PLAN.md) 和 [接力提示词](NEXT_AGENT_PROMPT.md)。

本文件只写现行版本。以前版本的改动、照片和图纸来源、构建命令见 [PREVIOUS_VERSIONS.md](PREVIOUS_VERSIONS.md)。

## 现行文件

| 类别 | 文件 | 版本 |
| --- | --- | --- |
| 单体模型 | [STREAM 学习中心](models/blender/STREAM_V6_9_3.blend) | V6.9.3 |
| 单体模型 | [行政楼](models/blender/Admin_0_2_0.blend) | 0.2.0 |
| 整体模型 | [全校](models/blender/Zhonghua_Yuhua_0_2_3.blend) | 0.2.3 |
| 引用的资产 | [教室资产包](models/blender/Classroom_Assets.blend)、[通用课桌椅](models/blender/Classroom_Set.blend) | 不编号 |
| 配套资产 | [构件库](models/blender/STREAM_Modules_V6_9.blend)、[glTF](models/export/V6_9/index.json)、[摆放表](models/export/V6_9/placements.csv) | V6.9 |
| 配套资产 | [引擎贴图清单](models/textures/V6_9_2/materials.json)，部分贴图指向 `V6_9` 和 `V6_9_1` | V6.9.2 |

三个模型的贴图都已内嵌，不链接外部 `.blend`。配套资产没有更新的版本，仍在使用，制作说明见旧版文档的 [V6.9](PREVIOUS_VERSIONS.md#stream-v69--四层交界收尾实景陈设与通用资产) 和 [V6.9.2](PREVIOUS_VERSIONS.md#stream-v692--外立面校正与南门厅平顶) 两节。

## 行政楼 0.2.0 与全校 0.2.3 · 一层隔墙和装修

[行政楼单体](models/blender/Admin_0_2_0.blend) · [全校](models/blender/Zhonghua_Yuhua_0_2_3.blend) · **[行政楼前后对照](previews/Admin_0_2_0/compare.html)** · [全校对照](previews/Campus_0_2_3/compare.html) · [一层剖切图](previews/Admin_0_2_0/plan_section.png) · 待核清单 [行政楼](previews/Admin_0_2_0/pending.csv)、[全校](previews/Campus_0_2_3/pending.csv) · [与平面的量测比对](previews/Admin_0_2_0/measure.csv) · [验收记录](previews/Campus_0_2_3/regression.txt)

| 电梯厅 · 0.1.2 | 电梯厅 · 0.2.0 |
| --- | --- |
| ![只有柱子和井壁](previews/Admin_0_2_0/before_LiftHall.jpg) | ![白墙、黑踢脚、电梯厅门和房间门](previews/Admin_0_2_0/after_LiftHall.jpg) |

| 文件 | 内容 |
| --- | --- |
| `Admin_0_2_0.blend` | 0.1.2 的全部内容，加一层室内。对象前缀 `XZ_`，共 126 个；新增的在集合 `XZ_一层室内` |
| `Zhonghua_Yuhua_0_2_3.blend` | 从 0.2.2 换上这个单体。地面、STREAM 前广场、食堂前楼梯和走道、STREAM V6.9.3 都与 0.2.2 相同 |

| 部位 | 做法 | 依据 |
| --- | --- | --- |
| 隔墙 | 走廊、电梯厅、管井和各房间的墙全部建出，外墙内侧抹白 | 一层平面；白墙为用户指定 |
| 踢脚线 | 黑色，高 10 cm，墙和柱都有，门洞处断开 | 用户指定 |
| 门 | 23 樘，其中双扇 6 樘，默认关闭。改门套的自定义属性 `开度`（0 至 1）开合 | 位置、宽度、开向按平面；样式同 STREAM |
| 电梯 | 两部，只做厅门外观 | 位置按平面 |
| 吊顶 | 离地 3.90 m。房间和会议室是白色格栅，走廊、电梯厅和四个小间是平顶，卫生间是分格吊顶；楼梯间不吊顶 | 推定，样式同 STREAM |
| 灯 | 长条灯、平板灯、筒灯，网格取自 STREAM | 推定 |
| 两部楼梯 | 改成平面的起步方向，补栏杆扶手。一层到二层四跑 × 9 级，每级 0.149 m；二至四层每层 2 × 12 级 | 一层起步线按平面，其余推定 |
| 西北楼梯二层以上的门 | 由南墙移到东墙北端 | 与平面的一层门对齐 |
| 2-5 轴的柱 | 一层补一根，0.1.0 漏建 | 一层平面 |
| 会议室 | 两间各一张主席台长桌 4.0 × 0.57 m | 一层平面；样式推定 |

- **比对结果。** 墙面和门洞边共 198 条与平面逐条比对，中位相差 0.01 m，197 条不超过 0.10 m。超出的一条落在柱子上，是自动读数不准。
- **会议室只有东面的门。** 两间都通向平台下方，与楼内走廊不通，平面就是这样画的。
- **级数。** 平面上西北楼梯每跑约 11 级，模型是 9 级，见待核项 A28。
- **出屋面一段缩窄了。** 机房由航拍反算，比梯井小，四层到屋面做成 0.98 m 宽、每级 0.18 m，才能从机房里出来，见 A30。
- **按用户要求先不做。** 厕所隔间、洁具和标识，会议室椅子，平面没画的设备（消火栓、疏散标志、空调、音箱、投影等）。
- **没做。** 二层以上的隔墙和装修，吊顶以上的管线，房间名，报告厅室内，CS2 导入。0.1.2 的外观和各项推定不变。新材质 `XZ_涂料_踢脚黑色` 是单色，没有引擎贴图。
- **敞开的边。** 平台北端、食堂前走道南侧和东端没有护栏，与 0.2.2 相同。

本版只用一张图：行政楼一层平面 `references/微信图片_20261224174532_86_16.jpg`。搜过网页，没有找到室内照片。外观用到的照片、录屏和图纸见 [0.1.2 与 0.2.2 的说明](PREVIOUS_VERSIONS.md#行政楼-012-与全校-022--按录屏改正西面和南面细部)、[0.1.1 与 0.2.1 的说明](PREVIOUS_VERSIONS.md#行政楼-011-与全校-021--按实拍修正行政楼外观)和 [0.1.0 与 0.2.0 的说明](PREVIOUS_VERSIONS.md#行政楼-010-与全校-020--平台前广场和食堂前走道)。

```powershell
$blender = 'D:/SteamLibrary/steamapps/common/Blender/blender.exe'
$flags = @('--factory-startup','--disable-autoexec','--python-exit-code','1')
$model = 'models/blender/Zhonghua_Yuhua_0_2_3.blend'
$admin = 'models/blender/Admin_0_2_0.blend'
$out = 'previews/Admin_0_2_0'
& $blender -b @flags -P scripts/admin_0_2_0.py
& $blender -b @flags -P scripts/campus_0_2_3.py
foreach ($k in 'indoor','keep','ground','stream','admin','walk','faces','diff') { & $blender -b $model @flags -P scripts/audit_campus_0_2_3.py -- $k }
& $blender -b $admin @flags -P scripts/measure_admin_0_2_0.py
& $blender -b $admin @flags -P scripts/preview_campus_0_2_3.py -- $out after Lobby LiftHall StairB WestRoom Meeting
& $blender -b $admin @flags -P scripts/preview_campus_0_2_3.py -- $out open open LiftHall StairB
```

两个构建都是增量的，读 `Admin_0_1_2.blend` 和 `Zhonghua_Yuhua_0_2_2.blend`。八项检查两个进程并行约 1.5 分钟。量测要读 `references/` 里的平面图；命令末尾加 `-- 目录` 会另存一张含原图的叠合图，只留本地，不要入库。

## STREAM V6.9.3 · 南平台与两座楼梯

[单体](models/blender/STREAM_V6_9_3.blend) · **[九组滑动对照](previews/V6_9_3/compare.html)** · [待核清单](previews/V6_9_3/pending.csv) · [平台检查](previews/V6_9_3/audit_platform_STREAM.json) · [验收记录](previews/V6_9_3/regression.txt)

| 西南角 · V6.9.2 | 西南角 · V6.9.3 |
| --- | --- |
| ![大楼梯没有花槽，平台边有缺口](previews/V6_9_3/Corner_before.png) | ![大楼梯两侧有花槽和栏杆，平台边补齐](previews/V6_9_3/Corner_after.png) |

| 位置 | V6.9.2 | V6.9.3 | 依据 |
| --- | --- | --- | --- |
| 南平台面 | 34.75，与室内齐平 | 34.60，比室内低 0.15 m，两处门前凹进的地面同高 | 二层平面、南立面 |
| 平台边 | 南边 x 7–12 m 和西段北边没有护栏 | 挡板 33.60–35.48、花槽、不锈钢栏杆顶 35.80，连续 | 二层平面、南立面、实景 |
| 西侧大楼梯 | 从 29.62 起步，宽 6.10 m | 31.05 起步，中间平台 32.902，12+11 级，每级 0.154 m，净宽 5.13 m，两侧花槽 | 二层平面的踏步线和标高、实景 |
| 南入口楼梯 | 32 级，每级 0.161 m，宽 2.85 m | 32 级，每级 0.156 m，净宽 1.91 m，平台缺口同步收窄 | 一、二层平面，实景 |
| 柱子 | 平台西端下面和台上靠教室一排都没有 | 台下补 4 根，台上补 7 根 | 一、二层平面，实景 |
| 四樘双开门、转梯底部 | 门内外齐平 | 门外下一级 0.15 m，转梯底部加一级 | 推定，图上没有画过渡 |

- **推定。** 三处 0.15 m 的过渡、花槽内沿高 0.45 m 和土面、栏杆间距、平台铺地、台上柱断面 0.90 m、板缝。逐项写在对象的「未核实」和[待核清单](previews/V6_9_3/pending.csv) P36–P43。
- **东端没有护栏。** 图上接天桥，用户 2026-12-24 决定保持原样，约 10 m 宽的一边敞开。导入 CS2 时要留意。
- **没做。** 绿篱（按植被规则）、花槽内侧的排水带、花槽在 31.05 平台上的南段、CS2 导入。构件库、glTF、LOD 仍为 V6.9，引擎贴图清单仍为 V6.9.2，新材质 `ST_专项_花槽种植土` 是单色，没有贴图。

### V6.9.3 构建与验收

```powershell
$blender = 'D:/SteamLibrary/steamapps/common/Blender/blender.exe'
$flags = @('-b','--factory-startup','--disable-autoexec','--python-exit-code','1')
& $blender @flags -P scripts/stream_v6_9_3.py
foreach ($p in 'platform','compare','faces') { & $blender @flags -P scripts/audit_v6_9_3.py -- $p }
& $blender @flags -P scripts/check_v6_9_3.py -- STREAM
& $blender @flags -P scripts/preview_v6_9_3.py -- gpu
python scripts/pending_v6_9_3.py
```

## 教室资产包

[打开 Classroom_Assets.blend](models/blender/Classroom_Assets.blend) · [教师操作面](previews/Classroom_Assets/Console.png) · [斜玻璃近景](previews/Classroom_Assets/Glass.png) · [学生侧](previews/Classroom_Assets/Lectern.png) · [白板展开](previews/Classroom_Assets/Whiteboard.png) · [白板遮屏](previews/Classroom_Assets/Closed.png)

![讲台、组合白板与课桌椅](previews/Classroom_Assets/Classroom.png)

在 Blender 5.3 资产浏览器的「当前文件」中可拖用 9 项资产。讲台、组合白板、课桌和课椅各有 LOD0 与 LOD1，另有双人组。打开文件时展示高模。切换精度时，在大纲视图切换同名集合的勾选状态。预览中的墙面、地面和灯光仅供展示。资产包独立维护，V6.3.2 已将选用的资产内嵌至单体和全校模型。

| 资产 | 尺寸（宽 × 深 × 高，毫米） | LOD0 / LOD1 三角面 | 导出 |
| --- | --- | --- | --- |
| 讲台 | 1400 × 720 × 1068，操作面高 926 | 9,984 / 1,364 | [近景](models/export/Classroom_Lectern_LOD0.glb) · [远景](models/export/Classroom_Lectern_LOD1.glb) |
| 组合白板 | 5400 × 178 × 1290，含托槽 | 6,960 / 1,752 | [近景](models/export/Classroom_Whiteboard_LOD0.glb) · [远景](models/export/Classroom_Whiteboard_LOD1.glb) |

以米为单位，学生面向 +Y。讲台原点在底面中心，白板原点在贴墙背面的底边中点，示例安装高度为 1 米。移动柜体或固定板时，子物体随之移动。在源文件中选中「横移书写板」，将局部位置 X 从 0 调到 −2.13 米即可遮住屏幕。导入其他场景时选用可编辑的集合以操作板扇。GLB 保留独立板扇网格，滑轨约束仅在 Blender 中生效。

教师视角左上方为斜玻璃，下方嵌入电脑屏幕。两块屏幕共用「教室 | 屏显 · 可换图」材质，更换图像纹理即可同步换图。用 Cycles 查看玻璃透射，GLB 查看器需支持 `KHR_materials_transmission`。

外形依据使用者实拍、操作面说明和[雨花校区启用时的教室全景](http://lzimg.vojs.cn/images/20228301661855601806_160.jpg)。深色底座、浅色柜体、木纹围板、希沃下框和米白板面可见。玻璃与边框参考[同类讲台近景](https://www.banjin.com/file/upload/banjin/201506/23/07-23-23-3904.jpg)。整体尺寸、玻璃厚度 5 毫米、坡度 15°、键鼠和中控布局、柜门、滑轨与行程均为估算。柜门为静态外观件。

用 Blender 5.3 在仓库根目录执行以下命令。生成脚本从下方课桌椅源文件读取资产，写出组合包、四个新增 GLB 和预览。末尾加 `-- draft` 只出草图。检查脚本回读成品和八个 GLB，检查模型尺寸、贴图、斜玻璃分层及板扇行程。

```powershell
blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P scripts/classroom_assets.py
blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P scripts/check_classroom_assets.py
```

## 通用课桌椅

[Blender 源文件](models/blender/Classroom_Set.blend) · [尺寸与依据](models/blender/Classroom_Set.md) · [课椅座面](previews/Classroom_Set/Chair_Seat.png) · [课椅侧面](previews/Classroom_Set/Chair_Side.png) · [教室摆放](previews/Classroom_Set/Classroom.png)

![单人课桌与课椅](previews/Classroom_Set/Set.png)

按雨花校区教室照片制作的单人课桌椅，V6.3.2 北侧教室使用低模。桌、椅各有高模和低模，另附双人组摆放，GLB 在 `models/export`。桌面和座面高度取 GB/T 3976-2014 的 2 号，其余尺寸按照片估算，没有实测。座面通风孔的位置和椅壳曲线为推定。

```powershell
blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P scripts/classroom_set.py
blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P scripts/check_classroom_set.py
```
