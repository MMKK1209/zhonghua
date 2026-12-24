# 中华中学雨花校区 · 三维模型

地图模型在 `main` 分支上持续开发。该分支维护可供多个引擎复用的 Blender 源模型、贴图、预览和构建脚本。沿用米制、既有场地原点和楼层标高。全校模型从 0.1.0 起独立编号，引用最新的 STREAM 单体；没有改动 STREAM 时不出新单体。推测构件在对象属性中标注依据和未核实项。

**当前进度**　STREAM 单体是 V6.9.3，行政楼单体是 0.1.2，全校是 0.2.2。STREAM 四层和通用资产已完成，全校已建好地面、行政楼外观、31.05 平台、STREAM 前广场和食堂前走道。STREAM 待核的 43 项见[待核清单](previews/V6_9_3/pending.csv)。下一步见 [进度与计划](AGENT_HANDOFF_PLAN.md) 和 [接力提示词](NEXT_AGENT_PROMPT.md)。

本文件只写现行版本。以前版本的改动、照片和图纸来源、构建命令见 [PREVIOUS_VERSIONS.md](PREVIOUS_VERSIONS.md)。

## 现行文件

| 类别 | 文件 | 版本 |
| --- | --- | --- |
| 单体模型 | [STREAM 学习中心](models/blender/STREAM_V6_9_3.blend) | V6.9.3 |
| 单体模型 | [行政楼](models/blender/Admin_0_1_2.blend) | 0.1.2 |
| 整体模型 | [全校](models/blender/Zhonghua_Yuhua_0_2_2.blend) | 0.2.2 |
| 引用的资产 | [教室资产包](models/blender/Classroom_Assets.blend)、[通用课桌椅](models/blender/Classroom_Set.blend) | 不编号 |
| 配套资产 | [构件库](models/blender/STREAM_Modules_V6_9.blend)、[glTF](models/export/V6_9/index.json)、[摆放表](models/export/V6_9/placements.csv) | V6.9 |
| 配套资产 | [引擎贴图清单](models/textures/V6_9_2/materials.json)，部分贴图指向 `V6_9` 和 `V6_9_1` | V6.9.2 |

