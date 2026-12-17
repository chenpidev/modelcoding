# 代码图谱 × 模型追溯：探索记录

> 本文件合并 2026-12-16 的两轮探索记录；图见 `docs/assets/`。

## 一、AstroScheduler 上的探针（GitNexus 1.6.12）

> 状态：探索记录，尚未进入论文正文。
> 对象：`D:\Projects\spacetaskscheduler`（即第 4.3 节评估的 AstroScheduler 存量软件）。
> 目的：验证"代码级知识图谱 × 模型级追踪链"的可行性——工具能白送什么、缺什么、代价是什么。

### 1. 一句话结论

GitNexus 1.6.12 在一份真实存量代码库（228 文件 / 3 442 符号）上可以稳定建出"符号—调用—执行流"图，
`context` / `impact` / `trace` 可用，`CALLS` 边带 0.5–0.9 的置信度和原因；
**它已经在语言层面提供了"函数—调用者—影响面"，但缺"模型元素—判据—工件"这三层及它们之间的绑定**。
把这几层接起来，就是下面"四层追溯链"图想讲的事。

### 2. 试验对象与环境

| 项 | 值 |
|---|---|
| 对象仓库 | `D:\Projects\spacetaskscheduler`，分支 `codex/cplex-solver-and-formal-samples`，提交 `a54acd3` |
| 规模 | 63 539 文件 / 662 MB（含 node_modules、.venv）；源码 183 文件（Vue 68、Python 45、JS 39 等） |
| 技术栈 | 后端 FastAPI + Python（`backend/main.py` 约 51 KB），前端 Vue |
| GitNexus | 1.6.12（npm 包，PolyForm Noncommercial 1.0.0） |
| Node | **v22.18.0（便携版）**；系统 v22.14.0 不满足 `engines: ^22.18.0 \|\| >=24.11.0`，`registerHooks` 缺失 |

> 说明：没有下载远程仓库，也没有 clone；索引在原工作副本上原地构建。

### 3. 执行步骤（实际命令）

```powershell
# 便携 Node 放到 PATH 最前（不改系统 Node）
$env:Path = "$env:TEMP\node22\node-v22.18.0-win-x64;" + $env:Path
cd D:\Projects\spacetaskscheduler

npx -y gitnexus analyze --index-only --no-stats .          # 22.4 s，建图
npx -y gitnexus analyze . --index-only --no-stats --force --embeddings  # 110.2 s，含嵌入
npx -y gitnexus serve --port 4747                         # 本地网页 UI（可选）
```

嵌入模型下载：直连 huggingface 失败，`HF_ENDPOINT=https://hf-mirror.com` 成功
（缓存 `all-MiniLM-L6-v2`，87.3 MB，384 维，2 614 条嵌入）。

### 4. 索引结果

| 指标 | 值 |
|---|---|
| 文件 | 228（68 vue / 45 py / 39 js / 24 md / 23 json / 10 ts / …） |
| 节点 | 3 442（Function 760、Method 275、Property 870、Section 384、Const 354、Process 236、File 228、Community 103、Class 73、Route 18 …） |
| 边 | 8 080 |
| 社区 / 执行流 | 118 / 236 |
| FastAPI 路由 | 18 条（`/api/schedule_algorithm` 等） |
| 索引体积 | 48.1 MB（无嵌入）→ 61.5 MB（含嵌入），其中 `lbug` 47.6 MB |
| 耗时 | 22.4 s（建图）/ 110.2 s（含嵌入） |
| 进不了图的源码 | 21 个，全是 `__tests__` / `*.spec.js`（工具默认跳过测试） |

`CALLS` 边置信度分布：

| confidence | 0.5 | 0.7 | 0.8 | 0.85 | 0.9 |
|---|---|---|---|---|---|
| 条数 | 68 | 32 | 389 | 822 | 11 |

`reason` 字段区分解析来源：`import-resolved`、`global`、`local-call`、`callable-value-flow` 等。

### 5. 实测到的能力与坑

| 命令 | 结果 |
|---|---|
| `context schedule_algorithm` | 找到 `backend/main.py:763-834`；出边到 `_solver_input_paths`、`heuristic_algorithm`、两个求解器的 `solve`、`solve_isolated` 等；**入边为空** |
| `impact resource_to_json` | 4 个受影响（直接 2；深度 1:2 / 2:1 / 3:1），risk LOW，`epistemic: exact` |
| `impact schedule_algorithm` | **0 个上游**、risk UNKNOWN。工具自带解释：没有调用边不代表没人用；原因是 FastAPI 装饰器注册的路由没有调用者边 |
| `trace convert_data resource_to_json` | 1 跳，成功 |
| `check --cycles` | 报出前端 2 个 store 循环：`keyManager.js ↔ resourceDetailNumStore.js`、`keyManager.js ↔ taskDetailNumStore.js` |
| `query "…"` | 未装嵌入时返回空；装嵌入后能出结果但排序一般（中文查询几乎不可用，模型是英文的） |

