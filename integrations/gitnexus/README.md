# GitNexus 集成：模型追溯层（modelcoding fork overlay）

把 `out/trace_graph.json` 的**模型层**（需求 / 约束 / 判据 / 工件 / 场景）并入 GitNexus 的代码图谱，
在 GitNexus Web UI 里同时看到 **SysML 模型、判据、代码与整条追溯链**，点节点直接看源码。

- 上游：GitNexus **1.6.12**（commit `96ba9a4`，PolyForm Noncommercial 1.0.0；仅限非商业用途；许可与署名见仓库根 `LICENSE` / `NOTICE`）
- 快照：`third_party/GitNexus/`（本地，不入库；见 `third_party/README.md`）
- 本目录：`overlay/`（修改/新增的 34 个源文件）、`apply.ps1`（覆盖进快照）、`run.ps1`（启动服务）

## 做了什么

| 文件 | 改动 |
|---|---|
| `gitnexus-shared/src/graph/types.ts` | `NodeLabel` 加 `Requirement / Constraint / Oracle / Artifact / Scenario`；`RelationshipType` 加 `HAS_CONSTRAINT / COMPILED_TO / VERIFIES / BINDS / HAS_SCENARIO` |
| `gitnexus/src/server/model-layer.ts`（新） | 读 `<repo>/out/trace_graph.json`，转成 GitNexus 节点/边：需求/约束/场景是**新节点**（带 `filePath` + 0-based `startLine/endLine`，点击即打开 SysML / 场景文件对应行）；`out/oracles/room_booking.py` 的判据函数**复用 GitNexus 的 Function 节点**改标 `Oracle`；`out/judge/GOLDEN/impl.py` 的工件函数改标 `Artifact`；代码调用不重造，直接用 GitNexus 的 `CALLS`（`book_room → _new_id`） |
| `gitnexus/src/server/api.ts` | `/api/graph` 的 JSON 与 NDJSON 流式返回都并入模型层（每次请求现读 `trace_graph.json`） |
| `gitnexus/src/core/ingestion/model/registration-table.ts` | 新 label 归 `inert`（不参与入库，只在 API 边界注入） |
| `gitnexus-web/src/lib/constants.ts` | 新节点/边的颜色、大小、图例、过滤器（沿用 GitNexus 调色板） |
| `gitnexus-web/src/lib/graph-adapter.ts` | 新增「追溯链」布局：`需求/约束同列 → 场景 → 判据 → 工件 → 调用函数`（无列头/边标签，箭头）；`covers`（场景→判据）等 8 种边颜色；文件流 `FileFlowView.tsx`、演示流 `DemoFlowView.tsx` |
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

- **追溯链** 标签：左→右 = 需求/约束（同列） → 场景 → 判据 → 工件 → 调用函数；每个节点可点，右侧「代码检查器」打开对应源码（SysML 行区间 / 判据函数 / 实现函数）；底部只留节点颜色/顺序图例。
- **演示流** 标签：6 步点「下一步」从 sysml 模型走到 trace_graph（`DemoFlowView.tsx`）。
- **力导向图** 标签仍是完整代码图：GitNexus 索引 42 文件 / 348 节点 / 752 边，叠加模型层后 369 节点 / 732 边（去重后）。
- **文件流** 标签：按 `tools/run_pipeline.py` 的执行顺序画文件级流水线（`FileFlowView.tsx`）；点文件名 → 代码检查器打开该文件。
- 左侧「过滤器」可单独开关 `Requirement / Constraint / Oracle / Artifact / Scenario` 节点与 `Has constraint / Compiled to / Verifies / Binds / Has scenario` 边。
- 顶部搜索仍可用（搜 `R1_Duration`、`oracle_R5`、`book_room` 等）。

## 边界 / 已知限制

- 模型层是 **API 边界叠加**，不写进 `.gitnexus` 图库：UI（图、搜索、代码查看）能看到模型层；`gitnexus` CLI / MCP / Cypher 仍只看到代码图（要进库需改 ingestion 与 DB schema，成本高）。
- `out/trace_graph.json` 不存在时模型层自动关闭（回到纯代码图），所以 fork 也能用于普通仓库。
- GitNexus 的 `impact` / `context` 等 MCP 工具同样看不到模型层节点；模型→代码的关联目前只在 UI 侧。
- 上游许可 PolyForm Noncommercial 1.0.0：fork 仅学术/非商业使用；`overlay/` 里的上游代码保留原许可。


## 2026-12-17：品牌外衣、界面精简与 MiniMax 助手

### 品牌
- 界面外壳统一为 **ModelCoding**：页面标题、Header Logo（`MC` + ModelCoding）、着陆/引导页、报错文案、AI 助手名（`ModelCoding AI`）、AI system prompt；
  节点/布局/配色不变。内部包名（`gitnexus`）、localStorage 键、接口路径保持原样（避免破坏上游逻辑）。
- 涉及：`index.html`、`Header.tsx`、`RepoLanding.tsx`、`OnboardingGuide.tsx`、`AnalyzeOnboarding.tsx`、`ExecutionDashboard.tsx`、
  `core/llm/agent.ts`、`locales/{en,zh-CN}/*.json`。

