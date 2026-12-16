# 实验记录（SEAI 论文②：模型主源 / 判据导出 / 追踪闭环）

> 本文件随实验材料拷贝自 SEAI 论文的实验记录目录。文中 `models\`、`runs\`、`tools\`、`oracles\` 等路径均**相对仓库根目录**（本文件位于 `docs/experiment/`）。
> 2026-12-16 的复跑记录见 [RERUN-2026-12-16.md](RERUN-2026-12-16.md)。

更新：2026-12-07 | 状态：实验已完成，材料已合并（原 `SysMLv2_建模实验` 并入本目录）

本目录是**一份材料、三种用途**：

| 用途 | 看哪里 |
|---|---|
| 复现论文里的全部数字 | `runs\` + `tools\` + `02_结果与论文对照.md` |
| 重新校验/渲染模型 | `models\` + `*.ps1`（运行时见 `04_环境与工具.md`） |
| 论文图 2 与图 4 的源文件 | `figures\` |

---

## 一、目录地图

```
实验记录\
├── README.md                    本文件
├── 00_术语与中间产物.md          术语（按论文口径）、IR / 登记表结构
├── 01_实验设置.md                E1/E2/E3 的自变量、因变量、控制、记录项
├── 02_结果与论文对照.md          实测数字 ↔ 论文表 II/III/IV
├── 03_建模与出图.md              语义模型 / 出图简化版 / M-Design 出图
├── 04_环境与工具.md              Pilot 运行时、脚本清单、常见坑
├── 05_LLM生成SysMLv2工作流.md    提示词模板与报错对照
├── models\
│   ├── RoomBooking.sysml        ★ 唯一事实源（5 需求 / 5 约束 / 5 satisfy）
│   ├── RoomBooking_Simple.sysml  只画结构的示意图模型（Pilot 渲染示例用）
│   └── render\                  M-Design 出图专用：present（BDD）/ present2（需求图）
├── tools\                       实验脚本 + 校验渲染程序 + _tooling\ 配置
├── ir\  oracles\  scenarios\    中间表示、判据、场景
├── runs\                        运行证据
│   ├── gen\          E1：P_1..3 / M_1..3
│   ├── judge\        E2 受控缺陷注入组：GOLDEN / V1..V4 / T_weak / T_strong
│   ├── natural\      E2 自然缺陷组：1..3
│   ├── contract\     接口契约实现的生成记录
│   └── trace_e3a.json / trace_e3b.json / trace_e3b_new.json
├── figures\                     论文图源（图 2(a)(b)、图 4）
└── trace_registry.json          ★ 追踪登记表（5 元素 / 5 判据 / 3 工件 / 11 场景）
```

---

## 二、与论文的对照

| 论文位置 | 内容 | 材料 |
|---|---|---|
| 表 III | E1：两条件 × U1–U5，P 9/15、M 15/15 | `runs\gen\` |
| 表 IV | E2 受控缺陷注入组：弱基线 3/4、强基线 4/4、模型导出判据 4/4，误报 0 | `runs\judge\` |
| （正文） | E2 自然缺陷组：三份实现均漏 R5，自写测试 16 条无一测时长 | `runs\natural\` |
| 图 4 | 追踪登记表三层映射：5 元素 → 5 判据 → 11 场景 | `trace_registry.json` |
| 表 V | E3a 归因 4/4；E3b① 119 ms、1/5 判据、624 vs 1275 token | `runs\trace_e3*.json` |
| 表 V | E3b② 新增 R6：5→6 判据、101 ms、13 场景 | `runs\trace_e3b_new.json` |
| 图 2(a) / 图 2(b) | 定义与使用视图 / 需求视图 | `figures\_sm_bdd.png`、`figures\_sm_req.png` |
| 图 4 | 追踪登记表三层映射 | `figures\图_追溯链.png` |

> 图 3（时段约束语义示意）的源文件（drawio）未随本仓库提供。

---

## 三、五分钟上手

1. 读 `00_术语与中间产物.md`：统一口径（判据 / 追踪登记表 / 三值判定）。
2. 读 `01_实验设置.md`：三个实验各自怎么跑、记录什么。
3. 读 `02_结果与论文对照.md`：每个数字对应哪个文件。
4. 想重跑：`04_环境与工具.md` 第 3 节有命令；Python 3.12 即可，重跑判据/场景不需要联网，也不需要 LLM。

---

## 四、规矩

- `models\RoomBooking.sysml` 是**唯一事实源**；改了它必须重跑 `tools\build_oracles.py`，不要手改 `oracles\`。
- `figures\` 里是论文图的**原始导出**，改图请改 `models\render\` 或 M-Design 工程后重新导出，不要在 PNG 上修。
- 大文件不入库：`figures\*.png` 不进 git；API key 放仓库根 `.env`（不入库）。
- 原论文正文（`SEAI_LATEX_CN/EN`）不在本仓库；本目录只提供证据，不复制论文段落。