三个环境/数据坑：

1. **FTS 扩展装不上**：`extension.ladybugdb.com/v0.18.1/win_amd64/fts/libfts.lbug_extension` 返回 404，
   BM25 全文检索被禁用（`query` 只能退化到向量 exact scan）。
2. **文档噪声**：24 个 `.md` 被当源码索引，产生 384 个 `Section` 节点、384 条 `CONTAINS(markdown-heading)` 边；
   做代码分析时应排除，以免统计被稀释。
3. **入口函数影响面为 0**：FastAPI 路由是装饰器注册的，没有"谁调用它"的边；
   `impact` 对入口只能给 UNKNOWN。要补这条，需要对接口/路由做显式登记（论文 3.4 的接口层正好可以做）。

### 6. 一张能讲的图：模型—判据—工件—符号的四层追溯链

图源：[assets/traceability-chain.drawio](assets/traceability-chain.drawio)
出图：[assets/traceability-chain.png](assets/traceability-chain.png)

出图命令：`"C:\Program Files\draw.io\drawio.exe" --no-sandbox --export --format png --scale 3 --output traceability-chain.png traceability-chain.drawio`

想让它讲清楚的事：

- 横向五列 = 需求 → 模型元素 → 独立判据 → 工件（处理单元）→ 代码符号；
- 两条实例链（上：窗口包含性；下：时态与逻辑约束）都用论文里的真名：
  `REQ_FUN_03/02`、`WithinWindow` / `TemporalOrder` / `LogicalExclusive`、
  `WithinWindow`、AstroScheduler 的"可行时间窗预处理 / STN 检测与约束校验"处理单元；
- 代码列的符号是 GitNexus 对 AstroScheduler V1.0 的实测结果：
  `Preprocessor.compute_all_feasible_options → compute_task_feasible_options → _compute_feasible_windows`，
  `_try_schedule_in_window → ConstraintChecker.check_all_constraints → _check_temporal_constraints / _check_logic_constraints`，
  调用边置信度均为 0.85（`import-resolved` 或 `global`）；
- 虚线 = 代码图静态边；实线 = 模型侧/登记侧关系；底部注记说明"置信度低于阈值 → 记「无法判定」"是预留规则。

**必须诚实标注的两点**（图里已写）：

1. 判据—工件的绑定口径来自 4.3.3 节的逆向登记设计，**实测数据尚待补**（4.3.4/4.3.5 的表仍为"待填"）；
2. 代码层的符号与调用边是实际静态分析输出（GitNexus 1.6.12，提交 `a54acd3`），不是示意数据。

### 7. 与论文的关系、边界

- 这条线**只用于归因/定位**，不参与判定：判据仍由模型确定性编译、不经过被测代码与 LLM；
  代码图只把"工件"再细化到符号，并给出受影响范围。
- 置信度不是概率：0.5–0.9 是工具的启发式打分，论文措辞宜用"置信度阈值"，阈值需要在自己的数据上标定。
- 许可：PolyForm Noncommercial 1.0.0（非 OSI 开源），学术非商用可用；
  论文里可写"某静态分析工具/代码知识图谱工具"，若要写实名需注明许可。
- 可复现性：需固定 GitNexus 版本、提交、Node 版本（22.18+）与索引快照；
  离线时 FTS 不可用，`query` 会退化。

### 8. 下一步（如果要继续）

1. 把第 2 章模型的元素清单（约束/实体/需求）导出为 JSON，与 4.3.3 的登记表做 join，替代图里手工画的判定；
2. 给 3–10 个模型元素做"工件级 → 符号级"映射标定，量一下符号级定位准确率与低置信度占比；
3. 作为第 4 章 4.3.5 的一张"扩展设计"图或下一节试点图，先补一条文字说明再决定是否入正文；
4. 若要长期维护，考虑把探针脚本固化为 `tools/` 下的可复现脚本（固定 commit、落盘快照）。

### 附录：原始数据来源

