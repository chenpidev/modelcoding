# -*- coding: utf-8 -*-
"""E3b-2：新增一条模型约束（R6 最长 8 小时），测增量影响。跑完还原模型。"""
import io, json, os, re, subprocess, sys, time, importlib
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
import importlib.util

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, ".."))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(ROOT, "out", "oracles"))
MODEL = os.path.join(ROOT, "model", "RoomBooking.sysml")
GOLDEN = os.path.join(ROOT, "out", "judge", "GOLDEN", "impl.py")

BLOCK_C = """
    // R6: 单次预约最长 8 小时（480 分钟）。新增约束，用于观察增量重导。
    constraint def MaxDuration {
        in s : Slot;
        s.endMin - s.startMin <= 480
    }
"""
BLOCK_R = """
    requirement def R6_MaxDuration {
        doc /* A single booking must not exceed 8 hours. */
        subject svc : BookingService;
        in s : Slot;
        require constraint { MaxDuration(s) }
    }
"""


def rebuild(model_path=None):
    """重建判据，返回耗时(ms)与判据条数。"""
    t0 = time.time()
    r = subprocess.run([sys.executable, os.path.join(HERE, "build_oracles.py")],
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    dt = (time.time() - t0) * 1000
    ir = json.load(open(os.path.join(ROOT, "out", "ir", "room_booking.ir.json"), encoding="utf-8"))
    return dt, len(ir["requirements"]), r.returncode


def oracles_before():
    ir = json.load(open(os.path.join(ROOT, "out", "ir", "room_booking.ir.json"), encoding="utf-8"))
    return len(ir["requirements"])


def main():
    print("== 基线 ==")
    _, n0, _ = rebuild()
    print(f"   当前判据 {n0} 条")

    src = open(MODEL, encoding="utf-8").read()
    # 在 requirements 段之前插约束定义
    anchor_c = "    // -------------------------------------------------------------------------\n    // 3. Requirements"
    assert anchor_c in src
    src2 = src.replace(anchor_c, BLOCK_C + anchor_c, 1)
    anchor_r = "    // -------------------------------------------------------------------------\n    // 4. Trace relations"
    assert anchor_r in src2
    src2 = src2.replace(anchor_r, BLOCK_R + anchor_r, 1)
    src2 = src2.replace("        satisfy requirement satisfyR5 : R5_Granularity;",
                        "        satisfy requirement satisfyR5 : R5_Granularity;\n"
                        "        satisfy requirement satisfyR6 : R6_MaxDuration;", 1)
    open(MODEL, "w", encoding="utf-8", newline="\n").write(src2)

    try:
        # Pilot 校验
        v = subprocess.run(["powershell", "-NoProfile", "-Command",
                            r".\validate-model.ps1 model\RoomBooking.sysml"],
                           cwd=ROOT,
                           capture_output=True, text=True, encoding="utf-8", errors="replace")
        m = re.search(r"RESULT.*", v.stdout or "")
        print("   Pilot:", m.group(0) if m else "(未取到)")

        dt, n1, rc = rebuild()
        print(f"   重导 {dt:.0f} ms，判据 {n0} -> {n1} 条，rc={rc}")

        # 新增场景：R6 边界（480 分钟与 481 分钟）
        sc = json.load(open(os.path.join(ROOT, "out", "scenarios", "room_booking.json"), encoding="utf-8"))
        exist = {s["id"] for s in sc}
        el = "RoomBooking::R6_MaxDuration"
        for sid, dur, why in [(f"{el}_exact", 480, "-<= 上限取等"), (f"{el}_above", 481, "-<= 上限加 1")]:
            if sid not in exist:
                sc.append({"id": sid, "target": el, "derived_from": why,
                           "ops": [{"op": "book", "room": "R1", "s": 480, "e": 480 + dur}]})
        json.dump(sc, open(os.path.join(ROOT, "out", "scenarios", "room_booking_extra.json"), "w", encoding="utf-8", newline="\n"),
                  ensure_ascii=False, indent=2)

        # 用模型导出判据跑无缺陷工件
        for m_ in list(sys.modules):
            if m_.startswith("room_booking"):
                del sys.modules[m_]
        import run_judges
        importlib.reload(run_judges)
        o = run_judges.run_oracles(GOLDEN, sc)
        els = sorted({f["element"] for f in o["failures"]})
        print(f"   无缺陷工件在 {len(sc)} 条场景上失败 {len(o['failures'])} 处 -> {els}")

        res = {"oracles_before": n0, "oracles_after": n1, "regen_ms": dt,
               "scenarios": len(sc), "failures": len(o["failures"]), "failed_elements": els,
               "note": "无缺陷工件未实现 R6，故 R6 场景失败属预期"}
        json.dump(res, open(os.path.join(ROOT, "out", "trace_e3b_new.json"), "w", encoding="utf-8", newline="\n"),
                  ensure_ascii=False, indent=2)
        print("   ", res)
    finally:
        open(MODEL, "w", encoding="utf-8", newline="\n").write(src)
        dt2, n2, _ = rebuild()
        print(f"   [已还原模型] 判据回到 {n2} 条，重导 {dt2:.0f} ms")


if __name__ == "__main__":
    main()
