# instructions（工作手册）

> 写给**接手这个仓库的人 / AI**：为什么这样组织、哪些不能动、环境怎么搭、坑在哪、现在到哪了。
> 项目门面（是什么、三分钟上手）看 [README.md](README.md)。
> 更新时间：2026-12-16。

---

## 0. 先看什么

1. 读 `README.md` → 这套方法想解决什么（模型即规范、独立判据、元素级追踪）。
2. 跑 `.\setup.ps1`，再跑 `.\.venv\Scripts\python.exe tools\run_pipeline.py`（确定性全链，不调 LLM）。
3. 要改模型 / 工具 / 文档前，读本文第 5 节「约定」与第 6 节「坑」。
4. 想知道代码图谱那条线在做什么，看 `docs/research.md`。

---

## 1. 不变式（改东西之前先记住）

1. **`model/RoomBooking.sysml` 是唯一事实源。** 改模型 → 重跑 `tools\build_oracles.py`；
   **不要手改** `out/` 下的生成物（`ir/`、`oracles/`、`scenarios/`、`trace_registry.json`、`judge/` 等）。
2. **判据不能经过 LLM、不能读被测代码。** `out/oracles/room_booking.py` 由模型机械编译而来。
3. **判据结论是三值**：通过 / 失败 / 不可判定；没有被任何场景触发的判据记 `undecided`，不能算通过。
4. **追踪登记表 `out/trace_registry.json` 是追溯主键**：模型元素 → 判据 → 工件（函数）→ 场景。
5. **代码图谱只用于归因/定位，不参与判定**（研究红线，见 `docs/research.md`）。
6. **从文本模型开始**：本仓库不包含图形化建模/出图，也不含 LLM 生成类实验的脚本与原始记录
   （E1 代码生成、契约/测试生成、自然缺陷组——它们只在 `docs/experiment.md` 里留有结论）。

---

## 2. 目录地图

```
modelcoding/
├── README.md / instructions.md / AGENTS.md
├── requirements.txt / setup.ps1 / validate-model.ps1
├── model/RoomBooking.sysml      ★ 唯一事实源（5 需求 / 5 约束 / 5 satisfy）
├── tools/                       全部脚本（见下）
├── out/                         全部产物（生成物 + 判定被测件 + 结果）
│   ├── ir/room_booking.ir.json       中间表示
│   ├── oracles/room_booking.py       独立判据 ×5
│   ├── scenarios/room_booking.json   边界场景 ×11
│   ├── judge/                        被测件与基线测试（GOLDEN、V1–V4、T_weak、T_strong）+ 判定结果
│   ├── trace_registry.json           追踪登记表
│   ├── trace_e3a.json / trace_e3b.json / trace_e3b_new.json
│   └── trace_graph.json              统一追溯图
├── docs/experiment.md           会议室预订案例实验记录（原 00–04 合并）
├── docs/research.md             代码图谱 × 模型追溯探索记录
├── docs/assets/                 追溯链图（AstroScheduler / 会议室两版）+ GitNexus 截图
├── integrations/gitnexus/       GitNexus 集成：overlay + apply.ps1 + run.ps1 + README
└── third_party/                 GitNexus 源码快照与说明（本地不入库）
```

| 在哪 | 是输入还是产物 |
|---|---|
| `model/RoomBooking.sysml` | **唯一手写输入**（改这里） |
| `tools/*.py` | 手写工具 |
| `out/judge/{GOLDEN,V1..V4,T_weak,T_strong}` | 判定用的"被测件 / 基线测试"（**手写产物，勿随意改**；改 V1–V4 会改变 E2 结论） |
| 其余 `out/**` | 生成物，可随时重跑重建 |
| `integrations/gitnexus/overlay/**` | 我们改的 GitNexus 源文件（13 个；`apply.ps1` 覆盖进快照） |
| `third_party/GitNexus/**` | 上游快照 + 本地构建产物（不入库） |

### tools 一览

