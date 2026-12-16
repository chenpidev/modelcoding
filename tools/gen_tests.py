# -*- coding: utf-8 -*-
"""判定方式 T（双基线）：弱基线只给需求原句，强基线给完整约束清单。

用法: python gen_tests.py weak|strong
"""
import io, json, os, re, sys
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, ".."))
sys.path.insert(0, HERE)
from llm import chat

IFACE = """【被测模块 impl.py 的接口】
```python
ROOMS: dict[str, dict] = {"R1": {"id": "R1", "openMin": 480, "closeMin": 1080}}

def book_room(room_id: str, start_min: int, end_min: int) -> str:
    \"\"\"成功返回预约 id；违反约束时抛 ValueError。\"\"\"

def cancel(booking_id: str) -> bool: ...
def list_bookings(room_id: str) -> list[dict]: ...
```
"""

REQ = """【需求】
会议室预订系统支持会议预约与取消；会议时长不得超过开放时段，同一会议室不得冲突。
"""

STRONG = """【必须逐条覆盖的约束（每条至少一个测试）】
1. R1 时段必须落在开放窗口内，含端点：start == openMin 或 end == closeMin 合法。
2. R2 同房间不得重叠；首尾相接（一个的 end == 另一个的 start）合法。
3. R3 startMin 必须小于 endMin；零长被拒绝。
4. R4 取消后该时段必须可被重新预约成功。
5. R5 单次预约不得短于 15 分钟：15 分钟合法，14 分钟被拒绝。
"""

RULES = """【写法要求】
- 至少 10 个 test_ 函数；每个测试开头用 importlib.reload(impl) 重置状态
- 断言要具体：能断言接受/拒绝就断言，必要时也断言 list_bookings 的返回
- 只输出一个 Python 代码块，不要解释
"""


def build(kind):
    body = IFACE + "\n" + REQ + "\n"
    if kind == "strong":
        body += STRONG + "\n"
    return "你是资深测试工程师。请为下面这个模块写 pytest 测试，只输出一个 Python 代码块。\n\n" + body + RULES


def strip_fence(text):
    m = re.search(r"```(?:python)?\s*(.*?)```", text, re.S)
    return (m.group(1) if m else text).strip()


def main():
    kind = sys.argv[1]
    tag = "T_strong" if kind == "strong" else "T_weak"
    prompt = build(kind)
    outdir = os.path.join(ROOT, "runs", "judge", tag)
    os.makedirs(outdir, exist_ok=True)
    print(f"{tag}，prompt {len(prompt)} 字，调用中…")
    text, usage = chat([{"role": "user", "content": prompt}], max_tokens=4096)
    if text is None:
        print("失败:", usage); sys.exit(1)
    code = strip_fence(text)
    open(os.path.join(outdir, "prompt.txt"), "w", encoding="utf-8", newline="\n").write(prompt)
    open(os.path.join(outdir, "raw.txt"), "w", encoding="utf-8", newline="\n").write(text)
    open(os.path.join(outdir, "test_impl.py"), "w", encoding="utf-8", newline="\n").write(code)
    json.dump({"usage": usage}, open(os.path.join(outdir, "meta.json"), "w", encoding="utf-8", newline="\n"),
              ensure_ascii=False, indent=2)
    print("usage:", usage)
    print("测试数:", len(re.findall(r"^def test_", code, re.M)))


if __name__ == "__main__":
    main()
