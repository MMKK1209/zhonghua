# 南楼屋顶温室 0.1.1

[模型](Greenhouse_0_1_1.blend) · [外壳 GLB](Greenhouse_Shell.glb) · [渲染图](../../previews/Greenhouse/) · [检查记录](../../previews/Greenhouse/check.txt)

![温室里面](../../previews/Greenhouse/Inside.jpg)

教学楼南楼屋面西段的两跨弧顶温室，48 × 8.6 m，檐口高 3.1 m，顶高约 4.0 m。单独资产，已放进全校 0.8.13 的南楼屋面。

## 用法

米制，X 朝东，Y 朝北，原点在温室地面中心，Z = 0 是地面完成面。

- **草莓架。** 横着摆，17 排，每排三段共 6 m，走道净宽 1.15 m，东端留出门口。打开时显示远景版（约 110 万面）；要走近看，在大纲里打开「温室_草莓架_近景」，关掉「温室_草莓架_远景」。近景全开约 950 万面。两个集合都关掉就是空温室。
- **开窗。** 南北墙下排每隔一个开间有一组推拉窗，窗扇是单独的对象，沿 X 平移即可。
- **开门。** 选「WS_门_控制」，在自定义属性里改“开度”，0 关，1 全开，净宽 1.54 m。
- **放上屋顶。** 位置在 [placement.json](placement.json)：教学楼坐标 (-65.0, 13.4)，不转角，误差约 0.35 m，地面在屋面以上 0.14 m。全校 0.8.13 用的就是这个位置。
- **其他软件。** GLB 只有外壳，草莓架用 `models/crops/glb/`，位置在 `placement.json`。

## 依据

照片和视频截帧都在仓库外 `references/农场/`，见其中的来源索引；对照图是那里的 `对照_温室0.1.1.jpg`。

- [现代快报 2025-03-20 的报道](https://www.yzwb.net/news/shaonianhi/202503/t20250320_182404.html)：楼顶航拍 nc01、草莓架 nc03、推拉窗 nc09。
- 学校官方号“璀璨雨花”的小红书视频：2025-03-20“摘草莓”（nc04）、2024-05-23“揭开欢乐农场‘大棚’里的秘密”（nc05、nc06）。
- 用户 2026-12-31 定：只做单独资产；弧顶半透明、四面玻璃；里面摆满草莓架；东端做推拉门，可开。

| 部分 | 依据 | 哪些是推定 |
| --- | --- | --- |
| 长宽、24 个开间、两跨 | 航拍反算 | 误差约 0.3 m |
| 檐口 3.1 m、横档 1.7 m | 航拍和 nc04 两种量法，相差 0.2 m 以内 | 无人机镜头视角 |
| 弧顶矢高 0.85 m | 航拍里屋脊的偏移，街景 jx05 量得 0.65 至 0.8 m | 误差约 0.15 m |
| 屋脊天窗 | 航拍：每跨南坡贴着屋脊一条，两头各空一个开间 | 抬高量；做成关着的 |
| 弧顶材料 | 航拍里的反光皱纹像塑料薄膜 | 没有近照确认 |
| 上排玻璃 1 m 一格，下排隔一个开间一组白框推拉窗 | nc04、nc09、航拍北墙 | 南墙按北墙做；哪几扇开着 |
| 格构桁架、白色遮阳帘、交叉钢索、浅绿地面 | nc03 至 nc05 | 杆件粗细；中柱 8 m 一根 |
| 草莓架横着摆、四层、端盖和滴灌管 | nc03 至 nc05 | 排数和每排长度；实景里还种芹菜、生菜、番茄等 |
| 门、两端山墙 | 航拍里东端有块红垫子 | 门的位置和形式，山墙分格 |

## 0.1.1 改了什么

用户要求再考证样式。0.1.0 只看了报道的照片，有几处做错了：草莓架由沿长向四排改成横着摆；横档由 2.1 m 降到 1.7 m；上排外开小窗改成下排推拉窗；矢高由 1.1 m 降到 0.85 m；加了屋脊天窗、格构桁架、遮阳帘、端盖和滴灌管。0.1.0 只留在本地。

## 没做

遮阳帘的收放机构、墙上的控制箱、水培槽、灯、供水管、碰撞体。没有导入 UE5 或 CS2，没有在 Blender 界面里测流畅度。

## 重建

```powershell
$blender = 'D:/SteamLibrary/steamapps/common/Blender/blender.exe'
$flags = @('--factory-startup','--disable-autoexec','--python-exit-code','1')
& $blender -b @flags -P scripts/greenhouse.py            # 先要有 models/crops/assets/StrawberryRack.blend
& $blender -b @flags -P scripts/check_crops.py -- previews/Greenhouse/check.txt greenhouse
& $blender -b models/greenhouse/Greenhouse_0_1_1.blend --python-exit-code 1 -P scripts/preview_greenhouse.py -- previews/Greenhouse
```