| 脚本 | 作用 | 需要 |
|---|---|---|
| `build_oracles.py` | 模型 → IR + 判据（零 LLM） | — |
| `gen_scenarios.py` | 由关系算子机械派生场景 | — |
| `selftest_oracles.py` | 判据自检 16 例 | — |
| `run_judges.py` | E2：T_weak / T_strong / 模型判据 + 决策一致性 + 覆盖/undecided | pytest |
| `run_e3.py` | 建登记表 + E3a 归因 + E3b① 改阈值（自动改模型并还原） | — |
| `run_e3_new.py` | E3b② 新增 R6（改模型 → Pilot 校验 → 重导 → 还原） | Windows + powershell |
| `trace_graph_export.py` | 统一追溯图（模型/判据/工件/场景 + 代码调用；需求/约束带 SysML 行号）→ `out/trace_graph.json` | — |
| `run_pipeline.py` | **一键跑上面全部确定性步骤** | — |
| `ValidateSysML.java/.class` `_tooling/` | Pilot 校验器（`validate-model.ps1` 调用） | JDK + `C:\sysmlcheck`（可选） |

---

## 3. 环境（换电脑怎么恢复）

- 系统：Windows（`.ps1` 脚本）；Python 3.12；`requirements.txt` 只含 `pytest`（`setup.ps1` 自动建 `.venv`）。
- **SysML v2 Pilot**（可选）：kernel **0.63.1**（2026-09.1），运行时固定放 `C:\sysmlcheck`
  （Pilot 对非 ASCII 路径不稳定）。只在做模型校验时需要；准备方法见 `docs/experiment.md` §四。
- **JDK 21**（可选）：仅 `validate-model.ps1` 需要。
- **可选：ModelCoding 界面（模型追溯层，基于 GitNexus 1.6.12 改造）**：Node `^22.18.0 || >=24.11.0`（22.14 跑不了 CLI）；
  源码快照 `third_party/GitNexus/`（commit `96ba9a4`，本地不入库，见 `third_party/README.md`）+ 我们的 `integrations/gitnexus/overlay/`。
  构建/安装见 `integrations/gitnexus/README.md`；启动 `.\integrations\gitnexus\run.ps1`（默认 4747）。

换机步骤：`git clone` → `.\setup.ps1` →（如需校验）准备 `C:\sysmlcheck` → `.\.venv\Scripts\python.exe tools\run_pipeline.py`
→（如需 GitNexus 界面）按 `integrations/gitnexus/README.md` 取快照 + 构建 + `run.ps1`。

---

## 4. 日常流程：改一处模型，全链重跑

```powershell
# 改完 model\RoomBooking.sysml 之后：
.\validate-model.ps1 model\RoomBooking.sysml          # 可选：官方 Pilot 校验
.\.venv\Scripts\python.exe tools\run_pipeline.py       # 一键：判据 → 场景 → 判定 → 归因/变更 → 追溯图
```

或分步：

```powershell
.\.venv\Scripts\python.exe tools\build_oracles.py      # 模型 → out\ir + out\oracles
.\.venv\Scripts\python.exe tools\gen_scenarios.py      # out\scenarios
.\.venv\Scripts\python.exe tools\selftest_oracles.py   # 判据自检
.\.venv\Scripts\python.exe tools\run_judges.py         # E2 判定 → out\judge\{results.json,table3.md}
.\.venv\Scripts\python.exe tools\run_e3.py             # 登记表 + 归因 + 改阈值
.\.venv\Scripts\python.exe tools\run_e3_new.py         # 新增 R6（可选）
.\.venv\Scripts\python.exe tools\trace_graph_export.py # out\trace_graph.json（含 SysML 行号，供 GitNexus 点击跳源码）
```

**预期基准**（确定性数值）：约束 5 / 需求 5 / 场景 11 / 判据 5；
E2 检出 3/4、4/4、4/4，误报 0，undecided 0；E3 元素级 4/4、工件级 4/4；
E3b① 判据 5→5（只改常量）、回归 10/11→11/11；E3b② 判据 5→6、场景 11→13。
重导耗时约 100–200 ms，随机器浮动，属正常。

**注意**：`out/judge/GOLDEN/impl.py` 与 `V1–V4`、`T_weak/T_strong` 是"被测件 / 基线"，不是生成物——
改它们等于改实验，记得在文档与 `docs/experiment.md` 里说明。

---

## 5. 约定（写代码 / 改文档时）

1. **禁止硬编码绝对路径**：脚本一律 `ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))`；
   `C:\sysmlcheck` 是唯一有意的外部绝对路径（Pilot 约定）。
