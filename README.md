# 中华中学雨花校区 · 三维模型

地图模型在 `main` 分支上持续开发。该分支维护可供多个引擎复用的 Blender 源模型、贴图、预览和构建脚本。沿用米制、既有场地原点和楼层标高。全校模型从 0.1.0 起独立编号，引用最新的 STREAM 单体；没有改动 STREAM 时不出新单体。推测构件在对象属性中标注依据和未核实项。

**当前进度**　STREAM 单体是 V6.9.4，行政楼单体是 0.2.1，教学楼单体是 0.1.0，全校是 0.3.0。STREAM 四层和通用资产已完成，全校已建好地面、教学楼、行政楼外观和一层室内、31.05 平台、STREAM 前广场和食堂前走道。STREAM 待核的 45 项见[待核清单](previews/V6_9_4/pending.csv)。下一步见 [进度与计划](AGENT_HANDOFF_PLAN.md) 和 [接力提示词](NEXT_AGENT_PROMPT.md)。

本文件只写现行版本。以前版本的改动、照片和图纸来源、构建命令见 [PREVIOUS_VERSIONS.md](PREVIOUS_VERSIONS.md)。

## 现行文件

| 类别 | 文件 | 版本 |
| --- | --- | --- |
| 单体模型 | [STREAM 学习中心](models/blender/STREAM_V6_9_4.blend) | V6.9.4 |
| 单体模型 | [行政楼](models/blender/Admin_0_2_1.blend) | 0.2.1 |
| 单体模型 | [教学楼](models/blender/Teaching_0_1_0.blend) | 0.1.0 |
| 整体模型 | [全校](models/blender/Zhonghua_Yuhua_0_3_0.blend) | 0.3.0 |
| 引用的资产 | [教室资产包](models/blender/Classroom_Assets.blend)、[通用课桌椅](models/blender/Classroom_Set.blend) | 不编号 |
| 配套资产 | [构件库](models/blender/STREAM_Modules_V6_9.blend)、[glTF](models/export/V6_9/index.json)、[摆放表](models/export/V6_9/placements.csv) | V6.9 |
| 配套资产 | [引擎贴图清单](models/textures/V6_9_2/materials.json)，部分贴图指向 `V6_9` 和 `V6_9_1` | V6.9.2 |

