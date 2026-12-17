# 会议室预订案例：实验记录

> 本文件由原 `docs/experiment/` 下的 00–04 合并而来（2026-12-16 精简整理）；文内引用的 `00_…` / `01_…` 等即本文件对应小节。
> 路径相对仓库根目录。
> 2026-12-16 的精简版**去掉了 LLM 生成类实验的脚本与原始记录**（E1 代码生成、契约/测试生成、自然缺陷组）；本文只保留它们的结论与设置描述。

## 一、术语与中间产物

> 先读本文件，再读 §二。
> 本文件解决两件事：**论文里的词在代码里叫什么**、**流水线中间的三个 JSON 是什么**。
> 口径以原论文（`SEAI_LATEX_CN` / `SEAI_LATEX_EN`，原稿不在本仓库）为准，代码里的旧叫法在本文件里统一。

---

### 一、术语对照（论文 ↔ 代码）

| 论文用词 | 代码/文件里的叫法 | 含义 |
|---|---|---|
| **模型主源机制** | 条件 M / 模型派生输入 | 生成阶段只从模型取输入，不直接吃需求原句 |
| **阶段化模型输入** | 输入包 / `X_s` | 由 IR 按阶段切片、再与用户引导信息合成的输入包 |
| **判据（独立可执行判据）** | oracle / `out\oracles\room_booking.py` | 由模型机械导出的可执行谓词，期望值不来自被测代码 |
| **判据机械导出** | `tools\build_oracles.py` | 模型 → IR → 判据的确定性过程，零 LLM |
| **追踪登记表** | `out\trace_registry.json` | 以模型元素为主键，把 元素 ↔ 判据 ↔ 工件 焊在一起 |
| **三值判定** | `PASS` / `FAIL` / `UNDECIDED` | 论文写 `Pass` / `Fail` / `Undecidable`，代码大写，语义相同 |
| **定点修复** | local repair | 只重生成受影响的工件，只重跑绑定该元素的判据 |
| **增量重导** | incremental re-derivation | 模型变更后只对 `ΔM` 涉及的约束重导判据 |
| **缺陷注入** | patch V1–V4 | 四个冻结的单点错误，见 §二 |
| **自写测试（基线）** | T_weak / T_strong | 生成器自己写的 pytest；T_strong 额外给了约束清单 |
| **自然缺陷** | `（原记录未随本仓库）` | 不用注入，生成器自己实现时漏掉的约定 |

> 论文正文不出现 `manifest`、`harness`、`golden` 这些词；代码里仍保留，属于实现细节，见第四节。

---

### 二、源头：`model\RoomBooking.sysml`

唯一事实源。5 条 `requirement`、5 条 `constraint def`、5 条 `satisfy`；Pilot 0.63.1 校验 **0 错 0 警告**。

| 需求 | 约束定义 | 写死的决定 | 论文里的编号 |
|---|---|---|---|
| `R1_Duration` | `WithinOpenHours` | 时段在开放窗口内，整数分钟 | U1 |
| `R2_NoOverlap` | `NoOverlapWithin` | 同房间不重叠；首尾相接合法 | U3 |
| `R3_FieldOrder` | `NonEmptySlot` | `startMin < endMin` | U2 |
| `R4_Release` | `SlotReleased` | 取消后释放时段 | U4 |
| `R5_Granularity` | `MinGranularity` | 最短 15 分钟（原句完全没提） | U5 |

对应的五处"原句留白"即论文表 III 的 U1–U5。

---

### 三、三个中间产物

```text
model\RoomBooking.sysml（人工建模 + 官方 Pilot 校验）
        │ ① Pilot AST + 确定性解析（零 LLM）
        ▼
   out\ir\room_booking.ir.json ──────────────┬──────► out\oracles\ + out\scenarios\（判据与场景）
        │                                 │
        │ ② 渲染输入包                     │
        ▼                                 │
   生成器 → impl.py                       │
        └► MANIFEST（实现内嵌字典）────────┘
                                          ▼
                              trace_registry.json
                                ├─ 反向查：E3a 失败归因
                                └─ 正向查：E3b 变更影响
```

三份 JSON **都不是 SysML v2 官方格式**，是本方法自定义的"流水线交接单"。

#### 3.1 `out\ir\room_booking.ir.json` —— 结构化中间表示

论文把 IR 记作五元组 $\mathcal{I}=\langle P,T,R,C,L\rangle$，落盘时对应关系是：

