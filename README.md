# modelcoding

**以 SysML v2 系统模型为唯一权威源，确定性导出独立验收判据，并做元素级追踪与增量回归。**

> Model-driven coding: one authoritative SysML v2 system model in, deterministic oracles out.

**项目主页**：<https://modelcoding.cn> ｜ **代码仓库**：<https://github.com/chenpidev/modelcoding>

> **接手开发请先读 [instructions.md](instructions.md)**（工作手册：约定、环境、坑、下一步）。
> 本文件只讲"是什么、怎么跑、有什么"。

---

## 这个仓库想解决什么

1. **规范漂移**——需求写在文档/对话里，代码一旦生成就与规范脱钩，无人说得清哪个函数对应哪条要求。
2. **循环自证**——模型既写业务代码又写测试，二者共享同一份误读；测试全绿只证明"代码与自己一致"。
3. **演化失控**——规范微调一处（如最小时长 15→30 分钟），不知道哪些函数受影响，只好整模块重写。

## 三条核心思路

| 思路 | 做法 | 区别 |
|---|---|---|
| **模型即规范** | SysML v2 文本记法写系统模型（需求、约束、状态、端口、追踪），一次解析成结构化中间表示 | 规范可程序解析、可版本比对，不是自然语言 |
| **独立判据** | 判据由模型按固定规则**确定性编译**，不调大模型、不读被测代码；结论为 通过 / 失败 / 不可判定 三值 | 判据不迁就实现，"没被测到"不会被静默算成通过 |
| **元素级追踪** | 以元素全局唯一标识为主键建追踪登记表，绑判据、工件与场景；失败零推理查表定位 | 定位不靠调用栈或事后推测 |

## 从文本模型开始的链路

本仓库**不包含图形化建模/出图**那一段；输入就是一份 SysML v2 文本模型：

```
model/RoomBooking.sysml                 唯一输入（5 需求 / 5 约束）
   │ build_oracles.py
   ├─→ out/ir/room_booking.ir.json      中间表示
   └─→ out/oracles/room_booking.py      独立判据 ×5
   │ gen_scenarios.py
   └─→ out/scenarios/room_booking.json  边界场景 ×11
   │ run_judges.py
   └─→ out/judge/                       T_weak / T_strong / 模型判据 的判定结果
   │ run_e3.py / run_e3_new.py
   ├─→ out/trace_registry.json          追踪登记表（元素 → 判据 → 工件 → 场景）
   └─→ out/trace_e3*.json               归因与增量变更
   │ trace_graph_export.py
   └─→ out/trace_graph.json             统一追溯图（模型—判据—工件—函数）
```

追溯图里既有**模型 / 判据侧**（需求 → 约束 → 判据 → 工件、场景），也有**代码侧**（工件函数的 `file`/`line`、`book_room → _new_id` 的调用边）。

## 看图：ModelCoding 界面（模型 + 判据 + 代码 + AI 助手）

![ModelCoding 追溯链视图](docs/assets/gitnexus-trace-view.png)

```powershell
.\integrations\gitnexus\run.ps1        # 启动（默认 4747；首次会自动给本仓库建索引）
```

浏览器打开 <http://localhost:4747> → 选 `modelcoding` → 自动进入「追溯链」视图
（顶部可切回 力导向图 / 顺序布局 / 径向布局 看完整代码图）。

- 左→右：**需求 → 约束 → 判据 → 工件 → 被调函数**（场景挂在各自需求下方，同一列）；节点配色沿用上游调色板
  （需求蓝 / 约束琥珀 / 判据绿 / 工件紫 / 场景玫红）。界面外壳为 ModelCoding（基于 GitNexus 1.6.12 改造，见 `third_party/README.md`）。
- **点任意节点 → 代码检查器打开对应源码并定位到行**：需求/约束 → `model/RoomBooking.sysml`；
  判据 → `out/oracles/room_booking.py`；工件 → `out/judge/GOLDEN/impl.py`。长行自动换行，不再被裁切。见 [截图](docs/assets/gitnexus-node-code.png)。
- 左侧「浏览器」上方新增**环节**页签：**SysML v2 模型 / 判据 / 场景 / 代码** —— 按追溯链的每个阶段列出对应节点与文件，
  点条目即可看源码（不用先在图上找节点）。见 [截图](docs/assets/modelcoding-stages.png)。
- 左侧「过滤器」可开关 `Requirement / Constraint / Oracle / Artifact / Scenario` 节点与
  `Has constraint / Compiled to / Verifies / Binds / Has scenario` 边；顶部搜索可搜模型节点（`R1_Duration`、`oracle_R5`…）。
