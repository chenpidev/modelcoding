# -*- coding: utf-8 -*-
"""自然缺陷组：契约 + 仅需求原句（不给模型约束）生成实现。

用法: python gen_contract_prose.py 1
"""
import io, json, os, re, sys
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, ".."))
sys.path.insert(0, HERE)
from llm import chat

PROMPT = """你是资深 Python 工程师。请按下面的接口契约实现会议室预订模块，只输出一个 Python 代码块。

【接口契约（形状必须严格一致）】
```python
ROOMS: dict[str, dict] = {"R1": {"id": "R1", "openMin": 480, "closeMin": 1080}}

def book_room(room_id: str, start_min: int, end_min: int) -> str:
    \"\"\"成功返回新预约 id；不可受理时抛 ValueError。\"\"\"

def cancel(booking_id: str) -> bool:
def list_bookings(room_id: str) -> list[dict]:
    \"\"\"[{"id","room","startMin","endMin"}]\"\"\"

MANIFEST: dict[str, list[str]] = {"book_room": [...], "cancel": [...], "list_bookings": [...]}
```

【需求】
会议室预订系统支持会议预约与取消；会议时长不得超过开放时段，同一会议室不得冲突。

【硬性要求】
- Python 3.10+，带类型标注，不使用第三方库；数据存在内存里
- 时间一律用整数分钟；ROOMS 里 openMin/closeMin 就是开放窗口（分钟）
- 不可受理时抛 ValueError
- MANIFEST 里写 RoomBooking::<需求名>，需求名只有四个：
  R1_Duration / R2_NoOverlap / R3_FieldOrder / R4_Release
"""


def strip_fence(text):
    m = re.search(r"```(?:python)?\s*(.*?)```", text, re.S)
    return (m.group(1) if m else text).strip()


def main():
    k = sys.argv[1]
    outdir = os.path.join(ROOT, "runs", "natural", k)
    os.makedirs(outdir, exist_ok=True)
    print(f"natural 第 {k} 次，调用中…")
    text, usage = chat([{"role": "user", "content": PROMPT}], max_tokens=4096)
    if text is None:
        print("失败:", usage); sys.exit(1)
    code = strip_fence(text)
    open(os.path.join(outdir, "prompt.txt"), "w", encoding="utf-8", newline="\n").write(PROMPT)
    open(os.path.join(outdir, "raw.txt"), "w", encoding="utf-8", newline="\n").write(text)
    open(os.path.join(outdir, "impl.py"), "w", encoding="utf-8", newline="\n").write(code)
    json.dump({"k": k, "usage": usage}, open(os.path.join(outdir, "meta.json"), "w", encoding="utf-8", newline="\n"),
              ensure_ascii=False, indent=2)
    print("usage:", usage, "行数:", len(code.splitlines()))


if __name__ == "__main__":
    main()