四个模型的贴图都已内嵌，不链接外部 `.blend`。配套资产没有更新的版本，仍在使用，制作说明见旧版文档的 [V6.9](PREVIOUS_VERSIONS.md#stream-v69--四层交界收尾实景陈设与通用资产) 和 [V6.9.2](PREVIOUS_VERSIONS.md#stream-v692--外立面校正与南门厅平顶) 两节。

## 教学楼 0.1.0 与全校 0.3.0 · 三栋楼、长廊、电梯和五座连桥

[教学楼单体](models/blender/Teaching_0_1_0.blend) · [全校](models/blender/Zhonghua_Yuhua_0_3_0.blend) · **[教学楼图册](previews/Teaching_0_1_0/compare.html)** · [全校对照](previews/Campus_0_3_0/compare.html) · 待核清单 [教学楼](previews/Teaching_0_1_0/pending.csv)、[全校](previews/Campus_0_3_0/pending.csv) · 量测比对 [照片](previews/Teaching_0_1_0/measure.csv)、[平面](previews/Teaching_0_1_0/plan.csv) · 验收记录 [教学楼](previews/Teaching_0_1_0/regression.txt)、[全校](previews/Campus_0_3_0/regression.txt)

| 全校 · 0.2.4 | 全校 · 0.3.0 |
| --- | --- |
| ![教学楼只有预留位置](previews/Campus_0_3_0/before_Aerial.jpg) | ![三栋教学楼和长廊，连桥接到 STREAM](previews/Campus_0_3_0/after_Aerial.jpg) |

| 文件 | 内容 |
| --- | --- |
| `Teaching_0_1_0.blend` | 南楼、中楼、北楼和东侧长廊，五层；楼梯、大台阶、三处二层平台、三部加装电梯、五座连桥、屋顶。对象前缀 `JX_`，共 958 个 |
| `Zhonghua_Yuhua_0_3_0.blend` | 从 0.2.4 放入教学楼，STREAM 换成 V6.9.4。行政楼、广场、走道不变，地面只在教学楼四周修边 |

| 项目 | 做法 | 依据 |
| --- | --- | --- |
| 标高 | 一层 26.75，二层 31.05，三至五层 34.95、38.85、42.75，屋面 46.65 | 前两个有图；层高 3.90 m 由航拍反算（3.92），用户 2026-12-25 定 |
| 外廊 | 分层边梁、1.2 m 穿孔栏板、穿孔吊顶、筒灯；南面白框宽 8.95 m、挑出 0.85 m | 西南角、庭院照片和航拍 |
| 隔墙和门窗 | 一层按平面，二至五层照搬；北楼一层按照片做教室 | 平面，用户同意 |
| 东墙 | 灰砖、五块镂空砖、藕红阳台、四层到三层的室外斜梯 | 东侧照片，误差约 0.3 m |
| 电梯 | 北院两部、南院一部，蓝玻璃井，一到五层都停，轿厢静止 | 用户说明，2026 年照片 |
| 连桥 | 桥面与 STREAM 楼面同高、水平，靠教学楼约 1.5 m 用台阶接：二、三、四层桥各 2、3、6 级 | STREAM 平面、东侧照片，用户同意 |
| 地面 | 预留块换成 26.60 的楼下地面；北楼北侧散水推到 y = 103.8 | 平面 |

- **旧的 4.05 m 层高作废。** 那次反推的脚本预先写了 4.05 的先验，不是独立结果。西南角照片做过竖向校正，不能直接量高度。
- **比对结果。** 照片 110 项，103 项在 0.3 m 内；平面 114 道墙，103 道在 0.10 m 内。超出的逐项写在验收记录，最大的是大台阶平台西北角，差 0.67 m，模型按平面。
- **与平面不同。** 大台阶平面没留顶部平台，照片上有，因此第二跑连续做 16 级，留出 1.45 m。通往地下的梯段没有做，一层用墙和关闭的门隔开。
- **推定很多。** 二至五层平面、北楼东段和北面、北楼南侧平台外形、南侧两座斜桥、电梯井顶和内部、颜色分界、栏杆样式，见待核清单 J01–J32。
- **门的用法。** 选中门框，改自定义属性“开度”，0 关、1 开 85 度。
- **没做。** 家具、洁具、装修、标牌、消火栓箱、管线、地下层、院子铺装和水池、植物、屋顶温室、CS2 导入。新材质没有烘焙引擎贴图。
- **敞开的边。** 平台北端已接上。食堂前走道南侧、东端仍没有护栏；北楼散水外侧的挡墙顶没有护栏（G25）。

照片和截图的来源、楼栋认定在仓库外的 `D:\zhzx\references\教学楼\来源索引.md`，机位和误差写在 [photo_cameras_teaching_0_1_0.py](scripts/photo_cameras_teaching_0_1_0.py)。

```powershell
$blender = 'D:/SteamLibrary/steamapps/common/Blender/blender.exe'
$flags = @('--factory-startup','--disable-autoexec','--python-exit-code','1')
$teach = 'models/blender/Teaching_0_1_0.blend'
$model = 'models/blender/Zhonghua_Yuhua_0_3_0.blend'
& $blender -b @flags -P scripts/teaching_0_1_0.py
& $blender -b @flags -P scripts/campus_0_3_0.py
foreach ($f in $teach, $model) { foreach ($k in 'mesh','walk','rail','doors','faces') { & $blender -b $f @flags -P scripts/audit_teaching_0_1_0.py -- $k } }
foreach ($k in 'ground','stream','admin','walk','diff','keep','teaching') { & $blender -b $model @flags -P scripts/audit_campus_0_3_0.py -- $k }
python scripts/measure_teaching_0_1_0.py
python scripts/pending_teaching_0_1_0.py
& $blender -b $teach @flags -P scripts/photo_cameras_teaching_0_1_0.py -- previews/Teaching_0_1_0 after
& $blender -b $teach @flags -P scripts/preview_teaching_0_1_0.py -- previews/Teaching_0_1_0 after
& $blender -b $model @flags -P scripts/preview_campus_0_3_0.py -- previews/Campus_0_3_0 after Aerial AerialNorth Platform Lane
```

教学楼从零构建，读 `STREAM_V6_9_3.blend` 和 `Admin_0_2_1.blend` 取材质。全校是增量的，读 `Zhonghua_Yuhua_0_2_4.blend`、`STREAM_V6_9_4.blend` 和教学楼单体。平面数据在 [teaching_plan.py](scripts/teaching_plan.py)，按图上像素记录。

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
