@AGENTS.md

## Claude Code

- 准则只在 `AGENTS.md` 里维护，本文件只写 Claude Code 专用的内容。
- 开工前用 Skill 工具调用 `grill-me:grill-me`，问完再列计划，等用户许可。

以下四条按用户要求与 `AGENTS.md` 同步，改动时两处一起改：

- 用 `grill-me` 向用户确认某处位置时，必须配图：在平面图、实景照片或模型截图上圈出或用箭头标出具体位置，多处就编号，不能只用文字描述。先用 SendUserFile 把图发给用户，再提问。
- `README.md` 只保存现行版本的说明。修改 README 写入新版本时，自动把上一版说明原文移到 `PREVIOUS_VERSIONS.md` 顶部，不删减。
- 查找以前版本的说明时，看 [PREVIOUS_VERSIONS.md](PREVIOUS_VERSIONS.md)，完整路径是 `D:\zhzx\CS2-Map\PREVIOUS_VERSIONS.md`。
- 换电脑或换目录前，先读 `AGENTS.md` 的“迁移到新环境”。照片图纸 `D:\zhzx\references\`、旧试验资产和仓库外的历史文件不会随 git 克隆，要另外复制并核对哈希。新环境验收通过前，继续用旧工作区。