2. **行尾统一 LF**（`.gitattributes` 设 `* text=auto eol=lf`）；Python 写文件用 `newline="\n"`，
   否则 Windows 上会把整个文件改成 CRLF、制造整文件 diff。
3. **生成物不手改**（`out/` 下除 `judge/` 外的内容）。手工改的话下次重跑就没了。
4. **不要提交**：`.venv/`、`.gitnexus/`、`third_party/GitNexus/`、`__pycache__/`、`.env`（`.gitignore` 已覆盖；后两者已不再需要）。
5. **文档分工**：`README.md` 回答"是什么、怎么跑、有什么"；本文件回答"为什么这样、不能改什么、坑在哪"；
   `docs/` 放专题记录。改结构/用法 → 更新 README；改约定/坑 → 更新本文件；大的改动在本文件「历史」追加一行。
6. **术语**（与 `docs/experiment.md` §一 一致）：判据 / 工件 / 模型元素 / 场景 / 登记表 / 三值判定（通过·失败·不可判定）。
7. **模型是唯一事实源**：`MANIFEST` 在 `out/judge/GOLDEN/impl.py` 里（记录函数→约束）；它是被测件的一部分，
   不随模型自动更新；改模型后若涉及 MANIFEST 覆盖的约束名，需同步（否则 E3 归因表会不准）。
8. **GitNexus 模型层是 API 边界叠加**：`/api/graph` 每次请求现读 `out/trace_graph.json` 拼模型节点/边，**不写进 `.gitnexus` 图库**；
   因此 UI 能看到模型层，而 CLI / MCP / Cypher 仍只看到代码图。改集成只动 `integrations/gitnexus/overlay/`，再 `apply.ps1` + 构建。

---

## 6. 常见坑

| 坑 | 处理 |
|---|---|
| **Python 没装 pytest** | `setup.ps1` 会装；或 `.venv\Scripts\python.exe -m pip install -r requirements.txt` |
| **`run_e3*.py` 会临时改模型** | 它们用 `try/finally` 还原；若中途强杀，用 `git checkout model/RoomBooking.sysml` 恢复 |
| **Pilot 校验要 `C:\sysmlcheck`** | 缺 kernel 时 `validate-model.ps1` 报错退出；不装也能跑 `run_pipeline.py`（跳过校验） |
| **Pilot 不接受非 ASCII 路径** | 运行时固定在 `C:\sysmlcheck`（脚本已复制 `_target.sysml`） |
| **Windows 写文件变 CRLF** | 用 `newline="\n"`；核心脚本已处理 |
| **跑 `run_e3_new.py` 需要 `powershell`** | 非 Windows 请用 `run_pipeline.py --skip-pilot` |
| **GitNexus 需要 Node ≥22.18** | 22.14 报 `registerHooks` 缺失；用便携版 Node 22.18 或升级本机 Node |
| **`gitnexus query` 空/差** | 1.6.12 依赖 FTS 扩展，离线装不上（extension 404）；可 `HF_ENDPOINT=https://hf-mirror.com` 配嵌入后再用；`context/impact/trace` 不依赖 FTS |
| **GitHub 直连 clone 失败** | 用 `codeload.github.com/.../zip/refs/heads/main` 下载 zip；`gitnexus` 本身可用 npm 装 |
| **GitNexus 索引里同名函数很多** | 本仓库 `out/judge/` 有 5 份 `impl.py`、`out/judge/GOLDEN` 等；按 `--file`/UID 限定，或只索引选定版本 |
| **模型层在 CLI/MCP/Cypher 里看不到** | 模型层只在 `/api/graph` 叠加（UI 可见）；要进库得改 ingestion + DB schema，成本高，暂不做 |
| **GitNexus 默认忽略 `out/`** | 默认忽略列表含 `out/`（当构建产物）；本仓库用 `.gitnexusignore` 里 `!out/` 取消忽略；同时忽略 `integrations/`（避免把 overlay 里的 GitNexus 源码当项目代码索引）→ 42 文件 / 348 节点 / 752 边 |
| **改了 fork 的源码不生效** | 要 `cd third_party\GitNexus\gitnexus; npm run build:web`（约 1.5 分钟）再重启 `run.ps1`；overlay 改了要重新 `apply.ps1` |

