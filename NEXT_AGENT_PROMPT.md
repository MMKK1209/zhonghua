# STREAM V6.9 之后的接力提示词

[秋装男生写实版 0.2.0](models/students/README.md) 单独存放。用户要求先在 Blender 建模，导入 UE5 以后再说。不要主动导入或修改校园工程。骨架来源和姿势检查见人物说明。

请接手中华中学雨花校区 STREAM 学习中心的 Blender 模型。第 3 阶段「四层扩展」和第 4 阶段「通用模型整理」已在 V6.9 完成。**下一步方向须先向用户确认，不要自行开工。** 用中文汇报。

**全校模型是 0.8.14**，在 0.8.13 上只换了教学楼（0.3.2，高三(4)班摆上书本和书包）。0.8.13 在 0.8.12 上换了教学楼（0.3.1，屋面改成菜地）并放上南楼屋顶温室；0.8.12 在 0.8.11 上只换了教学楼（0.3.0，三部电梯可升降开门、电梯厅墙面按实景）；0.8.11 在 0.8.10 上换了行政楼（0.2.2，北面按正面照片改）并把北面东边小路对准新门；0.8.10 在 0.8.9 上只换了教学楼（0.2.8，储物间、储物柜和楼梯间北侧打开）；0.8.9 在 0.8.8 上只换了教学楼（0.2.6，饮水机）；0.8.8 在 0.8.7 上只换了教学楼（0.2.5，五层厕所）；0.8.7 在 0.8.5 上只换了食堂体育馆。0.8.5 加了 STREAM 前广场的雕塑“花开中华”（单体 `Sculpture_0_1_0.blend`，前缀 `DS_`，形状和总高在 `scripts/sculpture_plan_0_1_0.py`，四条旋转对称和 10 m 总高为推定）。全校有从零建的地面和各楼预留位置，放入 STREAM V6.9.4、教学楼 0.2.8（含 30 间储物间和储物柜、饮水机房间、五层厕所、南北两个院子、转角平台、地下楼梯口、三部电梯和五座连桥，门已按实景分六类重做）和行政楼 0.2.1（含一层室内、31.05 平台、报告厅外壳），食堂体育馆 0.4.0（外观、屋面、西侧走道和整栋室内，数据在 `scripts/canteen_halls_0_3_0.py` 和 `canteen_halls_0_4_0.py`；北走道前缀 `CC_食堂北走道_`，尺寸在 `scripts/campus_0_8_4.py`），并建了 STREAM 前广场、食堂前走道、食堂西北角的新电梯、主席台、操场（构件前缀 `CC_`，西南角小花园按影像和航拍做，没有地面照片）、STREAM 北面的劳劳亭花园（前缀 `CC_劳劳亭_`，数据在 `scripts/laolao_plan_0_6_0.py`，植物没有摆）和西大门（前缀 `CC_西大门_`，数据在 `scripts/gate_plan_0_7_0.py`，南墩背面的红字留空），以及西校区一圈围墙（前缀 `CC_围墙_`，柱位在 `scripts/fence_plan_0_8_0.py`，东校区没有做），北门和食堂东车行口的道闸、铁门、两条地库坡道的标线、北门坡道矩形地块四周的围墙（前缀 `CC_入口_`，数据在 `scripts/entrance_plan_0_8_1.py`，默认关着，用“开度”打开；**西门仍只留开口，等用户提供照片**），行政楼西边地库坡道四周的矮墙、围墙和小屋（前缀 `CC_坡道_西地库_`、`CC_围墙_西地库坡道_`，数据在 `scripts/ramp_plan_0_8_2.py`），以及教学区内部道路（零件前缀 `CC_道路_`，路面是 `场地_西区_` 开头的地面对象，数据在 `scripts/road_plan_0_8_3.py`，花坛只有土面，东校区没有做）。V5 至 V6.9.2 的旧全校模型已删，见 [PREVIOUS_VERSIONS.md](PREVIOUS_VERSIONS.md) 和 [待核清单](previews/Campus_0_8_3/pending.csv)。**行政楼单体是 [Admin_0_2_1.blend](models/blender/Admin_0_2_1.blend)**，对象前缀 `XZ_`，待核项见 [清单](previews/Admin_0_2_1/pending.csv)。**食堂体育馆单体是 [Canteen_0_2_0.blend](models/blender/Canteen_0_2_0.blend)**，对象前缀 `SG_`，外观数据在 `scripts/canteen_plan.py`，室内数据在 `scripts/canteen_rooms_0_2_0.py`，待核项见 [清单](previews/Canteen_0_2_0/pending.csv)。训练馆和风雨操场室内还没有做。**教学楼单体是 [Teaching_0_2_7.blend](models/blender/Teaching_0_2_7.blend)**，对象前缀 `JX_`，待核项见 [清单](previews/Teaching_0_2_7/pending.csv)。**全校 0.8.9 里还是 0.2.6**，等储物柜做完再换入。0.2.0 和 0.2.1 做了一间教室样板：南楼二层高三(4)班，后墙有空白墙报板块。0.2.2 把桌椅北移，给南楼一层饮水间加门前白瓷砖台阶，全楼地面改成样板间的浅灰水磨石，卫生间、清洁间、饮水机间改成灰色地砖。0.2.3 把二层以上教室的门窗上沿按实景改到 2.83 m，并把内饰铺到其余 64 间。0.2.4 做南北两个院子，平面数据在 `scripts/teaching_yard_0_2_4.py`，种植区只有土面。0.2.5 做五层厕所，位置在 `scripts/teaching_restroom_0_2_5.py`，对象在集合 `JX_厕所`。0.2.6 放了六台饮水机。0.2.7 拆掉 30 间储物间中间的隔墙并照实景做了内饰（集合 `JX_储物间`），打开二至五层三部教室间楼梯通北面走廊的门和墙，位置在 `scripts/teaching_open_0_2_7.py`。**给某一间单独改家具前，先把网格设为单一用户**，决定和注意事项见 [交接计划](AGENT_HANDOFF_PLAN.md) 的最新增量。没有改动 STREAM 时不更新单体。

