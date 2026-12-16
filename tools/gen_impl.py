# -*- coding: utf-8 -*-
"""代码生成（RQ1）：M 的输入包由 ir.json 自动渲染，禁止手工改写。"""
import io, json, os, re, sys
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, ".."))
sys.path.insert(0, HERE)
from llm import chat

IR = os.path.join(ROOT, "ir", "room_booking.ir.json")
PROSE = "会议室预订系统支持会议预约与取消；会议时长不得超过开放时段，同一会议室不得冲突。"

SKELETON = """你是资深 Python 工程师。请实现下面这个模块，只输出一个 Python 代码块，不要解释。

【需求】
{requirement}

【模块】
单个模块文件，至少包含三个函数：
- book_room(...)  处理预约
- cancel(...)     处理取消
- list_bookings(...) 查询某会议室的预约

【约束】
- Python 3.10+，带类型标注，不使用第三方库
- 数据保存在模块内存中即可，不需要持久化
- 代码需可直接 import 运行
"""


def model_block():
    """从 IR 渲染模型派生的输入包（纯机械，无人工措辞）。"""
    ir = json.load(open(IR, encoding="utf-8"))
    lines = ["【模型派生输入】（由 ir.json 自动渲染，未经人工改写）", "", "类型："]
    for name, t in ir["types"].items():
        if t.get("kind") == "attribute def":
            lines.append(f"  {name} : {t.get('base')}")
        else:
            fields = ", ".join(f["name"] for f in t.get("fields", []))
            lines.append(f"  {name} : {fields}")
    lines += ["", "约束（下列每条需求都必须成立）："]
    for rid, meta in ir["requirements"].items():
        c = ir["constraints"][meta["constraint"]]
        lines.append(f"  {rid} : {c['expr_sysml']}")
    return "\n".join(lines)


def build_prompt(cond):
    req = PROSE if cond == "P" else PROSE + "\n\n" + model_block()
    return SKELETON.format(requirement=req)


def strip_fence(text):
    m = re.search(r"```(?:python)?\s*(.*?)```", text, re.S)
    return (m.group(1) if m else text).strip()


def main():
    cond, k = sys.argv[1], sys.argv[2]
    prompt = build_prompt(cond)
    outdir = os.path.join(ROOT, "runs", "gen", f"{cond}_{k}")
    os.makedirs(outdir, exist_ok=True)

    print(f"条件 {cond} 第 {k} 次，prompt {len(prompt)} 字，调用中…", flush=True)
    text, usage = chat([{"role": "user", "content": prompt}], max_tokens=4096)
    if text is None:
        print("失败:", usage)
        sys.exit(1)

    code = strip_fence(text)
    for fn, content in (("prompt.txt", prompt), ("raw.txt", text), ("impl.py", code)):
        with open(os.path.join(outdir, fn), "w", encoding="utf-8", newline="\n") as f:
            f.write(content)
    with open(os.path.join(outdir, "meta.json"), "w", encoding="utf-8", newline="\n") as f:
        json.dump({"cond": cond, "k": k, "usage": usage}, f, ensure_ascii=False, indent=2)

    n = len(code.splitlines())
    print(f"  ok  {n} 行  tokens={usage.get('total_tokens')}  {usage.get('latency_ms')}ms")


if __name__ == "__main__":
    main()