---

## 7. 当前状态与下一步

**已完成**

- 会议室预订案例（文本模型 → IR → 判据 → 场景 → 判定 → 归因/变更 → 统一追溯图）一键复跑通过，产物全在 `out/`。
- 统一追溯图：`out/trace_graph.json`（29 节点 / 48 边：5 需求、5 约束、5 判据、2 工件、1 被调函数 `_new_id`、11 场景；含 `file`/`line` 与 `calls` 边；场景→判据 `covers` 11 条）。
- **ModelCoding 界面（模型追溯层）**：fork 1.6.12 + overlay；UI 里「追溯链」视图（需求/约束同列 → 场景 → 判据 → 工件 → 调用函数；无列头、无边标签，底部只保留节点颜色/顺序一行）、
  「文件流」视图（文件级流水线，FileFlowView.tsx）、「演示流」视图（DemoFlowView.tsx，6 步点「下一步」演示 R1_Duration 全程），点节点看 SysML / 判据 / GOLDEN 源码；卡片/过滤器/颜色沿用 GitNexus。见 `integrations/gitnexus/`。
- 图：`docs/assets/traceability-chain-meeting-room.*`（静态四层，论文用）+ `docs/assets/gitnexus-*.png`（界面截图）。
- 代码图谱（GitNexus）调研：`docs/research.md`；源码快照 `third_party/GitNexus/`（`96ba9a4`，1.6.12，本地不入库）。
- 线上：<https://175.178.162.35/>（当前；域名 modelcoding.cn 的 ICP 备案办理中，被腾讯云未备案阻断；腾讯云 Lighthouse，nginx + 域名/IP 双证书 + 前端登录门禁 admin/123456；
  GitHub Actions CI/CD：`.github/workflows/ci.yml`、`cd.yml`；部署文档 `deploy/README.md`）。

**下一步（建议顺序）**

1. ✅ 代码层并入 `out/trace_graph.json`；✅ 会议室版四层图；✅ 走 **A 路线（fork GitNexus 加模型层）**，UI 里有「追溯链」视图 + 点节点看源码。
2. 用 V1–V4 做"定位/影响对照"：登记表口径 vs 加代码图口径。
3. （可选）把模型层写进 `.gitnexus` 图库，让 CLI/MCP/Cypher 也能查（改 ingestion + DB schema，成本高）。
4. ✅ 2026-12-17 已上线腾讯云：<https://175.178.162.35/>（域名 modelcoding.cn / www 已解析 + 证书就绪，**待腾讯云 ICP 备案**，备案通过后改回域名；见 `deploy/README.md`）。

**未决问题**

- 载体：论文里的一张静态图，还是可点的工具页？
- 代码图层要不要覆盖 `.md` 文档节点？（GitNexus 默认会索引，噪声）
- 是否把 GitNexus 的 `impact` 置信度用于"低置信度→判不可判定"？——会改动三值判定的定义，要慎。

---

## 8. 历史（新→旧）

- **2026-12-17（登录后直达）**：App.tsx 加 directBoot：登录后（无 query 参数）不再走 DropZone 的「启动本地服务器 → 服务器已连接 → 正在验证服务器 → 正在下载…」画面，直接 setBackendUrl(同源) → etchRepos → connectToServer(官方示例) → handleServerConnect → 追溯链；期间只显示一行「加载中…」。失败回退 DropZone。
- **2026-12-17（追溯链重排 + 演示流）**：
  ① 去掉追溯链列头节点（原 StageHeader）与边标签；底部图例下移（bottom-2、`w-max`）。
  ② 需求 + 约束合到同一列（需求 y=row+24、约束 y=row−24，`ROW=140`），列序：SysML v2 模型 → 场景 → 判据 → 工件 → 调用函数。
  ③ 新增 `covers` 边（场景 → 判据，11 条，来自 registry.element.scenarios/oracle）；关系图例加「场景 —覆盖→ 判据」；trace_graph 边数 37→48（CI 断言同步）。
  ④ 新增「演示流」视图 `DemoFlowView.tsx`：只有 SysML v2 模型起步，点「下一步」6 步走完 R1_Duration（模型→判据→场景→判定→追踪→追溯图）。
