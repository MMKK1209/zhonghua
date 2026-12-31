# 中华中学雨花校区 · 秋装男生写实版 0.2.0

[Blender 模型](Zhonghua_Autumn_0_2_0.blend) · [同机位对照](../../previews/Student_0_2_0/compare.html) · [面部](../../previews/Student_0_2_0/portrait.png) · [站姿](../../previews/Student_0_2_0/front.png) · [动作检查](../../previews/Student_0_2_0/test.png) · [回读记录](../../previews/Student_0_2_0/check.txt)

用 Blender 5.3.1 打开，人物高约 1.82 m，面向 −Y，原点在地面。文件内嵌五张贴图，无需安装 MPFB 或启动 UE。默认自然站姿，在大纲中选择第 04 集合下的骨架，打开视口叠加层即可进入姿态模式。骨架属性中可切换静置位置。第 05 集合只用于打光和预览。

## 造型与来源

- 基于本地保留的 [0.1.0](README_0_1_0.md)，保留秋装、鞋和 Manny Simple 的 89 根骨骼。衣身、衣袖及长裤重新加密，调整腰、肘、膝和裤脚的褶皱。虚构人物，未使用学生人脸。
- 秋装沿用 [中华美食节](https://www.xiaohongshu.com/explore/6ae440df0000000027031956) 实景，见仓库外 references/食堂体育馆/ 的 rs02、rs03，2026-10-30 发布，实际拍摄日期不明。左胸校名字体、衣物尺寸、暗扣、口袋和鞋是推定造型。
- [MPFB 固定版本](https://github.com/makehumancommunity/mpfb2/tree/33c2ef9af463d4e3c245026dfb5e27902584102c) 的 base.obj、形态和手指权重数据按 [CC0](https://github.com/makehumancommunity/mpfb2/blob/master/LICENSE.ASSETS.md) 使用。采用头颈、手部和相应 UV，调节年龄、眼形、鼻形和嘴角。手掌匹配腕骨和掌指关节，指节独立重定位。
- [MakeHuman 系统资产](https://static.makehumancommunity.org/assets/assetpacks/makehuman_system_assets.html) 中的 young_asian_male、high-poly 眼球、brown、eyebrow012、eyelashes01 和 short02 均为 CC0。贴图包含皮肤、虹膜、眉、睫毛和发片。额前、鬓角和发顶另做发丝。仅使用素材数据。
- 仓库外 D:/zhzx/references/学生/ 下保存两个参考包 mpfb2.zip 和 system.zip。原始下载为 [MPFB 仓库](https://codeload.github.com/makehumancommunity/mpfb2/zip/33c2ef9af463d4e3c245026dfb5e27902584102c) 和 [官方 CC0 资产包](https://files.makehumancommunity.org/asset_packs/makehuman_system_assets/makehuman_system_assets_cc0.zip)。重新下载前者时需把包内首层目录改为 mpfb2-master，或修改脚本里的路径前缀。

## 检查与范围

[增量构建](../../scripts/student_0_2_0.py) 读取旧模型和参考包，传入 -- build 会写入 0.2.0，请先另存有手动改动的成品。[回读脚本](../../scripts/check_student_0_2_0.py) 需要本机 0.1.0 和 ZhonghuaCampus 工程中的 Manny 参考骨架。仓库根目录下执行以下命令，末尾加 render 会重新渲染预览。

```powershell
& 'D:/SteamLibrary/steamapps/common/Blender/blender.exe' -b --factory-startup --disable-autoexec --python-exit-code 1 -P scripts/check_student_0_2_0.py --
```

实际检查自然站姿、参考姿势和左侧屈肘抬腿。发丝使用高密度网格，面部表情固定。衣褶为静态造型，没有布料模拟。没有做极端姿势全范围碰撞、游戏减面、LOD、UE 导入或动画兼容测试。
