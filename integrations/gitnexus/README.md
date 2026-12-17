# GitNexus 集成：模型追溯层（modelcoding fork overlay）

把 `out/trace_graph.json` 的**模型层**（需求 / 约束 / 判据 / 工件 / 场景）并入 GitNexus 的代码图谱，
在 GitNexus Web UI 里同时看到 **SysML 模型、判据、代码与整条追溯链**，点节点直接看源码。

- 上游：GitNexus **1.6.12**（commit `96ba9a4`，PolyForm Noncommercial 1.0.0；学术非商用可用）
- 快照：`third_party/GitNexus/`（本地，不入库；见 `third_party/README.md`）
- 本目录：`overlay/`（修改/新增的 13 个源文件）、`apply.ps1`（覆盖进快照）、`run.ps1`（启动服务）

## 做了什么

| 文件 | 改动 |
|---|---|
| `gitnexus-shared/src/graph/types.ts` | `NodeLabel` 加 `Requirement / Constraint / Oracle / Artifact / Scenario`；`RelationshipType` 加 `HAS_CONSTRAINT / COMPILED_TO / VERIFIES / BINDS / HAS_SCENARIO` |
| `gitnexus/src/server/model-layer.ts`（新） | 读 `<repo>/out/trace_graph.json`，转成 GitNexus 节点/边：需求/约束/场景是**新节点**（带 `filePath` + 0-based `startLine/endLine`，点击即打开 SysML / 场景文件对应行）；`out/oracles/room_booking.py` 的判据函数**复用 GitNexus 的 Function 节点**改标 `Oracle`；`out/judge/GOLDEN/impl.py` 的工件函数改标 `Artifact`；代码调用不重造，直接用 GitNexus 的 `CALLS`（`book_room → _new_id`） |
| `gitnexus/src/server/api.ts` | `/api/graph` 的 JSON 与 NDJSON 流式返回都并入模型层（每次请求现读 `trace_graph.json`） |
| `gitnexus/src/core/ingestion/model/registration-table.ts` | 新 label 归 `inert`（不参与入库，只在 API 边界注入） |
| `gitnexus-web/src/lib/constants.ts` | 新节点/边的颜色、大小、图例、过滤器（沿用 GitNexus 调色板） |
| `gitnexus-web/src/lib/graph-adapter.ts` | 新增「追溯链」布局：`需求 → 约束 → 判据 → 工件 → 被调函数`，场景在左 |
| `gitnexus-web/src/components/GraphCanvas.tsx` | 新增「追溯链」视图标签 + 图例；该视图下隐藏「查询」FAB |
| `gitnexus-web/src/components/FileTreePanel.tsx` | 过滤器里新类型的图标 |
| `gitnexus-web/src/hooks/{app-state/graph.tsx, useAppState.tsx, useSigma.ts}` | 视图模式类型、静态布局（不跑力导向） |
| `gitnexus-web/src/locales/{zh-CN,en}/graph.json` | `canvas.viewModes.trace`（追溯链 / Trace chain） |

## 用起来（本机已构建、已索引）

```powershell
.\integrations\gitnexus\run.ps1          # 启动服务（默认 4747）
# 浏览器打开 http://localhost:4747 → 选 modelcoding → 顶部「追溯链」
```

- **模型/判据/场景更新**：`.\.venv\Scripts\python.exe tools\run_pipeline.py` 重新生成 `out/trace_graph.json`，**刷新页面即可**（模型层每次请求现读，不用重索引）。
- **代码改了**：重新跑 `node third_party\GitNexus\gitnexus\dist\cli\index.js analyze --index-only --no-stats .`，重启服务。

## 从零搭（换电脑）

前置：Node `^22.18.0 || >=24.11.0`（22.14 跑不了 GitNexus CLI）。

1. 取 GitNexus 源码（commit `96ba9a4`）到 `third_party/GitNexus/`（见 `third_party/README.md`）。
2. `.\integrations\gitnexus\apply.ps1`：把 `overlay/` 覆盖进快照。
3. 安装依赖 + 构建（在 `third_party\GitNexus` 下）：
   ```powershell
   cd gitnexus-shared; npm ci; cd ..
   cd gitnexus; npm ci; cd ..
   cd gitnexus-web; npm ci; cd ..
   cd gitnexus; npm run build:web; cd ..
   ```
   （`build:web` 会依次编译 shared、gitnexus、gitnexus-web，并把 web 产物复制到 `gitnexus/web/`；约 2 分钟。）
4. 索引本仓库：
   ```powershell
   node gitnexus\dist\cli\index.js analyze --index-only --no-stats <仓库根>
   ```
   > 依赖仓库根的 `.gitnexusignore`（`!out/`）：GitNexus 默认把 `out/` 当构建产物忽略，不取消就索引不到 `out/oracles`、`out/judge`。
5. `.\integrations\gitnexus\run.ps1`（首次会自动补 `analyze`）。

## 界面里怎么看

- **追溯链** 标签：左→右 = 场景 ← 需求 → 约束 → 判据 → 工件 → 被调函数；每个节点可点，右侧「代码检查器」打开对应源码（SysML 行区间 / 判据函数 / 实现函数）。
- 其余标签（力导向图 / 顺序布局 / 径向布局）仍是完整代码图：GitNexus 索引 42 文件 / 348 节点 / 752 边，叠加模型层后 369 节点 / 732 边（去重后）。
- 左侧「过滤器」可单独开关 `Requirement / Constraint / Oracle / Artifact / Scenario` 节点与 `Has constraint / Compiled to / Verifies / Binds / Has scenario` 边。
- 顶部搜索仍可用（搜 `R1_Duration`、`oracle_R5`、`book_room` 等）。

## 边界 / 已知限制

- 模型层是 **API 边界叠加**，不写进 `.gitnexus` 图库：UI（图、搜索、代码查看）能看到模型层；`gitnexus` CLI / MCP / Cypher 仍只看到代码图（要进库需改 ingestion 与 DB schema，成本高）。
- `out/trace_graph.json` 不存在时模型层自动关闭（回到纯代码图），所以 fork 也能用于普通仓库。
- GitNexus 的 `impact` / `context` 等 MCP 工具同样看不到模型层节点；模型→代码的关联目前只在 UI 侧。
- 上游许可 PolyForm Noncommercial 1.0.0：fork 仅学术/非商业使用；`overlay/` 里的上游代码保留原许可。
