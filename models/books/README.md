# 书本

[课桌上的样子](../../previews/Books/Desk.jpg) · [桌斗](../../previews/Books/Drawer.jpg) · [远景版](../../previews/Books/DeskLOD1.jpg) · [单件图](../../previews/Books/items/) · [照片角度](../../previews/Books/match/) · [检查记录](../../previews/Books/check.txt)

![课桌上摆的书](../../previews/Books/Desk.jpg)

8 种单本、7 件成组的书，一种一个 `.blend`，可以单独拿走。每件有近景 LOD0 和远景 LOD1，都是一个对象。GLB 按远近合成两个文件，在 [glb](glb/)，全部共用一张 4096 贴图。教学楼 0.3.2 的高三(4)班已摆，见 `scripts/teaching_room_0_3_2.py`。

## 单本

| 资产 | 款式 | 尺寸（宽 × 高 × 厚，mm） | 面数（近景 / 远景） |
| --- | --- | --- | --- |
| [课本](assets/Textbook.blend) | 语文、数学、英语、物理、化学、生物、历史、政治 | 210 × 297 × 10–12 | 692 / 32 |
| [厚教辅](assets/StudyGuide.blend) | 红、黄、紫 | 210 × 285 × 25 | 692 / 32 |
| [练习册](assets/Workbook.blend) | 蓝、青、绿 | 210 × 285 × 8，一角翘到 24 | 804 / 32 |
| [词典](assets/Dictionary.blend) | 红色硬壳 | 150 × 210 × 50 | 244 / 12 |
| [练习本](assets/Notebook.blend) | 蓝、牛皮 | 185 × 260 × 5 | 804 / 32 |
| [试卷](assets/ExamPapers.blend) | 一叠，带长尾夹 | A4，厚 15，一角翘起 | 1228 / 32 |
| [文件袋](assets/FileBag.blend) | 透明，里面有卷子 | 330 × 249 × 5 | 356 / 132 |
| [摊开的书](assets/OpenBook.blend) | 一款 | 412 × 286 × 11 | 564 / 56 |

## 成组

| 资产 | 用在哪里 | 占地和高（mm） | 面数（近景 / 远景） |
| --- | --- | --- | --- |
| [书堆_整齐](assets/StackNeat.blend) | 桌角 | 225 × 306 × 135 | 6992 / 320 |
| [书堆_长尾夹](assets/StackClip.blend) | 桌角 | 249 × 312 × 152 | 6416 / 256 |
| [书堆_铺卷](assets/StackSpread.blend) | 桌角，顶上的 A3 卷子会伸出去 | 325 × 439 × 111 | 6740 / 384 |
| [书堆_凌乱](assets/StackMessy.blend) | 桌角 | 273 × 327 × 141 | 7564 / 320 |
| [书堆_桌斗](assets/StackDrawer.blend) | 桌斗里，两摞 | 410 × 304 × 102 | 8560 / 384 |
| [书堆_竖放](assets/RowUpright.blend) | 桌上或桌侧，书脊朝外 | 197 × 212 × 297 | 6584 / 300 |
| [散卷和文件袋](assets/LoosePapers.blend) | 桌面 | 385 × 348 × 10 | 1124 / 260 |

## 用法

- **原点。** 米制，Z 向上。原点在底面，书头朝 +Y，书脊在 −X。竖放一排的书脊朝 −Y。
- **放桌面。** [通用课桌](../blender/Classroom_Set.md)桌面高 0.730 m，+Y 朝讲台。桌角的书堆放在桌子中心左右 0.18 m、往前 0.04 m 处。
- **放桌斗。** 桌斗底板往里抬高 4 mm。相对课桌原点放在 (0, −0.020, 0.5672)，绕 X 转 0.73°，已核对不碰桌斗。
- **大量摆放。** 用远景版，或只在近处用近景版。同一件用关联复制，共用网格。
- **换封面。** 封面都在 [贴图集](textures/Books_Atlas.jpg) 里。改 `scripts/books_tex.py` 里的颜色和文字，再重建；也可以直接换“封面(可换图)”材质的贴图。
- 文件打开时只显示一款近景，其余在大纲里打开显示。

## 依据

- **照片。** 小红书“璀璨雨花”[高三一模，加油！](https://www.xiaohongshu.com/explore/67da242c000000001c00c919)，2025-03-19 发布，本校高三教室。能直接看到：书平摞在桌角，露出白色和米黄色书页边；错开、翘角、铺散卷；蓝色长尾夹；桌斗里的两摞；桌侧竖放的书；红色厚工具书；蓝色英语练习册；透明文件袋。
- **用户决定（2026-12-31）。** 只做书本类，笔袋、水杯、奶茶、落地书架不做；封面自己设计，不照抄真实封面和出版社标志；分近景、远景两档；这次只做资产，不摆进楼里。
- **推定。** 全部尺寸（按常见大 16 开和 A4 估计）；科目、封面和题目版式；词典的硬壳；练习册的青、绿两款；文件袋的拉链；每堆里有哪些书。

截图、来源和照片对照图在仓库外 `references/书本/`。对照图的机位是目测的，没有反算。每个对象的“依据”“可信度”“未核实”写在属性里。

## 已知情况

- 试卷和内页只有示意的横条，没有真内容。
- 书堆里转了 180° 的书，书脊上的字是倒的，和实际混放一样。
- 竖放一排的左端是直立的词典，没有做书立和筐。
- 远景版书堆里的书之间最多穿插 2.3 mm，近景版不超过 0.8 mm。
- 没有碰撞体，没有导入 UE5 或 CS2，没有引擎测试。

## 重建

```powershell
$blender = 'D:/SteamLibrary/steamapps/common/Blender/blender.exe'
$flags = @('-b','--factory-startup','--disable-autoexec','--python-exit-code','1','-P')
python scripts/books_tex.py
& $blender @flags scripts/books.py
& $blender @flags scripts/check_books.py -- log
```

贴图脚本要用装了 Pillow 的系统 Python。`-- save` 只写模型，`-- shots StackNeat Desk` 只出指定的图。重建会覆盖同名文件，手工改过的先另存。构建脚本用到 `restroom_set.py` 和 `classroom_set.py` 的函数。