**STREAM 单体最新是 V6.9.4**，在 V6.9.3 上只在西山墙开了五处连桥门，见 [README](README.md) 和 [回归记录](previews/V6_9_4/regression.txt)。门两侧的旧窗与平面不符，**是否改成砖墙要等用户决定**，见待核 P45。南平台东端按用户决定没有护栏。下文的 V6.9 说明仍适用，打开单体时用 `V6_9_4`。开工前先读 [AGENTS.md](AGENTS.md)。CS2 方向已由用户改定为直接导入 STREAM 整楼，在 `cs2` 分支进行。

## 从这里开始

```powershell
Set-Location -LiteralPath 'D:\zhzx\CS2-Map'
git status --short --branch
git log -3 --oneline --decorate
git log -1 -- models/blender/STREAM_V6_9.blend
Get-Content -Encoding UTF8 AGENT_HANDOFF_PLAN.md
Get-Content -Encoding UTF8 previews/V6_9/regression.txt
```

再读 [PREVIOUS_VERSIONS.md 的 V6.9 记录](PREVIOUS_VERSIONS.md)，看 [四层漫游](previews/V6_9/Walk.mp4) 和 [滑动对照](previews/V6_9/compare.html)。只读打开 [单体](models/blender/STREAM_V6_9.blend)、全校（已删，见 git 历史） 和 [构件库](models/blender/STREAM_Modules_V6_9.blend)。不要运行旧构建脚本或覆盖旧模型与报告。

## 可选方向