- **2026-12-17（域名被腾讯云未备案阻断）**：`modelcoding.cn` 解析 + 证书配好约 1 小时后，腾讯云按未备案域名拦截：HTTP 302 → `dnspod.qcloud.com/static/webblock.html?d=modelcoding.cn`，
  HTTPS SNI = 域名 的 TLS 握手被 reset；服务器 nginx / 证书 / 后端均正常（服务器侧 `--resolve` 200），`https://175.178.162.35/` 仍 200。
  README / deploy / 本文件的主链接临时改回 IP，注明「ICP 备案办理中」；备案通过后改回域名。
- **2026-12-17（追溯链重排 + 文件流）**：追溯链列序改为 **需求 → 约束 → 场景 → 判据 → 工件 → 调用函数**（场景独立一列 `XS=400`，`ROW=130`）；
  列头节点 `① 需求 … ⑥ 调用函数`（`StageHeader`，过滤时豁免）；边改箭头（`EdgeCurvedArrowProgram`）+ 标签（约束 / 编译 / 绑定 / 调用），
  HAS_SCENARIO 与两条回边（验证 / 实现）放在底部关系图例里说；新增第三个视图「文件流」（`components/FileFlowView.tsx`，按 run_pipeline.py 的文件级流水线，点文件名打开源码）。
- **2026-12-17（示例名）**：示例展示名改为「会议室预订」：`backend-client.ts` 的 `OFFICIAL_EXAMPLES`
  （`{ name: 'modelcoding', displayName: '会议室预订' }`）+ `exampleDisplayName()`，用在示例卡片、Header 仓库徽标、
  仓库下拉列表与搜索、重分析/删除文案；仓库目录名/API 内部标识仍是 `modelcoding`（不改路径）。
- **2026-12-17（第五轮）**：① 视图精简为两个：「追溯链」（默认）+「力导向图」，隐藏 顺序布局 / 径向布局 页签。
  ② 修「点文件夹 → 代码检查器显示内存中没有代码内容」：Folder 节点不再调 `/api/file`（显示文件夹提示）；
  `/api/file` 对目录返回 400（原先 `fs.readFile` 抛 EISDIR → 500）；前端连续 3 次 500 会打开共享熔断器 30s，
  熔断期间所有请求被拦截、CodeReferencesPanel 吞掉错误只显示 codeNotAvailable —— 现在显示真实错误 + 「重试」。
- **2026-12-17（域名 + 许可）**：`modelcoding.cn` 与 `www` 的 A 记录指到 `175.178.162.35`；签发域名证书（`/etc/letsencrypt/live/modelcoding.cn/`，90 天）；
  nginx 加 443 域名 SNI server 块（IP 的 default_server + IP 证书保留 → IP 访问不受影响）；新增根 `LICENSE`（PolyForm Noncommercial 1.0.0）
  与 `NOTICE`（上游署名、修改版声明、非商业范围）；README 加「许可与来源」与「许可与使用范围」。
- **2026-12-17（第四轮）**：① 地址栏去参数：连接后不再写 `project/repo/server`，并清掉 search 参数；单示例自动进入（`DropZone`），
  多示例才出选择页。② 场景可定位：`trace_graph_export.py` 新增 `parse_scenario_ranges()` 算 `out/scenarios/room_booking.json`
  行范围（0 基），`model-layer.ts` 把 `startLine/endLine` 透传给 Scenario 节点 → 点场景高亮对应条目。
  ③ 左侧「代码」环节改名「LLM生成代码」。④ 删掉其他仓库导入：删除 `RepoAnalyzer.tsx` / `AnalyzeOnboarding.tsx`，
  去掉 landing 与 Header 的「分析新仓库」入口；`backend-client.fetchRepos` 只返回 `OFFICIAL_EXAMPLE_NAMES = ['modelcoding']` 的官方示例。
- **2026-12-17（登录门禁）**：去掉 nginx Basic Auth，仿 spacetaskscheduler 改成**前端登录页**（`admin` / `123456`，`sessionStorage`）；
  仅线上启用：systemd `Environment=MODELCODING_AUTH=1` → `/api/app-config` → `AuthGate` 显示 `LoginGate`；本地 `run.ps1` 不设 → 无门禁；
  Header 加「退出登录」。新增 `gitnexus-web/src/lib/auth-gate.ts`、`components/{AuthGate,LoginGate}.tsx`，改 `App.tsx` / `Header.tsx` / `api.ts`。