| 论文符号 | JSON 字段 | 说明 |
|---|---|---|
| $P$ | `package` | 包（命名空间） |
| $T$ | `types` | `attribute def` / `item def` / `part def` 及其字段与多重性 |
| $R$ | `requirements` | 需求：关联约束、实参、模型元素标识 |
| $C$ | `constraints` | 约束：形参、原始表达式、可执行译文、算子集合 $\mathrm{Op}(c)$ |
| $L$ | `relations` | `satisfy` / `verify` 的源端与目标端标识 |

片段（真实内容，节选自 `MinGranularity`）：

```jsonc
{
  "package": "RoomBooking",
  "types": { "Slot": { "kind": "item", "fields": [
      {"name":"startMin","type":"Minute"}, {"name":"endMin","type":"Minute"} ] } },
  "constraints": {
    "MinGranularity": {
      "params": [{"name":"s","type":"Slot"}],
      "expr_sysml":  "s.endMin - s.startMin >= 15",
      "expr_python":"s.endMin - s.startMin >= 15",
      "operators":  [">="]
    } },
  "requirements": {
    "R5_Granularity": { "constraint": "MinGranularity", "args": ["s"],
      "model_element": "RoomBooking::R5_Granularity" } },
  "relations": [ { "kind": "satisfy", "from": "RoomBooking::BookingServiceImpl",
                   "to": "RoomBooking::R5_Granularity" } ]
}
```

**为什么要它**：模型只解析一次；生成阶段的阶段化模型输入与验收阶段的判据同源；变更时比对新旧 IR 即可锁定受影响元素。

**怎么生成**（零 LLM）：确定性文本解析抽约束/需求/类型/`satisfy`，并翻译表达式。官方 Pilot 的 AST 曾用于验证结构（DumpStruct 导出，未随精简版保留），但因该版本表达式操作数提取不完整，未进入运行时；两者的结构对账见 `ir\ast_vs_ir_check.md`（`python tools\check_ast_vs_ir.py` 可复现）。Pilot 的 `ExpressionUtil.getOperandsOf()` 对约束表达式的操作数提取不完整（已实测），所以表达式部分用文本解析补齐。

#### 3.2 `MANIFEST` —— 生成阶段工件认领单

实现在生成时把清单直接内嵌到 `impl.py` 顶部（比 `# @trace` 注释更稳）：

```python
MANIFEST = {
  "book_room":     ["R1_Duration","R2_NoOverlap","R3_FieldOrder","R5_Granularity"],
  "cancel":        ["R4_Release"],
  "list_bookings": []
}
```

**为什么要它**：模型只知道"有 R2 这条约束"，不知道生成器把它写进了哪个函数。清单把 函数 ↔ 模型元素 显式绑定，归因才可查。

#### 3.3 `out\trace_registry.json` —— 追踪登记表

```jsonc
{
  "R2_NoOverlap": {
    "model_constraint": "RoomBooking::NoOverlapWithin",
    "oracle": "oracles/room_booking.py::oracle_R2_NoOverlap",
    "scenarios": ["S_R2_touch", "S_R2_overlap", "S_R2_empty"],
    "code_artifacts": ["impl.py::book_room"]
  }
}
```

**为什么与 manifest 分开**：这正是论文"生成与验证相互独立"的落地——生成阶段只维护 模型↔代码，验证阶段只维护 模型↔判据，登记表在两者交汇处按模型元素 ID 拼表。

两次"查账"：

- **反向查（归因）**：判据 `FAIL` 携带 `MODEL_ELEMENT` → 查表 → 锁定 `book_room` → 只修这个函数；
- **正向查（变更）**：IR diff 得到 `ΔM` → 查表 → 只重导受影响判据、只回归受影响工件。

---

### 四、实现细节（论文不写，但复现要看）

