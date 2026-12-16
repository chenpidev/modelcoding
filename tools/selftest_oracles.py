# -*- coding: utf-8 -*-
"""判据自检：用构造数据验证 4 条判据的语义是否正确（不涉及被测实现）。"""
import io, os, sys
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.normpath(os.path.join(HERE, "..", "out", "oracles")))

from room_booking import (M, oracle_R1_Duration, oracle_R2_NoOverlap,
                          oracle_R3_FieldOrder, oracle_R4_Release, ORACLES)


def room(rid="R1", open_=480, close=1080):
    return M(id=rid, openMin=open_, closeMin=close)


def slot(a, b):
    return M(startMin=a, endMin=b)


def booking(bid, rm, sl):
    return M(id=bid, room=rm, slot=sl)


CASES = []


def check(name, got, want):
    CASES.append((name, got, want))


R = room()
# ---- R1 时长在开放时段内（含边界）----
check("R1 时段在开放窗口内", oracle_R1_Duration(R, slot(540, 600)), True)
check("R1 恰好贴开盘", oracle_R1_Duration(R, slot(480, 540)), True)
check("R1 恰好贴收盘", oracle_R1_Duration(R, slot(1020, 1080)), True)
check("R1 超出收盘", oracle_R1_Duration(R, slot(1020, 1140)), False)
check("R1 早于开盘", oracle_R1_Duration(R, slot(420, 480)), False)

# ---- R3 字段顺序 ----
check("R3 start<end", oracle_R3_FieldOrder(slot(540, 600)), True)
check("R3 start==end（零长）", oracle_R3_FieldOrder(slot(600, 600)), False)
check("R3 start>end（倒置）", oracle_R3_FieldOrder(slot(660, 600)), False)

# ---- R2 同房间不重叠，首尾相接合法 ----
b1 = booking("B1", R, slot(540, 600))
b2 = booking("B2", R, slot(600, 660))       # 相接
b3 = booking("B3", R, slot(570, 630))       # 重叠
R2 = room("R2")
b4 = booking("B4", R2, slot(540, 600))      # 另一房间，时间重叠也无妨

check("R2 首尾相接合法", oracle_R2_NoOverlap(R, [b1, b2]), True)
check("R2 真实重叠非法", oracle_R2_NoOverlap(R, [b1, b3]), False)
# 注意：booked 的域是「该房间的预约」，混入别的房间属非法输入（模型未定义）。
# 合法用法：查 R2 时传入 R2 的预约集合。
b5 = booking("B5", R2, slot(600, 660))
check("R2 另一房间内部不冲突", oracle_R2_NoOverlap(R2, [b4, b5]), True)
check("R2 单个预约", oracle_R2_NoOverlap(R, [b1]), True)
check("R2 空列表", oracle_R2_NoOverlap(R, []), True)

# ---- R4 取消必须释放时段 ----
s = slot(540, 600)
after_ok = [booking("B2", R, slot(600, 660))]     # 相接，合法
after_bad = [booking("B2", R, slot(570, 630))]    # 仍占用，非法
check("R4 时段已释放", oracle_R4_Release(s, R, after_ok), True)
check("R4 时段未释放", oracle_R4_Release(s, R, after_bad), False)
check("R4 其余房间占用无关", oracle_R4_Release(s, R, [booking("B9", R2, slot(540, 600))]), True)

# ---- 汇总 ----
fail = 0
print(f"{'用例':<24} {'得到':<6} {'期望':<6} 判定")
print("-" * 52)
for name, got, want in CASES:
    ok = got == want
    fail += 0 if ok else 1
    print(f"{name:<24} {str(got):<6} {str(want):<6} {'✓' if ok else '✗ 不符'}")

print()
print(f"判据注册表: {list(ORACLES.keys())}")
print(f"用例 {len(CASES)} 个，失败 {fail} 个")
if fail:
    sys.exit(1)
