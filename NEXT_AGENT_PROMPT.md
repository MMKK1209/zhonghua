# STREAM V6.8.7 接力提示词

请接手中华中学雨花校区 STREAM 学习中心的 Blender 模型，继续第 3 阶段「四层扩展」收尾。用户已确认 **V6.8.7 先复核一至四层全部楼梯、门洞和结构交界**。请直接开始盘点，先给出可复现的检查结果，再修复证据充分的问题。用中文汇报。

## 从这里开始

在 PowerShell 中执行以下只读检查，先确认工作区和模型版本。

```powershell
Set-Location -LiteralPath 'D:\zhzx\CS2-Map'
git status --short --branch
git log -3 --oneline --decorate
git log -1 -- models/blender/STREAM_V6_8_6.blend
Get-Content -Encoding UTF8 AGENT_HANDOFF_PLAN.md
Get-Content -Encoding UTF8 previews/V6_8_6/regression.txt
```

再读 [README 的 V6.8.6 记录](README.md) 和 [北廊对照图](previews/V6_8_6/compare.html)。模型基线为已推送到 `MMKK1209/zhonghua` 的 `main` 提交 `488ced3`。若已有后续改动，先核对哪些任务已完成，保留现场工作。只读打开 [单体](models/blender/STREAM_V6_8_6.blend) 和 [全校](models/blender/Zhonghua_Yuhua_V6_8_6.blend)，构件库沿用 [V6.8.1](models/blender/STREAM_Modules_V6_8_1.blend)。不要运行旧构建脚本或覆盖旧模型与报告。

## 先复测三处，再查完整栋

1. **首层大阶梯下**。参考 [旧探测脚本](scripts/audit_v6_8_2.py) 的 `probes()`，分别探测 C2 封闭面和原梯体。旧记录 3 个位置 × 4 个高度均命中梯体。对照斜墙图示门位与东侧直墙旧洞，记录实际净空和阻挡物。缺可靠剖面时保留封闭，勿直接凿通。
2. **首层东山墙 D167**。复测同一脚本中的 24 个外侧采样点，拆分灰砖、窗框、窄窗和窗台对门洞的影响。没有东侧近照或详图时保留外壳，标明冲突范围和缺少的证据。
3. **四层柱顶**。从 [柱段清单](previews/V6_8_5/columns.csv) 中的 50 段 `roof_zone` 入手。原检查只看上方有无覆盖。逐段测到梁、屋面、天窗边框和吊顶的间隙或穿入深度，区分外露断口与隐蔽接触。不要把饰面当支承或批量延长柱子。
4. **逐层查漏**。列出所有梯段、平台、门洞和主要交界，按楼层核对总数、已查数和遗漏。查踏步连续性、平台衔接、梯下和头顶净空、栏杆收口。查门套、门头、门槛、洞口两侧和门扇开合扫过的空间，区分门扇正常闭合与固定构件遮挡。查柱、墙、梁、楼板、桥、回廊、吊顶和屋面连接。包围盒相交只作初筛，疑点用实际网格、射线或剖切近景确认。

## 保留已有成果

- V6.8.5 已移除三层中庭东侧多余断柱并补地坪。V6.8.6 已完成五处北廊板边柱复核。保留 209 段柱网及五处主板 **6/9** 的预期结果。主板、斜桥、白色封边分开计，勿为达到 9/9 扩板或删柱。复查 37 个接头和金属、玻璃侵入柱芯的三角面数为零。
- V6.8.4 的西侧高窗属于采光试验。保持正式屋面，不将试验窗或展示补光写回模型。侧窗补证、分室设备、其他楼栋细化、引擎验证留待后续。
- 本轮只确认模型几何。推定构造写明依据和不确定性，不能用 Blender 检查代替实际结构验算或引擎通行测试。

## 实施与交付

- 本机 Blender 5.3.1 位于 `D:/SteamLibrary/steamapps/common/Blender/blender.exe`。后台启动参数见 [交接计划](AGENT_HANDOFF_PLAN.md) 末节，改用本轮新脚本。复用 [上一版构建入口](scripts/stream_v6_8_6.py) 的 `read(stem, version)`、`path`、`local` 和 [坐标变换](scripts/stream_v6.py) 的 `world`。使用「整楼」视图层、第 1 帧、米制，注意建筑绕 Z 轴旋转了 −15°。
- 本地资料在 `D:/zhzx/references/`。先读 `STREAM_V2.md`。一至四层依次看 `zhzx_yuhua_stream.jpg`、`stream_68.jpg`、`stream_69.jpg`、`stream_70.jpg`。剖透视、轴测、剖面模型、屋面分别看 `stream_41.jpg`、`stream_46.jpg`、`stream_59.jpg`、`stream_60.jpg`。
- 先写 `scripts/audit_v6_8_7.py` 读取两份基线，结果放入 `previews/V6_8_7/`。逐项记录楼层、对象编号、局部坐标、测量值与单位、证据、结论、修前修后差异和待补资料。区分正常、已确认错误、待核和未查。若证据不足，交付检查结果并说明保留原因。
- 确认有问题时，用 `scripts/stream_v6_8_7.py` 增量生成 `STREAM_V6_8_7.blend` 和 `Zhonghua_Yuhua_V6_8_7.blend`，同步处理两份文件中的 STREAM。另存后重新打开，比对几何、变换、UV、材质、贴图和非目标变动。
- 参考 [门头专项](scripts/audit_v6_8_3.py)、[柱网与东侧转角](scripts/audit_v6_8_5.py)、[北廊接头](scripts/audit_v6_8_6.py) 和 [通用回归](scripts/check_v6_8_6.py)。保留适用的历史检查，另做本轮专项，不照搬旧版变更名单。对修复项生成同机位前后对照并验证图片。更新 README 和交接计划，汇报覆盖数量、已修项、未决项、未运行检查及下一步。
- 保留 `maps/`、`materials/`、`models/stream_test/` 下已有未跟踪试验文件。按路径暂存本轮成果，勿用 `git add .`。完成后记录本地提交，用户另行要求推送时再推送。
