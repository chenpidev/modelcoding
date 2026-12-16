# -*- coding: utf-8 -*-
"""E2 被测件生成：按接口契约 + 模型派生输入生成实现与 MANIFEST。

用法: python gen_contract.py 1
"""
import io, json, os, re, sys
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, ".."))
sys.path.insert(0, HERE)
from llm import chat

PROMPT = """你是资深 Python 工程师。请按下面的接口契约实现会议室预订模块，只输出一个 Python 代码块。

【接口契约（形状必须严格一致，业务语义由模型给出）】
```python
# 房间表：键为房间 id
ROOMS: dict[str, dict] = {"R1": {"id": "R1", "openMin": 480, "closeMin": 1080}}

def book_room(room_id: str, start_min: int, end_min: int) -> str:
    \"\"\"成功返回新预约 id；违反任一约束时抛 ValueError。\"\"\"

def cancel(booking_id: str) -> bool:
    \"\"\"成功取消返回 True，不存在返回 False。\"\"\"

def list_bookings(room_id: str) -> list[dict]:
    \"\"\"返回 [{"id": str, "room": str, "startMin": int, "endMin": int}]。\"\"\"

# 工件映射：函数名 -> 它实现的模型元素全名
MANIFEST: dict[str, list[str]] = {
    "book_room": [...],
    "cancel": [...],
    "list_bookings": [...],
}
```

【模型派生的约束（必须逐条落实）】
1. 时间单位：整数分钟（RoomBooking::Minute）
2. 时段字段顺序：startMin 在前、endMin 在后（RoomBooking::Slot）
3. 时段必须落在房间开放窗口内，含端点（RoomBooking::WithinOpenHours，R1_Duration）
4. 同一房间的预约不得重叠；闭开区间，首尾相接合法（RoomBooking::NoOverlapWithin，R2_NoOverlap）
5. startMin < endMin，零长时段非法（RoomBooking::NonEmptySlot，R3_FieldOrder）
6. 取消预约后必须释放该时段，可被重新预约（RoomBooking::SlotReleased，R4_Release）
7. 单次预约不得短于 15 分钟（RoomBooking::MinGranularity，R5_Granularity）

【硬性要求】
- Python 3.10+，带类型标注，不使用第三方库
- 数据保存在模块内存中
- 违反约束必须抛 ValueError（不要返回 None 或静默失败）
- MANIFEST 里必须写出真实实现的模型元素全名，元素名为 RoomBooking::<需求名>
"""


def strip_fence(text):
    m = re.search(r"```(?:python)?\s*(.*?)```", text, re.S)
    return (m.group(1) if m else text).strip()


def main():
    k = sys.argv[1]
    outdir = os.path.join(ROOT, "runs", "contract", k)
    os.makedirs(outdir, exist_ok=True)
    print(f"contract 第 {k} 次，prompt {len(PROMPT)} 字，调用中…")
    text, usage = chat([{"role": "user", "content": PROMPT}], max_tokens=4096)
    if text is None:
        print("失败:", usage)
        sys.exit(1)
    code = strip_fence(text)
    open(os.path.join(outdir, "prompt.txt"), "w", encoding="utf-8", newline="\n").write(PROMPT)
    open(os.path.join(outdir, "raw.txt"), "w", encoding="utf-8", newline="\n").write(text)
    open(os.path.join(outdir, "impl.py"), "w", encoding="utf-8", newline="\n").write(code)
    json.dump({"k": k, "usage": usage}, open(os.path.join(outdir, "meta.json"), "w", encoding="utf-8", newline="\n"),
              ensure_ascii=False, indent=2)
    print("usage:", usage)
    print("行数:", len(code.splitlines()))


if __name__ == "__main__":
    main()
