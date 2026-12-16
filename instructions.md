# instructions（工作手册）

> 这份文件写给**接手这个仓库的人 / AI**：为什么这样组织、哪些不能动、环境怎么搭、坑在哪、现在到哪了。
> 项目门面（是什么、三分钟上手）看 [README.md](README.md)。
> 更新时间：2026-12-16。

---

## 0. 先看什么

1. 读 `README.md` → 这套方法想解决什么（模型即规范、独立判据、元素级追踪）。
2. 跑一次 `.\setup.ps1`，再跑 `.\.venv\Scripts\python.exe tools\run_pipeline.py`（确定性全链，不调 LLM）。
3. 要改模型 / 工具 / 文档前，读本文第 5 节「约定」与第 6 节「坑」。
4. 想接代码图谱这条线，看 `docs/explorations/` 里的两份记录。

---

## 1. 不变式（改东西之前先记住）

1. **`models/RoomBooking.sysml` 是唯一事实源。** 改模型 → 重跑 `tools/build_oracles.py`；
   **不要手改** `ir/`、`oracles/`、`scenarios/`、`trace_registry.json`——它们都是派生的。
2. **判据不能经过 LLM、不能读被测代码。** `oracles/room_booking.py` 由模型机械编译而来；
   LLM 只用在 E1/E2 的"生成被测件/测试"环节（`gen_*.py`、`run_natural.py`，需要 `.env` 里的 `DEEPSEEK_API_KEY`）。
3. **判据结论是三值**：通过 / 失败 / 不可判定；没有被任何场景触发的判据记 `undecided`，不能算通过。
4. **追踪登记表 `trace_registry.json` 是追溯主键**：模型元素 → 判据 → 工件（函数）→ 场景。
5. **代码图谱只用于归因/定位，不参与判定**（这条是研究红线，见 `docs/explorations/`）。
6. **从文本模型开始**：本仓库不包含图形化建模/出图那一段；输入是 `models/RoomBooking.sysml`，之后（IR → 判据 → 场景 → 判定 → 归因 → 变更）由 `tools/` 跑通。

---

## 2. 目录地图

| 路径 | 是什么 | 来源 |
|---|---|---|
| `models/RoomBooking.sysml` | 会议室预订系统模型：5 需求 / 5 约束 / satisfy | **手写（唯一事实源）** |
| `oracles/room_booking.py` | 5 条独立判据（`oracle_R*`） | **生成**：`build_oracles.py` |
| `ir/room_booking.ir.json` | 中间表示（需求、约束、类型、关系） | **生成**：`build_oracles.py` |
| `scenarios/room_booking.json` | 11 条边界/序列场景 | **生成**：`gen_scenarios.py` |
| `scenarios/room_booking_extra.json` | 新增 R6 时的扩展场景（13 条） | **生成**：`run_e3_new.py` |
| `trace_registry.json` | 追踪登记表（元素 → 判据/工件/场景） | **生成**：`run_e3.py` |
| `tools/` | 全部脚本（见下） | 手写 |
| `runs/gen/` `runs/contract/` `runs/natural/` `runs/judge/` | E1/E2 的 LLM 生成物与判定证据 | **生成**（LLM 或脚本） |
| `runs/trace_e3a.json` `trace_e3b*.json` | E3 归因与增量变更结果 | **生成**：`run_e3*.py` |
| `runs/trace_graph.json` | 统一追溯图（模型—判据—工件—场景） | **生成**：`trace_graph_export.py` |
| `runs/U_check_summary.md` `runs/judge/table3.md` | E1 / E2 汇总 | **生成** |
| `docs/experiment/` | 原 SEAI 论文实验记录（00–04）+ 复跑记录 | 拷贝 + 改写 |
| `docs/explorations/` | 代码图谱（GitNexus）探索记录与图 | 本轮产物 |
| `setup.ps1` `validate-model.ps1` | 环境安装 / Pilot 校验（可选） | 手写 |
| `third_party/GitNexus/` | GitNexus 源码快照，**本地不入库**（见 `third_party/README.md`） | 下载 |