- 索引元信息：`D:\Projects\spacetaskscheduler\.gitnexus\meta.json`、`gitnexus.json`
- 全局注册表：`C:\Users\20685\.gitnexus\registry.json`
- 运行命令输出：`%TEMP%\gitnexus_*.log`（探针期间生成，可删）

## 二、接入会议室案例：首轮勘察

> 本轮把 GitNexus 源码放进 `third_party/GitNexus/`（本地快照，不入库），并用它在本仓库上建了一次图。
> 目的：先看清 **代码图层能看到什么、看不到什么**，以及"模型—判据—工件—符号"要接的话，接在哪。

### 1. 本轮产物

| 产物 | 说明 |
|---|---|
| `third_party/GitNexus/` | 上游快照：commit `96ba9a4`（main，2026-12-15），324 MB，PolyForm Noncommercial 1.0.0；`.gitignore` 已忽略 |
| `tools/trace_graph_export.py` | 把 `ir` + `trace_registry` + `GOLDEN` 的 MANIFEST + `scenarios` 合成一张统一追溯图 |
| `out/trace_graph.json` | 首次导出：29 节点 / 39 边（5 需求、5 约束、5 判据、3 工件、11 场景） |
| `.gitnexus/`（本仓库） | GitNexus 索引，775 节点 / 1 236 边 / 40 社区 / 31 执行流（已忽略） |

### 2. GitNexus 在 `modelcoding` 上看到了什么

索引（`gitnexus analyze --index-only .`）：**775 节点、1,236 边、40 社区、31 执行流**。节点类型前几名：

| 标签 | 数量 |
|---|---|
| Function | 183 |
| File | 127 |
| Property | 120 |
| Variable | 112 |
| Section | 88 |
| Folder | 35 |
| Community | 33 |
| Process | 31 |
| Class | 25 |
| Method | 21 |

和会议室案例直接相关的发现：

1. **判据已经在图里**：`oracle_R1_Duration` … `oracle_R5_Granularity` 是 `oracles/room_booking.py` 里的 5 个 `Function` 节点；
   并且有调用者边——`tools/selftest_oracles.py`、`tools/run_judges.py` 的 `expected_accept` / `state_violations` 都调用它们。
2. **符号重名很严重**：`book_room`、`cancel`、`list_bookings` 各出现在 **18 个文件**里
   （（原 SEAI 记录中的多版本实现，本仓库已不再保留））。
   直接按符号名查会歧义；必须用 `--file` / UID 限定，或者只索引"选定版本"的代码。
3. **GOLDEN 实现的调用边只有一条**：`book_room → _new_id`（CALLS，0.85，`local-call`）。
   `cancel`、`list_bookings` 在图上没有出边；`oracle_R*` 之间的判定编排是运行期字典分发，没有静态调用边。
4. **模型元素、需求、场景不在代码图里**（它们不是代码）；`requirement`/`constraint`/`scenario` 这层必须由我们补。

结论：**在这个小案例上，代码图层的增量信息很薄**（1 条调用边 + 判据的调用者）；它的价值主要在"判据被谁调用""某函数被谁依赖"这种**函数/调用关系**上；要体现"判据—工件—符号"的强关联，更适合作为**统一追溯图的一个图层**接进来，而不是替代模型/登记表。

### 3. GitNexus 的可扩展性（读源码 + 试）

| 事实 | 依据 |
|---|---|
| 节点标签是**闭合联合类型**（`Project … BasicBlock`），没有自定义类型入口 | `gitnexus-shared/src/graph/types.ts` 第 10 行起 |
| 网页 UI 的配色表 `NODE_COLORS: Record<NodeLabel, string>`，未知标签会回退 `#6b7280` | `gitnexus-web/src/lib/constants.ts` |
| `gitnexus cypher` **只读**：写入被明确拒绝（`Write operations … are not allowed`） | 本轮实测 |
| Web UI 通过后端 `/api/graph` 取图；也能在浏览器里分析拖入的文件夹；**没找到"导入外部 JSON 图"的入口** | `gitnexus-web/src/services/`、`RepoAnalyzer.tsx` |

所以想把"模型元素/判据/场景"画进 GitNexus 的界面，只有两条路：

- **A. 外挂**：不动 GitNexus 源码。在本仓库把各层数据合成 `trace_graph.json`（已开工），再用自己的渲染
  （论文用静态图 / 演示用小网页）。风险最低、可复现，也符合"判据不依赖工具"的叙事。
