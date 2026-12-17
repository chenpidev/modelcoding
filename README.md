# modelcoding

**以 SysML v2 系统模型为唯一权威源，确定性导出独立验收判据，并做元素级追踪与增量回归。**

> 从一份能程序解析的系统模型出发，让「需求 → 约束 → 判据 → 工件 → 代码」每一环都对得上号；失败时能零推理地定位到模型元素。

[![CI](https://github.com/chenpidev/modelcoding/actions/workflows/ci.yml/badge.svg)](https://github.com/chenpidev/modelcoding/actions/workflows/ci.yml)
[![CD](https://github.com/chenpidev/modelcoding/actions/workflows/cd.yml/badge.svg)](https://github.com/chenpidev/modelcoding/actions/workflows/cd.yml)
[![License: PolyForm Noncommercial](https://img.shields.io/badge/License-PolyForm%20Noncommercial-blue.svg)](LICENSE)

> **许可与来源**：本项目是 [GitNexus](https://github.com/abhigyanpatwari/GitNexus) 1.6.12 的**修改版（fork）**，不是 GitNexus 官方项目，也未获其作者背书。
> 上游代码与本文的修改按 **PolyForm Noncommercial 1.0.0** 提供，**仅限非商业用途**（个人学习、学术研究等）；商业使用请联系 GitNexus 作者。
> 详见 [LICENSE](LICENSE) 与 [NOTICE](NOTICE)。

**在线体验**：<https://175.178.162.35/>（演示登录：账号 `admin` / 密码 `123456`）
**代码仓库**：<https://github.com/chenpidev/modelcoding>

> 域名 `modelcoding.cn` 已解析到同一台服务器、HTTPS 证书也已就绪，但**正在办理腾讯云 ICP 备案**（2026-12-17 起被腾讯云未备案阻断），当前请用上面的 IP 入口；备案通过后主入口改回域名。

![ModelCoding 追溯链视图](docs/assets/gitnexus-trace-view.png)

---

## 这是什么

一个「模型驱动代码生成」的验证实验：输入是一份 **SysML v2** 文本模型（会议室预订 `model/RoomBooking.sysml`），
仓库用确定性脚本把它编译成独立判据、边界场景和追踪登记表，并对多个版本实现做判定、归因与增量变更分析。

配套的 **ModelCoding 界面**把模型层（需求 / 约束 / 判据 / 工件 / 场景）和代码层画在同一张可交互的追溯链上：
点节点就能看源码，右侧还有一个能查图、读源码、给带引用回答的 AI 助手（MiniMax）。

### 想解决的三个问题

1. **规范漂移** —— 需求写在文档/对话里，代码一旦生成就与规范脱钩，没人说得清哪个函数对应哪条要求。
2. **循环自证** —— 模型既写业务代码又写测试，二者共享同一份误读；测试全绿只证明「代码与自己一致」。
3. **演化失控** —— 规范微调一处（例如最小时长 15→30 分钟），不知道哪些函数受影响，只好整模块重写。

### 三条核心思路

| 思路 | 做法 | 区别 |
|---|---|---|
| **模型即规范** | SysML v2 文本记法写系统模型（需求、约束、追踪），一次解析成结构化中间表示 | 规范可程序解析、可版本比对，不是自然语言 |
| **独立判据** | 判据由模型按固定规则**确定性编译**，不调大模型、不读被测代码；结论为 通过 / 失败 / 不可判定 三值 | 判据不迁就实现，「没被测到」不会被静默算成通过 |
| **元素级追踪** | 以元素全局唯一标识为主键建追踪登记表，绑判据、工件与场景；失败零推理查表定位 | 定位不靠调用栈或事后推测 |

---

## 在线体验：点开能看什么

打开 <https://175.178.162.35/> → 登录（演示账号 `admin` / 密码 `123456`）→ 自动进入「会议室预订」示例的「追溯链」视图（仓库目录名 `modelcoding`，界面显示名「会议室预订」）。
地址栏保持干净：`https://175.178.162.35/`（不会带 project / repo / server 参数）。域名入口 <https://modelcoding.cn/> 的 ICP 备案办理中，备案通过后改回域名。

1. **一条链**：左→右为 **需求/约束（同一列） → 场景 → 判据 → 工件 → 调用函数**。每个需求下面紧跟它的约束（同为 SysML v2 模型列）；
   底部图例列全 8 种关系：需求 —约束→ 约束、需求 —场景→ 场景、场景 —覆盖→ 判据、约束 —编译→ 判据、判据 —验证→ 需求、
   判据 —绑定→ 工件、工件 —实现→ 约束、工件 —调用→ 调用函数。
   节点配色：需求蓝、约束琥珀、场景玫红、判据绿、工件紫。
2. **点节点看源码**：点任意节点，代码检查器会打开对应文件并高亮定义行区间
   （需求/约束 → `model/RoomBooking.sysml`；判据 → `out/oracles/room_booking.py`；场景 → `out/scenarios/room_booking.json` 对应条目的行；
   工件/函数 → `out/judge/GOLDEN/impl.py`）。
3. **左侧「环节」页签**：`SysML v2 模型 / 判据 / 场景 / LLM生成代码` —— 按链条的每个阶段列出文件和节点（带行号），
   点条目直达源码；也可以「查看完整文件」。见 [截图](docs/assets/modelcoding-stages.png)。
   「LLM生成代码」是模型驱动生成的实现（`out/judge/GOLDEN/impl.py`）。
4. **ModelCoding AI**（右上角）：问它「需求 R1_Duration 对应哪个判据函数？」它会查图、读文件，给出带行号引用的回答，
   并自动把引用打开到侧边代码区。见 [截图](docs/assets/modelcoding-chat.png)。
5. **四个视图**：默认「追溯链」；「力导向图」是代码全图（含全部代码与文档）；**「文件流」**按 `tools/run_pipeline.py` 的顺序画出文件级流水线：
   `model/RoomBooking.sysml` → IR / 判据 → 场景 → 判定 → 追踪 → `out/trace_graph.json` → 追溯链；箭头旁标着产出它的脚本，点文件名直接看源码。
   **「演示流」**以 R1_Duration 为例，从 SysML v2 模型开始，点「下一步」一步步看判据、场景、判定、追踪、追溯图（6 步）。
   （顺序布局 / 径向布局已隐藏。）
6. **只用官方示例**：不支持导入其他 GitHub 仓库（导入 / 分析入口已移除，界面只展示官方示例白名单）；
   以后加示例：在 `gitnexus-web/src/services/backend-client.ts` 的 `OFFICIAL_EXAMPLES` 加一行 `{ name, displayName }`
   （`name`=仓库目录名，`displayName`=界面示例名；现在是 `modelcoding` → 会议室预订）。

> 在线站带一层前端登录门禁（`admin` / `123456`，仅演示用途）；本地起服务没有这层门禁。

---

## 从文本模型开始的链路

输入就是一份 SysML v2 文本模型（不包含图形化建模那一段）：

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

追溯图里既有**模型 / 判据侧**（需求 → 约束 → 判据 → 工件、场景），也有**代码侧**
（工件函数的 `file`/`line`、`book_room → _new_id` 的调用边）。界面里的「追溯链」就是把这张图分成几列来摆。

---

## 本地跑起来

### 1. 只跑确定性流水线（不调 LLM，不需要 API key）

需要 Python 3.11+（实测 3.12）。

```powershell
.\setup.ps1                                             # Windows：建 .venv、装 pytest、自检环境
.\.venv\Scripts\python.exe tools\run_pipeline.py         # 跑通全链
```

Linux / macOS：`python3 -m pip install pytest && python3 tools/run_pipeline.py`。

一次跑完应看到：5 需求 / 5 约束 / 5 判据 / 11 场景；E2 检出 3/4、4/4、4/4（误报 0、无法判定 0）；
E3 元素级 4/4、工件级 4/4；E3b 判据 5→6、场景 11→13。细节见 [docs/experiment.md](docs/experiment.md)。

### 2. 打开 ModelCoding 界面

需要 Node `^22.18.0 || >=24.11.0`。GitNexus 1.6.12 源码快照不入库，第一次按
[integrations/gitnexus/README.md](integrations/gitnexus/README.md) 的「从零搭」取回并构建（约几分钟），然后：

```powershell
.\integrations\gitnexus\run.ps1        # 启动（默认 4747；首次会自动给本仓库建索引）
# 浏览器打开 http://localhost:4747 → 自动进入「追溯链」（只有一个官方示例时；多个示例会先出现选择页）
```

- 模型 / 判据 / 场景改了：重新跑 `tools/run_pipeline.py`，**刷新页面即生效**（模型层每次请求现读 `out/trace_graph.json`）。
- 代码改了：`node third_party\GitNexus\gitnexus\dist\cli\index.js analyze --index-only --no-stats .` 后重启服务。
- 许可注意：GitNexus 为 **PolyForm Noncommercial 1.0.0**（学术非商用）；我们只通过 `overlay/` 打补丁，快照留在本地。

### 3. 打开 AI 助手（可选）

仓库根放一个 `.env`（已 gitignore，可参考 [.env.example](.env.example)）：

```
MINIMAX_API_KEY=...
MINIMAX_BASE_URL=https://api.minimaxi.com/anthropic
MINIMAX_MODEL=MiniMax-M3
MINIMAX_THINKING_MODE=disabled
```

服务端会经 `/api/local-ai-settings` 自动把它注入界面，走同源代理 `/api/anthropic-proxy` 调 MiniMax（绕开浏览器 CORS）；
真实 key 不会下发到浏览器。也可以不写 `.env`，直接在界面右上角「AI 设置」里填自己的 key。

### 4. 部署

线上在腾讯云 Lighthouse（<https://175.178.162.35/>；域名 modelcoding.cn 已解析、证书已配，腾讯云 ICP 备案办理中；nginx 反代 + Let's Encrypt 域名/IP 双证书 + 前端登录门禁），
push `main` 后 GitHub Actions 自动 CI + CD。服务器布局、证书续期、Secrets 见 [deploy/README.md](deploy/README.md)。

---

## 仓库里有什么

| 路径 | 内容 |
|---|---|
| `model/` | `RoomBooking.sysml` —— 唯一事实源（5 需求 / 5 约束） |
| `tools/` | 判据编译、场景派生、判定、归因、变更、追溯图导出、Pilot 校验（`ValidateSysML.java`） |
| `out/` | **全部产物**：`ir/`、`oracles/`、`scenarios/`、`judge/`、`trace_registry.json`、`trace_e3*.json`、`trace_graph.json` |
| `integrations/gitnexus/` | ModelCoding 界面：`overlay/`（对 GitNexus 的改动源文件）+ `apply.ps1` / `run.ps1` + 详细 README |
| `deploy/` | 腾讯云部署：nginx 配置、systemd unit、部署与证书说明 |
| `.github/workflows/` | CI（确定性流水线 + 界面构建）/ CD（自动部署到腾讯云） |
| `docs/` | `experiment.md`（实验记录）、`research.md`（代码图谱研究）、`assets/`（截图与追溯链图） |
| `third_party/` | GitNexus 源码快照（**本地，不入库**；见 [third_party/README.md](third_party/README.md)） |

根目录：`README.md`、`instructions.md`（开发工作手册）、`AGENTS.md`、`requirements.txt`、`setup.ps1`、`validate-model.ps1`、`.env.example`。

---

## 实验结果（摘要）

- **E2 判定**：模型判据检出 3/4 个缺陷版本，强/弱测试集各 4/4；误报 0，无法判定 0。
- **E3 归因**：元素级 4/4，工件级 4/4（失败后零推理查表定位到模型元素）。
- **E3b 变更**：新增约束 R6 后，判据 5→6、场景 11→13，受影响判据 / 工件可枚举。
- 界面：模型层 29 节点 / 48 边（`out/trace_graph.json`）；叠加完整代码图后节点/边数随索引文件数变化（会随文档改动增长）。

完整数字、环境与复跑方式在 [docs/experiment.md](docs/experiment.md)。

---

## 文档

- [instructions.md](instructions.md)：开发工作手册（不变式、环境、流程、约定、坑、下一步、历史）。
- [docs/experiment.md](docs/experiment.md)：会议室预订案例的实验记录（术语、设置、结果、环境、LLM 工作流、复跑）。
- [docs/research.md](docs/research.md)：代码图谱 × 模型追溯的探索记录。
- [integrations/gitnexus/README.md](integrations/gitnexus/README.md)：界面集成详解（做了什么、怎么用、换机、边界）。
- [deploy/README.md](deploy/README.md)：部署（腾讯云、nginx、证书、CI/CD Secrets）。

有问题或建议：<https://github.com/chenpidev/modelcoding/issues>。

---

## 许可与使用范围

- 本项目是 **GitNexus 1.6.12**（commit `96ba9a4`）的**修改版（fork）**：不是 GitNexus 官方项目，也未获其作者背书。
  上游版权归 Abhigyan Patwari；上游许可为 **PolyForm Noncommercial 1.0.0**。完整条款见 [LICENSE](LICENSE)，署名与改动清单见 [NOTICE](NOTICE)。
- 除另有说明外，本仓库（含对 GitNexus 的修改）按 **PolyForm Noncommercial 1.0.0** 提供，**仅限非商业用途**
  （个人学习、学术研究、教育 / 公共科研机构使用等）。**商业使用请联系 GitNexus 作者取得商业许可**（<https://akonlabs.com>）。
- 改动集中在 `integrations/gitnexus/overlay/`；GitNexus 快照 `third_party/GitNexus/` 不入库。
- 在线演示站仅供学习研究；它是演示环境（前端登录门禁不是生产级认证），按现状提供、不附带担保；AI 对话会把相关上下文发送给 MiniMax（`MiniMax-M3`）。

## 链接

| 入口 | 地址 |
|---|---|
| 在线体验 | <https://175.178.162.35/> |
| 代码仓库 | <https://github.com/chenpidev/modelcoding> |
| 项目主页 | <https://modelcoding.cn/>（ICP 备案办理中，暂用上方 IP） |
| 问题反馈 | <https://github.com/chenpidev/modelcoding/issues> |
