# 中华中学雨花校区 · 三维模型

[作者自述](intro.md)

地图模型在 `main` 分支上持续开发。该分支维护可供多个引擎复用的 Blender 源模型、贴图、预览和构建脚本。沿用米制、既有场地原点和楼层标高。全校模型从 0.1.0 起独立编号，引用最新的 STREAM 单体；没有改动 STREAM 时不出新单体。推测构件在对象属性中标注依据和未核实项。

**当前进度**　STREAM 单体是 V6.9.4，行政楼单体是 0.2.1，教学楼单体是 0.2.4，全校是 0.4.0（内放教学楼 0.2.4 和操场）。STREAM 四层和通用资产已完成，教学楼 65 间教室都有内饰，南北两个院子已建好。全校已建好地面、教学楼、行政楼外观和一层室内、31.05 平台、STREAM 前广场、食堂前走道和操场（主席台未做，小花园粗略）。STREAM 待核的 45 项见[待核清单](previews/V6_9_4/pending.csv)。下一步见 [进度与计划](AGENT_HANDOFF_PLAN.md) 和 [接力提示词](NEXT_AGENT_PROMPT.md)。

本文件只写现行版本。以前版本的改动、照片和图纸来源、构建命令见 [PREVIOUS_VERSIONS.md](PREVIOUS_VERSIONS.md)。

## 现行文件

| 类别 | 文件 | 版本 |
| --- | --- | --- |
| 单体模型 | [STREAM 学习中心](models/blender/STREAM_V6_9_4.blend) | V6.9.4 |
| 单体模型 | [行政楼](models/blender/Admin_0_2_1.blend) | 0.2.1 |
| 单体模型 | [教学楼](models/blender/Teaching_0_2_4.blend) | 0.2.4 |
| 整体模型 | [全校](models/blender/Zhonghua_Yuhua_0_4_0.blend) | 0.4.0 |
| 引用的资产 | [教室资产包](models/blender/Classroom_Assets.blend)、[通用课桌椅](models/blender/Classroom_Set.blend) | 不编号 |
| 植被资产 | [植被资产包](models/vegetation/README.md)，51 项，还没有摆进模型 | 不编号 |
| 配套资产 | [构件库](models/blender/STREAM_Modules_V6_9.blend)、[glTF](models/export/V6_9/index.json)、[摆放表](models/export/V6_9/placements.csv) | V6.9 |
| 配套资产 | [引擎贴图清单](models/textures/V6_9_2/materials.json)，部分贴图指向 `V6_9` 和 `V6_9_1` | V6.9.2 |