### tools 一览

| 脚本 | 作用 | 需要 |
|---|---|---|
| `build_oracles.py` | 模型 → IR + 判据（零 LLM） | — |
| `gen_scenarios.py` | 由关系算子机械派生场景 | — |
| `selftest_oracles.py` | 判据自检 16 例 | — |
| `run_judges.py` | E2：T_weak / T_strong / 模型判据 + 决策一致性 + 覆盖/undecided | pytest |
| `run_e3.py` | 建登记表 + E3a 归因 + E3b① 改阈值（自动改模型并还原） | — |
| `run_e3_new.py` | E3b② 新增 R6（改模型 → Pilot 校验 → 重导 → 还原） | Windows + `C:\sysmlcheck` |
| `summarize_e1.py` | E1 U1–U5 汇总（读 `runs/gen`） | — |
| `make_patches.py` | 由 `runs/contract/1/impl.py` 生成 GOLDEN/V1–V4 | — |
| `trace_graph_export.py` | 统一追溯图 → `runs/trace_graph.json` | — |
| `run_pipeline.py` | **一键跑上面全部确定性步骤** | — |
| `gen_impl.py` `gen_contract.py` `gen_contract_prose.py` `gen_tests.py` `run_natural.py` | E1/E2 的 LLM 生成环节 | `.env` 的 `DEEPSEEK_API_KEY` |
| `check_ast_vs_ir.py` | AST ↔ IR 对账 | `C:\sysmlcheck` |
| `ValidateSysML.java` | Pilot 校验器（`validate-model.ps1` 调用，复制到 `C:\sysmlcheck`） | JDK + `C:\sysmlcheck` |
| `llm.py` | DeepSeek 客户端（只从仓库根 `.env` 读 key） | — |

---

## 3. 环境（换电脑怎么恢复）

- 系统：Windows（`.ps1` 脚本）；Python 3.12；JDK 21 仅 `validate-model.ps1` 需要（可选）。
- **SysML v2 Pilot**（可选）：kernel **0.63.1**（2026-09.1），运行时固定放 `C:\sysmlcheck`（Pilot 对非 ASCII 路径不稳定）。
  只在做模型校验 / AST 对账时需要；缺失时按 `docs/experiment/03_环境与工具.md` 第 2 节准备（约 141 MB，**不入库**）。
- **Python 依赖**：`requirements.txt`（目前只有 `pytest`）；`setup.ps1` 会自动建 `.venv` 并安装。
- **LLM**（仅 E1/E2 生成环节）：仓库根放 `.env`，内容 `DEEPSEEK_API_KEY=...`（不入库）。
- **可选：代码图谱**：Node `^22.18.0 || >=24.11.0`（**22.14 跑不了**）、`npx -y gitnexus@1.6.12`。
  GitNexus 索引目录 `.gitnexus/` 不入库；`third_party/GitNexus/` 也不入库（见 `third_party/README.md`）。

换机步骤：`git clone` → `.\setup.ps1` →（如需 Pilot）准备 `C:\sysmlcheck` → `\.\.venv\Scripts\python.exe tools\run_pipeline.py`。

---

## 4. 日常流程：改一处模型，全链重跑

```powershell
# 改完 models\RoomBooking.sysml 之后：
.\validate-model.ps1 models\RoomBooking.sysml                       # 可选：官方 Pilot 校验
.\.venv\Scripts\python.exe tools\build_oracles.py                   # 模型 → IR + 判据
.\.venv\Scripts\python.exe tools\gen_scenarios.py                   # 场景
.\.venv\Scripts\python.exe tools\selftest_oracles.py                # 判据自检
.\.venv\Scripts\python.exe tools\run_judges.py                      # E2 判定
.\.venv\Scripts\python.exe tools\run_e3.py                          # 登记表 + 归因 + 改阈值
.\.venv\Scripts\python.exe tools\run_e3_new.py                      # 新增 R6（可选）
.\.venv\Scripts\python.exe tools\trace_graph_export.py              # 统一追溯图
```

