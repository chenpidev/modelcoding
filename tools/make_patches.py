# -*- coding: utf-8 -*-
"""生成 V1–V4 四个缺陷实现（打补丁），并记录 diff。

被测件：runs/contract/1/impl.py（黄金代码）
输出：runs/judge/V1..V4/impl.py + .diff
"""
import io, os, shutil, sys, difflib
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
SRC = os.path.join(ROOT, "runs", "contract", "1", "impl.py")
OUT = os.path.join(ROOT, "runs", "judge")

PATCHES = {
    # V1 边界：窗口下界 <= 误改为 <（贴边合法预约被拒）
    "V1": [(
        'if start_min < room["openMin"] or end_min > room["closeMin"]:',
        'if start_min <= room["openMin"] or end_min > room["closeMin"]:',
    )],
    # V2 相接：重叠判据 <= 误改为 <（首尾相接被误判冲突）
    "V2": [(
        'if start_min < b["endMin"] and b["startMin"] < end_min:',
        'if start_min <= b["endMin"] and b["startMin"] <= end_min:',
    )],
    # V3 单位：最小时长阈值按“秒”比较，等价于把 15 分钟规则静默关掉
    "V3": [(
        'if end_min - start_min < 15:',
        'if (end_min - start_min) * 60 < 15:      # 缺陷：单位按秒比较',
    )],
    # V4 完备性：取消只置标记，不从占用集合释放
    "V4": [(
        'if booking_id in _bookings:\n        del _bookings[booking_id]\n        return True\n    return False',
        'if booking_id in _bookings:\n        _bookings[booking_id]["cancelled"] = True   # 缺陷：未释放时段\n        return True\n    return False',
    )],
}


def main():
    base = open(SRC, encoding="utf-8").read()
    for name, edits in PATCHES.items():
        code = base
        for old, new in edits:
            assert old in code, f"{name}: 补丁锚点未找到 -> {old[:50]}"
            code = code.replace(old, new, 1)
        d = os.path.join(OUT, name)
        os.makedirs(d, exist_ok=True)
        open(os.path.join(d, "impl.py"), "w", encoding="utf-8", newline="\n").write(code)
        diff = "".join(difflib.unified_diff(
            base.splitlines(True), code.splitlines(True),
            fromfile="golden/impl.py", tofile=f"{name}/impl.py", n=2))
        open(os.path.join(d, "patch.diff"), "w", encoding="utf-8", newline="\n").write(diff)
        print(f"{name}: {len(diff.splitlines())} 行 diff")
        print("".join("   " + l for l in diff.splitlines(True)[2:])[:600])
    # 黄金代码也复制一份，便于对齐
    g = os.path.join(OUT, "GOLDEN")
    os.makedirs(g, exist_ok=True)
    shutil.copy2(SRC, os.path.join(g, "impl.py"))
    print("GOLDEN 已复制")


if __name__ == "__main__":
    main()
