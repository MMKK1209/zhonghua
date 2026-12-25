# 植被资产包

[Vegetation_Assets.blend](Vegetation_Assets.blend) · [预览](../../previews/Vegetation_Assets/) · [组合示意](../../previews/Vegetation_Assets/Scene_Bed.jpg) · [检查记录](../../previews/Vegetation_Assets/check.txt)

20 项植被，每项有近景 LOD0 和远景 LOD1。只是资产，还没有摆进单体和全校模型。树和观赏草用 [PolyPlant](https://github.com/henry-luo/polyplant) 生成（MIT，版本固定在 `3eb0eff`，许可在 [licenses](licenses/)），其余由脚本自建。

**树种都没有核实。** 名称按照片里的样子起，“广场树”按榉树、“羽叶树”按黄连木、“粉花树”按樱花生成。高度和直径按照片目测，没有实测。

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

## 用法

- **Blender。** 打开文件，在资产浏览器的「当前文件」里拖用。把本文件夹加进资产库后，会按乔木、灌木、绿篱、地被、观赏草、草坪分类。「陈列」集合只用来展示。
- **其他软件。** 用 `glb/` 里的文件，贴图已内嵌。清单在 [index.json](index.json)。
- **原点。** 在地面中心，Z 向上，米制。绿篱圆头的原点在接缝处，向 +X 伸出；弧段的圆心在 −Y 方向 2 m。
- **绿篱拼接。** 直段沿 X 每 1 m 接一段，两端用圆头收口。直段和弧段两端是敞开的，不能单独露出端面。
- **冬态。** 树的枝干和叶是两个对象，藏起「叶」就是落叶后的样子。
- **草坪。** LOD0 每平方米约 1,200 面，只铺在近处；大面积用 LOD1（2 面）。
- **观赏草 LOD1** 是三片交叉卡片，正反各一层，明暗已烘进贴图。

## 没做

- 树干刷白、树撑。照片里有，需要时另做。
- 没有导入 CS2，没有引擎测试，没有碰撞体。
- 粉花树是开花、无叶的早春样子，红枫是红叶的样子，其余树是夏季。同一场景里要不要统一季节，等用户决定。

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
