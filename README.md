# 中华中学雨花校区 · 三维模型

[作者自述](intro.md)

地图模型在 `main` 分支上持续开发。该分支维护可供多个引擎复用的 Blender 源模型、贴图、预览和构建脚本。沿用米制、既有场地原点和楼层标高。全校模型从 0.1.0 起独立编号，引用最新的 STREAM 单体；没有改动 STREAM 时不出新单体。推测构件在对象属性中标注依据和未核实项。

**当前进度**　STREAM 单体是 V6.9.4，行政楼单体是 0.2.1，教学楼单体是 0.2.7，食堂体育馆单体是 0.4.0，广场雕塑单体是 0.1.0，全校是 0.8.9（里面的教学楼还是 0.2.6）。STREAM 四层和通用资产已完成，教学楼 65 间教室都有内饰，五层厕所、饮水机房间和南北两个院子已建好。全校已建好地面、教学楼、行政楼外观和一层室内、31.05 平台、STREAM 前广场、食堂前走道、食堂体育馆外观和整栋室内、食堂一层北入口和走道、食堂西北角的新电梯、主席台、操场（小花园没有地面照片）、STREAM 北面的劳劳亭花园、西大门、西校区围墙，北门和食堂东车行口的道闸铁门，西地库坡道四周的围墙，教学区的内部道路，以及 STREAM 前广场上的雕塑“花开中华”（西门还空着；植物不在全校文件里，单独一个植被文件）。STREAM 待核的 45 项见[待核清单](previews/V6_9_4/pending.csv)。下一步见 [进度与计划](AGENT_HANDOFF_PLAN.md) 和 [接力提示词](NEXT_AGENT_PROMPT.md)。

远端只保存现行版本的模型。旧版 `.blend` 只在作者本地，文档里指向旧版模型的链接打不开，需要读上一版模型的构建和差异检查在新克隆里跑不了。

本文件只写现行版本。以前版本的改动、照片和图纸来源、构建命令见 [PREVIOUS_VERSIONS.md](PREVIOUS_VERSIONS.md)。

## 现行文件

| 类别 | 文件 | 版本 |
| --- | --- | --- |
| 单体模型 | [STREAM 学习中心](models/blender/STREAM_V6_9_4.blend) | V6.9.4 |
| 单体模型 | [行政楼](models/blender/Admin_0_2_1.blend) | 0.2.1 |
| 单体模型 | [教学楼](models/blender/Teaching_0_2_7.blend) | 0.2.7 |
| 单体模型 | [食堂体育馆](models/blender/Canteen_0_4_0.blend) | 0.4.0 |
| 单体模型 | [广场雕塑](models/blender/Sculpture_0_1_0.blend) | 0.1.0 |
| 整体模型 | [全校](models/blender/Zhonghua_Yuhua_0_8_9.blend) | 0.8.9 |
| 引用的资产 | [教室资产包](models/blender/Classroom_Assets.blend)、[通用课桌椅](models/blender/Classroom_Set.blend) | 不编号 |
| 室内资产 | [厕所内饰资产包](models/restroom/README.md)，25 件，一件一个文件，教学楼已用上 | 不编号 |
| 室内资产 | [饮水机](models/drinking_water/README.md)，一款，全校通用，教学楼已用上 6 台 | 不编号 |
| 室内资产 | [储物柜](models/lockers/README.md)，两款：教学楼储物间的蓝白柜、体育馆外走道的白柜，还没有摆进各楼 | 不编号 |
| 引用的资产 | [围墙零件](models/blender/Fence_Set.md)，四种，0.8.0 起已铺进全校 | 不编号 |
| 植被资产 | [植被资产包](models/vegetation/README.md)，72 种，一种一个文件 | 不编号 |
| 植被 | [西校区植被](models/vegetation/Campus_Vegetation_0_3_5.blend)，链接全校 0.8.9 和植被资产包 | 0.3.5 |
| 配套资产 | [构件库](models/blender/STREAM_Modules_V6_9.blend)、[glTF](models/export/V6_9/index.json)、[摆放表](models/export/V6_9/placements.csv) | V6.9 |
| 配套资产 | [引擎贴图清单](models/textures/V6_9_2/materials.json)，部分贴图指向 `V6_9` 和 `V6_9_1` | V6.9.2 |

