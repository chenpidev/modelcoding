# -*- coding: utf-8 -*-
"""导出会议室案例的统一追溯图（模型—判据—工件—场景），供后续接入代码图谱/可视化。

数据来源（全部来自本仓库已有产物，不新增判断）：
  ir/room_booking.ir.json      需求 → 约束（constraint）
  trace_registry.json          需求元素 → 判据 / 工件 / 场景
  out/judge/GOLDEN/impl.py    MANIFEST（工件函数 → 约束元素）
  scenarios/room_booking.json  场景 → 目标模型元素

输出：out/trace_graph.json
"""
import importlib.util
import io
import json
import os
import sys
from collections import Counter

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))


def load_json(rel):
    with open(os.path.join(ROOT, rel), encoding="utf-8") as f:
        return json.load(f)


def load_manifest():
    p = os.path.join(ROOT, "out", "judge", "GOLDEN", "impl.py")
    spec = importlib.util.spec_from_file_location("golden_impl", p)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return getattr(mod, "MANIFEST", {})


def main():
    ir = load_json(os.path.join("out", "ir", "room_booking.ir.json"))
    reg = load_json(os.path.join("out", "trace_registry.json"))
    scen = load_json(os.path.join("out", "scenarios", "room_booking.json"))
    manifest = load_manifest()

    nodes, edges, seen = [], [], set()

    def node(nid, ntype, **kw):
        if nid in seen:
            return
        seen.add(nid)
        nodes.append(dict(id=nid, type=ntype, **kw))

    def edge(s, t, etype, **kw):
        edges.append(dict(source=s, target=t, type=etype, **kw))

    # 需求 + 约束（IR）
    for rname, meta in ir["requirements"].items():
        cname = meta["constraint"].split("::")[-1]
        node("req:" + rname, "requirement", name=rname,
             qualified=meta["model_element"], constraint=cname)
        edge("req:" + rname, "con:" + cname, "has_constraint")
    for cname, meta in ir["constraints"].items():
        node("con:" + cname, "constraint", name=cname,
             expr=meta["expr_sysml"], operators=meta.get("operators", []))

    # 判据 + 工件（登记表）
    for elem, info in reg["elements"].items():
        rname = elem.split("::")[-1]
        cname = info["constraint"].split("::")[-1]
        oracle = info.get("oracle")
        if oracle:
            node("oracle:" + oracle, "oracle", name=oracle, element=elem)
            edge("con:" + cname, "oracle:" + oracle, "compiled_to")
            edge("oracle:" + oracle, "req:" + rname, "verifies")
        for a in info.get("artifacts", []):
            node("artifact:" + a["symbol"], "artifact", name=a["symbol"], path=a["path"])
            if oracle:
                edge("oracle:" + oracle, "artifact:" + a["symbol"], "binds")

    # 场景（target 指向需求元素）
    for s in scen:
        node("scen:" + s["id"], "scenario", name=s["id"], derived_from=s.get("derived_from", ""))
        tgt = s["target"].split("::")[-1]
        edge("req:" + tgt, "scen:" + s["id"], "has_scenario")

    # 工件 → 约束（GOLDEN 实现的 MANIFEST）
    for fn, elements in manifest.items():
        node("artifact:" + fn, "artifact", name=fn, path="impl.py")
        for e in elements:
            edge("artifact:" + fn, "con:" + e.split("::")[-1], "implements")

    out = {"nodes": nodes, "edges": edges}
    path = os.path.join(ROOT, "out", "trace_graph.json")
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)

    print(f"节点 {len(nodes)}，边 {len(edges)}")
    print("节点类型:", dict(Counter(n["type"] for n in nodes)))
    print("边类型:", dict(Counter(e["type"] for e in edges)))
    print("->", path)


if __name__ == "__main__":
    main()
