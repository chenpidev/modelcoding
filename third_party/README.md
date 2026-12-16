# third_party

本目录存放**第三方项目源码快照**，仅供本地研究使用，不纳入本仓库的 git（见根目录 `.gitignore`）。

## GitNexus

- 上游：<https://github.com/abhigyanpatwari/GitNexus>
- 版本：commit `96ba9a46f225bafe4d115051975c1ab717d19a37`（`main`，2026-12-15）
- 许可：**PolyForm Noncommercial 1.0.0**（见 `GitNexus/LICENSE`；非 OSI 开源，学术非商用可用，商用需向作者获得授权）
- 获取方式：2026-12-16 从 `https://codeload.github.com/abhigyanpatwari/GitNexus/zip/refs/heads/main` 下载（当时 `git clone` 直连 GitHub 失败），解压后**未作改动**放入；
- 体积约 324 MB，其中 `gitnexus/vendor/`（约 246 MB）是 tree-sitter 解析器与预编译二进制，`gitnexus/test/` 约 26 MB；
- 用途：作为代码级图谱层，为"模型—判据—工件—符号"追溯链提供函数/调用/影响面数据（不参与判据与判定）；
- 如需重新获取：

```powershell
git clone --depth 1 https://github.com/abhigyanpatwari/GitNexus.git third_party/GitNexus
cd third_party/GitNexus; git checkout 96ba9a46f225bafe4d115051975c1ab717d19a37
```