三个模型的贴图都已内嵌，不链接外部 `.blend`。配套资产没有更新的版本，仍在使用，制作说明见旧版文档的 [V6.9](PREVIOUS_VERSIONS.md#stream-v69--四层交界收尾实景陈设与通用资产) 和 [V6.9.2](PREVIOUS_VERSIONS.md#stream-v692--外立面校正与南门厅平顶) 两节。

## 行政楼 0.1.2 与全校 0.2.2 · 按录屏改正西面和南面细部

[行政楼单体](models/blender/Admin_0_1_2.blend) · [全校](models/blender/Zhonghua_Yuhua_0_2_2.blend) · **[行政楼前后对照](previews/Admin_0_1_2/compare.html)** · [全校对照](previews/Campus_0_2_2/compare.html) · 待核清单 [行政楼](previews/Admin_0_1_2/pending.csv)、[全校](previews/Campus_0_2_2/pending.csv) · [与照片和录屏的量测比对](previews/Admin_0_1_2/measure.csv) · [验收记录](previews/Campus_0_2_2/regression.txt)

| 西面 · 0.1.1 | 西面 · 0.1.2 |
| --- | --- |
| ![三、四层是镂空砖，敞口偏北，没有雨篷](previews/Admin_0_1_2/before_WestNear.jpg) | ![三、四层是四扇窗，敞口后面是落地窗，门上有藕红雨篷](previews/Admin_0_1_2/after_WestNear.jpg) |

| 文件 | 内容 |
| --- | --- |
| `Admin_0_1_2.blend` | 行政楼外观、屋顶、楼板、柱、楼梯和电梯井；31.05 平台和架空层；报告厅外壳；南端 36 级下行楼梯。对象前缀 `XZ_`，共 34 个 |
| `Zhonghua_Yuhua_0_2_2.blend` | 从 0.2.1 换上这个单体。地面、STREAM 前广场、食堂前楼梯和走道、STREAM V6.9.3 都与 0.2.1 相同 |

| 部位 | 0.1.1 | 0.1.2 | 依据 |
| --- | --- | --- | --- |
| 西面三、四层 | 镂空砖，砖后每层两扇窗 | 实砖墙上每层两扇窗，三层 z 9.45–12.25，四层 13.25–16.05 | 白天照片，用户决定按现状做 |
| 西面二层敞口 | y -33.80 至 -26.70，z 5.60–8.30，后墙为实墙 | y -34.70 至 -27.20，z 5.30–8.50，后墙为一排落地窗 | 录屏 |
| 西面一层门 | 洞顶 3.90，没有雨篷 | 洞顶 2.80，上方藕红雨篷宽 2.3 m、顶面 3.45、挑出 1.0 m | 录屏；洞顶为推定 |
| 东、西凹槽 | 窗之间是灰砖 | 窗之间是藕红板，窗下部有栏杆；三、四层窗改为 9.40–12.00、13.15–15.75 | 东面按录屏，西面按东面推定 |
| 南面一、二层 | 整片灰砖 | 一层门窗上方是深灰平板，二层窗下有通长横缝 | 录屏、近景 |
| 南面竖片 | 整根 | 每根 5 块板，有横向板缝 | 录屏 |
| 机房西侧屋面 | 有约 1 m 宽的露空 | 补板 | 待核项 A22 |

- **西面三、四层改过。** 2022 年的录屏和航拍是一整片镂空砖，2025 年 5 月发布的白天照片已是四扇普通窗。0.1.1 把两者合成“砖后有窗”，不成立：那张照片几乎贴着墙斜拍，隔着 0.12 m 厚的砖看不到窗。用户 2026-12-24 决定按现状做窗。
- **改正 0.1.1 的量测。** 那版西面 y 值偏北约 0.7 m，`measure.csv` 里敞口的比对用的是同一组偏了的数，所以显示相符，不能再用。本版改用录屏机位重量。
- **比对结果。** 共 111 项，南面 80 项沿用 0.1.1，西面和东面凹槽重量 31 项。107 项相差不超过 0.3 m，超出的四项：两道凹槽的南边在上段各差 0.34 m（平面图上凹槽比录屏里宽，按平面没有改），四层北扇窗的北边差 0.33 m，二层第 2 跨宽窗东边与夜景差 0.33 m（0.1.1 就有）。
- **推定。** 敞口后墙的 6 格落地窗（可信度低）和 1.2 m 深，西面门洞顶，雨篷厚度和挑出，西面凹槽的做法，窗的分格，平板和横缝的尺寸、颜色。0.1.1 其余的推定不变。逐项写在对象的「未核实」和待核清单。
- **没做。** 南墙白色标识，西墙空调外机，东面大屏后的镂空砖，下行楼梯底面封板，室内隔墙和装修，报告厅室内，树和绿篱，CS2 导入。新材质 `XZ_涂料_南墙深灰平板` 是单色，没有引擎贴图。
- **敞开的边。** 平台北端、食堂前走道南侧和东端没有护栏，与 0.2.1 相同。

本版新用到的依据。录屏有人像，只在本地用，画面和含画面的拼图不进仓库：

| 依据 | 用途 | 来源 |
| --- | --- | --- |
| 录屏第一段 `2b32abaf3bc0a2ceb00571b605224a42.mp4` | 0 至 0.8 秒东面正面，8 至 17 秒从西侧上空看西面 | 学校视频号“一镜到底”，约 2022 年。文件在 `D:/zhzx/references/` |
| 录屏第二段 `c67aab2a8bb2c07679a97b24b09d9768.mp4` | 4 秒前后南面东段和竖片板缝，12 至 23 秒东面和平台入口 | 同上 |
| 南墙近景 | 深灰平板、横缝 | [小红书](https://www.xiaohongshu.com/explore/6b079ebf000000001603f5b2) 跑操视频约 28 秒，要从站内搜索进 |
| 南面全景 | 二层最西一跨窗的次序 | [小红书](https://www.xiaohongshu.com/explore/6b1bb5e8000000000202ef68) 足球赛视频约 13 秒，要从站内搜索进 |
| 东面 2022 年 1 月航拍 | 东面装大屏以前 | [网易](https://m.163.com/dy/article/GU44O40C0516HGOR.html) 内嵌视频 23 至 25 秒 |
| 材料说明“干挂灰砖幕墙” | 外墙材料 | [有方](https://www.archiposition.com/items/20230106084609) |

白天、夜景、航拍和架空层四张照片同 0.1.1，见 [0.1.1 与 0.2.1 的说明](PREVIOUS_VERSIONS.md#行政楼-011-与全校-021--按实拍修正行政楼外观)。其余照片和图纸的来源见 [0.1.0 与 0.2.0 的说明](PREVIOUS_VERSIONS.md#行政楼-010-与全校-020--平台前广场和食堂前走道)。

```powershell
$blender = 'D:/SteamLibrary/steamapps/common/Blender/blender.exe'
$flags = @('--factory-startup','--disable-autoexec','--python-exit-code','1')
$model = 'models/blender/Zhonghua_Yuhua_0_2_2.blend'
$out = 'previews/Admin_0_1_2'
& $blender -b @flags -P scripts/admin_0_1_2.py
& $blender -b @flags -P scripts/campus_0_2_2.py
foreach ($k in 'keep','ground','stream','admin','walk','faces','diff') { & $blender -b $model @flags -P scripts/audit_campus_0_2_2.py -- $k }
& $blender -b @flags -P scripts/measure_admin_0_1_2.py
& $blender -b $model @flags -P scripts/photo_cameras_0_1_2.py -- $out after VideoWest VideoSouth Day
& $blender -b $model @flags -P scripts/photo_cameras_0_1_2.py -- $out after noscreen VideoEast
& $blender -b $model @flags -P scripts/preview_campus_0_2_2.py -- $out after West South WestNear SouthNear WestDoor WestNotch SouthPlates Fins RoofPatch
& $blender -b $model @flags -P scripts/preview_campus_0_2_2.py -- $out after noscreen EastNotch
```

两个构建都是增量的，读 `Admin_0_1_1.blend` 和 `Zhonghua_Yuhua_0_2_1.blend`。`noscreen` 只在渲染时隐藏东面大屏，用来对照大屏安装以前的录屏，不改模型。七项检查两个进程并行约 1 分钟。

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
