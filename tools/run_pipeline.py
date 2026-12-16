# -*- coding: utf-8 -*-
r"""一键跑通确定性流程（不调用 LLM，不需要 API key）。

顺序：
  build_oracles → gen_scenarios → selftest_oracles → run_judges →
  run_e3 → run_e3_new（需 Windows + C:\sysmlcheck）→ summarize_e1 → trace_graph_export

用法：
    .\.venv\Scripts\python.exe tools\run_pipeline.py
    .\.venv\Scripts\python.exe tools\run_pipeline.py --skip-pilot
"""
import io
import os
import shutil
import subprocess
import sys
import time

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, ".."))
PY = sys.executable


def run_step(title, script):
    print(f"\n{'=' * 60}\n[{title}] {script}\n{'=' * 60}", flush=True)
    t0 = time.time()
    r = subprocess.run([PY, os.path.join(HERE, script)], cwd=ROOT)
    print(f"[{title}] -> rc={r.returncode}  ({time.time() - t0:.1f}s)", flush=True)
    if r.returncode != 0:
        print(f"[FAIL] 停在 {title}，先修它再继续。", flush=True)
        sys.exit(r.returncode)


def main():
    skip_pilot = "--skip-pilot" in sys.argv
    has_pilot = sys.platform == "win32" and shutil.which("powershell") is not None

    steps = [
        ("1/8 模型 → IR + 判据", "build_oracles.py"),
        ("2/8 派生场景", "gen_scenarios.py"),
        ("3/8 判据自检", "selftest_oracles.py"),
        ("4/8 三种判定（E2）", "run_judges.py"),
        ("5/8 登记表 + 归因 + 改阈值（E3）", "run_e3.py"),
    ]
    if skip_pilot or not has_pilot:
        print("[skip] run_e3_new（需要 Windows + powershell + C:\\sysmlcheck）")
    else:
        steps.append(("6/8 新增约束 R6（E3b②）", "run_e3_new.py"))
    steps += [
        ("7/8 E1 汇总", "summarize_e1.py"),
        ("8/8 统一追溯图导出", "trace_graph_export.py"),
    ]

    for title, script in steps:
        run_step(title, script)

    print("\n全部完成：确定性流水线全部通过。")
    print("主要产物：")
    for rel in ["trace_registry.json", "runs/judge/results.json", "runs/judge/table3.md",
                "runs/trace_e3b.json", "runs/trace_e3b_new.json", "runs/trace_graph.json",
                "runs/U_check_summary.md"]:
        print("  " + rel)


if __name__ == "__main__":
    main()
