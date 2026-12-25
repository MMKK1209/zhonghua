# 中华中学雨花校区 · 三维模型

地图模型在 `main` 分支上持续开发。该分支维护可供多个引擎复用的 Blender 源模型、贴图、预览和构建脚本。沿用米制、既有场地原点和楼层标高。全校模型从 0.1.0 起独立编号，引用最新的 STREAM 单体；没有改动 STREAM 时不出新单体。推测构件在对象属性中标注依据和未核实项。

**当前进度**　STREAM 单体是 V6.9.4，行政楼单体是 0.2.1，教学楼单体是 0.1.2，全校是 0.3.2。STREAM 四层和通用资产已完成，全校已建好地面、教学楼、行政楼外观和一层室内、31.05 平台、STREAM 前广场和食堂前走道。STREAM 待核的 45 项见[待核清单](previews/V6_9_4/pending.csv)。下一步见 [进度与计划](AGENT_HANDOFF_PLAN.md) 和 [接力提示词](NEXT_AGENT_PROMPT.md)。

本文件只写现行版本。以前版本的改动、照片和图纸来源、构建命令见 [PREVIOUS_VERSIONS.md](PREVIOUS_VERSIONS.md)。

## 现行文件

| 类别 | 文件 | 版本 |
| --- | --- | --- |
| 单体模型 | [STREAM 学习中心](models/blender/STREAM_V6_9_4.blend) | V6.9.4 |
| 单体模型 | [行政楼](models/blender/Admin_0_2_1.blend) | 0.2.1 |
| 单体模型 | [教学楼](models/blender/Teaching_0_1_2.blend) | 0.1.2 |
| 整体模型 | [全校](models/blender/Zhonghua_Yuhua_0_3_2.blend) | 0.3.2 |
| 引用的资产 | [教室资产包](models/blender/Classroom_Assets.blend)、[通用课桌椅](models/blender/Classroom_Set.blend) | 不编号 |
| 配套资产 | [构件库](models/blender/STREAM_Modules_V6_9.blend)、[glTF](models/export/V6_9/index.json)、[摆放表](models/export/V6_9/placements.csv) | V6.9 |
| 配套资产 | [引擎贴图清单](models/textures/V6_9_2/materials.json)，部分贴图指向 `V6_9` 和 `V6_9_1` | V6.9.2 |

