# STREAM V6.8.9 接力提示词

请接手中华中学雨花校区 STREAM 学习中心的 Blender 模型，继续第 3 阶段「四层扩展」收尾。V6.8.7 已完成一至四层楼梯、门洞和结构交界盘点，并按平面修正 12 组双跑梯。V6.8.8 建出二层东北角图书馆的内部空间。**下一批 V6.8.9 的范围是建议，开始建模前先向用户确认。** 用中文汇报。

## 从这里开始

在 PowerShell 中执行以下只读检查，先确认工作区和模型版本。

```powershell
Set-Location -LiteralPath 'D:\zhzx\CS2-Map'
git status --short --branch
git log -3 --oneline --decorate
git log -1 -- models/blender/STREAM_V6_8_8.blend
Get-Content -Encoding UTF8 AGENT_HANDOFF_PLAN.md
Get-Content -Encoding UTF8 previews/V6_8_8/regression.txt
```

再读 [README 的 V6.8.8 和 V6.8.7 记录](README.md) 和 [楼梯对照图](previews/V6_8_7/compare.html)。V6.8.7 与 V6.8.8 已推送到 `MMKK1209/zhonghua` 的 `main`；后续版本仍须用户要求时再推送。只读打开 [单体](models/blender/STREAM_V6_8_8.blend) 和 [全校](models/blender/Zhonghua_Yuhua_V6_8_8.blend)，构件库沿用 [V6.8.1](models/blender/STREAM_Modules_V6_8_1.blend)。不要运行旧构建脚本或覆盖旧模型与报告。

## 建议的 V6.8.9 范围

1. **楼梯细部。** 12 组双跑梯的梯段先后、平台接墙和平台净高已修正。仍缺扶手、梯井栏杆和四层洞口护栏；梯段侧边离墙 49–200 mm。按平面的梯井线建扶手和栏杆。若收窄侧缝，要同时改上层楼板洞口边，不能让加宽的踏步插进楼板。一层平面中北梯、东梯首跑旁的隔墙和西梯西墙外门在模型中缺失，先对图再定。
2. **门套透光缝。** 南入口 S11–S13、S21–S24、S31、三层斜挑厅 D312A/B 和 D107 在门套外缘 60 mm 内有穿透墙体的射线，见 [门洞记录](previews/V6_8_7/doors_6_8_7.csv) 的 `beside_open`、`above_open`。逐处近景确认缝宽，再决定补框或延长窗框。D107 为 V6.8.3 已记录的转角墙。
3. **顶层柱头。** 西侧 (19.68, 20.70) m 一段柱顶三面无吊顶，上方 2.6 m 才到屋面；4 段柱顶部分伸出天窗采光井下口。先找梁位或剖面，不要批量延长柱子，不要把饰面当支承。
4. **保留项。** 首层大阶梯梯下、东山墙 D167 外壳与开向仍缺剖面或东侧近照，复测后保留。D167 若按平面改为向外开，可去掉东梯首层平台在门宽内抬高的底面。

## 保留已有成果

- V6.8.8：图书馆为一间连通的空室，净高 3.491 m，南门为 D35，内室门为 D36。用户要求只做空间，未经确认不要加家具和灯具。没有室内照片，材质与高度为推定。
- V6.8.7：12 组双跑梯首跑位置与二、三层平面「上」标注一致；平台外缘空隙为 0，平台净高 3.25–6.05 m；首层西梯隔墙为阶梯形墙顶；全校版西区办公长廊桥面板截至西山墙内饰面（x = 0.21 m）。复跑盘点时这些结论应保持。
- V6.8.6 的 209 段柱网及北廊五处主板 **6/9** 为预期结果。主板、斜桥、白色封边分开计。V6.8.4 西侧高窗属于采光试验，保持正式屋面。
- 本轮只确认模型几何。推定构造写明依据和不确定性，不能用 Blender 检查代替结构验算或引擎通行测试。

## 实施与交付

- 本机 Blender 5.3.1 位于 `D:/SteamLibrary/steamapps/common/Blender/blender.exe`，命令见 [交接计划](AGENT_HANDOFF_PLAN.md) 末节。复用 [V6.8.7 构建](scripts/stream_v6_8_7.py) 的 `Boxes`（盒体切割、按边外推 UV）和 [盘点](scripts/audit_v6_8_7.py) 的 `Scene.cast`、`components`。使用「整楼」视图层、第 1 帧、米制，建筑绕 Z 轴旋转 −15°，校园西区与 STREAM 不平行。
- 射线起点若落在实体内，会先碰到背面，盘点用面朝向判「埋入」。跳过对象后再前进 0.1 mm 会漏掉共面面，需要时临时隐藏对象。全校文件中室外地坪与单体不同，比对时按 V6.8.7 的 `comparable()` 处理。
- 本地资料在 `D:/zhzx/references/`。一至四层平面依次为 `zhzx_yuhua_stream.jpg`、`stream_68.jpg`、`stream_69.jpg`、`stream_70.jpg`，像素换算见 `audit_v6_8_7.px()`。
- 新建 `scripts/audit_v6_8_9.py`、`scripts/stream_v6_8_9.py` 等，输出到 `previews/V6_8_9/`。增量生成两份 V6.8.9 模型，改动对象加「V6.8.9 复核」属性，用差异脚本确认只有这些对象变化、单体与全校一致，再跑继承回归和图片校验。
- 保留 `maps/`、`materials/`、`models/stream_test/` 下已有未跟踪试验文件。按路径暂存，勿用 `git add .`。完成后本地提交，用户另行要求时再推送。
