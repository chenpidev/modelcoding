# -*- coding: utf-8 -*-
"""导出会议室案例的统一追溯图（需求—约束—判据—工件/函数—场景），含代码层调用关系。

数据来源（全部来自本仓库已有产物，不新增判断）：
  out/ir/room_booking.ir.json        需求 → 约束
  out/trace_registry.json            需求元素 → 判据 / 工件 / 场景
  out/judge/GOLDEN/impl.py           MANIFEST（工件函数 → 约束）+ 函数定义与调用（ast）
  out/oracles/room_booking.py        判据函数的位置（ast）
  out/scenarios/room_booking.json    场景 → 目标模型元素

输出：
  out/trace_graph.json   统一追溯图（模型—判据—工件—场景 + 代码调用边）
  viewer/graph-data.js   同一份图的 JS 数据（供 viewer/index.html 直接打开）
"""
import ast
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


def parse_functions(rel):
    """返回 {name: {"file": rel, "line": lineno, "end": end_lineno}}, 以及调用边 [(caller, callee, line)]"""
    p = os.path.join(ROOT, rel)
    tree = ast.parse(open(p, encoding="utf-8").read())
    funcs, calls = {}, []
    names = set()
    for n in tree.body:
        if isinstance(n, ast.FunctionDef):
            names.add(n.name)
            funcs[n.name] = {"file": rel.replace("\\", "/"), "line": n.lineno, "end": n.end_lineno}
    for n in tree.body:
        if not isinstance(n, ast.FunctionDef):
            continue
        for sub in ast.walk(n):
            if isinstance(sub, ast.Call) and isinstance(sub.func, ast.Name):
                if sub.func.id in names and sub.func.id != n.name:
                    calls.append((n.name, sub.func.id, sub.lineno))
    return funcs, calls


def main():
    ir = load_json(os.path.join("out", "ir", "room_booking.ir.json"))
    reg = load_json(os.path.join("out", "trace_registry.json"))
    scen = load_json(os.path.join("out", "scenarios", "room_booking.json"))
    manifest = load_manifest()
    impl_funcs, impl_calls = parse_functions(os.path.join("out", "judge", "GOLDEN", "impl.py"))
    oracle_funcs, _ = parse_functions(os.path.join("out", "oracles", "room_booking.py"))

    nodes, edges, seen = [], [], set()
    by_id = {}

    def node(nid, ntype, **kw):
        if nid in seen:
            return by_id[nid]
        seen.add(nid)
        d = dict(id=nid, type=ntype, **kw)
        nodes.append(d)
        by_id[nid] = d
        return d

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
            of = oracle_funcs.get(oracle, {})
            node("oracle:" + oracle, "oracle", name=oracle, element=elem,
                 file=of.get("file", ""), line=of.get("line"))
            edge("con:" + cname, "oracle:" + oracle, "compiled_to")
            edge("oracle:" + oracle, "req:" + rname, "verifies")
        for a in info.get("artifacts", []):
            af = impl_funcs.get(a["symbol"], {})
            node("artifact:" + a["symbol"], "artifact", name=a["symbol"], path=a["path"],
                 file=af.get("file", ""), line=af.get("line"))
            if oracle:
                edge("oracle:" + oracle, "artifact:" + a["symbol"], "binds")

    # 场景（target 指向需求元素）
    for s in scen:
        node("scen:" + s["id"], "scenario", name=s["id"], derived_from=s.get("derived_from", ""))
        tgt = s["target"].split("::")[-1]
        edge("req:" + tgt, "scen:" + s["id"], "has_scenario")

    # 工件 → 约束（GOLDEN 实现的 MANIFEST）
    for fn, elements in manifest.items():
        af = impl_funcs.get(fn, {})
        node("artifact:" + fn, "artifact", name=fn, path="impl.py",
             file=af.get("file", ""), line=af.get("line"))
        for e in elements:
            cid = "con:" + e.split("::")[-1]
            if cid in by_id:          # 仅连到约束节点（Minute / Slot 是类型，不在本图）
                edge("artifact:" + fn, cid, "implements")

    # 代码层：工件函数以外的同模块函数 + 调用关系（Python ast）
    artifact_names = {n["name"] for n in nodes if n["type"] == "artifact"}
    for name, info in impl_funcs.items():
        if name not in artifact_names:
            node("fn:" + name, "function", name=name, file=info["file"], line=info["line"])
    for caller, callee, line in impl_calls:
        s = ("artifact:" if caller in artifact_names else "fn:") + caller
        t = ("artifact:" if callee in artifact_names else "fn:") + callee
        edge(s, t, "calls", line=line)

    # 剪掉没有任何连边的孤立节点（例如只绑定到类型 Slot 的 list_bookings）
    used = {e["source"] for e in edges} | {e["target"] for e in edges}
    nodes = [n for n in nodes if n["id"] in used]

    out = {"nodes": nodes, "edges": edges}
    path = os.path.join(ROOT, "out", "trace_graph.json")
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)

    # 供 viewer 直接打开（file://）的数据文件
    viewer = os.path.join(ROOT, "viewer")
    if os.path.isdir(viewer):
        with open(os.path.join(viewer, "graph-data.js"), "w", encoding="utf-8", newline="\n") as f:
            f.write("window.GRAPH = ")
            json.dump(out, f, ensure_ascii=False)
            f.write(";\n")

    print(f"节点 {len(nodes)}，边 {len(edges)}")
    print("节点类型:", dict(Counter(n["type"] for n in nodes)))
    print("边类型:", dict(Counter(e["type"] for e in edges)))
    print("->", path)


if __name__ == "__main__":
    main()
