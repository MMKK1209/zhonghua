# 中华中学雨花校区 · 三维模型

[作者自述](intro.md)

地图模型在 `main` 分支上持续开发。该分支维护可供多个引擎复用的 Blender 源模型、贴图、预览和构建脚本。沿用米制、既有场地原点和楼层标高。全校模型从 0.1.0 起独立编号，引用最新的 STREAM 单体；没有改动 STREAM 时不出新单体。推测构件在对象属性中标注依据和未核实项。

**当前进度**　STREAM 单体是 V6.9.4，行政楼单体是 0.2.1，教学楼单体是 0.2.4，食堂体育馆单体是 0.2.0，全校是 0.8.1。STREAM 四层和通用资产已完成，教学楼 65 间教室都有内饰，南北两个院子已建好。全校已建好地面、教学楼、行政楼外观和一层室内、31.05 平台、STREAM 前广场、食堂前走道、食堂体育馆外观和一、二层餐厅室内、食堂西北角的新电梯、主席台、操场（小花园没有地面照片）、STREAM 北面的劳劳亭花园、西大门、西校区围墙，以及北门和食堂东车行口的道闸铁门（西门还空着，植物都没有建）。STREAM 待核的 45 项见[待核清单](previews/V6_9_4/pending.csv)。下一步见 [进度与计划](AGENT_HANDOFF_PLAN.md) 和 [接力提示词](NEXT_AGENT_PROMPT.md)。

本文件只写现行版本。以前版本的改动、照片和图纸来源、构建命令见 [PREVIOUS_VERSIONS.md](PREVIOUS_VERSIONS.md)。

## 现行文件

| 类别 | 文件 | 版本 |
| --- | --- | --- |
| 单体模型 | [STREAM 学习中心](models/blender/STREAM_V6_9_4.blend) | V6.9.4 |
| 单体模型 | [行政楼](models/blender/Admin_0_2_1.blend) | 0.2.1 |
| 单体模型 | [教学楼](models/blender/Teaching_0_2_4.blend) | 0.2.4 |
| 单体模型 | [食堂体育馆](models/blender/Canteen_0_2_0.blend) | 0.2.0 |
| 整体模型 | [全校](models/blender/Zhonghua_Yuhua_0_8_1.blend) | 0.8.1 |
| 引用的资产 | [教室资产包](models/blender/Classroom_Assets.blend)、[通用课桌椅](models/blender/Classroom_Set.blend) | 不编号 |
| 引用的资产 | [围墙零件](models/blender/Fence_Set.md)，四种，0.8.0 起已铺进全校 | 不编号 |
| 植被资产 | [植被资产包](models/vegetation/README.md)，57 项，还没有摆进模型 | 不编号 |
| 配套资产 | [构件库](models/blender/STREAM_Modules_V6_9.blend)、[glTF](models/export/V6_9/index.json)、[摆放表](models/export/V6_9/placements.csv) | V6.9 |
| 配套资产 | [引擎贴图清单](models/textures/V6_9_2/materials.json)，部分贴图指向 `V6_9` 和 `V6_9_1` | V6.9.2 |