- 代码之间的关系（`CALLS` 等）**直接复用 GitNexus 的索引**；模型层由 `out/trace_graph.json` 叠加。
  做法、构建与换机步骤见 [integrations/gitnexus/README.md](integrations/gitnexus/README.md)。
- 模型改动后跑 `tools/run_pipeline.py`，刷新页面即生效（模型层每次请求现读）；只改代码时才需重新索引。
- 右上角 **ModelCoding AI**（保留的右侧聊天）：用 **MiniMax**（`MiniMax-M3`）回答，能在图上定位、读源码、给带引用的答案；
  截图见 [docs/assets/modelcoding-chat.png](docs/assets/modelcoding-chat.png)。API key 放仓库根 `.env` 的 `MINIMAX_API_KEY`（已 gitignore），
  或点右上角齿轮「AI 设置」手动填；两者都没有时聊天不可用，其余功能不受影响。
- 另有静态四层图（供论文排版）：[docs/assets/traceability-chain-meeting-room.png](docs/assets/traceability-chain-meeting-room.png)
  （drawio 同目录；AstroScheduler 版 `traceability-chain.png`）。

## 当前状态（2026-12-16）

**会议室预订案例**完整入仓，并已在本仓库内从头跑通：文本模型 → IR → 判据 → 场景 → 判定 → 归因/变更。
ModelCoding 界面已集成**模型层（需求/约束/判据/工件/场景）+ 代码层**，点节点直接看源码，右侧 AI 助手（MiniMax）可对话定位
（见「看图」；实现见 `integrations/gitnexus/`，研究与取舍见 [docs/research.md](docs/research.md)）。

## 快速开始

```powershell
.\setup.ps1                                              # 建 .venv、装 pytest、自检环境
.\.venv\Scripts\python.exe tools\run_pipeline.py          # 一键跑通确定性全链（不调 LLM）
.\validate-model.ps1 model\RoomBooking.sysml              # 可选：官方 SysML v2 Pilot 校验（需 C:\sysmlcheck）
```

一次跑完应看到：5 需求 / 5 约束 / 5 判据 / 11 场景；E2 检出 3/4、4/4、4/4（误报 0、无法判定 0）；
E3 元素级 4/4、工件级 4/4；E3b 判据 5→6、场景 11→13。

细节见 [docs/experiment.md](docs/experiment.md)。

## 目录

| 路径 | 内容 |
|---|---|
| `model/` | `RoomBooking.sysml`——唯一事实源（5 需求 / 5 约束） |
| `tools/` | 判据编译、场景派生、判定、归因、变更、追溯图导出、Pilot 校验（`validate-model.ps1`） |
| `out/` | **全部产物**：`ir/`、`oracles/`、`scenarios/`、`judge/`、`trace_registry.json`、`trace_e3*.json`、`trace_graph.json` |
| `docs/` | `experiment.md`（实验记录）、`research.md`（代码图谱研究）、`assets/`（追溯链图 + GitNexus 截图） |
| `integrations/gitnexus/` | GitNexus 集成：`overlay/`（改动源文件）+ `apply.ps1` / `run.ps1` + README |
| `third_party/` | GitNexus 源码快照（**本地，不入库**，见 `third_party/README.md`） |

根目录：`README.md`、`instructions.md`、`AGENTS.md`、`requirements.txt`、`setup.ps1`、`validate-model.ps1`。

## 文档

- [instructions.md](instructions.md)：工作手册（不变式、环境、流程、约定、坑、下一步、历史）。
- [docs/experiment.md](docs/experiment.md)：会议室预订案例的实验记录（术语、设置、结果、环境、LLM 工作流、复跑）。
- [docs/research.md](docs/research.md)：代码图谱 × 模型追溯的探索记录。
- [integrations/gitnexus/README.md](integrations/gitnexus/README.md)：GitNexus 模型追溯层集成（做了什么、怎么用、换机、边界）。

## 第三方代码

`third_party/GitNexus/` 为上游 **GitNexus** 快照（commit `96ba9a4`，1.6.12，2026-12-15），
许可 **PolyForm Noncommercial 1.0.0**（非 OSI 开源；学术非商用可用）。**不入库**，按 commit 取回即可。
本仓库通过 `integrations/gitnexus/overlay/` 给快照打了「模型追溯层」补丁（快照仍是本地副本）；上游部分保留其原许可。

## 链接 / 许可

| 入口 | 地址 |
|---|---|
| 项目主页 | <https://modelcoding.cn> |
| 代码仓库 | <https://github.com/chenpidev/modelcoding> |
| 讨论与问题 | <https://github.com/chenpidev/modelcoding/issues> |

本仓库许可待定；`third_party/` 中的第三方代码保留其原始许可。
