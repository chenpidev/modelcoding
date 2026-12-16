# -*- coding: utf-8 -*-
"""E3：建 trace_registry.json，做失败归因与模型变更增量。"""
import io, json, os, re, shutil, subprocess, sys, time, importlib
import importlib.util
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, ".."))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(ROOT, "out", "oracles"))

IR = json.load(open(os.path.join(ROOT, "out", "ir", "room_booking.ir.json"), encoding="utf-8"))
SCEN = json.load(open(os.path.join(ROOT, "out", "scenarios", "room_booking.json"), encoding="utf-8"))
RESULTS = json.load(open(os.path.join(ROOT, "out", "judge", "results.json"), encoding="utf-8"))
MODEL = os.path.join(ROOT, "model", "RoomBooking.sysml")
GOLDEN = os.path.join(ROOT, "out", "judge", "GOLDEN", "impl.py")


def load_json(p):
    return json.load(open(p, encoding="utf-8"))


# ---------------------------------------------------------------- 1. 登记表
def build_registry():
    sys.path.insert(0, os.path.join(ROOT, "out", "judge", "GOLDEN"))
    spec = importlib.util.spec_from_file_location("golden_mod", GOLDEN)
    gm = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(gm)
    manifest = gm.MANIFEST

    # 约束名 -> 需求名（IR 里已有），把 manifest 归一化到需求元素
    c2r = {m["constraint"]: k for k, m in IR["requirements"].items()}
    norm = {}
    for fn, els in manifest.items():
        norm[fn] = sorted({f"RoomBooking::{c2r[e.split('::')[1]]}"
                           if e.split("::")[1] in c2r else e for e in els})

    reg = {"meta": {"model": "model/RoomBooking.sysml", "generated_at": time.strftime("%Y-%m-%dT%H:%M:%S")},
           "elements": {}, "oracles": {}, "artifacts": {}, "scenarios": {}}

    for rname, meta in IR["requirements"].items():
        elem = meta["model_element"]
        arts = [{"path": "impl.py", "symbol": fn} for fn, els in norm.items() if elem in els]
        reg["elements"][elem] = {
            "kind": "requirement",
            "constraint": f"RoomBooking::{meta['constraint']}",
            "oracle": "oracle_" + rname,
            "artifacts": arts,
            "scenarios": [s["id"] for s in SCEN if s["target"] == elem],
        }
        reg["oracles"]["oracle_" + rname] = {"element": elem, "params": meta["args"]}

    for fn, els in norm.items():
        reg["artifacts"][f"impl.py::{fn}"] = {"satisfies": els}

    for s in SCEN:
        reg["scenarios"][s["id"]] = {"target": s["target"], "derived_from": s["derived_from"],
                                     "ops": s["ops"]}
    p = os.path.join(ROOT, "out", "trace_registry.json")
    json.dump(reg, open(p, "w", encoding="utf-8", newline="\n"), ensure_ascii=False, indent=2)
    print(f"[registry] {p}")
    for elem, v in reg["elements"].items():
        arts = ",".join(a["symbol"] for a in v["artifacts"]) or "-"
        print(f"   {elem.split('::')[1]:<16} -> {v['oracle']:<24} 工件={arts:<15} 场景 {len(v['scenarios'])} 条")
    return reg


