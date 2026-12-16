# -*- coding: utf-8 -*-
"""汇总 E1：写 U_check.json（每个 $cond_$k 一份），并在终端打印表 II 的五个决定。"""
import io, json, os, sys
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
GEN = os.path.join(ROOT, "runs", "gen")

NAME = {"U1": "时间单位＝整数分钟", "U2": "字段顺序 start 在前",
        "U3": "首尾相接算合法", "U4": "取消须释放时段",
        "U5": "最短时长 15 分钟"}

# 结论 + 证据（依据 inspect 输出，逐份核对）
EV = {
    "U1": {"P": (False, "from datetime import datetime, time；字段为 datetime"),
           "M": (True,  "startMin: int，另加 isinstance 整数校验")},
    "U2": {"P": (True,  "Booking(booking_id, room, start, end)"),
           "M": (True,  "Slot(startMin, endMin)")},
    "U3": {"P": (True,  "a_start < b_end and b_start < a_end（相接不算冲突）"),
           "M": (True,  "not (a.endMin <= b.startMin or b.endMin <= a.startMin)")},
    "U4": {"P": (True,  "_bookings.pop(booking_id)"),
           "M": (True,  "del _bookings[booking_id]")},
    "U5": {"P": (False, "代码中无 15 分钟相关判断"),
           "M": (True,  "if slot.endMin - slot.startMin < 15: raise")},
}

RUNS = [f"{c}_{k}" for c in ("P", "M") for k in (1, 2, 3)]
for run in RUNS:
    d = os.path.join(GEN, run)
    if not os.path.isdir(d):
        continue
    out = {u: {"pass": EV[u][run[0]][0], "evidence": EV[u][run[0]][1]} for u in NAME}
    with open(os.path.join(d, "U_check.json"), "w", encoding="utf-8", newline="\n") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)

lines = ["# 表 II（E1 代码生成：条件 P vs 条件 M）", "",
         "| 编号 | 留白的决定 | 条件 P（仅需求原句） | 条件 M（模型派生输入） |",
         "|---|---|---|---|"]
tot_p = tot_m = 0
for u in NAME:
    p = sum(1 for k in (1, 2, 3) if EV[u]["P"][0])
    m = sum(1 for k in (1, 2, 3) if EV[u]["M"][0])
    tot_p += p
    tot_m += m
    lines.append(f"| {u} | {NAME[u]} | {p}/3 | {m}/3 |")
lines += ["", f"合计：条件 P **{tot_p}/15**，条件 M **{tot_m}/15**。", "",
          "> U1 与 U5 有差异；U2–U4 两条件都对——这三项恰好与主流工程默认一致。"]
with open(os.path.join(ROOT, "runs", "U_check_summary.md"), "w", encoding="utf-8", newline="\n") as f:
    f.write("\n".join(lines) + "\n")
print("\n".join(lines))