### 界面精简
- 删除：GitHub 点星按钮、页脚赞助、语言切换（固定简体中文，`i18n/index.ts` 设 `lng: 'zh-CN'`）、帮助按钮、
  Cypher「查询」FAB、Header 的 Embedding 状态。
- 删除 4 个不再引用的组件文件：`HelpPanel.tsx`、`QueryFAB.tsx`、`LanguageSwitcher.tsx`、`EmbeddingStatus.tsx`。
- 布局保持：追溯链视图仍为默认；顶部四个视图标签、左侧浏览器/过滤器、右侧代码检查器与聊天都在。

### AI 聊天（MiniMax）
- 配置来源：仓库根 `.env`（**已 gitignore，勿提交**）：
  ```
  MINIMAX_API_KEY=...
  MINIMAX_BASE_URL=https://api.minimaxi.com/anthropic   # 国内站；海外站用 https://api.minimax.io/anthropic（当前 key 不适用）
  MINIMAX_MODEL=MiniMax-M3
  MINIMAX_THINKING_MODE=disabled   # 关闭思考，回复更干净；也可设 adaptive
  ```
- 服务端新增两条本机接口（`gitnexus/src/server/api.ts`）：
  - `GET /api/local-ai-settings`：读 `<cwd>/.env` 的 `MINIMAX_*`，返回 `{minimax:{apiKey,baseUrl,model,thinkingMode}}`；
  - `POST /api/anthropic-proxy/*`：同源转发到上游 Anthropic 兼容接口（浏览器直连会被 provider 的 CORS 预检拒绝 —— Anthropic SDK 的 `x-stainless-*` 头不在白名单）。
- 前端（`hooks/useAppState.tsx`）：打开页面时若本 tab 还没有 key，就拉 `/api/local-ai-settings` 并写入 sessionStorage，自动激活 `minimax` 提供商；
  之后聊天照常走原 LangGraph agent（搜索/读文件/Cypher 工具 + 引用）。
- 换机/分享：` .env` 不进仓库；把 `MINIMAX_API_KEY` 写进本机 `.env`，或在界面右上齿轮「AI 设置」里选 MiniMax 填入自己的 key。

### 验证
- 打开 <http://localhost:4747> → 自动进入「追溯链」，顶部显示 `MC ModelCoding`，无点星/赞助/语言/帮助/查询。
- 右上角 `ModelCoding AI`：问“R1_Duration 对应哪条约束、判据、函数？”→ 正确回答 `WithinOpenHours → oracle_R1_Duration → book_room`，并给出文件行号引用；
  同时自动打开代码检查器展示相关 AI 引用。
- 截图：`docs/assets/gitnexus-trace-view.png`、`docs/assets/gitnexus-node-code.png`、`docs/assets/modelcoding-chat.png`。


## 2026-12-17（晚）：需求在最左 + 左侧「环节」页签 + 代码可读性

- **布局顺序**：`graph-adapter.ts` 的追溯链改为 `需求 → 约束 → 判据 → 工件 → 被调函数`（最左是需求）；场景节点挂到各自需求
  下方同列（`ROW=120`，场景步距 22），并加隐藏的 padding 节点给顶部视图切换 / 底部图例留白；场景加 `forceLabel` 保证名字不被
  label 密度算法丢掉。图例顺序也改成带箭头的链条顺序。
- **左侧「环节」页签**（`FileTreePanel.tsx`，侧栏加宽到 340px）：`SysML v2 模型 / 判据 / 场景 / 代码`，按追溯链阶段列出
  文件入口 + 节点条目（带行号）；点条目 = 选中节点 + 打开代码检查器 + 定位。
  - SysML v2 模型：`model/RoomBooking.sysml` 的 5 需求 + 5 约束
  - 判据：`out/oracles/room_booking.py` 的 5 个 oracle
  - 场景：`out/scenarios/room_booking.json` 的 11 个场景
  - 代码：`out/judge/GOLDEN/impl.py` 的 2 工件 + 被调函数 `_new_id`（按 `Artifact --CALLS--> Function` 从全图里筛）
- **代码查看**：`CodeReferencesPanel.tsx` 的代码主题加 `white-space: pre-wrap; word-break: break-word`（配合 `wrapLongLines`），
  长 SysML 行不再被裁切；默认面板宽 560 → 620（旧默认 560 自动迁移）。
- **AI 回复偶发丢失修复**（`hooks/useAppState.tsx`）：stream 的 `finally` 里原本直接 `cancelAnimationFrame` 掉最后一次
  `scheduleMessageUpdate`，若最终回复的所有 chunk + done 在一个 rAF 内到达，答案就不会写进 state（看起来“卡在最后一步”）。
  现在 finally 先把 pending 的 update flush 掉再收尾。

验证：默认视图需求在最左、场景挂在需求下、5 列链条无裁切；「SysML v2 模型」→ `R1_Duration`（L165–172）→ 代码检查器
高亮 165–172 且长行换行；「判据」→ `oracle_R1_Duration`（L18–20）；「场景」「代码」列表内容正确；AI 问 R1_Duration 判据
可正常显示带引用的完整回答。