# ---------------------------------------------------------------- 2. E3a 归因
def e3a(reg):
    GT = {"V1": ("RoomBooking::R1_Duration", "book_room"),
          "V2": ("RoomBooking::R2_NoOverlap", "book_room"),
          "V3": ("RoomBooking::R5_Granularity", "book_room"),
          "V4": ("RoomBooking::R4_Release", "cancel")}
    rows, elem_hit, art_hit = [], 0, 0
    for v, (el, fn) in GT.items():
        fails = RESULTS[v]["O"]["failures"]
        els = sorted({f["element"] for f in fails})
        # 元素级：失败元素是否等于真值
        el_ok = el in els
        # 工件级：登记表里该元素对应的函数
        arts = [a["symbol"] for a in reg["elements"].get(el, {}).get("artifacts", [])]
        art_ok = fn in arts
        elem_hit += el_ok
        art_hit += art_ok
        rows.append({"defect": v, "gt_element": el, "gt_artifact": fn,
                     "reported": els, "element_hit": el_ok, "artifact_map": arts, "artifact_hit": art_ok})
        print(f"   {v}: 报告元素={els} 真值={el} -> {'✓' if el_ok else '✗'} | "
              f"工件映射={arts} 真值={fn} -> {'✓' if art_ok else '✗'}")
    print(f"   元素级 {elem_hit}/4，工件级 {art_hit}/4")
    json.dump(rows, open(os.path.join(ROOT, "out", "trace_e3a.json"), "w", encoding="utf-8", newline="\n"),
              ensure_ascii=False, indent=2)
    return elem_hit, art_hit, rows


# ---------------------------------------------------------------- 3. E3b 变更
def rebuild_oracles():
    t0 = time.time()
    r = subprocess.run([sys.executable, os.path.join(HERE, "build_oracles.py")],
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    dt = (time.time() - t0) * 1000
    return dt, r.returncode


def run_O(impl):
    for m in list(sys.modules):
        if m.startswith("room_booking"):
            del sys.modules[m]
    sys.path.insert(0, os.path.join(ROOT, "out", "oracles"))
    import run_judges
    importlib.reload(run_judges)
    o = run_judges.run_oracles(impl, SCEN)
    return o


def e3b(reg):
    src = open(MODEL, encoding="utf-8").read()
    assert "s.endMin - s.startMin >= 15" in src
    print("\n   [变更] 最小时长 15 -> 30 分钟")
    changed = src.replace("s.endMin - s.startMin >= 15", "s.endMin - s.startMin >= 30")
    open(MODEL, "w", encoding="utf-8", newline="\n").write(changed)
    try:
        dt, rc = rebuild_oracles()
        print(f"   [重导] {dt:.0f} ms, rc={rc}")
        # 重导后用同一份代码跑
        before = run_O(GOLDEN)
        els = sorted({f["element"] for f in before["failures"]})
        print(f"   [回归-修复前] 失败 {len(before['failures'])} 条 -> {els}")

        # 定点修复：只改常量（模拟把 15 改成 30）
        patch = os.path.join(ROOT, "out", "judge", "GOLDEN", "impl.py")
        code = open(patch, encoding="utf-8").read().replace("< 15:", "< 30:")
        fixed = os.path.join(ROOT, "out", "judge", "GOLDEN", "impl_fixed30.py")
        open(fixed, "w", encoding="utf-8", newline="\n").write(code)
        after = run_O(fixed)
        print(f"   [回归-修复后] 失败 {len(after['failures'])} 条")

        total_scen = len(SCEN)
        pass_before = total_scen - len({f['scenario'] for f in before['failures']})
        pass_after = total_scen - len({f['scenario'] for f in after['failures']})
        return {"regen_ms": dt, "affected_oracles": len(els), "affected_artifacts": 1,
                "scenarios": total_scen, "pass_before": pass_before, "pass_after": pass_after,
                "failed_elements": els}
    finally:
        open(MODEL, "w", encoding="utf-8", newline="\n").write(src)
        rebuild_oracles()
        print("   [已还原模型 15 分钟并重导]")


def main():
    print("== 1. 建追踪登记表 ==")
    reg = build_registry()
    print("\n== 2. E3a 失败归因 ==")
    eh, ah, _ = e3a(reg)
    print("\n== 3. E3b 模型变更与增量重导 ==")
    info = e3b(reg)
    info["element_acc"] = f"{eh}/4"
    info["artifact_acc"] = f"{ah}/4"
    json.dump(info, open(os.path.join(ROOT, "out", "trace_e3b.json"), "w", encoding="utf-8", newline="\n"),
              ensure_ascii=False, indent=2)
    print("\n   ", info)


if __name__ == "__main__":
    main()