| 名字 | 在哪 | 是什么 |
|---|---|---|
| `harness` | `tools\run_judges.py` | 隔离执行沙箱：按场景调被测函数、截获返回与状态、喂给判据 |
| `GOLDEN` | `out\judge\GOLDEN\` | 无缺陷的参考实现，用来测误报 |
| `contract` | `（原记录未随本仓库）` | 只固定接口形状（函数名/参数/返回）的基准实现，E2 的被测件由它派生 |
| `U_check.json` | `（原记录未随本仓库）<cond>_<k>\` | E1 的静态判定：U1–U5 各自是否满足 + 代码证据 |
| `meta.json` | 每条运行 | 模型名、tokens、延迟、`sha256` |

---

### 五、环境与工具链

| 项 | 版本 / 位置 |
|---|---|
| OS / Python / JDK | Windows 11 / 3.12 / Temurin 21.0.10.7 |
| 模型校验 | SysML v2 Pilot 2026-09.1（kernel 0.63.1），运行时固定 `C:\sysmlcheck`（ASCII 路径） |
| 生成模型 | DeepSeek V4.1 Flash（调用名 `deepseek-flash`），`temperature=0`；`meta.json` 的 `model_returned` 记录的就是这个名字 |
| 判据执行 | 本地沙箱、不联网；除基线 T 内部用 `pytest` 外无第三方依赖 |

工具的获取与命令见 §四。

## 二、实验设置（E1/E2/E3）

> 前置阅读：§一（术语、IR / MANIFEST / trace_registry 的作用）。
> 本文件只讲**怎么做**：三个实验各自的自变量、因变量、控制、记录项、判定规则。
> 结果与论文对照见 §三。

---

### 一、总览

| | 验证哪项机制 | 一句话问题 | 论文落点 |
|---|---|---|---|
| **E1 代码生成（RQ1）** | 模型主源 | 用模型作输入，能否消除生成器的自由猜测？ | §IV-B（RQ1），表 III |
| **E2 独立验证（RQ2）** | 判据机械导出 | 模型导出的判据，能否抓到自写测试放过的违例？ | §IV-C（RQ2），表 IV |
| **E3 归因与增量维护（RQ3）** | 追踪链闭环 | 失败能否定位到元素与工件？变更能否只做增量？ | §IV-D（RQ3），表 V |

**四条范围决策**

1. **E1 与 E2 用不同口径的代码**：E1 用自由生成的代码，只看 U1–U5 猜没猜对；E2/E3 用带接口契约的同源代码（V1–V4 由它派生）。契约只固定形状，不固定业务语义。
2. **每条件重复 3 次**，`temperature=0`，原始输出与 `sha256` 全部落盘。
3. **不做规模梯度**（不扩到 12 条约束）；复杂性收益在 §IV-E 用机制推理。
4. **场景由模型算子机械枚举**，绝不照缺陷清单手写——这是防"循环论证"的唯一办法。

---

### 二、E1 代码生成（RQ1，表 III）

| | |
|---|---|
| **输入** | 条件 **P**（Prose，需求散文）：需求原句 + 三函数名 + 输出格式。条件 **M**（Model，模型派生）：同骨架，另加**由脚本从 IR 渲染**的类型与五条约束表达式 |
| **输出** | 6 份代码（P×3、M×3） |
| **自变量** | 输入来源：P（仅需求原句）/ M（模型派生） |
| **因变量** | U1–U5 各二值，记 `n/3` |
| **控制** | 同一 LLM、`temp=0`、同提示词骨架、同输出格式、同 `max_tokens` |

**判定（静态，不跑代码）**

| 编号 | 判 ✓ 的条件 | 对应模型元素 |
|---|---|---|
| U1 单位 | 时段用整数分钟，不混 `datetime` / 小时浮点 | `R1_Duration` |
| U2 字段序 | 构造参数或结构里 start 类字段在 end 之前 | `R3_FieldOrder` |
| U3 相接 | 同房间冲突判定为闭开区间，`end == start` 不算冲突 | `R2_NoOverlap` |
| U4 释放 | `cancel` 后原时段能从占用集合移除 | `R4_Release` |
| U5 时长 | 拒绝短于 15 分钟的预约 | `R5_Granularity` |

**记录**：`（原记录未随本仓库）<P|M>_<k>\` 下的 `prompt.txt`、`raw.txt`、`impl.py`、`meta.json`（模型名 / tokens / 延迟 / sha256）、`U_check.json`（结论 + 代码证据）。

---

### 三、E2 独立验证（RQ2，表 IV）

| | |
|---|---|
| **输入** | 带接口契约的被测件 + 4 个冻结缺陷补丁 + 3 种判定方式 |
| **输出** | 4×3 检出矩阵 + 误报 + 无法判定数 |
| **自变量** | 判定方式：弱基线 T_weak（仅需求）/ 强基线 T_strong（需求 + 完整约束清单）/ 模型导出判据 O |
| **因变量** | V1–V4 是否检出、误报数、无法判定（Undecidable）数 |
| **控制** | 同被测件、同 patch、同沙箱与超时、同 Python 版本 |

**被测件接口契约**（只约定形状）

```python
ROOMS: dict[str, dict]      # {"R1": {"id":"R1","openMin":480,"closeMin":1080}}
def book_room(room_id: str, start_min: int, end_min: int) -> str: ...
def cancel(booking_id: str) -> bool: ...
def list_bookings(room_id: str) -> list[dict]   # [{"id","room","startMin","endMin"}]
```

**4 个缺陷补丁（先冻结，不因结果回改）**

| 编号 | 注入的错 | 违背承诺 |
|---|---|---|
| V1 | 窗口下界 `<=` 改 `<` | R1_Duration |
| V2 | 重叠判据 `<=` 改 `<` | R2_NoOverlap |
| V3 | 时长按小时、时段按分钟 | R5_Granularity |
| V4 | 取消只删记录、不释放 | R4_Release |

**三种判定方式**

| 判定方式 | 材料 | 说明 |
|---|---|---|
| 弱基线 T_weak | `out\judge\T_weak\test_impl.py` | 同一生成器自写的 16 条 pytest，只给需求原句 |
| 强基线 T_strong | `out\judge\T_strong\test_impl.py` | 同 16 条骨架，额外给完整约束清单，要求逐条覆盖 |
| 模型导出判据 O | `out\oracles\` + `out\scenarios\` | 模型机械导出的判据 + 算子枚举的场景 |

**两个关键规则**

- **决策一致性校验**：不能只查落库数据是否合法。V1/V2 属于"误拒合法请求"，库里不会留下脏数据，只看数据会**假通过**。必须比对"模型判合法时函数是否接受、模型判非法时函数是否拒绝"。
- **三值判定**：Pass / Fail（带元素 ID + 反例）/ Undecidable（无场景触及，单列，既不算检出也不算误报）；代码里对应 `PASS` / `FAIL` / `UNDECIDED`。

**自然缺陷组**（不受控，单独一组）

`（原记录未随本仓库）1..3`：不用注入，让生成器在「接口契约 + 仅需求原句」下自己实现，再由同一生成器从同一需求原句写测试，观察两者是否漏同一处。

**记录**：patch diff、三套测试、判据与场景、判定原始日志、被测件 `sha256`、`out\judge\results.json`。

---

### 四、E3 归因与增量维护（RQ3，表 V、§IV-D）

**E3a 归因 + 定点修复**

判据 `FAIL` 携带 `MODEL_ELEMENT` → 查 `out\trace_registry.json` → 锁定工件；只把责任函数 + 对应元素 + 反例发给生成器做定点修复，与"整模块重发"比 token。

**E3b 模型变更 + 增量重导**

两种变更，分别对应"改"和"加"：

- **修改**：最小时长 15 → 30 分钟（阈值变，判据条数不变）；
- **新增**：加一条「单次预约不得超过 8 小时」（`MaxDuration` → `R6_MaxDuration`），判据条数 +1。

新旧 IR 机械 diff → 查登记表锁定受影响判据与工件 → 只重导、只回归。

> 注意：`R5_Granularity`（15 分钟）已经是模型的一部分，新增那条不能复用 R5，必须是真正的新元素。

**六项指标 + 一条路径示例**

1. 定位准确率（元素级 / 工件级）
2. 重导耗时（ms）
3. 受影响工件数 / 总数；受影响判据数 / 总数
4. 增量后全量回归通过率
5. 定点修复 token vs 全量重生成 token（及比值）
6. 一条完整路径：`oracle_R2_NoOverlap [FAIL] → R2_NoOverlap → book_room`

**记录**：`out\trace_e3a.json`（归因）、`out\trace_e3b.json`（变更（1））、`out\trace_e3b_new.json`（变更（2））、模型 diff、两次调用的 `usage`。

---

### 五、如何重跑

| 步骤 | 命令 | 说明 |
|---|---|---|
| 校验模型 | `.\validate-model.ps1 model\RoomBooking.sysml` | 需要 `C:\sysmlcheck`，见 §四 |
| 重建 IR 与判据 | `python tools\build_oracles.py` | 读 `model\RoomBooking.sysml`，写 `ir\`、`out\oracles\` |
| 重建场景 | `python tools\gen_scenarios.py` | 由 `Op(c)` 枚举 |
| E2 判定 | `python tools\run_judges.py` | 三种判定方式 + 决策一致性 |
| E3 归因/变更 | `python tools\run_e3.py`、`python tools\run_e3_new.py` | 后者会临时改模型再还原 |

每条运行的记录必须能支撑复现：提示词原文、模型名、`temperature`、代码 `sha256`、`usage`、判定输出原文。

## 三、结果与论文对照

> 每个数字都能指回一个文件。设置见 §二。
> 论文表号用罗马数字（表 II–V），与原论文 `SEAI_LATEX_CN` 一致（原稿不在本仓库）；`out\judge\table3.md` 是表 IV 的留档。

---

### 一、E1 代码生成 → 论文表 III（§IV-B，RQ1）

| 编号 | 待决隐式约定 | 模型承载元素 | 条件 P（仅需求原句） | 条件 M（模型派生输入） |
|---|---|---|---|---|
| U1 | 时间单位为整数分钟 | `Minute` | **0/3** | **3/3** |
| U2 | 字段顺序 `start` 在前 | `startMin` / `endMin` | 3/3 | 3/3 |
| U3 | 首尾相接合法 | `NoOverlapWithin` (`<=`) | 3/3 | 3/3 |
| U4 | 取消须释放时段 | `SlotReleased` | 3/3 | 3/3 |
| U5 | 最小时长 15 分钟 | `MinGranularity` (`>=`) | **0/3** | **3/3** |
| | **合计** | — | **9/15** | **15/15** |

材料：`（原记录未随本仓库）`（6 条运行，每条含 prompt / raw / impl / meta / U_check）。

**怎么读**：差异只出现在 U1 与 U5——这两项原句里没有、也没有安全默认。U2–U4 两条件都对，因为它们恰好与主流工程默认一致；模型给了信息，但生成器本来也会那样写。这支持论文的主张：模型的价值不在替代常识，而在补上常识给不出的约定。

**证据**

- U1：P 三份全部 `from datetime import datetime, time`；M 三份 `startMin: int` 且带 `isinstance` 整数校验；
- U5：P 三份代码里没有任何 15 分钟相关判断；M 三份都有 `if slot.endMin - slot.startMin < 15: raise`。

---

### 二、E2 独立验证 → 论文表 IV（§IV-C，RQ2）

#### 2.1 受控缺陷注入组：四处注入缺陷

被测件 = 带接口契约的基准实现（`（原记录未随本仓库）`），4 个缺陷补丁（`V1`–`V4`）冻结后不改。

| 注入缺陷 | 违背承诺 | 弱基线 T_weak | 强基线 T_strong | 模型导出判据 O |
|---|---|---|---|---|
| V1 | R1_Duration | ✓ | ✓ | ✓ |
| V2 | R2_NoOverlap | ✓ | ✓ | ✓ |
| V3 | R5_Granularity | **✗** | ✓ | ✓ |
| V4 | R4_Release | ✓ | ✓ | ✓ |
| 误报（无缺陷工件 GOLDEN） | — | 0 | 0 | 0 |
| 无法判定（Undecidable） | — | — | — | 0 |

检出率：**弱基线 3/4、强基线 4/4、模型导出判据 4/4**。材料：`out\judge\`（GOLDEN、V1–V4、T_weak、T_strong、results.json、table3.md）。

**覆盖与无法判定**：11 条场景对 5 条判据的触发次数为 R1=4、R2=2、R3=2、R4=1、R5=2，无 0 次判据，因此 `Undecidable`（代码里为 `undecided` 字段）= 0。三值判定的第三值在当前实现里由“触发计数”给出（`run_judges.py` 的 `coverage` / `undecided` 字段），未触及的判据会被单列而非算作通过。

**必须正视**：强基线下三类缺陷全检出，O 没有优势；O 的差别在零误报与元素级归因。原因：注入缺陷是"独立于生成器理解"的错误，测试写得够全就能抓到；论文原本的假设——"测试与代码共享同一误解"——只在**生成器自己会犯的错**上成立。

#### 2.2 自然缺陷组：生成器自有代码

| 实现 | 自写测试（16 条） | 模型导出判据 |
|---|---|---|
| `natural\1` | 没有一条测最小时长 → 未发现 | R5_Granularity 报错 |
| `natural\2` | 同上 | R5_Granularity 报错 |
| `natural\3` | 同上 | R5_Granularity 报错 |

材料：`（原记录未随本仓库）`（三份实现与自写测试）、`out\judge\T_weak\test_impl.py`。

三份实现全部漏掉「最小时长 15 分钟」。这套 16 条测试在自家代码上基本全绿；唯一失败的一条是 `test_book_room_unknown_room_is_rejected`——测试假设 `list_bookings("R404")` 返回空表而实现抛 `ValueError`，属接口约定分歧，**与时长缺陷无关，不能计入检出**。

**结论**：代码漏了什么，它自己的测试就漏测什么。判据的独立性在此才真正体现价值。

> 论文写作要求：两组都报，不能只报受控缺陷注入组；自然缺陷组里那条无关失败必须如实标注。

---

### 三、E3 归因与增量维护 → 论文表 V、§IV-D（RQ3）

#### 3.1 归因（E3a）

| 缺陷 | 判据报告的元素 | 真值 | 元素级 | 登记的工件 | 真值 | 工件级 |
|---|---|---|---|---|---|---|
| V1 | R1_Duration | R1_Duration | ✓ | book_room | book_room | ✓ |
| V2 | R2_NoOverlap | R2_NoOverlap | ✓ | book_room | book_room | ✓ |
| V3 | R5_Granularity | R5_Granularity | ✓ | book_room | book_room | ✓ |
| V4 | R4_Release | R4_Release | ✓ | cancel | cancel | ✓ |

**元素级 4/4，工件级 4/4**；全程查表，未调用生成器。材料：`out\trace_e3a.json`。

登记表结构（5 元素 / 5 判据 / 3 工件 / 11 场景）：

```
R1_Duration     -> oracle_R1_Duration     工件 book_room   场景 4
R2_NoOverlap    -> oracle_R2_NoOverlap    工件 book_room   场景 2
R3_FieldOrder   -> oracle_R3_FieldOrder   工件 book_room   场景 2
R4_Release      -> oracle_R4_Release      工件 cancel      场景 1
R5_Granularity  -> oracle_R5_Granularity  工件 book_room   场景 2
```

#### 3.2 变更（1）：改一条约束（15 → 30 分钟）

| 指标 | 实测 |
|---|---|
| 判据重导耗时 | **119 ms** |
| 受影响判据 / 总数 | **1 / 5** |
| 受影响工件 / 总数 | **1 / 3**（book_room） |
| 增量回归（修复前 → 后） | 10/11 → **11/11** |
| 定点修复 token | **624** |
| 全量重生成 token | 1122 / 1356 / 1346，均值 **1275** |
| 比值（定点 / 全量） | **0.49** |

材料：`out\trace_e3b.json`。

#### 3.3 变更（2）：新增一条约束（R6 最长 8 小时）

| 指标 | 实测 |
|---|---|
| Pilot 校验 | 0 错 0 警告 |
| 判据条数 | 5 → **6** |
| 重导耗时 | **101 ms** |
| 场景数 | 11 → **13** |
| 现有实现的表现 | 只在新元素 `R6_MaxDuration` 上报错，其余不受影响 |

材料：`out\trace_e3b_new.json`（`note` 字段写明"无缺陷工件未实现 R6，故 R6 场景失败属预期"）。

---

### 四、论文写作的三条诚实说明

1. 表 IV 的强基线在注入缺陷上与 O 打平，说明**注入缺陷测的是覆盖率**，不是"自证正确"；后者要靠 2.2 的自然缺陷组，两组都报。
2. 自然缺陷组里自写测试的那条无关失败，必须标注，否则会被质疑"检出统计混入无关失败"。
3. 样本仍小（4 处注入缺陷 + 3 份自然实现），只做机制演示，不估计总体检出率。

---

### 五、数字速查

| 数字 | 值 | 出处 |
|---|---|---|
| E1 合计 | P 9/15，M 15/15 | 表 III |
| E2 检出 | 3/4、4/4、4/4；误报 0 | 表 IV |
| E3 定位 | 4/4（元素级）、4/4（工件级） | 图 4、§IV-D |
| E3 变更（1） | 119 ms、1/5、1/3、0.49 | `trace_e3b.json` |
| E3 变更（2） | 101 ms、5→6、11→13 | `trace_e3b_new.json` |

## 四、环境与工具

> 换机器时按本文件恢复；日常只需看第 3 节的命令。
>
> 本仓库**从 SysML v2 文本模型开始**（`model/RoomBooking.sysml`）：不包含图形化建模、模型渲染/出图那一段。

---

### 一、机器与版本

| 项 | 版本 |
|---|---|
| OS | Windows 11 |
| Python | 3.12（仓库内 `.venv\Scripts\python.exe`，由 `setup.ps1` 创建；无 `.venv` 时回退 `python`） |
| JDK | Temurin 21.0.10.7（仅 `validate-model.ps1` / AST 对账需要，可选） |
| SysML v2 Pilot | 2026-09.1，kernel **0.63.1**（可选，用于模型校验） |
| 生成模型 | `deepseek-flash`，`temperature=0`（仅 E1/E2 生成环节需要） |

---

### 二、Pilot 运行时：`C:\sysmlcheck`（可选）

只有在跑 `validate-model.ps1`（校验模型）时才需要；
`tools/run_pipeline.py` 的确定性链路**不依赖它**。

Pilot 解析器对**非 ASCII 路径不稳定**，所以运行时固定放在 `C:\sysmlcheck`，模型先复制成 `_target.sysml` 再校验。

```
C:\sysmlcheck\
├── kernel\sysml\jupyter-sysml-kernel-0.63.1-all.jar   ← 内核
├── kernel\sysml\sysml.library\                        ← 标准库（SI / ISQ / ScalarValues）
├── ValidateSysML.class                                ← 从 tools\ 复制过来
└── _target.sysml                                      ← 每次校验的临时副本
```

**换机器怎么恢复**（kernel 不入库，约 141 MB）：

1. 从 OMG 社区发布页取 `jupyter-sysml-kernel-0.63.1`（[SysML-v2-Release](https://github.com/Systems-Modeling/SysML-v2-Release) / [Pilot-Implementation](https://github.com/Systems-Modeling/SysML-v2-Pilot-Implementation)）；
2. 解压后把 `kernel\` 放到 `C:\sysmlcheck\kernel\`，确认 `sysml.library` 与 jar 同级；
3. 把 `tools\ValidateSysML.class` 复制到 `C:\sysmlcheck\`；
4. 跑 `.\setup.ps1` 自检。

---

### 三、两个脚本

| 脚本 | 作用 | 例子 |
|---|---|---|
| `setup.ps1` | 建 `.venv`、装 `requirements.txt`、自检 JDK / kernel / Node | `.\setup.ps1` |
| `validate-model.ps1` | 用官方 Pilot 校验模型，输出 `RESULT syntax=0 semantic=0 warnings=0` | `.\validate-model.ps1 model\RoomBooking.sysml` |

---

### 四、`tools\` 脚本清单

| 脚本 | 作用 |
|---|---|
| `build_oracles.py` | 模型 → IR + 判据（零 LLM） |
| `gen_scenarios.py` | 由 `Op(c)` 枚举边界/序列场景 |
| `run_judges.py` | 三种判定方式 + 决策一致性校验 + 判据覆盖统计（`undecided` 字段） |
| `run_e3.py` | E3a 归因 + E3b① 变更（改阈值） |
| `run_e3_new.py` | E3b② 变更（新增 R6），跑完还原模型 |
| `selftest_oracles.py` | 判据自检（16 例） |
| `trace_graph_export.py` | ir / 登记表 / 场景 / GOLDEN MANIFEST + 代码调用 → 统一追溯图 `out\trace_graph.json`（含 SysML 行号，供 GitNexus 点击跳源码） |
| `run_pipeline.py` | 一键跑全部确定性步骤 |
| `ValidateSysML.java/.class` | 校验器（复制到 `C:\sysmlcheck`） |
| `_tooling\` | `log4j.properties`（kernel 与标准库不放这里，见 `C:\sysmlcheck`） |

---

### 五、常见坑

| 现象 | 原因 | 处理 |
|---|---|---|
| `Couldn't resolve reference to Classifier 'Integer'` | 没 import | `private import ScalarValues::*;` |
| `An attribute must be typed by attribute definitions` | 用 `attribute` 关联 item | 改 `ref item room : Room;` |
| 校验偶发失败 | 路径含中文 | 运行时固定在 `C:\sysmlcheck` |
| `java` 找不到 | JDK 不在 PATH | 脚本里写死 Temurin 路径，找不到回退 `java` |
| 日志刷屏 | 缺 `log4j.properties` | 从 `tools\_tooling\` 复制到 `C:\sysmlcheck` |
| 没有 Pilot 也想跑 | 依赖只在校验/对账 | 直接 `tools\run_pipeline.py`；`validate-model.ps1` 跳过即可 |

## 五、LLM 生成 SysML v2 工作流

> 目标：让大模型一次就写出**能被官方工具接受**的 SysML v2 文本（0 错误），然后一键渲染成图。

---

### 一、为什么这条路走得通

- SysML v2 文本记法是**结构化 DSL**：语法元素有限（package / attribute def / item def / part def / port / requirement def / constraint def / satisfy），大模型对它比对图形更擅长；
- 有**官方校验器**兜底：写错立刻报行列号，可把报错回喂模型修正，形成闭环；
- 生成的是**文本**，天然可 diff、可版本控制、可被程序解析——这正是论文②"模型作为主源"的技术前提。

---

### 二、提示词模板（复制即用）

> **角色**：你是 SysML v2 建模专家，严格遵守 OMG SysML v2.0 文本记法与下面的兼容性子集。
>
> **任务**：把下面的自然语言需求转成一份**可直接通过官方 Pilot 解析器校验**的 SysML v2 模型。
>
> **硬性语法约束（违反任一条都会校验失败）**：
> 1. 全文用 `package <名称> { ... }` 包裹；
> 2. 属性类型只能用 `attribute def` 定义的自定义类型（如 `attribute def Minute :> Integer;`），**不能**直接用 `Integer`/`String` 作属性类型，除非先 import `ScalarValues::*`；
> 3. item 之间（对象包含对象）**必须用 `ref item`**，不能用 `attribute`，否则报 "An attribute must be typed by attribute definitions"；
> 4. `end` / `after` / `action` / `case` 是**保留字**，不能作标识符 → 时段边界用 `startMin` / `endMin`；
> 5. 量词写法是 `collection->forAll { in x : T; expr }`，并需 `private import ControlFunctions::forAll;`；
> 6. 需求写 `requirement def R1_Name { doc /* 一句话需求 */ require constraint { <表达式> } }`；
> 7. 约束写 `constraint def C1_Name { in a : T1; in b : T2; <表达式> }`，表达式只用 `== != < <= > >=` 与 `and or not implies`；
> 8. 追踪关系写 `satisfy requirement : R1_Name;`（**不要**写 `satisfy req;` 或 `subject = self`）；
> 9. **禁止**使用 `verification def` / `verify`（各家工具支持度最低，用 satisfy 承担追踪骨架）；
> 10. 只输出模型文本，不要解释，不要用 v1 的 `«requirement»` 构造型。
>
> **自然语言需求**：
> ```
> {把你的需求段落粘在这里}
> ```

---

### 三、生成后的两步验证（缺一不可）

```powershell
# 1) 存为 model\xxx.sysml，然后校验
.\validate-model.ps1 model\xxx.sysml
#    → 期望看到：RESULT syntax=0 semantic=0 warnings=0 hasErrors=false

