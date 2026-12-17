# third_party

本目录存放**第三方项目源码快照**，仅供本地研究使用，不纳入本仓库的 git（见根目录 `.gitignore`）。

## GitNexus

- 上游：<https://github.com/abhigyanpatwari/GitNexus>
- 版本：commit `96ba9a46f225bafe4d115051975c1ab717d19a37`（`main`，2026-12-15）
- 许可：**PolyForm Noncommercial 1.0.0**（见 `GitNexus/LICENSE`；非 OSI 开源，学术非商用可用，商用需向作者获得授权）
- 获取方式：2026-12-16 从 `https://codeload.github.com/abhigyanpatwari/GitNexus/zip/refs/heads/main` 下载（当时 `git clone` 直连 GitHub 失败），解压后放入；
- **本地改造**：为了把模型层（需求/约束/判据/工件/场景）并入界面、并将外壳改为 ModelCoding / 接入 MiniMax 助手，本目录的快照被 `integrations/gitnexus/overlay/` 覆盖了 34 个源文件（见 `integrations/gitnexus/README.md`）并本地构建；
  这些改动不进本仓库 git（本目录整体被忽略），换机时用 `apply.ps1` 重放即可；上游许可不变；
- 体积约 324 MB，其中 `gitnexus/vendor/`（约 246 MB）是 tree-sitter 解析器与预编译二进制，`gitnexus/test/` 约 26 MB；
- 用途：作为代码级图谱层，为"模型—判据—工件—符号"追溯链提供函数/调用/影响面数据（不参与判据与判定）；
- 如需重新获取：

```powershell
git clone --depth 1 https://github.com/abhigyanpatwari/GitNexus.git third_party/GitNexus
cd third_party/GitNexus; git checkout 96ba9a46f225bafe4d115051975c1ab717d19a37
```