- **2026-12-17（部署）**：模型上线腾讯云 Lighthouse `<https://175.178.162.35/>`（nginx 443 + Let's Encrypt IP 证书 shortlived 自动续期；
  systemd `modelcoding.service` 跑 `gitnexus serve --port 4747 --host 127.0.0.1`）；新增 `.github/workflows/ci.yml`（确定性流水线 + GitNexus overlay 构建）
  与 `cd.yml`（rsync → overlay → build:web → 重索引 → 重启 → 校验），Secrets 用 `DEPLOY_*`；新增 `deploy/`（nginx/systemd/README）；
  `index.html` 注入 `backendUrl: '/'` 让远程访问走同源 API；`/api/local-ai-settings` 只下发占位 key（真实 key 由代理注入）；README 重写为读者视角。
- **2026-12-17（晚）**：追溯链布局把**需求放最左**（需求 → 约束 → 判据 → 工件 → 被调函数；场景挂需求下方）；左侧新增**环节页签**
  （SysML v2 模型 / 判据 / 场景 / 代码，点条目直接看源码）；代码检查器长行自动换行（默认宽 620）；
  修复 AI 回复偶发不显示（stream 结束时 pending rAF 被 cancel，最后一段没写进 state）。
- **2026-12-17（下午）**：界面外壳改为 **ModelCoding**（Logo `MC`、页面标题、着陆/引导页、文案、AI system prompt；内部包名/存储键/接口不动）；
  精简 UI：去掉 GitHub 点星、页脚赞助、语言切换（固定简体中文）、帮助按钮、Cypher「查询」FAB、Embedding 状态，并删除 4 个不再引用的组件文件；
  右侧 AI 聊天接入 **MiniMax**（`MiniMax-M3`）：`/api/local-ai-settings` 从仓库根 `.env` 读 `MINIMAX_*`，`/api/anthropic-proxy` 同源转发绕开 CORS；
  布局不动（追溯链仍为默认）。
- **2026-12-17**：GitNexus 模型追溯层落地——fork 1.6.12（`integrations/gitnexus/overlay/` 13 文件）：
  新增 `Requirement / Constraint / Oracle / Artifact / Scenario` 节点与 5 种追踪边；`/api/graph` 叠加 `out/trace_graph.json`；
  新增「追溯链」视图（需求→约束→判据→工件→函数）；点节点直接在代码检查器看 SysML/判据/GOLDEN 源码；
  移除上一版自研 `viewer/`（改为 GitNexus 一套）；`.gitnexusignore` 增加 `integrations/`；重新索引 42 文件 / 348 节点 / 752 边。
- **2026-12-16（深夜）**：`trace_graph_export.py` 加代码层（`file`/`line`、`function` 节点、`calls` 边）；
  产出会议室版四层追溯图 `docs/assets/traceability-chain-meeting-room.*`、可交互图 `viewer/index.html`；
  新增 `.gitnexusignore`（`!out/`，GitNexus 默认忽略 `out/`）。
- **2026-12-16（晚）**：结构精简——`models/`→`model/`；`ir/`、`oracles/`、`scenarios/`、`trace_registry.json`、`runs/` 合并为 `out/`；
  `docs/experiment/`（00–04）+ `docs/explorations/` 合并为 `docs/experiment.md` + `docs/research.md`；
  移除 LLM 生成类实验的脚本与原始记录（`gen_impl.py`、`gen_contract*.py`、`gen_tests.py`、`run_natural.py`、`make_patches.py`、`summarize_e1.py`、`check_ast_vs_ir.py`、`llm.py` 及 `runs/gen`、`runs/contract`、`runs/natural`）。
- **2026-12-16**：省略图形化建模/出图（原论文的模型出图流程）；`docs/experiment` 编号 00–04；从文本模型开始。
- **2026-12-16**：把 SEAI 论文实验记录（会议室预订案例）拷入本仓库并跑通；新增 `trace_graph_export.py`、`run_pipeline.py`；`setup.ps1` 建 `.venv`；统一 LF；GitNexus 快照与首轮勘察。
- **2026-12-07 前**：SEAI 论文实验（E1–E3）在另一台工作目录完成。
