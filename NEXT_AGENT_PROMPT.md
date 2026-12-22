# STREAM V6.8.9 之后的接力提示词

请接手中华中学雨花校区 STREAM 学习中心的 Blender 模型。V6.8.7 盘点出的可修项已在 V6.8.9 处理完，第 3 阶段「四层扩展」只剩缺资料的待核项。**下一步方向须先向用户确认，不要自行开工。** 用中文汇报。

## 从这里开始

```powershell
Set-Location -LiteralPath 'D:\zhzx\CS2-Map'
git status --short --branch
git log -3 --oneline --decorate
git log -1 -- models/blender/STREAM_V6_8_9.blend
Get-Content -Encoding UTF8 AGENT_HANDOFF_PLAN.md
Get-Content -Encoding UTF8 previews/V6_8_9/regression.txt
```

再读 [README 的 V6.8.9 记录](README.md) 和 [滑动对照](previews/V6_8_9/compare.html)。只读打开 [单体](models/blender/STREAM_V6_8_9.blend) 和 [全校](models/blender/Zhonghua_Yuhua_V6_8_9.blend)，构件库沿用 [V6.8.1](models/blender/STREAM_Modules_V6_8_1.blend)。不要运行旧构建脚本或覆盖旧模型与报告。

## 可选方向

1. **CS2 灰盒。** 用户已问过能否开始，评估结论是可以先做灰盒，不能直接导入整楼。布局用虚构平面，不照搬真实校区。CS2 与 Workshop Tools 在 `C:/Steam/steamapps/common/Counter-Strike Global Offensive`，插件目录为 `after_the_bell`。
2. **通用资产整理。** 命名、贴图烘焙、面数和远景模型，见交接计划第 4 阶段。
3. **补证后修改。** 楼梯间扶手样式、4 段顶层柱顶、东山墙 D167、大阶梯梯下、图书馆饰面。都需要现场照片或剖面，没有新资料时保留现状。

## 保留已有成果

- V6.8.9：12 组双跑梯每跑一个斜底面，踏步和平台贴墙，扶手 0.90 m，四层护栏 1.10 m，杆件净距不大于 0.11 m。首层四个梯间的首跑旁有隔墙，墙内侧是未建的地下层梯段。扶手样式、梯段厚度为推定。
- V6.8.9 复核：V6.8.7 的 11 处门套透光缝是测法误报，复测门缝时只跳过门扇和闭门器，不要跳过止口和填缝条。柱 (19.68, 20.70) m 在管井内，不用延长。
- V6.8.8：图书馆为一间连通的空室，净高 3.491 m，南门为 D35，内室门为 D36。用户要求只做空间，未经确认不要加家具和灯具。
- V6.8.7：双跑梯首跑位置与二、三层平面「上」标注一致。全校版西区办公长廊桥面板截至西山墙内饰面（x = 0.21 m）。
- V6.8.6 的 209 段柱网及北廊五处主板 **6/9** 为预期结果。V6.8.4 西侧高窗属于采光试验，保持正式屋面。

## 实施与交付

- 本机 Blender 5.3.1 位于 `D:/SteamLibrary/steamapps/common/Blender/blender.exe`，命令见 [交接计划](AGENT_HANDOFF_PLAN.md) 末节。内存 16 GB，整楼回归最多同时跑两个进程。
- 切盒体用 [V6.8.8](scripts/stream_v6_8_8.py) 的 `Edit`，建斜面、圆管和封闭体用 [V6.8.9](scripts/stream_v6_8_9.py) 的 `Parts`。大量射线用 [V6.8.9 检查](scripts/audit_v6_8_9.py) 的 `Near`，只取附近几何建树，比整楼射线快十倍以上。
- 使用「整楼」视图层、第 1 帧、米制，建筑绕 Z 轴旋转 −15°。平面像素换算见 `audit_v6_8_7.px()`，资料在 `D:/zhzx/references/`。
- 增量生成单体和全校两份模型，改动对象写复核属性，用差异脚本确认只有这些对象变化。再跑继承回归和图片校验。
- 保留 `maps/`、`materials/`、`models/stream_test/` 下已有未跟踪试验文件。按路径暂存，勿用 `git add .`。用户要求时再提交和推送。