或：

```powershell
.\.venv\Scripts\python.exe tools\run_pipeline.py
```

**预期基准**（12-16 复跑，与本机无关的数值）：约束 5 / 需求 5 / 场景 11 / 判据 5；
E2 检出 3/4、4/4、4/4，误报 0，undecided 0；E3 元素级 4/4、工件级 4/4；
E3b① 判据 5→5（只改常量）、回归 10/11→11/11；E3b② 判据 5→6、场景 11→13；
E1 汇总 P 9/15、M 15/15。重导耗时（约 100–200 ms）随机器浮动，属正常。

**历史遗留**：`runs/gen/*`、`runs/contract/*`、`runs/natural/*` 是早先用 LLM 生成的证据，**不重跑**就已存在；
重跑它们需要 API key，且会覆盖原记录。

---

## 5. 约定（写代码 / 改文档时）

1. **禁止硬编码绝对路径**：脚本一律 `ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))`；
   `C:\sysmlcheck` 是唯一有意的外部绝对路径（Pilot 运行时约定）。
2. **行尾统一 LF**（`.gitattributes` 已设 `* text=auto eol=lf`）；Python 写文件用 `newline="\n"`，
   否则 Windows 上会把整个文件改成 CRLF、制造整文件 diff。
3. **生成物不手改**（`ir/`、`oracles/`、`scenarios/`、`trace_registry.json`、`runs/` 下的结果文件）。
   手工改的话，下次重跑就没了。
4. **不要提交**：`.env`、`.venv/`、`.gitnexus/`、`third_party/GitNexus/`、`__pycache__/`（`.gitignore` 已覆盖）。
5. **文档分工**：`README.md` 回答"是什么、怎么跑、有什么"；本文件回答"为什么这样、不能改什么、坑在哪"。
   改结构/用法 → 更新 README；改约定/坑 → 更新本文件；大的改动在本文第 7 节"历史"追加一行。
6. **术语**（与 `docs/experiment/00_术语与中间产物.md` 一致）：判据 / 工件 / 模型元素 / 场景 / 登记表 / 三值判定（通过·失败·不可判定）。
7. **模型是唯一事实源**：`MANIFEST`（在 `runs/judge/GOLDEN/impl.py` 里，记录函数→约束）是 E2 被测件的一部分，
   不随模型自动更新——改模型后若涉及被 MANIFEST 覆盖的约束名，需同步（它是生成时的产物，见 `gen_contract*.py`）。

---

## 6. 常见坑

| 坑 | 处理 |
|---|---|
| **Python 没装 pytest** | `setup.ps1` 会装；或 `.venv\Scripts\python.exe -m pip install -r requirements.txt` |
| **`run_e3*.py` 会临时改模型** | 它们用 `try/finally` 还原；若中途强杀，用 `git checkout models/RoomBooking.sysml` 恢复 |
| **Pilot 校验要 `C:\sysmlcheck`** | 缺 kernel 时 `validate-model.ps1` 报错退出；不装也能跑 `run_pipeline.py` |
| **Pilot 不接受非 ASCII 路径** | 运行时固定在 `C:\sysmlcheck`（脚本已复制 `_target.sysml`） |
| **Windows 写文件变 CRLF** | 用 `newline="\n"`；已修复 `run_e3*.py` |
| **跑 `run_e3_new.py` 最后一步可能失败** | 它用 `powershell` 调 `validate-model.ps1`；非 Windows 请用 `run_pipeline.py --skip-pilot` |
| **GitNexus 需要 Node ≥22.18** | 22.14 报 `registerHooks` 缺失；用便携版 Node 22.18 或升级本机 Node |
| **`gitnexus query` 空/差** | 1.6.12 依赖 FTS 扩展，离线装不上（extension 404）；可 `HF_ENDPOINT=https://hf-mirror.com` 配嵌入后再用；`context/impact/trace` 不依赖 FTS |
| **GitHub 直连 clone 失败** | 用 `codeload.github.com/.../zip/refs/heads/main` 下载 zip；`gitnexus` 本身可用 npm 装 |
| **GitNexus 索引里同名函数很多** | 本仓库 `runs/` 有 18 份 `impl.py`；按 `--file`/UID 限定，或只索引选定版本 |
| **GitNexus cypher 只读** | 不能往图里写节点；要加模型/判据节点须改源码（`NodeLabel` 是封闭联合）或做外挂层 |

