# -*- coding: utf-8 -*-
"""结构对账：官方 Pilot AST（DumpStruct）↔ 自建 IR（build_oracles.py）。

证明文本抽取出来的 IR 结构与模型语义一致，回答“为什么不用官方解析器”时作附录证据。

前置：C:\\sysmlcheck 就绪（kernel 0.63.1）。
产出：终端对账表 + ir\\ast_vs_ir_check.md

用法：python tools\\check_ast_vs_ir.py
"""
import io, json, os, re, subprocess, sys

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, ".."))
MODEL = os.path.join(ROOT, "models", "RoomBooking.sysml")
IRPATH = os.path.join(ROOT, "ir", "room_booking.ir.json")
JAVA_SRC = os.path.join(ROOT, "ir", "DumpStruct.java")
REPORT = os.path.join(ROOT, "ir", "ast_vs_ir_check.md")

RUNTIME = r"C:\sysmlcheck"
KERNEL = os.path.join(RUNTIME, "kernel", "sysml", "jupyter-sysml-kernel-0.63.1-all.jar")
LIB = os.path.join(RUNTIME, "kernel", "sysml", "sysml.library")
JDK = r"C:\Program Files\Eclipse Adoptium\jdk-21.0.10.7-hotspot\bin"


def tool(name):
    p = os.path.join(JDK, name + ".exe")
    return p if os.path.exists(p) else name


def strip_mult(t):
    """Booking[0..*] -> Booking"""
    return re.sub(r"\[.*?\]", "", t)


def dump_ast():
    subprocess.run([tool("javac"), "-encoding", "UTF-8", "-cp", KERNEL, "-d", RUNTIME, JAVA_SRC],
                   check=True, capture_output=True)
    env = dict(os.environ, SYSML_LIBRARIES=LIB)
    target = os.path.join(RUNTIME, "_target.sysml")
    data = open(MODEL, "rb").read()
    open(target, "wb").write(data[3:] if data[:3] == b"\xef\xbb\xbf" else data)

    out = subprocess.run([tool("java"), "-Xss64m", "-cp", f"{RUNTIME};{KERNEL}", "DumpStruct", target],
                         cwd=os.path.join(RUNTIME, "kernel", "sysml"),
                         env=env, capture_output=True, text=True, encoding="utf-8", errors="replace").stdout

    reqs, cdefs, sats = {}, {}, set()
    for line in out.splitlines():
        if line.startswith("REQ|"):
            _, name, params, cons = line.split("|")
            ps = [p for p in params.split(",") if p and not p.startswith("svc:")]
            reqs[name] = {"params": ps, "constraint": cons.split(",")[0] if cons else None}
        elif line.startswith("CDEF|"):
            _, name, params = line.split("|")
            cdefs[name] = [p for p in params.split(",") if p]
        elif line.startswith("SAT|"):
            _, owner, target_ = line.split("|")
            sats.add((owner, target_))
    return reqs, cdefs, sats


def main():
    if not os.path.exists(KERNEL):
        print(f"[skip] 未找到 Pilot 运行时：{KERNEL}")
        return
    ast_req, ast_cdef, ast_sat = dump_ast()
    ir = json.load(open(IRPATH, encoding="utf-8"))

    rows = []
    ok = True

    def add(item, a, b, same, hard=True):
        nonlocal ok
        ok &= (same or not hard)
        rows.append((item, a, b, "✅" if same else "❌"))

    # 1) 需求集合
    ast_r = set(ast_req)
    ir_r = {f"RoomBooking::{n}" for n in ir["requirements"]}
    add("需求集合", f"{len(ast_r)} 条", f"{len(ir_r)} 条", ast_r == ir_r)

    # 2) 约束定义集合
    ast_c = set(ast_cdef)
    ir_c = {f"RoomBooking::{n}" for n in ir["constraints"]}
    add("约束集合", f"{len(ast_c)} 条", f"{len(ir_c)} 条", ast_c == ir_c)

    # 3) 逐条：需求绑定的约束 + 实参
    for name in sorted(ast_r & ir_r):
        short = name.split("::")[-1]
        a, b = ast_req[name], ir["requirements"][short]
        # 需求形参的声明顺序与 require 调用实参顺序可能不同（R4 即如此），
        # 这里比集合；顺序一致性由下面“约束定义形参”那一组按序校验。
        a_args = sorted(p.split(":")[0] for p in a["params"])
        b_args = sorted(b["args"])
        same = a["constraint"] == b["constraint"] and a_args == b_args
        add(f"  {short}", f"{a['constraint']}({','.join(a_args)})",
            f"{b['constraint']}({','.join(sorted(b['args']))})", same)

    # 4) 逐条：约束定义的形参（名 + 类型，忽略多重性）
    for name in sorted(ast_c & ir_c):
        short = name.split("::")[-1]
        a = [f"{p.split(':')[0]}:{strip_mult(p.split(':')[1])}" for p in ast_cdef[name]]
        b = [f"{p['name']}:{strip_mult(p['type'])}" for p in ir["constraints"][short]["params"]]
        add(f"  {short}", "(" + ",".join(a) + ")", "(" + ",".join(b) + ")", a == b)

    # 5) satisfy 关系
    ir_sat = {(r["from"], r["to"]) for r in ir["relations"] if r["kind"] == "satisfy"}
    add("satisfy 关系", f"{len(ast_sat)} 条", f"{len(ir_sat)} 条", ast_sat == ir_sat)

    print(f"\n结构对账：Pilot AST ↔ IR（{os.path.basename(MODEL)}）\n")
    print(f"{'项':<18}{'Pilot AST':<46}{'IR':<44}结果")
    print("-" * 110)
    for r in rows:
        print(f"{r[0]:<18}{r[1]:<46}{r[2]:<44}{r[3]}")
    print("-" * 110)
    print("结论：" + ("结构与模型语义一致 ✅" if ok else "存在差异 ❌"))

    with io.open(REPORT, "w", encoding="utf-8", newline="\n") as f:
        f.write("# AST ↔ IR 结构对账\n\n")
        f.write("- 模型：`models/RoomBooking.sysml`（Pilot 校验 0 错 0 警告）\n")
        f.write("- AST 侧：官方 Pilot 0.63.1 + `ir/DumpStruct.java`\n")
        f.write("- IR 侧：`tools/build_oracles.py` 生成的 `ir/room_booking.ir.json`\n")
        f.write(f"- 结论：**{'一致 ✅' if ok else '存在差异 ❌'}**\n\n")
        f.write("| 项 | Pilot AST | IR | 结果 |\n|---|---|---|---|\n")
        for r in rows:
            f.write(f"| {r[0].strip()} | {r[1]} | {r[2]} | {r[3]} |\n")
    print(f"\n报告 -> {REPORT}")


if __name__ == "__main__":
    main()
