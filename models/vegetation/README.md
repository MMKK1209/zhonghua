# 植被资产包

[Vegetation_Assets.blend](Vegetation_Assets.blend) · [预览](../../previews/Vegetation_Assets/) · 组合示意 [院子](../../previews/Vegetation_Assets/Scene_Bed.jpg)、[步道](../../previews/Vegetation_Assets/Scene_Path.jpg)、[花园](../../previews/Vegetation_Assets/Scene_Garden.jpg)、[草坪](../../previews/Vegetation_Assets/Scene_Lawns.jpg) · [全部一览](../../previews/Vegetation_Assets/Overview.jpg) · [检查记录](../../previews/Vegetation_Assets/check.txt)

57 项植被和配件，每项有近景 LOD0 和远景 LOD1。2026-12-25 先做 20 项，12-26 从操场、食堂和 STREAM 北花园的照片补了 18 项，同一天重看全部照片又补了 13 种，12-27 加了 6 种草坪。原有各项的模型没有改，只更正了“地被 黄花1m”的依据。只是资产，还没有摆进单体和全校模型。树和观赏草用 [PolyPlant](https://github.com/henry-luo/polyplant) 生成（MIT，版本固定在 `3eb0eff`，许可在 [licenses](licenses/)），其余由脚本自建。

**树种都没有核实。** 名称按照片里的样子起，“广场树”按榉树、“羽叶树”按黄连木、“粉花树”按樱花生成。银杏、香樟、芭蕉是照片里比较像的，也没有近照确认。高度和直径按照片目测，没有实测。

## 清单

尺寸为 LOD0 的宽 × 深 × 高，单位米。三角面为 LOD0 / LOD1。

| 资产 | 来源 | 尺寸 | 三角面 | 照片依据 | 未核实 |
| --- | --- | --- | --- | --- | --- |
| [乔木 广场树A](../../previews/Vegetation_Assets/Tree_Plaza_A.jpg) | PolyPlant | 6.0 × 5.7 × 8.50 | 28,713 / 4,686 | STREAM 南广场实景里的六棵树、jx14 路边行道树 | 按榉树生成，树种和树高没有核实 |
| [乔木 广场树B](../../previews/Vegetation_Assets/Tree_Plaza_B.jpg) | PolyPlant | 5.6 × 5.9 × 7.80 | 26,368 / 4,312 | 同广场树A，换一个形状避免重复 | 按榉树生成，树种和树高没有核实 |
| [乔木 羽叶树](../../previews/Vegetation_Assets/Tree_Pinnate.jpg) | PolyPlant | 6.0 × 6.7 × 6.80 | 25,421 / 4,188 | jx02 南院带支撑的羽状叶树 | 按黄连木生成，也可能是栾树或无患子 |
| [乔木 粉花树](../../previews/Vegetation_Assets/Tree_PinkBlossom.jpg) | PolyPlant | 4.2 × 4.0 × 4.50 | 33,293 / 5,474 | jx04 院子里的粉花树 | 按樱花生成，也可能是梅或海棠 |
| [乔木 红枫](../../previews/Vegetation_Assets/Tree_RedMaple.jpg) | PolyPlant | 4.5 × 3.2 × 3.60 | 33,063 / 5,376 | jx32 南院红叶小树 | 树高没有核实 |
| [乔木 低分枝树](../../previews/Vegetation_Assets/Tree_LowBranch.jpg) | PolyPlant | 5.6 × 4.9 × 5.00 | 27,306 / 4,472 | jx24 北院、jx02 左侧低分枝落叶树 | 照片里都已落叶，叶形为推定；藏起叶子即冬态 |
| [观赏草 芒草](../../previews/Vegetation_Assets/Grass_Miscanthus.jpg) | PolyPlant | 1.5 × 1.6 × 1.48 | 9,300 / 12 | jx02 南院高草丛 | 也可能是狼尾草类 |
| [观赏草 狼尾草](../../previews/Vegetation_Assets/Grass_Fountain.jpg) | PolyPlant | 1.1 × 1.1 × 0.86 | 11,028 / 12 | jx30 南院草丛 | 草种没有核实 |
| [观赏草 粉黛乱子草](../../previews/Vegetation_Assets/Grass_PinkMuhly.jpg) | PolyPlant | 0.7 × 0.7 × 0.56 | 11,310 / 12 | jx02 南院紫红色矮草带 | 草种没有核实 |
| [地被 条叶草](../../previews/Vegetation_Assets/Cover_Sedge.jpg) | PolyPlant | 0.6 × 0.5 × 0.37 | 8,514 / 5,346 | jx02 南院水边条形叶草丛 | 可能是鸢尾或麦冬，没有核实 |
| [乔木 银杏](../../previews/Vegetation_Assets/Tree_Ginkgo.jpg) | PolyPlant | 4.8 × 4.4 × 9.50 | 33,072 / 5,500 | ex08 食堂西北角、xhs_07 步道左上角：叶子成簇、主干笔直 | 叶形像银杏，没有近照确认 |
| [乔木 香樟](../../previews/Vegetation_Assets/Tree_Camphor.jpg) | PolyPlant | 7.7 × 8.2 × 7.50 | 34,090 / 5,504 | 560B 连桥下道路两侧常绿树 | 像香樟，没有近照确认 |
| [乔木 操场绿荫树](../../previews/Vegetation_Assets/Tree_Shade.jpg) | PolyPlant | 7.1 × 6.9 × 8.50 | 31,964 / 5,234 | xhs_07 操场西南步道（2025-05） | 按榉树生成，树种没有核实 |
| [乔木 操场绿荫树秋色](../../previews/Vegetation_Assets/Tree_Shade_Autumn.jpg) | PolyPlant | 7.1 × 6.9 × 8.50 | 31,964 / 5,234 | dy01、dy04（2024-12）、cc08、cc09（2026-11）操场西侧 | 和操场绿荫树是否同一种没有核实 |
| [灌木 大叶丛](../../previews/Vegetation_Assets/Shrub_BroadLeaf.jpg) | PolyPlant | 1.4 × 1.5 × 1.06 | 10,344 / 2,918 | xhs_07 步道左下角大叶灌木 | 树种没有核实 |
| [乔木 银杏秋色](../../previews/Vegetation_Assets/Tree_Ginkgo_Autumn.jpg) | PolyPlant | 4.8 × 4.4 × 9.50 | 33,072 / 5,500 | 食堂西北角（2026-11-26 学校视频，标注_食堂_图8） | 和绿叶版同一棵树的形状，照片里树顶叶子更少 |
| [乔木 乌桕红叶](../../previews/Vegetation_Assets/Tree_Tallow_Red.jpg) | PolyPlant | 6.4 × 7.4 × 8.00 | 29,077 / 4,778 | jx03 国际部院子（2026-11） | 按乌桕生成，没有近照确认；树高按楼层目测 |
| [乔木 枇杷](../../previews/Vegetation_Assets/Tree_Loquat.jpg) | PolyPlant | 3.9 × 4.6 × 3.60 | 29,141 / 4,788 | jx03 国际部院子左侧（2026-11） | 按枇杷生成，没有近照确认；树高目测 |
| [乔木 黄果树](../../previews/Vegetation_Assets/Tree_YellowFruit.jpg) | PolyPlant | 3.1 × 3.3 × 5.00 | 33,238 / 5,734 | jx03 国际部院子右侧结黄果的小树（2026-11） | 按木瓜海棠生成，也可能是柑橘或其他果树 |
| [乔木 垂柳](../../previews/Vegetation_Assets/Tree_Willow.jpg) | PolyPlant | 5.1 × 6.1 × 9.00 | 29,578 / 4,178 | stream_40 STREAM 北花园（2022） | 2022 年照片，现在还在不在没有核实；照片里刚种下，枝叶更少 |
| [乔木 紫薇](../../previews/Vegetation_Assets/Tree_CrapeMyrtle.jpg) | PolyPlant | 1.9 × 2.1 × 3.60 | 24,392 / 4,184 | youfang64 教学楼南院、youfang38 教学楼西侧路边（2022） | 2022 年照片，现在还在不在没有核实；没有拍到花，所以不带花 |
| [灌木 杜鹃](../../previews/Vegetation_Assets/Shrub_Azalea.jpg) | PolyPlant | 1.1 × 1.1 × 0.66 | 10,206 / 4,720 | 560B 连桥下道路左侧粉红花矮灌木（胶片，2025-05 扫描） | 像杜鹃，没有近照确认；花比照片多，不开花时换绿色地被 |
| [灌木 苏铁](../../previews/Vegetation_Assets/Shrub_Cycad.jpg) | PolyPlant | 1.5 × 1.4 × 1.00 | 9,226 / 4,628 | 560B 连桥后面平台上（胶片，2025-05 扫描） | 只在远处看到一棵，高度按栏杆目测 |
| [灌木 散枝丛](../../previews/Vegetation_Assets/Shrub_OpenStems.jpg) | PolyPlant | 1.7 × 1.6 × 2.01 | 8,376 / 2,338 | ex08 食堂西北角银杏下面（2022） | 2022 年照片，现在还在不在没有核实；像刚种下的丛生灌木 |
| [绿篱 直段1m](../../previews/Vegetation_Assets/Hedge_Straight.jpg) | 自建 | 1.2 × 1.0 × 0.83 | 3,128 / 896 | jx02 南院灰绿色绿篱 | 树种和高宽没有实测 |
| [绿篱 弧段45度](../../previews/Vegetation_Assets/Hedge_Curve45.jpg) | 自建 | 2.0 × 1.0 × 0.84 | 4,880 / 1,464 | jx02、jx30 南院弧形绿篱 | 半径 2 m 为推定，铺放时按现场边线重做 |
| [绿篱 圆头](../../previews/Vegetation_Assets/Hedge_End.jpg) | 自建 | 0.6 × 0.9 × 0.81 | 1,652 / 540 | jx02 南院绿篱端头 | 尺寸没有实测 |
| [地被 绿1m](../../previews/Vegetation_Assets/Cover_Green.jpg) | 自建 | 1.2 × 1.2 × 0.39 | 2,446 / 738 | STREAM 南广场夜景、jx14 路边矮绿带 | 高度 0.3 m 为推定 |
| [地被 黄绿1m](../../previews/Vegetation_Assets/Cover_Yellow.jpg) | 自建 | 1.2 × 1.2 × 0.39 | 2,450 / 742 | jx30、jx32 南院黄绿色地被 | 高度 0.3 m 为推定 |
| [灌木 圆球绿](../../previews/Vegetation_Assets/Shrub_Ball_Green.jpg) | 自建 | 1.3 × 1.3 × 1.12 | 7,536 / 2,204 | jx24 北院圆球灌木 | 直径没有实测 |
| [灌木 圆球金边](../../previews/Vegetation_Assets/Shrub_Ball_Variegated.jpg) | 自建 | 1.1 × 1.1 × 0.93 | 5,308 / 1,600 | jx32 南院浅色圆球灌木 | 金边叶是按颜色推定 |
| [灌木 圆冠多干](../../previews/Vegetation_Assets/Shrub_Round_MultiStem.jpg) | 自建 | 2.8 × 2.7 × 3.15 | 14,452 / 4,440 | jx02 南院窗前圆冠常绿树 | 像桂花，没有核实 |
| [乔木 造型松](../../previews/Vegetation_Assets/Tree_CloudPine.jpg) | 自建 | 3.0 × 2.5 × 3.16 | 19,888 / 3,438 | jx24 北院造型松 | 云片数量和位置为推定 |
| [草坪 1m](../../previews/Vegetation_Assets/Lawn_1m.jpg) | 自建 | 1.0 × 1.0 × 0.04 | 1,202 / 2 | jx02 南院草坪 | 草种没有核实 |
| [草坪 长草1m](../../previews/Vegetation_Assets/Lawn_Long_1m.jpg) | 自建 | 1.1 × 1.1 × 0.13 | 1,922 / 2 | jx34 南院水池边（2024-12）、xhs_07 步道左侧（2025-05）没修剪的草 | 草种没有核实；草高 7–13 cm 为目测 |
| [草坪 半黄1m](../../previews/Vegetation_Assets/Lawn_Yellowing_1m.jpg) | 自建 | 1.0 × 1.0 × 0.04 | 1,202 / 2 | dy01、dy02、dy04 器械区和跑道西侧草地（2024-12） | 只有航拍，黄绿比例为目测 |
| [草坪 稀疏1m](../../previews/Vegetation_Assets/Lawn_Worn_1m.jpg) | 自建 | 1.0 × 1.1 × 0.04 | 958 / 2 | xhs_07 操场西南树下（2025-05）、stream_40 北花园（2022）露土的草地 | 露土的位置和大小为推定；和普通草坪混铺 |
| [草坪 落叶1m](../../previews/Vegetation_Assets/Lawn_Leaves_1m.jpg) | 自建 | 1.0 × 1.1 × 0.07 | 1,306 / 2 | jx34、jx20 南院草坪上的零星落叶（2024-12） | 落叶数量为目测；和普通草坪混铺 |
| [草坪 厚落叶1m](../../previews/Vegetation_Assets/Lawn_Litter_1m.jpg) | 自建 | 1.1 × 1.1 × 0.07 | 1,162 / 2 | dy02、dy04 器械区和步道边树下的落叶层（2024-12） | 只有航拍，叶形和厚度为推定 |
| [草坪 圆叶1m](../../previews/Vegetation_Assets/Lawn_Broadleaf_1m.jpg) | 自建 | 1.1 × 1.1 × 0.10 | 1,402 / 2 | jx03 国际部院子汀步两侧的矮草皮（2026-11） | 像马蹄金或白三叶，没有近照确认 |
| [地被 红叶1m](../../previews/Vegetation_Assets/Cover_Red.jpg) | 自建 | 1.1 × 1.1 × 0.47 | 4,946 / 1,366 | 560B 连桥下道路左侧紫红色矮灌木、dy01 器械区 | 像红花檵木，没有核实；高度 0.4 m 为推定 |
| [地被 黄花1m](../../previews/Vegetation_Assets/Cover_YellowFlower.jpg) | 自建 | 1.2 × 1.2 × 0.45 | 2,962 / 930 | 原按 jx34、cc12、xhs_07 做；放大后 jx34 改用大吴风草，后两处更像金黄色叶子 | 现在没有照片能对上这一项，摆放前要先核实 |
| [灌木 红叶丛](../../previews/Vegetation_Assets/Shrub_Red.jpg) | 自建 | 1.2 × 1.2 × 0.98 | 4,696 / 1,440 | dy01、dy04、dy10 器械区和步道边红褐色灌木 | 只有航拍，叶形看不清 |
| [绿篱 高篱1m](../../previews/Vegetation_Assets/Hedge_Tall.jpg) | 自建 | 1.2 × 1.1 × 1.50 | 2,932 / 860 | cc06 器械区后面、dy04 围栏边的高绿篱 | 高 1.4 m 按照片里的人目测 |
| [灌木 芭蕉](../../previews/Vegetation_Assets/Shrub_Banana.jpg) | 自建 | 1.6 × 1.7 × 2.27 | 800 / 274 | stream_40 STREAM 北花园草地 | 2022 年照片，现在还在不在没有核实 |
| [灌木 月季红花](../../previews/Vegetation_Assets/Shrub_RedRose.jpg) | 自建 | 0.9 × 1.0 × 1.24 | 3,084 / 1,112 | cc04 31.05 平台边（2025-11）、xhs_07 步道边 | 像月季，没有核实 |
| [爬藤 墙面](../../previews/Vegetation_Assets/Climber_Wall.jpg) | 自建 | 1.5 × 0.2 × 2.68 | 2,800 / 1,040 | dy02 行政楼墙角藤蔓 | 像爬山虎或凌霄，只有航拍 |
| [垂枝 花槽1m](../../previews/Vegetation_Assets/Trailing_Planter.jpg) | 自建 | 1.5 × 0.7 × 1.42 | 2,432 / 192 | ex01、ex02 食堂外墙花槽 | 像云南黄馨，没有核实 |
| [盆栽 圆盆](../../previews/Vegetation_Assets/Potted_Round.jpg) | 自建 | 0.8 × 0.8 × 1.00 | 1,716 / 644 | dy02 行政楼南墙根一排盆栽 | 只有航拍，盆的样式和植物看不清 |
| [屋顶 佛甲草1m](../../previews/Vegetation_Assets/Roof_Sedum.jpg) | 自建 | 1.0 × 1.0 × 0.04 | 1,202 / 2 | 2022 年航拍（微信图片 90）教学楼、行政楼屋面 | 像佛甲草，没有核实 |
| [地被 大吴风草1m](../../previews/Vegetation_Assets/Cover_Farfugium.jpg) | 自建 | 1.2 × 1.2 × 0.73 | 2,146 / 742 | jx34、jx20 南院水池边圆叶高花茎的黄花（2024-12） | 像大吴风草，没有近照确认 |
| [地被 金叶1m](../../previews/Vegetation_Assets/Cover_GoldLeaf.jpg) | 自建 | 1.2 × 1.2 × 0.52 | 3,782 / 1,242 | cc12 训练馆西侧台阶旁矮墙上（2026-05）、xhs_07 步道边（2025-05） | 像金森女贞一类的金叶灌木，没有核实；高度 0.45 m 为推定 |
| [地被 窄叶常绿1m](../../previews/Vegetation_Assets/Cover_NarrowLeaf.jpg) | 自建 | 1.3 × 1.3 × 0.73 | 2,270 / 758 | stream_40 STREAM 北花园石板路边（2022） | 2022 年照片，现在还在不在没有核实；高度约 0.6 m 为推定 |
| [地被 草花1m](../../previews/Vegetation_Assets/Cover_Bedding.jpg) | 自建 | 1.2 × 1.2 × 0.32 | 3,010 / 1,038 | IMG_7453 校门景石前紫、粉色花坛（日期未查） | 时令草花，可能已经换过；花种和高度没有核实 |
| [配件 树撑四脚](../../previews/Vegetation_Assets/Stake_Four.jpg) | 自建 | 1.3 × 1.3 × 1.58 | 256 / 128 | 560B 连桥下道路、ex08 食堂西北角 | 高度和杆径为目测 |
| [配件 树撑三脚](../../previews/Vegetation_Assets/Stake_Three.jpg) | 自建 | 1.3 × 1.5 × 1.47 | 192 / 96 | jx02 南院 | 高度和杆径为目测 |
| [配件 树干绑带](../../previews/Vegetation_Assets/Trunk_Wrap.jpg) | 自建 | 0.3 × 0.3 × 1.50 | 168 / 84 | 560B、ex08、stream_40 树干上的蓝绿色绑带 | 上下半径 0.118 和 0.145 m，按香樟做，套别的树要缩放 |

## 用法

- **Blender。** 打开文件，在资产浏览器的「当前文件」里拖用。把本文件夹加进资产库后，会按乔木、灌木、绿篱、地被、观赏草、草坪、垂枝、爬藤、盆栽、屋顶、配件分类。「陈列」集合只用来展示。
- **其他软件。** 用 `glb/` 里的文件，贴图已内嵌。清单在 [index.json](index.json)。
- **原点。** 在地面中心，Z 向上，米制。绿篱圆头的原点在接缝处，向 +X 伸出；弧段的圆心在 −Y 方向 2 m。
- **绿篱拼接。** 直段沿 X 每 1 m 接一段，两端用圆头收口。直段和弧段两端是敞开的，不能单独露出端面。
- **冬态。** 树的枝干和叶是两个对象，藏起「叶」就是落叶后的样子。
- **果实。** 黄果树的果实是单独的对象，名字以“果”结尾，藏起来就是没结果的样子。
- **共用树皮。** 新补的树和灌木借用香樟、操场绿荫树、银杏和大叶丛的树皮贴图，苏铁除外。
- **刷白。** 两版银杏和两种操场绿荫树的刷白是单独的对象，名字以“刷白”结尾，藏起来就是没刷白的树。
- **挂在墙上的。** 垂枝花槽的原点在花槽外沿，X 沿墙，−Y 朝外，枝条垂到原点以下约 0.9 m；爬藤的墙面是 Y = 0，−Y 朝外，原点在藤根。
- **树撑和绑带。** 和树放在同一个原点。绑带按香樟的主干做，套别的树先缩放。
- **草坪混铺。** 稀疏、落叶两种的边缘和“草坪 1m”一样，掺着铺，再随机转 90 度，才不会看出重复。长草、半黄、厚落叶、圆叶各自成片铺。
- **草坪和屋顶。** LOD0 每平方米约 900 到 1,900 面，只铺在近处；大面积用 LOD1（2 面）。
- **观赏草 LOD1** 是三片交叉卡片，正反各一层，明暗已烘进贴图。

## 没做

- 像丝兰的一丛和宽叶成片的地被（dy01 器械区跑道边）只有模糊航拍，没有做。
- “地被 黄花1m”现在没有照片能对上，摆放前要先核实。
- 源文件约 102 MB，GitHub 单个文件上限是 100 MiB（约 104.9 MB）。再加新植物前要先拆成两个文件。
- 南院几棵树的刷白没有补，第一批资产保持原样。
- 爬藤在照片（dy02）里是从墙上垂下来的一小片，资产做成从地面往上爬的一片，摆放时按实景裁剪或改形。
- 银杏的叶子比 2022 年照片密，那时刚种下。
- 没有导入 CS2，没有引擎测试，没有碰撞体。
- 粉花树是开花、无叶的早春样子，红枫是红叶的样子，银杏和操场绿荫树各有绿叶、秋色两版，乌桕是秋天红叶，黄果树挂果，杜鹃和草花是开花的样子，其余是夏季。同一场景里要不要统一季节，等用户决定。

## 重建

树种参数在 [recipes.json](recipes.json)，自建部分的参数在 `scripts/vegetation_assets.py`。需要 Node 22 以上和 Blender 5.3，在仓库根目录执行。

```powershell
$blender = 'D:/SteamLibrary/steamapps/common/Blender/blender.exe'
$flags = @('--factory-startup','--disable-autoexec','--python-exit-code','1')
$tmp = "$env:TEMP/vegetation"
git clone https://github.com/henry-luo/polyplant.git "$tmp/polyplant"
git -C "$tmp/polyplant" checkout 3eb0effa8c6967dae99aa723a4ae97fae6b5673a
node scripts/vegetation_polyplant.mjs "$tmp/polyplant" "$tmp/raw"
& $blender -b @flags -P scripts/vegetation_assets.py -- "$tmp/raw"
& $blender -b models/vegetation/Vegetation_Assets.blend @flags -P scripts/check_vegetation_assets.py
& $blender -b models/vegetation/Vegetation_Assets.blend @flags -P scripts/preview_vegetation_assets.py -- previews/Vegetation_Assets
```