---

## 7. 当前状态与下一步

**已完成**

- 会议室预订案例全量入仓（模型、判据、场景、工具、E1–E3 证据、登记表），离线链路一键复跑通过。
- 统一追溯图导出（模型—判据—工件—场景，29 节点 / 39 边），见 `runs/trace_graph.json`、`tools/trace_graph_export.py`。
- 代码图谱（GitNexus）调研：
  - `docs/explorations/2026-12-16-gitnexus-探针.md`（在 AstroScheduler 上的探针）
  - `docs/explorations/2026-12-16-代码图谱接入-首轮勘察.md`（在 modelcoding 上的首轮、可扩展性判断）
- GitNexus 源码快照 `third_party/GitNexus/`（commit `96ba9a4`，1.6.12，本地不入库）。

**下一步（建议顺序）**

1. 把 `GOLDEN/impl.py` 的函数节点（file+line）和 `book_room → _new_id` 调用边并入 `trace_graph.json`（代码层快照）。
2. 用 V1–V4 做"定位/影响对照"：登记表口径 vs 加代码图口径；看符号级定位（`book_room` 等）是否带来增量。
3. 出会议室版"四层追溯图"（对照 `docs/explorations/assets/traceability-chain.*` 的 AstroScheduler 版）。
4. 决定可视化路线：**A 外挂导出 + 自己的渲染**（已开始）还是 **B fork GitNexus 加模型层**（成本高、需跟上游 rebase）。

**未决问题**

- 这条线的"载体"是论文里的一张静态图，还是可点的工具页？（决定 A/B）
- 代码图层要不要覆盖 `.md` 文档节点？（GitNexus 默认会索引，噪声）
- 是否把 GitNexus 的 `impact` 置信度用于"低置信度→判不可判定"？——会改动三值判定的定义（第 3 章），要慎。

---

## 8. 历史（新→旧）

- **2026-12-16**：省略图形化建模/出图那一段（删除 `models/render/`、`RoomBooking_Simple.sysml`、`figures/`、`render-model.ps1`、`RenderSysML.*`、`svg2png.py`、`docs/experiment/03_建模与出图.md`），从文本模型开始；`docs/experiment` 重编号为 00–04。
- **2026-12-16**：把 SEAI 论文实验记录（会议室预订案例）拷入本仓库并跑通；新增 `trace_graph_export.py` 与 `runs/trace_graph.json`；新增一键 `run_pipeline.py`；`setup.ps1` 改为建 `.venv`；统一 LF；研究记录（GitNexus 探针、首轮勘察）。详细复跑见 `docs/experiment/RERUN-2026-12-16.md`。
- **2026-12-16**：`third_party/GitNexus/` 放入上游快照（`96ba9a4`，1.6.12），不入库。
- **2026-12-16**：仓库初始化（README、`models`、`oracles`、`scenarios`、`tools`、`runs` 等由原实验记录迁入）。
- **2026-12-07 前**：SEAI 论文实验（E1–E3）在另一台工作目录完成，见 `docs/experiment/`（00–05）。