四个模型的贴图都已内嵌，不链接外部 `.blend`。配套资产没有更新的版本，仍在使用，制作说明见旧版文档的 [V6.9](PREVIOUS_VERSIONS.md#stream-v69--四层交界收尾实景陈设与通用资产) 和 [V6.9.2](PREVIOUS_VERSIONS.md#stream-v692--外立面校正与南门厅平顶) 两节。

## 教学楼 0.2.4 · 南北两个院子

[单体](models/blender/Teaching_0_2_4.blend) · **[前后对照](previews/Teaching_0_2_4/compare.html)** · [待核清单](previews/Teaching_0_2_4/pending.csv) · [验收记录](previews/Teaching_0_2_4/regression.txt)

| 南院 | 北院 |
| --- | --- |
| ![南院俯看，水池、水渠和平台](previews/Teaching_0_2_4/after_SouthTop.jpg) | ![北院俯看，水池和两个平台](previews/Teaching_0_2_4/after_NorthTop.jpg) |

| 内容 | 做法 | 依据 |
| --- | --- | --- |
| 布局 | 铺装、种植区、小路、水面和平台的轮廓 | 2025-06-05 卫星影像旋正后描，南院再按照片改准 |
| 铺装 | 条石 0.25 × 0.75 m，长边朝南北，通缝；深灰路缘宽 0.12 m，与铺装齐平 | 三张照片投到地面量得 |
| 水池和水渠 | 两个院子的水各自连成一片。南院水渠外沿到外沿 1.14 至 1.48 m；北院取 1.3 m | 南院按照片量；连通关系由用户确认；北院水渠宽为推定 |
| 标高 | 铺装 26.60，土面 26.55，池边 26.48，水面 26.33，池底 25.93，平台 26.75 | 平台按侧面露出水面约 0.43 m；水深 0.40 m 为推定 |
| 小路 | 跨水处是石板，水从下面连通；南院小路北端是一条条隔开的条石 | 南院有照片，北院照南院 |
| 平台和栏杆 | 三个平台，临水一侧黑色石材侧面，木色栏杆高 1.0 m | 视频和照片 |
| 小品 | 石面坐凳、灯柱、草坪灯、长椅、景石、踏步石、北院指示牌 | 位置和高度由照片反算 |

- **种植区只有土面。** 植物按约定先不建，做成比路缘低 5 cm 的平整土面，边界照实，以后可以直接往里加。
- **没做。** 红鼓凳、垃圾桶、遮阳伞、黑天鹅、喷泉水柱、北院绿色围栏；转角平台附近还有三根灯柱，照片里看不到柱脚，没有做。
- **推定。** 靠长廊约 11 m 宽的一条在影像里被挡住，按同样的条石铺。北院的轮廓误差约 1 至 2 m。
- **怎么改。** 平面数据都在 `scripts/teaching_yard_0_2_4.py`，改轮廓只改这个文件再重建。地面与水池是一整块封闭实体，水面、跨水石板另成对象。
- **命名。** `JX_南院_…`、`JX_北院_…`，在集合 `JX_院子` 里，共 18 个。原有 11,241 个对象没有变。
- **其余内容**与 0.2.3 相同，见 [0.2.3 的说明](PREVIOUS_VERSIONS.md#教学楼-023--门窗上沿按实景64-间教室内饰)。

```powershell
$blender = 'D:/SteamLibrary/steamapps/common/Blender/blender.exe'
$flags = @('--factory-startup','--disable-autoexec','--python-exit-code','1')
$teach = 'models/blender/Teaching_0_2_4.blend'
& $blender -b @flags -P scripts/teaching_0_2_4.py
foreach ($k in 'yard','props','diff','room1','room2','copies','heads','steps','sight','floor','wet','board','mesh','walk','rail','doors','faces','spec') { & $blender -b $teach @flags -P scripts/audit_teaching_0_2_4.py -- $k }
python scripts/pending_teaching_0_2_4.py
& $blender -b $teach @flags -P scripts/preview_teaching_0_2_4.py -- previews/Teaching_0_2_4 after
& $blender -b $teach @flags -P scripts/photo_cameras_teaching_0_2_4.py -- previews/Teaching_0_2_4 after YardWest SnowS SnowN YardEast
python scripts/compare_teaching_0_2_4.py
```

构建是增量的，读 `Teaching_0_2_3.blend`。

## 全校 0.4.0 · 操场

[全校](models/blender/Zhonghua_Yuhua_0_4_0.blend) · **[前后对照](previews/Campus_0_4_0/compare.html)** · [待核清单](previews/Campus_0_4_0/pending.csv) · [验收记录](previews/Campus_0_4_0/regression.txt) · [照片比对](previews/Campus_0_4_0/measure.csv)

| 从西南看全场 | 平台往西南，与照片同机位 |
| --- | --- |
| ![从西南俯看操场](previews/Campus_0_4_0/after_Aerial.jpg) | ![从平台往西南看草坪和球网](previews/Campus_0_4_0/after_PhotoStairsWest.jpg) |

从 0.3.5 增量构建，操场直接建在全校里，没有单体。STREAM、行政楼、教学楼没有改。

| 内容 | 做法 | 依据 |
| --- | --- | --- |
| 跑道 | 8 道，每道 1.22 m，外圈半径 48.0 m，内侧排水缝，沙坑 | 总平面；外圈和东直道由照片核对 |
| 足球场 | 人造草 73.6 × 97.2 m，场线 93.8 × 68 m，23 条深浅带；南端大门一副，东西两侧小门各两副 | 2025-06 卫星影像，2025 至 2026 年照片 |
| 网球场 | 标准场地，顶棚 37.6 × 18.4 m、檐高 6.0 m，围网高 4 m，两只蓝色储物箱 | 照片反算；脊高、榀数、门洞为推定 |
| 篮球场 | 六片对齐，端线 x = -14.0 和 10.7；篮球架 12 个，球场灯 10 根 | 总平面，照片核对 |
| 球网 | 北半圆排球网两副、羽毛球网两副，另画四片羽毛球场线 | 照片反算，误差约 1 m |
| 灯 | 高杆灯三座，高 20 m；西南角园林高杆灯一座 | 照片，部分柱脚被挡 |
| 器械区、步道 | 西北角天梯、肋木、高低杠、说明牌；跑道西侧步道 | 影像定位置，照片定样式 |
| 小花园 | **粗略。** 低 1.5 m，只有铺地、种植池土面、坡道和高差 | 影像和用户说明，没有地面照片 |

- **没做。** 主席台的膜顶、看台和旗杆（用户定这一版不做），校园围栏，植物，垫子和锥桶，跑道起终点标记，足球场上横向小场地的细线。
- **与图纸不同。** 总平面的足球场长 105 m，西南角是两片网球场，都已按实景改。
- **怎么改。** 平面数据都在 `scripts/field_plan_0_4_0.py`，改完再重建。画线是地面的分区，不是另叠一层，所以没有闪面。
- **命名。** 地面是 `场地_操场_…`，共 10 个；立着的构件是 `CC_…`，共 58 个，在集合 `操场` 里。同类构件共用网格。

```powershell
$model = 'models/blender/Zhonghua_Yuhua_0_4_0.blend'
& $blender -b @flags -P scripts/campus_0_4_0.py
foreach ($k in 'ground','seam','stream','admin','walk','diff','keep','teaching','mesh','field') { & $blender -b $model @flags -P scripts/audit_campus_0_4_0.py -- $k }
foreach ($k in 'yard','props','room1','room2','copies','heads','steps','sight','floor','wet','board','mesh','walk','rail','doors','faces','spec') { & $blender -b $model @flags -P scripts/audit_teaching_0_2_4.py -- $k }
python scripts/photo_field_0_4_0.py
& $blender -b $model @flags -P scripts/preview_campus_0_4_0.py -- previews/Campus_0_4_0 after
python scripts/compare_campus_0_4_0.py
```

`$blender` 和 `$flags` 与上一节相同。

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

## 植被资产包

[说明和清单](models/vegetation/README.md) · [Vegetation_Assets.blend](models/vegetation/Vegetation_Assets.blend) · 组合示意 [院子](previews/Vegetation_Assets/Scene_Bed.jpg)、[步道](previews/Vegetation_Assets/Scene_Path.jpg)、[花园](previews/Vegetation_Assets/Scene_Garden.jpg) · [全部一览](previews/Vegetation_Assets/Overview.jpg)

17 种树、10 种灌木、4 种绿篱、9 种地被、3 种观赏草、草坪和屋顶佛甲草，以及垂枝花槽、爬藤、盆栽、树撑和树干绑带，共 51 项，各有 LOD0 与 LOD1。树和观赏草由 PolyPlant（MIT）生成，其余自建。树种没有核实，还没有摆进单体和全校模型。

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
