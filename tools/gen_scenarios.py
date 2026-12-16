# -*- coding: utf-8 -*-
"""从 IR 的算子机械生成边界场景。

原则：场景的取值只来自模型（算子、常量、ROOMS 数据），不参照缺陷清单。
每个场景标注它探测的模型元素，供归因使用。
"""
import io, json, os, re, sys
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
IR = os.path.join(ROOT, "out", "ir", "room_booking.ir.json")

# Room 的开放窗口（与模型 Room.openMin/closeMin 一致）
ROOM = {"id": "R1", "openMin": 480, "closeMin": 1080}


def constants(expr):
    return [int(x) for x in re.findall(r"\b(\d+)\b", expr)]


def main():
    ir = json.load(open(IR, encoding="utf-8"))
    reqs = ir["requirements"]
    scen = []

    def add(sid, target, ops, why):
        scen.append({"id": sid, "target": target, "ops": ops, "derived_from": why})

    for rname, meta in reqs.items():
        if rname == "R4_Release":
            # R4 讲的是"取消之后"的状态，不能复用相接/重叠的通用探测
            continue
        expr = ir["constraints"][meta["constraint"]]["expr_sysml"]
        elem = meta["model_element"]
        ops = re.findall(r"<=|>=|!=|==|<|>", expr)
        cs = [c for c in constants(expr) if c not in (0, 1)]

        if "openMin" in expr and "<=" in ops:      # 窗口边界：含端点
            o, c = ROOM["openMin"], ROOM["closeMin"]
            add(f"{rname}_at_open", elem, [{"op": "book", "room": "R1", "s": o, "e": o + 60}], "<= 下界取等")
            add(f"{rname}_below_open", elem, [{"op": "book", "room": "R1", "s": o - 1, "e": o + 59}], "<= 下界减 1")
            add(f"{rname}_at_close", elem, [{"op": "book", "room": "R1", "s": c - 60, "e": c}], "<= 上界取等")
            add(f"{rname}_above_close", elem, [{"op": "book", "room": "R1", "s": c - 60, "e": c + 1}], "<= 上界加 1")

        elif "forAll" in expr and "<=" in ops:     # 重叠：相接取等
            add(f"{rname}_touch", elem,
                [{"op": "book", "room": "R1", "s": 540, "e": 600},
                 {"op": "book", "room": "R1", "s": 600, "e": 660}], "<= 相邻取等")
            add(f"{rname}_overlap", elem,
                [{"op": "book", "room": "R1", "s": 540, "e": 600},
                 {"op": "book", "room": "R1", "s": 570, "e": 630}], "<= 真重叠")

        elif "<" in ops and "duration" not in expr and "-" not in expr:
            add(f"{rname}_zero", elem, [{"op": "book", "room": "R1", "s": 600, "e": 600}], "< 取等（零长）")
            add(f"{rname}_inverted", elem, [{"op": "book", "room": "R1", "s": 700, "e": 600}], "< 倒置")

        elif "-" in expr and ">=" in ops and cs:   # 最小时长：常量取等、减 1
            g = cs[0]
            add(f"{rname}_exact", elem, [{"op": "book", "room": "R1", "s": 600, "e": 600 + g}], f">= {g} 取等")
            add(f"{rname}_below", elem, [{"op": "book", "room": "R1", "s": 600, "e": 600 + g - 1}], f">= {g} 减 1")

    # R4：取消后释放（唯一的“操作后状态”场景）
    if "R4_Release" in reqs:
        add("R4_release_rebook", reqs["R4_Release"]["model_element"],
            [{"op": "book", "room": "R1", "s": 540, "e": 600},
             {"op": "cancel", "id": "@last"},
             {"op": "book", "room": "R1", "s": 540, "e": 600}], "取消后同段可重订")

    out = os.path.join(ROOT, "out", "scenarios")
    os.makedirs(out, exist_ok=True)
    p = os.path.join(out, "room_booking.json")
    json.dump(scen, open(p, "w", encoding="utf-8", newline="\n"), ensure_ascii=False, indent=2)

    print(f"生成 {len(scen)} 条场景 -> {p}")
    for s in scen:
        print(f"  {s['id']:<26} -> {s['target']:<32} [{s['derived_from']}]")


if __name__ == "__main__":
    main()
