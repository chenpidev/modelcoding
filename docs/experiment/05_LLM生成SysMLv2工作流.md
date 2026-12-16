# 用大模型生成 SysML v2 模型：工作流与提示词模板

> 目标：让大模型一次就写出**能被官方工具接受**的 SysML v2 文本（0 错误），然后一键渲染成图。

---

## 一、为什么这条路走得通

- SysML v2 文本记法是**结构化 DSL**：语法元素有限（package / attribute def / item def / part def / port / requirement def / constraint def / satisfy），大模型对它比对图形更擅长；
- 有**官方校验器**兜底：写错立刻报行列号，可把报错回喂模型修正，形成闭环；
- 生成的是**文本**，天然可 diff、可版本控制、可被程序解析——这正是论文②"模型作为主源"的技术前提。

---

## 二、提示词模板（复制即用）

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

## 三、生成后的三步验证（缺一不可）

```powershell
# 1) 存为 models\xxx.sysml，然后校验
.\validate-model.ps1 models\xxx.sysml
#    → 期望看到：RESULT syntax=0 semantic=0 warnings=0 hasErrors=false

# 2) 若报错：把【报错原文 + 模型文本】一起回喂大模型，要求"只改报错行"
#    重复直到 0 错误

# 3) 渲染成图
.\render-model.ps1 models\xxx.sysml
#    → output\ 下生成 PNG
```

---

## 四、常见报错对照表（实测）

| 报错 | 原因 | 改法 |
|---|---|---|
| `Couldn't resolve reference to Namespace 'SI' / 'ISQ' / 'ScalarValues'` | 少了 import | 加 `private import SI::*;` 等 |
| `Couldn't resolve reference to Classifier 'Integer'` | 未 import 或库未加载 | `private import ScalarValues::*;` |
| `An attribute must be typed by attribute definitions` | 用 `attribute` 关联 item | 改成 `ref item room : Room;` |
| `expecting ';'` / `no viable alternative at input ...` | 缺分号、括号不配对、用了保留字 | 检查第 4 条保留字规则 |
| `Couldn't resolve reference to Element 'XXX'`（渲染时） | 元素名必须**全限定** | 用 `包名::元素名`，如 `RoomBooking::BookingService` |
| `Couldn't resolve reference to Membership 'XXX'` | 模型没注册进作用域 | 渲染时用 `process(content, true)`（见 04_环境与工具.md 第六节） |

---

## 五、从需求到图的完整闭环（本项目的实际做法）

```
① 写需求（自然语言，一段话）
        ↓  用上面的提示词模板
② 大模型生成 SysML v2 文本
        ↓  存 models\xxx.sysml
③ .\validate-model.ps1   →  0 错则继续；有错则回喂修正
        ↓
④ .\render-model.ps1     →  output\*.png
        ↓
⑤ 插入论文（图 + 代码片段天然一致）
```

---

## 六、进阶：让大模型"看着报错自己改"

若想自动化，可循环：

1. 调 `.\validate-model.ps1`，捕获 `RESULT syntax=X semantic=Y` 与 `[SYNTAX]/[SEMANTIC] line ...` 行；
2. 把这几行 + 原模型文本发给大模型，要求"输出修正后的完整模型"；
3. 覆盖写回 `models\xxx.sysml`，重复直到 `hasErrors=false`。

实践表明，多数模型 1–2 轮即可收敛到 0 错误。
