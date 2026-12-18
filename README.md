# 中华中学雨花校区 · 三维模型

地图模型在 `main` 分支上持续开发。该分支维护可供多个引擎复用的 Blender 源模型、贴图、预览和构建脚本。沿用米制、既有场地原点和楼层标高。单体与全校模型中的同一区域应保持一致。推测构件在对象属性中标注依据和未核实项。

## STREAM V6 · 中庭大阶梯

[单体模型](models/blender/STREAM_V6.blend) · [全校模型](models/blender/Zhonghua_Yuhua_V6.blend) · [扶手近景](previews/V6/Rail.png) · [面层近景](previews/V6/Detail.png)

![首层视角](previews/V6/Steps.png)

V6 保留 V5 梯体，替换踏面和座面，增加平台拼缝、防滑条、金属收边与扶手五金。木纹和石材贴图已打包。分格、材料和构件尺寸属于近景设计，未做现场测绘。三处相机使用 Blender 展示光。其余区域保留 V5 进度。

## 后续迭代

1. 从首层地面、墙脚和二层回廊继续，完成门窗与一间功能教室样板。用人眼高度连续检查交界位置、净空与近景材质。
2. 统一可复用构件、UV 密度、材质命名和楼层组织。同步整校版本，核对各楼层动线与可进入范围。
3. 在主要空间、开口和楼梯稳定，材质依赖完整，近景和几何复核通过后，选定一个模型提交作为分支起点。

模型成熟后，再从 `main` 上选定的提交创建 `cs2` 分支，在其中维护 Hammer、Source 2 材质、碰撞、导航和编译配置。独立游戏需要引擎工程时可以从相同模型版本另建分支。通用模型的修正在 `main` 上进行，引擎专用调整留在对应分支。

## V6 构建与复核

在仓库根目录用 Blender 5.3 执行。第一条命令会从仓库内的 V5 重新生成并覆盖两份 V6 和正式预览。手工修改后请先另存。只需渲染草图时在第一条命令末尾追加 `-- draft`。

```powershell
blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P scripts/stream_v6.py
blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P scripts/check_v6.py
```

复核覆盖本次大阶梯的 40 处面层高度、8 个对象的网格和 UV，以及两张内嵌贴图。游戏碰撞、光照与运行性能待引擎分支验证。
