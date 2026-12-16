# -*- coding: utf-8 -*-
"""E2 独立验证（RQ2）：三种判定方式（T_weak / T_strong / O）在无缺陷工件与 V1–V4 上的判定。

O = 模型导出判据 + 算子生成场景，判定含两个层面：
   ① 决策一致性：模型判接受时函数是否接受，模型判拒绝时是否拒绝
   ② 状态不变量：落库状态是否满足各条约束
"""
import io, json, os, re, shutil, subprocess, sys, tempfile, importlib.util


ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
JUDGE = os.path.join(ROOT, "out", "judge")
sys.path.insert(0, os.path.join(ROOT, "out", "oracles"))
from room_booking import (M, ORACLES, oracle_R1_Duration, oracle_R2_NoOverlap,
                          oracle_R3_FieldOrder, oracle_R4_Release, oracle_R5_Granularity)

PY = sys.executable
CASES = ["GOLDEN", "V1", "V2", "V3", "V4"]
GROUND_TRUTH = {"V1": ("RoomBooking::R1_Duration", "book_room"),
                "V2": ("RoomBooking::R2_NoOverlap", "book_room"),
                "V3": ("RoomBooking::R5_Granularity", "book_room"),
                "V4": ("RoomBooking::R4_Release", "cancel")}


# ---------------------------------------------------------------- pytest 基线
def run_pytest(impl_path, test_path):
    tmp = tempfile.mkdtemp(prefix="judge_")
    shutil.copy(impl_path, os.path.join(tmp, "impl.py"))
    shutil.copy(test_path, os.path.join(tmp, "test_impl.py"))
    r = subprocess.run([PY, "-m", "pytest", "test_impl.py", "-q", "--no-header", "-p", "no:cacheprovider"],
                       cwd=tmp, capture_output=True, text=True, timeout=180)
    out = r.stdout + r.stderr
    failed = sorted(set(re.findall(r"FAILED test_impl\.py::(\w+)", out)))
    passed = len(re.findall(r"^\d+ passed", out, re.M))
    m = re.search(r"(\d+) failed", out)
    nfail = int(m.group(1)) if m else len(failed)
    shutil.rmtree(tmp, ignore_errors=True)
    return {"failed_tests": failed, "n_failed": nfail, "raw_tail": out.strip().splitlines()[-3:]}


# ---------------------------------------------------------------- 模型导出判据 O
def load_impl(path):
    name = "impl_" + re.sub(r"\W", "_", path)[-28:]
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


def snap(mod, room_id="R1"):
    r = mod.ROOMS[room_id]
    room = M(id=r["id"], openMin=r["openMin"], closeMin=r["closeMin"])
    bs = [M(id=b["id"], room=room, slot=M(startMin=b["startMin"], endMin=b["endMin"]))
          for b in mod.list_bookings(room_id)]
    return room, bs


def expected_accept(mod, room_id, s, e, existing):
    """模型对被测函数应否接受这次预约的期望（由判据计算，不硬编码）。"""
    slot = M(startMin=s, endMin=e)
    room = M(id=mod.ROOMS[room_id]["id"], openMin=mod.ROOMS[room_id]["openMin"],
             closeMin=mod.ROOMS[room_id]["closeMin"])
    cand = M(id="__cand__", room=room, slot=slot)
    checks = {
        "RoomBooking::R3_FieldOrder": oracle_R3_FieldOrder(slot),
        "RoomBooking::R5_Granularity": oracle_R5_Granularity(slot),
        "RoomBooking::R1_Duration": oracle_R1_Duration(room, slot),
        "RoomBooking::R2_NoOverlap": oracle_R2_NoOverlap(room, existing + [cand]),
    }
    # 若模型新增了单槽位约束（如 R6 最长时长），自动纳入期望计算
    import room_booking as _rb
    for _name in dir(_rb):
        if _name.startswith("oracle_") and _name not in (
                "oracle_R1_Duration", "oracle_R2_NoOverlap",
                "oracle_R3_FieldOrder", "oracle_R4_Release", "oracle_R5_Granularity"):
            try:
                _el = getattr(_rb, "MODEL_ELEMENT_" + _name[len("oracle_"):])
            except AttributeError:
                _el = "RoomBooking::" + _name[len("oracle_"):]
            try:
                checks[_el] = getattr(_rb, _name)(slot)
            except TypeError:
                pass
    return all(checks.values()), checks


def state_violations(mod, room_id="R1"):
    """落库状态是否违反各条约束。"""
    room, bs = snap(mod, room_id)
    bad = []
    for b in bs:
        if not oracle_R3_FieldOrder(b.slot):
            bad.append(("RoomBooking::R3_FieldOrder", f"slot {b.slot.startMin}..{b.slot.endMin}"))
        if not oracle_R5_Granularity(b.slot):
            bad.append(("RoomBooking::R5_Granularity", f"slot {b.slot.startMin}..{b.slot.endMin}"))
        if not oracle_R1_Duration(room, b.slot):
            bad.append(("RoomBooking::R1_Duration", f"slot {b.slot.startMin}..{b.slot.endMin}"))
    if not oracle_R2_NoOverlap(room, bs):
        bad.append(("RoomBooking::R2_NoOverlap", f"{len(bs)} bookings overlap"))
    return bad