除植被外，六个模型的贴图都已内嵌，不链接外部 `.blend`。配套资产没有更新的版本，仍在使用，制作说明见旧版文档的 [V6.9](PREVIOUS_VERSIONS.md#stream-v69--四层交界收尾实景陈设与通用资产) 和 [V6.9.2](PREVIOUS_VERSIONS.md#stream-v692--外立面校正与南门厅平顶) 两节。

## 教学楼 0.2.7 · 储物间打通和内饰，楼梯间北侧打开

[单体](models/blender/Teaching_0_2_7.blend) · **[前后对照](previews/Teaching_0_2_7/compare.html)** · [二层平面](previews/Teaching_0_2_7/plan_2F_0.2.7.png) · [待核清单](previews/Teaching_0_2_7/pending.csv) · [验收记录](previews/Teaching_0_2_7/regression.txt)

| 储物间，南楼二层 | 楼梯间，从北面走廊看 |
| --- | --- |
| ![隔墙拆掉，照实景做内饰](previews/Teaching_0_2_7/after_Photo.jpg) | ![通北面走廊的门和墙打开](previews/Teaching_0_2_7/after_PassNorth.jpg) |

从 0.2.6 增量构建，删掉 36 个门的对象，改 42 个墙和顶的对象，新增 210 个储物间内饰的对象，其余 12,854 个没动。**全校 0.8.9 里还是教学楼 0.2.6**，用户决定等储物柜做完再换入。

| 部位 | 做法 | 依据 |
| --- | --- | --- |
| 两教室之间的储物间，每层 6 间，五层共 30 间 | 中间隔墙从楼面到板底整道拆掉，南北两头的门保留 | 用户说明后期改造，并在平面图上圈出；2024-11 实景（references/储物柜 cw01、cw02、cw09）证实隔墙整道拆除、门保留 |
| 储物间地面 | 拆墙处一条水泥 0.34 m；两侧、门口和沿墙有 0.20 m 深色边带；中间水磨石，正中一条纵缝 | 同一组实景；**沿两侧墙的边带被柜子挡住，为推定** |
| 储物间墙面和顶 | 灰墙砖高 1.30 m，砖 0.30 × 0.10 m，凸角白色圆条，以上刷白；白色平顶离地 3.03 m | 实景反算，误差约 0.05 m |
| 储物间灯和空调 | 两盏 1.2 m 长条灯横放，灯底 2.75 m；两台壁挂空调分在原隔墙两侧，底边 2.32 m，带线槽和插座盒 | 实景；**南半的灯按对称推定，空调在西墙由用户选定** |
| 教室 2、3 之间的楼梯，二至五层，三栋楼共 12 处 | 通北面走廊的双开门、两侧墙垛和门上的墙拆掉，通道南北直通 | 用户说明，看图选定；没有照片 |

- **没动的。** 一层楼梯间的门和墙（2024-12 照片拍到中楼一层南面那道墙），楼梯平台背后的外墙，通道和梯段之间的墙，两扇通往地下的门。
- **楼梯间拆除处的面层。** 墙砖、涂料和吊顶照旁边原有的做法接平，为推定。
- **只拍到一间。** 实景没写哪栋哪层，30 间按同一做法，由用户同意。
- **没做。** 储物柜（下一步）、桌椅、杯架，平顶上的检修口，空调外机；门锁的样子与实景不同，没有改。
- **怎么改。** 位置都在 `scripts/teaching_open_0_2_7.py`，改完重建。各层平面图用 `scripts/plan_teaching.py` 从模型剖切。
- **其余内容**与以前相同：[饮水机](PREVIOUS_VERSIONS.md#教学楼-026--饮水机)、[厕所](PREVIOUS_VERSIONS.md#教学楼-025--五层厕所)、[院子](PREVIOUS_VERSIONS.md#教学楼-024--南北两个院子)、[教室](PREVIOUS_VERSIONS.md#教学楼-023--门窗上沿按实景64-间教室内饰)。

```powershell
$blender = 'D:/SteamLibrary/steamapps/common/Blender/blender.exe'
$flags = @('--factory-startup','--disable-autoexec','--python-exit-code','1')
$teach = 'models/blender/Teaching_0_2_7.blend'
& $blender -b @flags -P scripts/teaching_0_2_7.py
foreach ($k in 'open','lining','diff','water','toilet','swing','reach','yard','props','room1','room2','copies','heads','steps','sight','floor','wet','board','mesh','walk','rail','doors','faces','spec') { & $blender -b $teach @flags -P scripts/audit_teaching_0_2_7.py -- $k }
python scripts/pending_teaching_0_2_7.py
& $blender -b $teach @flags -P scripts/preview_teaching_0_2_7.py -- previews/Teaching_0_2_7 after
& $blender -b $teach @flags -P scripts/plan_teaching.py -- cut "$env:TEMP/teaching_plan.pkl"
python scripts/plan_teaching.py draw "$env:TEMP/teaching_plan.pkl" previews/Teaching_0_2_7 0.2.7 0 1 2 3 4
python scripts/compare_teaching_0_2_7.py
```

构建是增量的，读 `Teaching_0_2_6.blend`。

## 食堂体育馆 0.4.0 · 羽毛球馆改布置，整栋室内补完

[单体](models/blender/Canteen_0_4_0.blend) · **[前后对照](previews/Canteen_0_4_0/compare.html)** · [待核清单](previews/Canteen_0_4_0/pending.csv) · [验收记录](previews/Canteen_0_4_0/regression.txt)

| 羽毛球馆南区 | 羽毛球馆 |
| --- | --- |
| ![朝东南，与 2026-09 照片同机位](previews/Canteen_0_4_0/after_PhotoGymS.jpg) | ![从西北角看](previews/Canteen_0_4_0/after_GymWest.jpg) |
| **篮球场** | **教师餐厅** |
| ![篮球场右移，看台收起](previews/Canteen_0_4_0/after_GymBasket.jpg) | ![圆桌椅](previews/Canteen_0_4_0/after_Teacher2.jpg) |

从 0.3.0 增量构建。风雨操场、跑道、乒乓球室、门厅的做法见 [0.3.0 的说明](PREVIOUS_VERSIONS.md#食堂体育馆-030--羽毛球馆风雨操场三层和四层)，餐厅和外观见 [0.2.1](PREVIOUS_VERSIONS.md#食堂体育馆-021--一层北入口)、[0.2.0](PREVIOUS_VERSIONS.md#食堂体育馆-020--餐厅室内楼梯和红色楼梯) 和 [0.1.0](PREVIOUS_VERSIONS.md#食堂体育馆-010--外观屋面和西侧走道) 的说明。

| 部位 | 做法 | 依据 |
| --- | --- | --- |
| 羽毛球场 | 十一片，都是标准双打场 13.40 × 6.10 m，编号见仓库外图 24 | 1 至 3 号和 9 至 11 号由照片反算；7、8 号是用户说明；**4 至 6 号的南北位置为推定** |
| 篮球场 | 往右移，宽 15 m、长 25.3 m，再长会撞到南边的柱子 | 用户要求；**准确位置为推定** |
| 看台 | 四段全部收起，进深 0.92 m | 用户要求；**收起后的样子为推定** |
| 厨房、卫生间、更衣室 | 白墙砖、灰地砖、吊顶、灯，门开着，设备留空；一、二层相同，羽毛球馆更衣室两层 | 房间位置按二层平面；**做法为推定** |
| 教师餐厅 | 每间四张圆桌，每桌八把椅子 | **没有照片，全部为推定** |
| 机房 | 风机箱、风机、风管、配电柜 | **示意** |
| 羽毛球馆下面 | 工程部、器材室、清洁部三间空房，门面不变，只有白门开着 | 有哪些房间是用户说明；**先后、进深和隔墙为推定** |

- **还空着。** 厨房设备、卫生间洁具、更衣柜，健身房和办公室的陈设，都是用户要求留空。
- **怎么改。** 球场、篮球场、房间、设备和圆桌的位置都在 `scripts/canteen_halls_0_4_0.py`；场馆其余尺寸仍在 `canteen_halls_0_3_0.py`。

照片来源见仓库外的 `D:\zhzx\references\食堂体育馆\来源索引.md`。

```powershell
$blender = 'D:/SteamLibrary/steamapps/common/Blender/blender.exe'
$flags = @('--factory-startup','--disable-autoexec','--python-exit-code','1')
$canteen = 'models/blender/Canteen_0_4_0.blend'
& $blender -b @flags -P scripts/canteen_0_4_0.py
foreach ($k in 'mesh','faces','indoor','room','entry','float','halls','leak','photo','diff') { & $blender -b $canteen @flags -P scripts/audit_canteen_0_4_0.py -- $k }
python scripts/pending_canteen_0_4_0.py
& $blender -b $canteen --factory-startup --disable-autoexec -P scripts/preview_canteen_0_4_0.py -- previews/Canteen_0_4_0 after
python scripts/compare_canteen_0_4_0.py
```

构建读 `Canteen_0_3_0.blend`。

## 全校 0.8.9 · 换入教学楼 0.2.6

[全校](models/blender/Zhonghua_Yuhua_0_8_9.blend) · [待核清单](previews/Campus_0_8_9/pending.csv) · [验收记录](previews/Campus_0_8_9/regression.txt)

从 0.8.8 增量构建，只换教学楼，其余对象一个没动。和植物一起看，打开[植被 0.3.5](models/vegetation/Campus_Vegetation_0_3_5.blend)。

```powershell
$campus = 'models/blender/Zhonghua_Yuhua_0_8_9.blend'
& $blender -b @flags -P scripts/campus_0_8_9.py
foreach ($k in 'keep','hollow','stone','surface','route','mark','clash','wall','way','link','parts','open','pass','ring','paint','fence_shape','fence_sit','fence_clash','ground','seam','stream','admin','walk','diff','teaching','mesh','field') { & $blender -b $campus @flags -P scripts/audit_campus_0_8_9.py -- $k }
foreach ($k in 'water','toilet','swing','reach','mesh','faces','walk','rail','doors') { & $blender -b $campus @flags -P scripts/audit_teaching_0_2_6.py -- $k }
```

## 广场雕塑 0.1.0 · “花开中华”

[单体](models/blender/Sculpture_0_1_0.blend) · **[前后对照](previews/Campus_0_8_5/compare.html)** · [待核清单](previews/Campus_0_8_5/pending.csv) · [验收记录](previews/Campus_0_8_5/regression.txt)

| 草坪上仰看 | 顶部 |
| --- | --- |
| ![从草坪上看雕塑](previews/Campus_0_8_5/after_Lawn.jpg) | ![四条缎带在顶部互相搭着](previews/Campus_0_8_5/after_Top.jpg) |

STREAM 前广场草坪上的红色雕塑。全校 0.8.5 起放入，28 个 `DS_` 对象。

| 内容 | 做法 | 依据 |
| --- | --- | --- |
| 形状 | 四条相同的缎带，绕中心每 90° 一条；下段直立、上宽下窄，顶部扭转斜搭，末端斜切外翘 | 四张照片联合反算，336 个板边读数，九成偏差在 8 cm 以内，最大约 15 cm；**四条旋转对称为推定**，各面照片都对得上 |
| 板片 | 每条六片分开的弯板，板厚 2 cm，中心距约 7.7 cm | 片数有照片；**板厚和板距按照片比例估** |
| 板槽 | 槽里有一块往里缩 0.18 m 的芯 | 照片里板槽后面不透光；**深度为推定** |
| 总高 | 10 m | 用户定。照片反算 9.5 至 10.7 m，与西大门联合核算为 9.5 m |
| 位置 | (49.5, -31)，地面 29.60 m | 两张航拍和西大门照片反算，误差约 1 m；旧记录 (56, -31) 是错的 |
| 颜色 | 哑光红褐色涂装，没有锈斑 | 照片目测；**是涂装还是耐候钢没有核实** |

- **名称。** “花开中华”只有一处来源，是小红书“璀璨雨花”2025-03-27 的笔记。作者和材质没有查到。
- **没做。** 顶部内侧的连接件、宽面中间的竖线、底座、射灯和铭牌，都没有看得清的照片。
- **和植物一起看。** 打开植被 0.3.5。
- **怎么改。** 形状和尺寸都在 `scripts/sculpture_plan_0_1_0.py`，总高只改 `HEIGHT`；四条共用网格，在 Blender 里改一片，四条一起变。改完重建单体，再重建全校。

照片和来源见仓库外的 `D:\zhzx\references\广场雕塑\来源索引.md`。

食堂北走道见 [0.8.4 的说明](PREVIOUS_VERSIONS.md#全校-084--食堂北走道)，教学区道路见 [0.8.3 的说明](PREVIOUS_VERSIONS.md#全校-083--教学区内部道路)，西地库坡道四周的围墙见 [0.8.2 的说明](PREVIOUS_VERSIONS.md#全校-082--西地库坡道四周的围墙)，北门和食堂东的门、道闸怎么打开，见 [0.8.1 的说明](PREVIOUS_VERSIONS.md#全校-081--北门和食堂东车行口的门)。围墙见 [0.8.0 的说明](PREVIOUS_VERSIONS.md#全校-080--西校区围墙)，西大门见 [0.7.0 的说明](PREVIOUS_VERSIONS.md#全校-070--西大门)，劳劳亭花园见 [0.6.0 的说明](PREVIOUS_VERSIONS.md#全校-060--劳劳亭花园)，食堂西北角电梯、红色楼梯见 [0.5.1 的说明](PREVIOUS_VERSIONS.md#全校-051--新电梯和红色楼梯脚下)，主席台见 [0.5.0 的说明](PREVIOUS_VERSIONS.md#全校-050--食堂体育馆和主席台)，操场其余部分见 [0.4.2 的说明](PREVIOUS_VERSIONS.md#全校-042--球场改长跑道红边和高杆灯)。

本版没有改动。构建和检查命令见 [全校 0.8.5 的说明](PREVIOUS_VERSIONS.md#广场雕塑-010-与全校-085--花开中华)。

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

## 植被 0.3.5 · 底图换成全校 0.8.9

[模型](models/vegetation/Campus_Vegetation_0_3_5.blend) · 渲染图：[食堂体育馆](previews/Campus_Vegetation_0_3_3/)、[雕塑和前广场](previews/Campus_Vegetation_0_3_1/)、[屋面](previews/Campus_Vegetation_0_3_0/)、[前广场和操场等](previews/Campus_Vegetation_0_2_0/)、[院子和花园](previews/Campus_Vegetation_0_1_0/) · 检查记录：[本版](previews/Campus_Vegetation_0_3_5/check.txt)、[0.3.4](previews/Campus_Vegetation_0_3_4/check.txt)、[0.3.3](previews/Campus_Vegetation_0_3_3/check.txt)、[0.3.2](previews/Campus_Vegetation_0_3_2/check.txt)、[0.3.1](previews/Campus_Vegetation_0_3_1/check.txt)、[屋面](previews/Campus_Vegetation_0_3_0/check.txt)、[第二批](previews/Campus_Vegetation_0_2_0/check.txt)、[第一批](previews/Campus_Vegetation_0_1_0/check.txt)

植被单独存一个文件，不放进全校模型。打开它就能看到全校 0.8.9 加植被，包括广场雕塑和食堂的场馆室内：全校和植物都是相对路径链接，`models/` 里的文件夹位置不能动。季节统一按 11 月下旬。0.3.5 只在 0.3.4 上换了底图，植物一棵没动。

- **单株 263 个点。** 对象名是 `ZB_V编号_植物`，属性里写依据、等级、可信度和未核实项。
- **草坪和地被约 8,300 m²，花槽垂枝约 470 m，高绿篱约 140 m。** 屋面佛甲草约 3,270 m²。
- **集合。** 每区一个「植被_区名」，下面分单株、地被、草坪、草叶、推定。嫌卡就关掉「草叶」，地面贴图还在；「推定」可以一次隐藏；「底图_全校_0_8_9（链接）」关掉就只剩植被。操场西侧窄段的 8 棵单独在「植被_操场_西侧窄段树」。
- **屋面。** 颜色分绿、黄绿、红褐，教学楼的分布取自 2025-06 卫星影像，行政楼的分布是推定。南楼西边约三分之二现在是温室，模型没有做温室，那一段单独在「植被_屋面_南楼温室位置」，关掉就是空出来的样子。
- **树种都没有核实。** 道路花坛和食堂东路大半是推定。

### 怎么改

- **直接拖。** 在 Blender 里选 `ZB_V编号_` 开头的对象，移动、旋转、缩放、删除都行，存盘即可。
- **按编号改。** 写一个修改表，用 `scripts/vegetation_edit.py` 挪、转、缩放、换种、删、加，根部高度自动落地，结果存成新文件，改动记在场景属性「修改记录」里。格式见脚本开头。
- **以后接着加。** 增量脚本只往底本上添，手工改过的都保留。不要重跑构建脚本覆盖改过的文件。从头重建依次跑 `campus_vegetation_0_1_0.py`、`0_2_0.py`、`0_3_0.py`、`0_3_1.py`、`0_3_2.py`、`0_3_3.py`、`0_3_4.py`、`0_3_5.py`，每个都能在后面写底本和输出文件名。

```powershell
$blender = 'D:/SteamLibrary/steamapps/common/Blender/blender.exe'
$flags = @('--disable-autoexec','--python-exit-code','1')
& $blender -b --factory-startup @flags -P scripts/vegetation_edit.py -- models/vegetation/Campus_Vegetation_0_3_5.blend 修改.json models/vegetation/Campus_Vegetation_0_3_6.blend
& $blender -b models/vegetation/Campus_Vegetation_0_3_5.blend @flags -P scripts/check_campus_vegetation_0_3_5.py -- "$env:TEMP/veg_check.txt"
& $blender -b models/vegetation/Campus_Vegetation_0_3_5.blend @flags -P scripts/preview_campus_vegetation_0_3_3.py -- "$env:TEMP/veg_preview"      # 后面加镜头名也能出前两批的图
```

## 植被资产包

72 种植物和配件，一种一个 `.blend`，还没有摆进单体和全校模型。每种植物的说明在 [植物说明](models/vegetation/plants/植物说明.md)，用法和重建方法在 [资产包说明](models/vegetation/README.md)。

## 厕所内饰资产包

25 件洁具、隔间和配件，一件一个 `.blend`，另有一间照教学楼平面布置的示范间。教学楼 0.2.5 已按它做好五层厕所，其他楼还没有摆。清单、用法、依据和重建方法在 [资产包说明](models/restroom/README.md)。

![厕所资产一览](previews/Restroom_Set/Overview.jpg)

## 储物柜

[说明](models/lockers/README.md) · [检查记录](previews/Lockers/check.txt)

两款：教学楼储物间的蓝白柜，3 列 2 层一组，两组叠成 4 层；体育馆外走道的两层白柜。照 2024-11 和 2026-05 的实拍做，尺寸由照片反算，柜门能打开，另有远景版。还没有摆进各楼。

## 饮水机

[说明](models/drinking_water/README.md) · [检查记录](previews/Drinking_Water/check.txt)

![黑色机身，不锈钢接水处](previews/Drinking_Water/Hero.jpg)

照 A.O. 史密斯 BZR800-T6H 做，503 × 495 × 1660 mm，一个常温龙头、一个热水龙头。机型由用户确认，外形尺寸来自厂家参数页，没有本校照片。前置滤芯、进水软管和排水管是单独的对象，可以隐藏，样式和走向为推定。教学楼 0.2.6 放了 6 台，其他楼还没有摆。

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