- **B. Fork**：在 GitNexus 的 ingestion 里加一个"模型层"阶段，新增 `Requirement`/`Constraint`/`Oracle`/`Scenario`
  节点与 `compiled_to`/`binds`/`has_scenario` 边，并在 `NODE_COLORS`/过滤器和 MCP 工具里暴露。
  体验最好，但要跟着上游 rebase；且许可为 PolyForm Noncommercial（学术可用，派生作品须保留其许可）。

### 4. 现在能说清的"四层"（会议室案例）

```
R1_Duration ─┐                          ┌─ oracle_R1_Duration ─→ book_room
R2_NoOverlap ┤→（约束表达式）→ 判据（5 条）┤                          └→ _new_id（CALLS 0.85）
R3_FieldOrder┤                          ├─ oracle_R4_Release ─→ cancel
R4_Release   ┤                          └─ oracle_R5_Granularity ─→ book_room
R5_Granularity┘
```

（顺方向：需求→约束→判据→工件函数→被调用函数；例：`R5_Granularity → MinGranularity → oracle_R5_Granularity → book_room`。）

**2026-12-16 晚更新**：代码层已并入 `out/trace_graph.json`（29 节点 / 37 边）——
`oracle` / `artifact` 带 `file`、`line`；新增 `function` 节点 `_new_id` 与 `calls` 边（`book_room → _new_id`）；
静态四层图 `docs/assets/traceability-chain-meeting-room.*`。

**一个 GitNexus 的坑**：它的默认忽略列表包含 `out/`（当作构建输出），索引本仓库时 `out/oracles`、`out/judge` 会被跳过；
仓库里加了 `.gitnexusignore`（`!out/`）取消忽略（同时忽略 `integrations/`，避免把 overlay 里的 GitNexus 源码当项目代码）；
之后索引到 42 文件 / 348 节点 / 752 边（含 `out/oracles/room_booking.py`、`out/judge/GOLDEN/impl.py`）。

### 5. 2026-12-17：落地（采用 A 路线的 fork 版）

> 结论先行：**fork GitNexus 1.6.12 加一个"模型层 overlay"**，UI、配色、布局、代码检查器、文件树、搜索全部复用原装；
> 代码关系（`CALLS` / `DEFINES` / `CONTAINS` …）直接来自 GitNexus 索引；模型层由 `out/trace_graph.json` 在 `/api/graph` 叠加。
> 实现与使用见 `integrations/gitnexus/`。

- **数据**：`gitnexus/src/server/model-layer.ts` 读 `out/trace_graph.json`：
  需求/约束/场景 → 新节点（带 `filePath` + 0-based `startLine/endLine`）；`out/oracles/room_booking.py` 的判据函数复用 GitNexus 的
  `Function` 节点改标 `Oracle`；`out/judge/GOLDEN/impl.py` 的工件函数改标 `Artifact`；新增 5 种追踪边；
  `CALLS`（`book_room → _new_id`）不重造，直接用索引结果。
- **接入点**：`/api/graph` 的 JSON 与 NDJSON 流式返回都合并模型层（每次请求现读，改模型后刷新页面即生效，不用重索引）。
- **前端**：`NODE_COLORS / NODE_SIZES / FILTERABLE_LABELS / EDGE_INFO` 加新类型（沿用 GitNexus 调色板）；
  新增「追溯链」视图 `knowledgeGraphToTraceGraphology`（需求→约束→判据→工件→被调函数，场景挂在需求下方；带图例），有模型层的仓库默认进这个视图。
- **点节点看源码**：沿用 GitNexus 的 `CodeReferencesPanel`——需求/约束 → `model/RoomBooking.sysml` 行区间；判据 → 判据函数；工件 → `GOLDEN/impl.py`。
- **边界**：模型层只在 `/api/graph` 叠加，不写进 `.gitnexus` 图库 → CLI / MCP / Cypher 看不到模型层（要进库需改 ingestion + DB schema）。
- **放弃上一版自研 `viewer/`**：功能被 GitNexus 界面覆盖（配色/代码检查/文件树/搜索/布局），不再维护两套 UI。

### 6. 下一步（建议）

1. **做"定位/影响"对照**：以 V1–V4 四个缺陷为输入，比"登记表（元素→工件）"与"加代码图（→符号/调用者）"两种口径的定位结果。
2. （可选）把模型层写进 `.gitnexus` 图库，让 CLI/MCP/Cypher 也能查（改 ingestion + DB schema）。
3. （可选）部署 GitNexus 界面到 modelcoding.cn / 内网，供外部直接点着看。