- **能乘坐的电梯。** 教学楼三部电梯的构件已在 Blender 拆好，轿厢、门、按钮都是单独的对象，用法见 README 教学楼一节。还没有同步到 UE5，UE 里的叫梯、选层、载人逻辑没有写，动手前先问用户。
- **饮水机。** 资产已做好，在 `models/drinking_water/`，用法见 [说明](models/drinking_water/README.md)。教学楼已放 6 台，其他楼还没有，摆放前先问用户台数和位置。
- **书本和书包。** 资产在 `models/books/`、`models/bags/`。教学楼 0.3.2 只在高三(4)班样板间摆了（摆法在 `scripts/teaching_room_0_3_2.py`：书 88 件，书包 20 个；各桌不一样、有空桌，后面地上不放包，都是用户要求）。其余教室摆之前先配图问用户哪些要摆、摆多少；挂侧钩分左右两种，背包占过道约 20 cm，一条过道只挂一侧；整层或整楼摆要用远景版。
- **楼顶农场。** 教学楼楼顶现在是教学农场，不要按卫星颜色判断。农作物在 `models/crops/`，温室在 `models/greenhouse/`，都已摆上：屋面在教学楼 0.3.1，温室在全校 0.8.13，66 垄作物在植被 0.3.10，季节 11 月下旬。平面和每垄种什么在 `scripts/roof_farm_plan.py`。改种之前配图问用户；太阳能板和空调外机没做。
- **储物柜。** 资产已做好，在 `models/lockers/`，用法见 [说明](models/lockers/README.md)。教学楼 30 间储物间已摆好蓝白柜，摆法在 `scripts/teaching_lockers_0_2_8.py`。体育馆外走道还是旧的白柜简模，换之前先配图问用户数量和位置；实景照片在仓库外 `references/储物柜/`。
- **厕所。** 通用资产包已做好，25 件，在 `models/restroom/`，一件一个文件，用法见 [说明](models/restroom/README.md)。教学楼已摆好，其他楼还没有，摆放前先问用户。教学楼、行政楼、STREAM 的蹲位有两级台阶，教学楼和 STREAM 的台面是黑色石材。
0. **植被。** 西校区地面两批和屋面都已摆好：`models/vegetation/Campus_Vegetation_0_3_11.blend`（0.3.11 只换底图；0.3.10 把教学楼屋面换成菜地；0.3.9 照片补了行政楼北面的树，地被去掉方格；0.3.7 去掉了院子草坪的方格线，0.3.8 随行政楼北面小路改了两侧地被，都还没有同步到 UE5），链接全校 0.8.14。全校出新版后照 `scripts/campus_vegetation_0_3_11.py` 换底图。用户要求保留以后修改的余地：改动用 `scripts/vegetation_edit.py` 或直接在文件里改，存成新版本，不要重跑构建脚本覆盖。方案、分区图在仓库外 `references/植被/`，做法见交接计划“植被 0.3.0”和“植被 0.2.0”。
1. **接着平台和广场往外做。** 行政楼一层隔墙和装修已在 0.2.0 做完，厕所设施和会议室椅子按用户要求先不做，二至四层缺图。食堂体育馆整栋室内已在 0.4.0 做完，厨卫设备、健身房和办公室陈设按用户要求留空。导入 CS2 前要给新材质烘焙贴图，并封住走道东端（等过街天桥）。
2. **STREAM 其余出入。** 花园照片量出北面藕红挑窗高约 7.1 m，模型是 5.1 m；架空层圆柱现在是红底白花纹（全校待核 G58、G59）。是否改要先问用户。中庭木格栅与天窗横梁、卫生间隔间、北面二至四层窗墙，依据见待核清单。藕红色铝板的颜色由用户决定保持现状，不要改。
3. **CS2。** 直接导入整楼，在 `cs2` 分支进行，原“虚构布局灰盒”已作废。CS2 与 Workshop Tools 在 `C:/Steam/steamapps/common/Counter-Strike Global Offensive`，插件目录为 `after_the_bell`。通用构件从 `models/export/V6_9` 取，先用一件已知尺寸的核对单位和轴向。
4. **校园其他楼栋。** 由用户选一栋试作。
5. **补证后修改。** STREAM [45 项](previews/V6_9_4/pending.csv)、教学楼 [68 项](previews/Teaching_0_2_7/pending.csv)待核都写明了需要的照片或图纸，没有新资料时保留现状。

## 保留已有成果

- **命名。** V6.9 全楼用 `ST_` 命名，旧名在属性「旧名」。旧检查脚本要先调用 `tidy_v6_9.legacy()`，见 [check_v6_9.py](scripts/check_v6_9.py)。
- **实景优先。** 陈设以校区教室照片和四层北廊照片为准。门牌不编房间号，照片看不清。图书馆按用户要求保持空室，不加家具和灯具。
- **V6.8.9 楼梯。** 12 组双跑梯每跑一个斜底面，扶手 0.90 m，四层护栏 1.10 m，杆件净距不大于 0.11 m。扶手样式和梯段厚度为推定。
- V6.8.6 的 209 段柱网及北廊五处主板 **6/9** 为预期结果。V6.8.4 西侧高窗属于采光试验，保持正式屋面。

## 实施与交付

- 本机 Blender 5.3.1 位于 `D:/SteamLibrary/steamapps/common/Blender/blender.exe`，命令见 [交接计划](AGENT_HANDOFF_PLAN.md) 末节。内存 16 GB，整楼进程最多同时跑两个。
- 查看得见的问题先用 [交界扫描](scripts/sweep_v6_9.py)，每层约 1 分钟。放置贴墙构件用 [stream_v6_9.py](scripts/stream_v6_9.py) 的 `Place`，切盒体用 V6.8.8 的 `Edit`，建圆管和封闭体用 V6.8.9 的 `Parts`。
- 使用「整楼」视图层、第 1 帧、米制，建筑绕 Z 轴旋转 −15°。平面像素换算见 `audit_v6_8_7.px()`，资料在 `D:/zhzx/references/`。
- 改动对象写复核属性，用差异脚本确认只有这些对象变化，再跑继承回归和图片校验。
- 保留 `maps/`、`materials/`、`models/stream_test/` 下已有未跟踪试验文件。按路径暂存，勿用 `git add .`。用户要求时再提交和推送。
