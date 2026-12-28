# 植被资产包

**每种植物的说明见 [plants/植物说明.md](plants/植物说明.md)**（尺寸、面数、照片依据、哪些没核实）· [预览](../../previews/Vegetation_Assets/) · [全部一览](../../previews/Vegetation_Assets/Overview.jpg) · 组合示意 [院子](../../previews/Vegetation_Assets/Scene_Bed.jpg)、[步道](../../previews/Vegetation_Assets/Scene_Path.jpg)、[花园](../../previews/Vegetation_Assets/Scene_Garden.jpg)、[草坪](../../previews/Vegetation_Assets/Scene_Lawns.jpg) · [检查记录](../../previews/Vegetation_Assets/check.txt)

72 种植被和配件，一种一个 `.blend`，放在 [plants](plants/)，最大 5.4 MB，合计约 156 MB。每个文件有近景 LOD0 和远景 LOD1，贴图内嵌，可以单独拿走。2026-12-27 按用户要求从原来的一个大文件（102 MB）拆开，原有 57 种的模型、贴图和说明没有改；同时新做 15 种，照片里圈出的位置在仓库外 `references/植被/` 图 9 至图 18。西校区已用它们摆好，见 [Campus_Vegetation_0_3_0.blend](Campus_Vegetation_0_3_0.blend)，它链接这里的文件，改名或移动会断链。树和部分观赏草、水生植物用 [PolyPlant](https://github.com/henry-luo/polyplant) 生成（MIT，版本固定在 `3eb0eff`，许可在 [licenses](licenses/)），其余由脚本自建。

**树种都没有核实。** 名称按照片里的样子起，“广场树”按榉树、“羽叶树”按黄连木、“粉花树”按樱花生成。银杏、香樟、芭蕉是照片里比较像的，也没有近照确认。高度和直径按照片目测，没有实测。

## 用法

- **Blender。** 把本文件夹（`models/vegetation`）加进资产库，资产浏览器会列出全部植物，按乔木、灌木、绿篱、地被、观赏草、草坪、垂枝、爬藤、盆栽、屋顶、配件、水生分类，直接拖用。也可以在「文件 > 关联」里选某个 `.blend` 的 `ZB_名称_LOD0` 或 `ZB_名称_LOD1` 集合。
- **打开单个文件。** 直接看到近景版；远景版在同一位置，默认在视图层里关掉。
- **其他软件。** 用 `glb/` 里的文件，贴图已内嵌。清单在 [index.json](index.json)。
- **原点。** 在地面中心，Z 向上，米制。绿篱圆头的原点在接缝处，向 +X 伸出；弧段的圆心在 −Y 方向 2 m。
- **绿篱拼接。** 直段沿 X 每 1 m 接一段，两端用圆头收口。直段和弧段两端是敞开的，不能单独露出端面。
- **冬态。** 树的枝干和叶是两个对象，藏起「叶」就是落叶后的样子。
- **花。** 白花拱枝、连翘、紫花丛、紫荆、桃的花、叶、枝是分开的对象，名字以“花”“叶”“枝”或“枝干”结尾。花和叶都藏起来就是深秋的枝条。紫荆和桃先开花后长叶，所以叶子默认藏着；GLB 里叶子也在，导入后要自己藏。
- **睡莲。** 原点在水面，三株拼成约 1.5 m 的一片。
- **果实。** 黄果树的果实是单独的对象，名字以“果”结尾，藏起来就是没结果的样子。
- **共用树皮。** 新补的树和灌木借用香樟、操场绿荫树、银杏和大叶丛的树皮贴图，苏铁除外。
- **刷白。** 两版银杏和两种操场绿荫树的刷白是单独的对象，名字以“刷白”结尾，藏起来就是没刷白的树。
- **挂在墙上的。** 垂枝花槽的原点在花槽外沿，X 沿墙，−Y 朝外，枝条垂到原点以下约 0.9 m；爬藤的墙面是 Y = 0，−Y 朝外，原点在藤根。
- **树撑和绑带。** 和树放在同一个原点。绑带按香樟的主干做，套别的树先缩放。
- **草坪混铺。** 稀疏、落叶两种的边缘和“草坪 1m”一样，掺着铺，再随机转 90 度，才不会看出重复。长草、半黄、厚落叶、圆叶各自成片铺。
- **草坪和屋顶。** LOD0 每平方米约 900 到 1,900 面，只铺在近处；大面积用 LOD1（2 面）。
- **观赏草 LOD1** 是三片交叉卡片，正反各一层，明暗已烘进贴图。

## 没做

- 丝兰、宽叶地被只有模糊航拍（dy01），紫花丛看不清花形和叶形，外形都是推定，有近照后要重做。
- 树的远景版枝条简化过，部分叶片离枝条有几十厘米，只能放远处；近处用 LOD0。
- 睡莲照片里种在水下的方盆里，盆没有做。
- “地被 黄花1m”现在没有照片能对上，摆放前要先核实。
- 南院几棵树的刷白没有补，第一批资产保持原样。
- 爬藤在照片（dy02）里是从墙上垂下来的一小片，资产做成从地面往上爬的一片，摆放时按实景裁剪或改形。
- 银杏的叶子比 2022 年照片密，那时刚种下。
- 没有导入 CS2，没有引擎测试，没有碰撞体。
- 粉花树是开花、无叶的早春样子，红枫是红叶的样子，银杏和操场绿荫树各有绿叶、秋色两版，乌桕是秋天红叶，黄果树挂果，杜鹃、草花和新做的白花拱枝、连翘、紫荆、桃、紫花丛、睡莲是开花的样子，蒲苇带穗，其余是夏季。同一场景里要不要统一季节，等用户决定。

## 重建

树种参数在 [recipes.json](recipes.json)，自建部分的参数在 `scripts/vegetation_assets.py` 和 `scripts/vegetation_extra.py`，每种都写成单独的文件，不影响别的植物。需要 Node 22 以上和 Blender 5.3，在仓库根目录执行。

```powershell
$blender = 'D:/SteamLibrary/steamapps/common/Blender/blender.exe'
$flags = @('--factory-startup','--disable-autoexec','--python-exit-code','1')
$tmp = "$env:TEMP/vegetation"
git clone https://github.com/henry-luo/polyplant.git "$tmp/polyplant"
git -C "$tmp/polyplant" checkout 3eb0effa8c6967dae99aa723a4ae97fae6b5673a
node scripts/vegetation_polyplant.mjs "$tmp/polyplant" "$tmp/raw"
& $blender -b @flags -P scripts/vegetation_assets.py -- "$tmp/raw"      # 前 57 种；后面加名称就只写那几种
& $blender -b @flags -P scripts/vegetation_extra.py -- "$tmp/raw"       # 后 15 种，同样可以加名称
& $blender -b @flags -P scripts/check_vegetation_assets.py
& $blender -b @flags -P scripts/preview_vegetation_assets.py -- previews/Vegetation_Assets
python scripts/vegetation_doc.py
```