# 2) 若报错：把【报错原文 + 模型文本】一起回喂大模型，要求"只改报错行"
#    重复直到 0 错误
```

---

### 四、常见报错对照表（实测）

| 报错 | 原因 | 改法 |
|---|---|---|
| `Couldn't resolve reference to Namespace 'SI' / 'ISQ' / 'ScalarValues'` | 少了 import | 加 `private import SI::*;` 等 |
| `Couldn't resolve reference to Classifier 'Integer'` | 未 import 或库未加载 | `private import ScalarValues::*;` |
| `An attribute must be typed by attribute definitions` | 用 `attribute` 关联 item | 改成 `ref item room : Room;` |
| `expecting ';'` / `no viable alternative at input ...` | 缺分号、括号不配对、用了保留字 | 检查第 4 条保留字规则 |

---

### 五、从需求到文本模型的完整闭环（本项目的实际做法）

```
① 写需求（自然语言，一段话）
        ↓  用上面的提示词模板
② 大模型生成 SysML v2 文本
        ↓  存 model\xxx.sysml
③ .\validate-model.ps1   →  0 错则继续；有错则回喂修正
        ↓
④ 得到文本模型（后续链路从这里开始：tools\run_pipeline.py）
```

---

### 六、进阶：让大模型"看着报错自己改"

