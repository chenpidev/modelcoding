# modelcoding

**以 SysML v2 系统模型为唯一权威源，确定性生成代码与独立验收判据，并做元素级追踪与增量回归。**

> Model-driven coding: one authoritative SysML v2 system model in, deterministic oracles and
> incrementally-maintained code out.

**项目主页**：<https://modelcoding.cn> ｜ **代码仓库**：<https://github.com/chenpidev/modelcoding>

> **接手开发请先读 [instructions.md](instructions.md)**（工作手册：约定、环境、坑、下一步）。
> 本文件只讲"是什么、怎么跑、有什么"。

---

## 这个仓库想解决什么

大模型把编码的边际成本压到接近零之后，真正昂贵的不是"写出代码"，而是：

1. **规范漂移**——需求写在文档/对话里，代码一旦生成就与规范脱钩，无人说得清哪个函数对应哪条要求。
2. **循环自证**——模型既写业务代码又写测试，二者共享同一份误读；测试全绿只证明"代码与自己一致"。
3. **演化失控**——规范微调一处（如最小时长 15→30 分钟），不知道哪些函数受影响，只好整模块重写。

## 三条核心思路

| 思路 | 做法 | 区别 |
|---|---|---|
| **模型即规范** | SysML v2 文本记法写系统模型（需求、约束、状态、端口、追踪），一次解析成结构化中间表示 | 规范可程序解析、可版本比对，不是自然语言 |
| **独立判据** | 判据由模型按固定规则**确定性编译**，不调大模型、不读被测代码；结论为 通过 / 失败 / 不可判定 三值 | 判据不迁就实现，"没被测到"不会被静默算成通过 |
| **元素级追踪** | 以元素全局唯一标识为主键建追踪登记表，绑判据、工件与场景；失败零推理查表定位 | 定位不靠调用栈或事后推测 |

闭环：**模型 → 判据与场景 → 沙箱比对 → 失败按登记表归因 → 局部修复 → 演化时增量回归**。

## 从文本模型开始的链路

本仓库**不包含图形化建模/出图**那一段；输入就是一份 SysML v2 文本模型：

```
models/RoomBooking.sysml                 唯一输入（5 需求 / 5 约束）
   │ build_oracles.py
   ├─→ ir/room_booking.ir.json            中间表示
   └─→ oracles/room_booking.py            独立判据 ×5
   │ gen_scenarios.py
   └─→ scenarios/room_booking.json        边界场景 ×11
   │ run_judges.py
   └─→ runs/judge/                        T_weak / T_strong / 模型判据的判定结果
   │ run_e3.py / run_e3_new.py
   ├─→ trace_registry.json                追踪登记表（元素 → 判据 → 工件 → 场景）
   └─→ runs/trace_e3*.json                归因与增量变更
   │ trace_graph_export.py
   └─→ runs/trace_graph.json              统一追溯图（模型—判据—工件—场景）
```

## 当前状态（2026-12-16）

**会议室预订案例**完整入仓，并已在本仓库内从头跑通：文本模型 → IR → 判据 → 场景 → 判定 → 归因/变更。
代码图谱（GitNexus）接入"模型—判据—工件—符号"追溯链的探索已开始（`docs/explorations/`）。

## 快速开始

```powershell
.\setup.ps1                                              # 建 .venv、装 pytest、自检环境
.\.venv\Scripts\python.exe tools\run_pipeline.py          # 一键跑通确定性全链（不调 LLM）
.\validate-model.ps1 models\RoomBooking.sysml             # 可选：官方 SysML v2 Pilot 校验（需 C:\sysmlcheck）
```

一次跑完应看到：5 需求 / 5 约束 / 5 判据 / 11 场景；E2 检出 3/4、4/4、4/4（误报 0、无法判定 0）；
E3 元素级 4/4、工件级 4/4；E3b 判据 5→6、场景 11→13；E1 汇总 P 9/15、M 15/15。

复跑细节见 [docs/experiment/RERUN-2026-12-16.md](docs/experiment/RERUN-2026-12-16.md)。

## 目录

| 路径 | 内容 |
|---|---|
| `models/` | `RoomBooking.sysml`（唯一事实源：5 需求 / 5 约束） |
| `oracles/` | 模型导出的 5 条独立判据（生成，勿手改） |
| `scenarios/` | 模型算子派生的 11 条边界场景（生成） |
| `ir/` | 中间表示（生成） |
| `tools/` | 判据编译、场景派生、判定、归因、变更、追溯图导出、Pilot 校验（可选） |
| `runs/` | E1–E3 运行证据、追溯图 `trace_graph.json`、汇总表 |
| `trace_registry.json` | 追踪登记表：5 元素 → 5 判据 → 3 工件 → 11 场景（生成） |
| `docs/experiment/` | 实验说明（00–04）与复跑记录 |
| `docs/explorations/` | 代码图谱（GitNexus）探索记录与四层追溯链图 |
| `third_party/` | GitNexus 源码快照（**本地，不入库**，见 `third_party/README.md`） |

## 文档

- [instructions.md](instructions.md)：工作手册（不变式、目录、环境、流程、约定、坑、下一步、历史）。
- [docs/experiment/README.md](docs/experiment/README.md)：SEAI 论文实验说明。
- [docs/explorations/2026-12-16-gitnexus-探针.md](docs/explorations/2026-12-16-gitnexus-探针.md)、
  [docs/explorations/2026-12-16-代码图谱接入-首轮勘察.md](docs/explorations/2026-12-16-代码图谱接入-首轮勘察.md)：代码图谱研究方向。

## 第三方代码

`third_party/GitNexus/` 为上游 **GitNexus** 快照（commit `96ba9a4`，1.6.12，2026-12-15），
许可 **PolyForm Noncommercial 1.0.0**（非 OSI 开源；学术非商用可用）。**不入库**，按 commit 取回即可。

## 链接 / 许可

| 入口 | 地址 |
|---|---|
| 项目主页 | <https://modelcoding.cn> |
| 代码仓库 | <https://github.com/chenpidev/modelcoding> |
| 讨论与问题 | <https://github.com/chenpidev/modelcoding/issues> |

本仓库许可待定；`third_party/` 中的第三方代码保留其原始许可。