五个模型的贴图都已内嵌，不链接外部 `.blend`。配套资产没有更新的版本，仍在使用，制作说明见旧版文档的 [V6.9](PREVIOUS_VERSIONS.md#stream-v69--四层交界收尾实景陈设与通用资产) 和 [V6.9.2](PREVIOUS_VERSIONS.md#stream-v692--外立面校正与南门厅平顶) 两节。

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

## 食堂体育馆 0.2.0 · 餐厅室内、楼梯和红色楼梯

[单体](models/blender/Canteen_0_2_0.blend) · **[前后对照](previews/Canteen_0_2_0/compare.html)** · [待核清单](previews/Canteen_0_2_0/pending.csv) · [验收记录](previews/Canteen_0_2_0/regression.txt) · [照片比对](previews/Canteen_0_2_0/measure.csv)

| 一层餐厅 | 打饭窗口 |
| --- | --- |
| ![红椅为主，北边几排灰椅](previews/Canteen_0_2_0/after_Hall1South.jpg) | ![号牌、点餐机和菜单屏](previews/Canteen_0_2_0/after_Serve1.jpg) |

从 0.1.0 增量构建。外观、屋面和走道的做法没有变，见 [0.1.0 的说明](PREVIOUS_VERSIONS.md#食堂体育馆-010--外观屋面和西侧走道)。

| 内容 | 做法 | 依据 |
| --- | --- | --- |
| 桌椅 | 每层 237 组、948 座，与平面上“可容纳 948 人”相符；一层红椅为主、北边六排灰椅，二层全灰 | 二层平面，2026-09 至 10 的照片 |
| 餐厅 | 木纹地砖，柱和墙下截灰砖、上截白，东西向条形格栅吊顶，条形灯、四向风口、电视 | 照片 |
| 打饭窗口 | 每层 28 个：石材台面、深棕窗框、号牌、点餐机，上面是菜单屏和竖格片；窗内有工作台 | 照片，位置按平面 |
| 隔墙和门 | 厨房、库房、卫生间、机房、教师餐厅按平面，门都关着 | 平面，用户定的范围 |
| 室内楼梯 | 西北、西南、东北三部从一层到三层，后勤一部到二层；级高 0.15 m | 平面，用户说明 |
| 一层西门 | 北边第二跨由窗改成门；南门往北移约 2 m | 用户说明，2022 和 2026-05 照片 |
| 红色楼梯 | 走道南端，冲孔网栏板和围挡、不锈钢扶手、上段 14 级、平台、下段 4 级 | 2026-05-09 正面照 |

- **推定。** 一层布局照二层；二层椅子颜色只有一张照片；两层窗口做成一样；净高约 3.3 m 由窗顶推得；灯、风口、电视的数量；四部室内楼梯的样式；三层两处楼梯间的墙和门。
- **按用户说明没有做。** 两处餐具回收（现实没有，并入餐厅，空着）、灯笼。
- **没做。** 厨房、卫生间、机房、教师餐厅的内部陈设，训练馆和风雨操场室内，植物。
- **红色楼梯的尺寸。** 照片反算的结果比图上标高大约 9%，原因没有查清，已按标高差收回，水平误差约 0.4 m。
- **怎么改。** 室内数据在 `scripts/canteen_rooms_0_2_0.py`，外观数据仍在 `scripts/canteen_plan.py`。新对象在集合 `SG_室内` 里，前缀 `SG_1F_`、`SG_2F_`、`SG_3F_`、`SG_楼梯_`。桌椅共用两份网格，单独改某一组前先设为单一用户。

照片来源见仓库外的 `D:\zhzx\references\食堂体育馆\来源索引.md`，机位在 [photo_cameras_canteen_0_2_0.py](scripts/photo_cameras_canteen_0_2_0.py)。

```powershell
$blender = 'D:/SteamLibrary/steamapps/common/Blender/blender.exe'
$flags = @('--factory-startup','--disable-autoexec','--python-exit-code','1')
$canteen = 'models/blender/Canteen_0_2_0.blend'
& $blender -b @flags -P scripts/canteen_0_2_0.py
foreach ($k in 'mesh','faces','indoor','room','diff') { & $blender -b $canteen @flags -P scripts/audit_canteen_0_2_0.py -- $k }
python scripts/measure_canteen_0_2_0.py
python scripts/pending_canteen_0_2_0.py
& $blender -b $canteen @flags -P scripts/preview_canteen_0_2_0.py -- previews/Canteen_0_2_0 after
python scripts/compare_canteen_0_2_0.py
```

构建读 `Canteen_0_1_0.blend`，另从 `Teaching_0_2_4.blend` 和 `STREAM_V6_9_4.blend` 取材质。

## 全校 0.8.1 · 北门和食堂东车行口的门

[全校](models/blender/Zhonghua_Yuhua_0_8_1.blend) · **[前后对照](previews/Campus_0_8_1/compare.html)** · [待核清单](previews/Campus_0_8_1/pending.csv) · [照片比对](previews/Campus_0_8_1/measure.csv) · [验收记录](previews/Campus_0_8_1/regression.txt)

| 食堂东车行口 | 北门 |
| --- | --- |
| ![两副白色栅栏道闸在中间相接](previews/Campus_0_8_1/after_CanteenBarrier.jpg) | ![北门坡道口的道闸、截水沟和标线](previews/Campus_0_8_1/after_NorthBarrier.jpg) |

从 0.8.0 增量构建，只新增 35 个对象，原有对象一个没有变。**西门仍只留开口**，没有现状照片，等用户提供。

| 内容 | 做法 | 依据 |
| --- | --- | --- |
| 食堂东道闸 | 两台机箱对开，两根白色栅栏闸杆各长约 3.7 m，在中间相接，下杆有红白条；北端有识别立柱和一小段矮栏杆 | 约 2022 年航拍放大反算 |
| 食堂东院内铁门 | 南北各一道，垂直于围墙，两扇各宽约 1.9 m、高 1.9 m，门柱高 2.45 m | 同上；南侧东头被挡住，按北侧推定 |
| 北门道闸 | 与食堂东同款两副，各长约 3.6 m | 东边照片清楚；西边看得到抬起的闸杆，机箱按对称推定（用户同意） |
| 坡口截水沟 | 宽 0.3 m，贴地 | 照片里一道深色横条，2025-06 卫星影像上还在；**样式为推定** |
| 北门坡道围墙 | 把坡道所在的矩形地块整个围起来，南面沿 STREAM 北面车道，只有坡口开着；补 8 根柱、9 跨，与校园围墙同款 | 用户 2026-12-27 指定；东侧到坡道拐弯处有 2022-04 航拍，**其余柱位为推定** |
| 北门地库坡道标线 | 绿色地面，黄色斜纹横贯全宽、间距约 1 m，靠东墙一段往南斜，中间一道细黄线 | 2022-04 航拍，约 2022 年夏的照片核对东半幅 |
| 西地库坡道标线 | 绿色地面，东侧斜纹间距 0.53 m，一白两黄三道纵线，坡口一道横线 | 同上；照片量得坡道比模型窄，标线按比例放 |

- **打开道闸和铁门。** 默认都关着。选中同名的 `闸机` 或 `门柱`，把属性“开度”从 0 调到 1。道闸抬起 85 度，上下杆合拢，竖杆保持竖直；铁门每扇开 90 度。
- **更正。** 以前待核项写的“地库坡道顶棚”是看错了照片，坡道上是地面标线。旧版说明里的这个说法作废。
- **推定。** 机箱细部、杆件粗细、红白条宽度、铁门开向、颜色。照片约 2022 年，后来有没有换过没有核实。
- **没做。** 西门、东大门和东校区围墙、食堂东路面的黄色网格线、院内花坛（铁门旁边因此留空，人能绕过去）、南侧铁门前的一根高杆、植物。
- **怎么改。** 尺寸在 `scripts/entrance_plan_0_8_1.py`，改完重跑构建。对象前缀 `CC_入口_`，在集合 `场地_校门入口` 里；坡道四周补的围墙前缀 `CC_围墙_北门坡道_`，在集合 `场地_围墙_北门坡道` 里。

照片来源见仓库外的 `D:\zhzx\references\校门入口\来源索引.md`。围墙见 [0.8.0 的说明](PREVIOUS_VERSIONS.md#全校-080--西校区围墙)，西大门见 [0.7.0 的说明](PREVIOUS_VERSIONS.md#全校-070--西大门)，劳劳亭花园见 [0.6.0 的说明](PREVIOUS_VERSIONS.md#全校-060--劳劳亭花园)，食堂西北角电梯、红色楼梯见 [0.5.1 的说明](PREVIOUS_VERSIONS.md#全校-051--新电梯和红色楼梯脚下)，主席台见 [0.5.0 的说明](PREVIOUS_VERSIONS.md#全校-050--食堂体育馆和主席台)，操场其余部分见 [0.4.2 的说明](PREVIOUS_VERSIONS.md#全校-042--球场改长跑道红边和高杆灯)。

```powershell
$model = 'models/blender/Zhonghua_Yuhua_0_8_1.blend'
& $blender -b @flags -P scripts/campus_0_8_1.py
foreach ($k in 'keep','parts','open','pass','paint','ring','fence_shape','fence_sit','fence_clash','ground','seam','stream','admin','walk','diff','teaching','mesh','field') { & $blender -b $model @flags -P scripts/audit_campus_0_8_1.py -- $k }
foreach ($k in 'mesh','faces','walk','rail','indoor') { & $blender -b $model @flags -P scripts/audit_canteen_0_2_0.py -- $k }
foreach ($k in 'yard','props','room1','room2','copies','heads','steps','sight','floor','wet','board','mesh','walk','rail','doors','faces','spec') { & $blender -b $model @flags -P scripts/audit_teaching_0_2_4.py -- $k }
python scripts/measure_entrance_0_8_1.py
& $blender -b $model @flags -P scripts/preview_campus_0_8_1.py -- previews/Campus_0_8_1 after CanteenGate CanteenBarrier CanteenAir CanteenGateS CanteenGateN Case GateNorth NorthAir NorthBarrier RampNorth RampWest WestAir Drain RingAir RingSouth RingWest
& $blender -b $model @flags -P scripts/preview_campus_0_8_1.py -- previews/Campus_0_8_1 after CanteenOpen BarrierOpen NorthOpen
& $blender -b $model @flags -P scripts/photo_cameras_entrance_0_8_1.py -- previews/Campus_0_8_1 after
python scripts/compare_campus_0_8_1.py
```

`$blender` 和 `$flags` 的取值同上面食堂体育馆一节。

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

[说明和清单](models/vegetation/README.md) · [Vegetation_Assets.blend](models/vegetation/Vegetation_Assets.blend) · 组合示意 [院子](previews/Vegetation_Assets/Scene_Bed.jpg)、[步道](previews/Vegetation_Assets/Scene_Path.jpg)、[花园](previews/Vegetation_Assets/Scene_Garden.jpg)、[草坪](previews/Vegetation_Assets/Scene_Lawns.jpg) · [全部一览](previews/Vegetation_Assets/Overview.jpg)

17 种树、10 种灌木、4 种绿篱、9 种地被、3 种观赏草、7 种草坪、屋顶佛甲草，以及垂枝花槽、爬藤、盆栽、树撑和树干绑带，共 57 项，各有 LOD0 与 LOD1。树和观赏草由 PolyPlant（MIT）生成，其余自建。树种没有核实，还没有摆进单体和全校模型。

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