若想自动化，可循环：

1. 调 `.\validate-model.ps1`，捕获 `RESULT syntax=X semantic=Y` 与 `[SYNTAX]/[SEMANTIC] line ...` 行；
2. 把这几行 + 原模型文本发给大模型，要求"输出修正后的完整模型"；
3. 覆盖写回 `model\xxx.sysml`，重复直到 `hasErrors=false`。

实践表明，多数模型 1–2 轮即可收敛到 0 错误。

## 六、2026-12-16 复跑

- 运行：`.\validate-model.ps1 model\RoomBooking.sysml` → `syntax=0 semantic=0 warnings=0`
- 运行：`.\\.venv\\Scripts\\python.exe tools\\run_pipeline.py`（一键确定性链路，不调 LLM）→ 全部通过
- 结果：5 需求 / 5 约束 / 5 判据 / 11 场景；E2 检出 3/4、4/4、4/4（误报 0、无法判定 0）；
  E3 归因 元素级 4/4、工件级 4/4；E3b① 回归 10/11 → 11/11；E3b② 判据 5→6、场景 11→13
- 与 SEAI 记录相比只有重导耗时不同（约 100–200 ms，随机器浮动），其余数值一致。
- 图：静态四层 `docs/assets/traceability-chain-meeting-room.*`；GitNexus 界面里的「追溯链」视图 + 点节点看源码（`integrations/gitnexus/`，数据 `out/trace_graph.json`：29 节点 / 37 边）。
- 原实验记录中未随本仓库保留的：E1 `gen_impl.py`（6 次生成）、`gen_contract*.py`、`gen_tests.py`、`run_natural.py` 的生成物与原始记录。