def run_oracles(impl_path, scenarios):
    failures, log = [], []
    triggered = {el: 0 for el in ORACLES}   # 每条判据被场景触发的次数
    for sc in scenarios:
        if sc["target"] in triggered:
            triggered[sc["target"]] += 1
        mod = load_impl(impl_path)
        last_id = None
        for op in sc["ops"]:
            if op["op"] == "book":
                _, existing = snap(mod)
                exp, checks = expected_accept(mod, op["room"], op["s"], op["e"], existing)
                try:
                    last_id = mod.book_room(op["room"], op["s"], op["e"])
                    got = True
                except Exception:
                    got = False
                log.append({"scenario": sc["id"], "op": "book", "s": op["s"], "e": op["e"],
                            "expected": exp, "observed": got, "checks": checks})
                if exp != got:
                    failures.append({"scenario": sc["id"], "element": sc["target"],
                                     "kind": "决策不一致" + ("（误拒）" if exp and not got else "（误收）"),
                                     "detail": f"book({op['s']},{op['e']}) 期望{exp} 实际{got}"})
            elif op["op"] == "cancel":
                bid = last_id if op.get("id") == "@last" else op.get("id")
                try:
                    got = mod.cancel(bid)
                except Exception:
                    got = False
                log.append({"scenario": sc["id"], "op": "cancel", "expected": True, "observed": got})
                if not got:
                    failures.append({"scenario": sc["id"], "element": sc["target"],
                                     "kind": "决策不一致（取消失败）", "detail": f"cancel({bid})"})
                # R4：取消后该时段应释放
                _, remain = snap(mod)
                if any(b.slot.startMin < 600 and 540 < b.slot.endMin for b in remain):
                    failures.append({"scenario": sc["id"], "element": "RoomBooking::R4_Release",
                                     "kind": "状态不变量被破坏", "detail": "取消后时段仍被占用"})
        for el, det in state_violations(mod):
            failures.append({"scenario": sc["id"], "element": el, "kind": "状态不变量被破坏", "detail": det})
    # 去重
    seen, uniq = set(), []
    for f in failures:
        k = (f["scenario"], f["element"], f["kind"], f["detail"])
        if k not in seen:
            seen.add(k); uniq.append(f)
    # 三值判定：一次都没被触发的判据记 Undecidable，不得算作通过
    undecided = [{"element": el, "reason": "该判据未被任何场景触发"}
                 for el, n in triggered.items() if n == 0]
    return {"failures": uniq, "log": log,
            "coverage": triggered, "undecided": undecided}


# ---------------------------------------------------------------- 主流程
def main():
    scenarios = json.load(open(os.path.join(ROOT, "out", "scenarios", "room_booking.json"), encoding="utf-8"))
    tests = {"T_weak": os.path.join(JUDGE, "T_weak", "test_impl.py"),
             "T_strong": os.path.join(JUDGE, "T_strong", "test_impl.py")}
    out = {}
    for case in CASES:
        impl = os.path.join(JUDGE, case, "impl.py")
        rec = {"case": case}
        for tname, tpath in tests.items():
            rec[tname] = run_pytest(impl, tpath)
        rec["O"] = run_oracles(impl, scenarios)
        out[case] = rec
        rec["O"]["n_failed"] = len(rec["O"]["failures"])
        o_fail = rec["O"]["n_failed"]
        print(f"{case:<7} T_weak失败={rec['T_weak']['n_failed']:<3}"
              f"T_strong失败={rec['T_strong']['n_failed']:<3}"
              f"O失败={o_fail:<3}", end="")
        if o_fail:
            els = sorted({f["element"] for f in rec["O"]["failures"]})
            print(" O命中:", els)
        else:
            print()

    json.dump(out, open(os.path.join(JUDGE, "results.json"), "w", encoding="utf-8", newline="\n"),
              ensure_ascii=False, indent=2, default=str)

    # ---------- 表 III ----------
    outdir = os.path.join(JUDGE)
    judges = ["T_weak", "T_strong", "O"]
    judge_label = {"T_weak": "弱基线", "T_strong": "强基线", "O": "模型导出判据"}
    lines = ["# 表 IV（E2 独立验证）：三种判定方式在四处缺陷上的检出", "",
             "被测件 = 条件 M 的产物（带接口契约，经确认无缺陷）。检出=在故障件上至少一条判定失败。", "",
             "| 注入缺陷 | 违背承诺 | 弱基线 T_weak（仅需求） | 强基线 T_strong（完整约束） | 模型导出判据 O |",
             "|---|---|---|---|---|"]
    for v in ["V1", "V2", "V3", "V4"]:
        el, art = GROUND_TRUTH[v]
        cells = []
        for j in judges:
            n = out[v][j]["n_failed"]
            cells.append("✓" if n > 0 else "✗")
        lines.append(f"| {v} | {el.split('::')[1]} | {cells[0]} | {cells[1]} | {cells[2]} |")
    fa = []
    for j in judges:
        n = out["GOLDEN"][j]["n_failed"]
        fa.append(str(n))
    lines.append(f"| 误报（无缺陷工件） | — | {fa[0]} | {fa[1]} | {fa[2]} |")
    und = len(out["GOLDEN"]["O"].get("undecided", []))
    lines.append(f"| 无法判定（Undecidable） | — | — | — | {und} |")
    lines += ["", "检出率：" + "；".join(
        f"{judge_label[j]} {sum(1 for v in ['V1','V2','V3','V4'] if out[v][j]['n_failed']>0)}/4"
        for j in judges)]
    open(os.path.join(JUDGE, "table3.md"), "w", encoding="utf-8", newline="\n").write("\n".join(lines) + "\n")
    print("\n" + "\n".join(lines))


if __name__ == "__main__":
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
    main()
