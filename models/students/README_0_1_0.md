# 中华中学雨花校区 · 秋装男生 0.1.0

[打开 Blender 模型](Zhonghua_Autumn_0_1_0.blend) · [站姿](../../previews/Student_0_1_0/front.png) · [上身](../../previews/Student_0_1_0/detail.png) · [侧面](../../previews/Student_0_1_0/side.png) · [背面](../../previews/Student_0_1_0/back.png) · [参考姿势](../../previews/Student_0_1_0/bind.png) · [屈肘抬腿](../../previews/Student_0_1_0/test.png) · [检查记录](../../previews/Student_0_1_0/check.txt)

在 Blender 5.3.1 中建模。角色高约 1.83 m，面向 −Y，原点在地面。打开时是自然站姿。右上角大纲里选中第 04 集合下的骨架，按 Shift + Alt + Z 或使用视口右上角的“显示叠加层”按钮打开叠加层，切换到姿态模式即可操作。要查看绑定姿势，在骨架数据属性里切换到静置位置。第 05 集合只用于预览。

## 外观依据

- 仓库外 `D:/zhzx/references/食堂体育馆/来源索引.md` 收录的[中华美食节](https://www.xiaohongshu.com/explore/6ae440df0000000027031956)，2026-10-30 发布，拍摄日期不详。rs02 的 13.6 秒看正面，rs03 的 19 秒看袖子和后背。采用白身、酒红袖、双白条、条纹领和袖口、深蓝裤。校方[校服采购公告](https://www.njzhzx.net/3g/show.asp?d=8088&m=1)仅用于核对夏秋冬装分类。
- 造型为虚构短发男生，脸、发型、鞋是原创。胸前小字按“中华中学”近似制作，字体、扣件、口袋、褶皱、色值和尺寸未核实。没有照搬照片中的个人形象。

## 骨架和检查

仅从本机 `D:/UEProjects/ZhonghuaCampus/Content/Characters/Mannequins/Meshes/` 下的 SKM_Manny_Simple.uasset 读取 89 根骨骼的父子关系和局部参考变换，与 SK_Mannequin.uasset 核对同名骨的父级。没有复制小白人的网格、材质或动画。参考变换存入各骨骼自定义属性，单位为厘米。转到 Blender 时反转 Y 轴，并将长骨的局部 ±X 换成 Blender 骨长方向。只使用 Simple 骨集，未添加完整版的额外修正骨。

服装、头发、五官和鞋为独立网格。按关节位置分配顶点组，使用骨架修改器。手指可独立旋转。采用正向运动学，保留原有 IK 骨名，未设 IK 约束、面部控制器、布料模拟或动画片段。预览使用程序材质，未展开游戏贴图 UV。只核对了所示姿势，极端姿势可能穿插。未做引擎导入和动画兼容测试。

回读检查用 [检查脚本](../../scripts/check_student_0_1_0.py)。在仓库根目录执行下列命令。末尾加 `render` 会重新渲染预览。检查需要上述本机工程作为对照，打开成品不需要 UE。首次建模的[脚本](../../scripts/student_0_1_0.py)使用本机楷体，参数 `-- build` 会写入同名成品，重建前请另存。

```powershell
& 'D:/SteamLibrary/steamapps/common/Blender/blender.exe' -b --factory-startup --disable-autoexec --python-exit-code 1 -P scripts/check_student_0_1_0.py --
```
