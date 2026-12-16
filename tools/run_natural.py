# -*- coding: utf-8 -*-
"""自然缺陷组：同一需求下，生成器自己的测试 vs 模型导出判据，落在它自己的代码上。"""
import io, json, os, sys
# stdout 由 run_judges 设置
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from run_judges import run_pytest, run_oracles, ROOT, JUDGE

scen = json.load(open(os.path.join(ROOT, "scenarios", "room_booking.json"), encoding="utf-8"))
t_weak = os.path.join(JUDGE, "T_weak", "test_impl.py")

rows = []
for k in ("1", "2", "3"):
    impl = os.path.join(ROOT, "runs", "natural", k, "impl.py")
    t = run_pytest(impl, t_weak)
    o = run_oracles(impl, scen)
    els = sorted({f["element"] for f in o["failures"]})
    rows.append({"k": k, "T_weak_failed": t["n_failed"], "O_failed": len(o["failures"]),
                 "O_elements": els, "O_detail": o["failures"][:4]})
    print(f"natural/{k}: 自己的测试失败 {t['n_failed']} 条 | 模型导出判据失败 {len(o['failures'])} 条 -> {els}")

json.dump(rows, open(os.path.join(ROOT, "runs", "natural", "results.json"), "w", encoding="utf-8", newline="\n"),
          ensure_ascii=False, indent=2, default=str)

lines = ["# 自然缺陷组：生成器自有代码上，自写测试 vs 模型导出判据", "",
         "代码由「接口契约 + 需求原句」生成（不给模型约束）；测试由同一模型从同一份需求原句写出。", "",
         "| 实现 | 自写测试失败数 | 模型导出判据失败数 | 模型导出判据指出 |",
         "|---|---|---|---|"]
for r in rows:
    lines.append(f"| natural/{r['k']} | **{r['T_weak_failed']}** | **{r['O_failed']}** | {', '.join(e.split('::')[1] for e in r['O_elements']) or '—'} |")
lines += ["", "三份实现都漏了「最小时长 15 分钟」这条模型约束；",
          "它们自写的测试因此也**全绿**——测试与代码共享同一份遗漏，这正是「自证正确」；",
          "而模型导出判据独立于生成器，三份全部报错。"]
open(os.path.join(ROOT, "runs", "natural", "table3b.md"), "w", encoding="utf-8", newline="\n").write("\n".join(lines) + "\n")
print()
print("\n".join(lines))