四个模型的贴图都已内嵌，不链接外部 `.blend`。配套资产没有更新的版本，仍在使用，制作说明见旧版文档的 [V6.9](PREVIOUS_VERSIONS.md#stream-v69--四层交界收尾实景陈设与通用资产) 和 [V6.9.2](PREVIOUS_VERSIONS.md#stream-v692--外立面校正与南门厅平顶) 两节。

## 教学楼 0.1.2 与全校 0.3.2 · 按实景和图纸重做所有的门

[教学楼单体](models/blender/Teaching_0_1_2.blend) · [全校](models/blender/Zhonghua_Yuhua_0_3_2.blend) · **[前后对照](previews/Teaching_0_1_2/compare.html)** · 待核清单 [教学楼](previews/Teaching_0_1_2/pending.csv)、[全校](previews/Campus_0_3_2/pending.csv) · [量测比对](previews/Teaching_0_1_2/measure.csv) · 验收记录 [教学楼](previews/Teaching_0_1_2/regression.txt)、[全校](previews/Campus_0_3_2/regression.txt)

| 教室门和小房间门 · 0.1.1 | 教室门和小房间门 · 0.1.2 |
| --- | --- |
| ![全楼同一种门，深色框](previews/Teaching_0_1_2/before_ClassDoor.jpg) | ![教室门一大一小两扇，小房间门加宽，墙上有空白班牌和门禁键盘](previews/Teaching_0_1_2/after_ClassDoor.jpg) |

用户 2026-12-25 要求考证教学楼所有的门。原来 307 樘门是同一种样式，现在分六类做。

| 类 | 每层 | 0.1.2 的做法 | 依据 |
| --- | --- | --- | --- |
| 1 教室门 | 27 | 一大一小两扇，大扇约 0.80 m，小扇 0.32 m，靠窗。往教室里开，框和门扇同为米灰偏棕，观察窗只在大扇上 | 2024、2025 年照片，尺寸量自 2022 年夜景 |
| 2 两教室之间小房间的门 | 12 | 洞宽由 1.01 改为 1.48 m，大小两扇，往里开 | 一层平面，2022、2024 年照片 |
| 3 厕所、清洁间、饮水间的门 | 14 | 单扇，黑框，浅灰门扇，框顶 2.30 m，没有亮窗；黑框盖出洞口两侧各 0.12 m | 2022 年庭院照片 |
| 4 管井门 | 5 | 棕灰色单扇，离地 0.22 m，门顶 2.17 m，没有亮窗 | 同上，合页侧按平面 |
| 5 楼梯间北侧双开门 | 3 | 位置不变，颜色改成与教室门一致 | 一层平面，其余推定 |
| 6 通往地下的门 | 一层 2 | 棕灰色实心门，没有亮窗 | 一层平面，样式推定 |

- **另外新增。** 长廊厕所每层两扇高窗；60 块班牌，牌面空白，按用户要求不写班级；120 个简化的门禁键盘。
- **改动范围。** 门、门洞所在的 40 个墙体和饰面对象、5 组高窗、班牌和键盘。其余 130 个对象与 0.1.1 相同，新材质 5 种，都是单色。全校只换教学楼，STREAM、行政楼和场地不变。
- **比对结果。** 33 项里 32 项在 0.10 m 内。超出的一项是中楼教室门的亮窗顶，照片量得 2.95 m，模型 2.80 m；同样的门在南楼量得 2.85 m。
- **推定。** 二至五层的门、南楼和北楼的厕所门、三处管井门、5 和 6 两类的样式、二层以上的高窗。逐项见待核清单。
- **矛盾。** 教室门的开启方向，图纸和 2022 年照片往走廊开，2024、2025 年照片往教室里开。按较新的照片做，一层没有近年开着门的照片。
- **没做。** 电梯门和屋面楼梯间没有改。红色标牌、海报、开关面板没有做。没有导入 CS2。
- **其余内容**与 0.1.1 相同，见 [0.1.1 的说明](PREVIOUS_VERSIONS.md#教学楼-011-与全校-031--按实景改二层平台和南院电梯)。

门在成品文件里都关着。门框对象上的「开度」从 0 到 1，对应 0 到 85 度。位置和尺寸在 [teaching_plan_0_1_2.py](scripts/teaching_plan_0_1_2.py)，考证记录在仓库外的 `D:\zhzx\references\教学楼\门考证.md`。

```powershell
$blender = 'D:/SteamLibrary/steamapps/common/Blender/blender.exe'
$flags = @('--factory-startup','--disable-autoexec','--python-exit-code','1')
$teach = 'models/blender/Teaching_0_1_2.blend'
$model = 'models/blender/Zhonghua_Yuhua_0_3_2.blend'
& $blender -b @flags -P scripts/teaching_0_1_2.py
& $blender -b @flags -P scripts/campus_0_3_2.py
foreach ($f in $teach, $model) { foreach ($k in 'mesh','walk','rail','doors','faces','spec') { & $blender -b $f @flags -P scripts/audit_teaching_0_1_2.py -- $k } }
& $blender -b $teach @flags -P scripts/audit_teaching_0_1_2.py -- diff
foreach ($k in 'ground','stream','admin','walk','diff','keep','teaching') { & $blender -b $model @flags -P scripts/audit_campus_0_3_2.py -- $k }
python scripts/measure_teaching_0_1_2.py
python scripts/pending_teaching_0_1_2.py
& $blender -b $teach @flags -P scripts/preview_teaching_0_1_2.py -- previews/Teaching_0_1_2 after
& $blender -b $model @flags -P scripts/photo_cameras_teaching_0_1_1.py -- previews/Teaching_0_1_2 after TYard TSouthWest
```

两个构建都是增量的：教学楼读 `Teaching_0_1_1.blend`，全校读 `Zhonghua_Yuhua_0_3_1.blend` 和教学楼单体。

## STREAM V6.9.4 · 西山墙五处连桥门

[单体](models/blender/STREAM_V6_9_4.blend) · [前后对照](previews/V6_9_4/compare.html) · [待核清单](previews/V6_9_4/pending.csv) · [验收记录](previews/V6_9_4/regression.txt)

- **改动。** 从 V6.9.3 增量构建，北桥二、三、四层和南桥二、三层各开一处门洞，宽 1.48 m、高 2.45 m，装铝框玻璃双开门，向桥面开。改 4 个对象，新增 15 个，其余不变。
- **依据。** 二至四层平面的门位、宽 1500 和开向。门的样式为推定。
- **没有解决。** 这五处原来各有一扇大窗，平面和航拍上是砖墙，门现在从窗中间开出来。是否改成砖墙等用户决定，见 P45。
- **其余内容**与 V6.9.3 相同，见 [V6.9.3 的说明](PREVIOUS_VERSIONS.md#stream-v693--南平台与两座楼梯)。南平台东端仍没有护栏。

```powershell
$blender = 'D:/SteamLibrary/steamapps/common/Blender/blender.exe'
$flags = @('-b','--factory-startup','--disable-autoexec','--python-exit-code','1')
& $blender @flags -P scripts/stream_v6_9_4.py
foreach ($p in 'compare','faces','openings') { & $blender @flags -P scripts/audit_v6_9_4.py -- $p }
& $blender @flags -P scripts/check_v6_9_4.py -- STREAM
```

## 行政楼 0.2.1

[单体](models/blender/Admin_0_2_1.blend) · [前后对照](previews/Admin_0_2_1/compare.html) · [待核清单](previews/Admin_0_2_1/pending.csv)

本版没有改动。含外观、一层室内、31.05 平台、报告厅外壳和南端下行楼梯，对象前缀 `XZ_`，共 126 个。做法、来源和命令见 [0.2.1 与全校 0.2.4 的说明](PREVIOUS_VERSIONS.md#行政楼-021-与全校-024--北面按南面的外观重做)。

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
