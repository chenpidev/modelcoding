# -*- coding: utf-8 -*-
"""判据编译器：RoomBooking.sysml → IR JSON + 可执行判据。

路线（方案 B）：
  结构/签名：Pilot AST（DumpExpr，已跑通）
  谓词体：  从模型文本确定性解析（不经过任何 LLM）

本脚本只做后者 + 组装，不依赖外部服务。
"""
import io, json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, ".."))
MODEL = os.path.join(ROOT, "model", "RoomBooking.sysml")


# ---------------------------------------------------------------- 词法工具
def strip_comments(s):
    s = re.sub(r"/\*.*?\*/", " ", s, flags=re.S)
    s = re.sub(r"//[^\n]*", " ", s)
    return s


def find_block(text, start):
    """text[start] == '{'，返回匹配的 '}' 下标。"""
    depth = 0
    for i in range(start, len(text)):
        if text[i] == "{":
            depth += 1
        elif text[i] == "}":
            depth -= 1
            if depth == 0:
                return i
    raise ValueError("括号不配对")


def extract_defs(text, keyword):
    """抽取 `keyword def NAME { ... }`，返回 {name: body}。"""
    out = {}
    for m in re.finditer(rf"\b{keyword}\s+def\s+(\w+)\s*\{{", text):
        i = m.end() - 1
        j = find_block(text, i)
        out[m.group(1)] = text[i + 1:j]
    return out


# ---------------------------------------------------------------- 表达式翻译
def translate(expr):
    """SysML 约束表达式 → Python 表达式（保持字段名，靠 M 的属性访问）。"""
    expr = strip_comments(expr)
    expr = re.sub(r"\s+", " ", expr).strip()
    expr = expr.replace("->", "->")          # 保留特性链

    # 处理 X->forAll { in v : T; BODY }
    while True:
        m = re.search(r"([\w\.\[\]]+)->forAll\s*\{", expr)
        if not m:
            break
        coll = m.group(1)
        i = m.end() - 1
        j = find_block(expr, i)
        inner = expr[i + 1:j]
        pm = re.match(r"\s*in\s+(\w+)\s*:\s*[^;]+;\s*(.*)$", inner, re.S)
        if not pm:
            raise ValueError(f"无法解析 forAll 形参: {inner[:60]}")
        var, body = pm.group(1), pm.group(2)
        sub = f"all({translate(body)} for {var} in {coll})"
        expr = expr[:m.start()] + sub + expr[j + 1:]

    expr = expr.replace("->", ".")            # 残留的特性链
    expr = re.sub(r"\band\b", " and ", expr)
    expr = re.sub(r"\bor\b", " or ", expr)
    expr = re.sub(r"\bnot\b", " not ", expr)
    expr = re.sub(r"\s+", " ", expr).strip()
    return expr


def split_params(body):
    params, rest = [], body
    while True:
        m = re.match(r"\s*in\s+(\w+)\s*:\s*([^;]+?)\s*;", rest)
        if not m:
            break
        params.append({"name": m.group(1), "type": m.group(2)})
        rest = rest[m.end():]
    return params, rest.strip()


# ---------------------------------------------------------------- 主流程
def main():
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
    src = open(MODEL, encoding="utf-8").read()
    text = strip_comments(src)

    cdefs = extract_defs(text, "constraint")
    rdefs = extract_defs(text, "requirement")
    print(f"约束定义 {len(cdefs)} 条，需求定义 {len(rdefs)} 条")

    # requirement 里 require constraint { Ctor(args) } 的调用关系
    req_to_ctor = {}
    for name, body in rdefs.items():
        m = re.search(r"require\s+constraint\s*\{\s*(\w+)\s*\(([^)]*)\)", body)
        if m:
            req_to_ctor[name] = (m.group(1), [a.strip() for a in m.group(2).split(",") if a.strip()])

    ir = {"package": "RoomBooking", "constraints": {}, "requirements": {}}
    for cname, body in cdefs.items():
        params, expr = split_params(body)
        ir["constraints"][cname] = {
            "params": params,
            "expr_sysml": re.sub(r"\s+", " ", expr).strip(),
            "expr_python": translate(expr),
        }
    for rname, (cname, args) in req_to_ctor.items():
        ir["requirements"][rname] = {
            "constraint": cname,
            "args": args,
            "model_element": f"RoomBooking::{rname}",
        }

    # ---------- 补 types / operators / satisfy，使 IR 可作为文档描述的那份 ----------
    ir["types"] = {}
    for name, body in extract_defs(text, "item").items():
        fields = []
        for m in re.finditer(r"(?:ref\s+item|attribute)\s+(\w+)\s*:\s*([\w\.\[\]]+)", body):
            fields.append({"name": m.group(1), "type": m.group(2)})
        ir["types"][name] = {"kind": "item", "fields": fields}
    for name, body in extract_defs(text, "attribute").items():
        m = re.search(r":>\s*([\w\.]+)", body)
        ir["types"][name] = {"kind": "attribute def", "base": m.group(1) if m else None}

    OPS = [">=", "<=", "!=", "==", "and", "or", "not", "implies", "forAll", ">", "<"]
    for c in ir["constraints"].values():
        e = c["expr_sysml"]
        found, buf = [], e.replace("->", " ")   # 箭头里的 > 不算算子
        for op in OPS:               # 长算子优先；命中后从串中抹掉，避免 ">=" 再匹配出 ">"
            pat = (r"\b" + op + r"\b") if op.isalpha() else re.escape(op)
            if re.search(pat, buf):
                found.append(op)
                buf = re.sub(pat, " ", buf)
        c["operators"] = found

    ir["relations"] = []
    owner = None
    for m in re.finditer(r"part\s+def\s+(\w+)[^{]*\{(.*?)\n    \}", text, re.S):
        owner = m.group(1)
        for s in re.finditer(r"satisfy\s+requirement\s+\w+\s*:\s*(\w+)\s*;", m.group(2)):
            ir["relations"].append({"kind": "satisfy",
                                    "from": f"RoomBooking::{owner}",
                                    "to": f"RoomBooking::{s.group(1)}"})
    os.makedirs(os.path.join(ROOT, "out", "ir"), exist_ok=True)
    irpath = os.path.join(ROOT, "out", "ir", "room_booking.ir.json")
    with open(irpath, "w", encoding="utf-8", newline="\n") as f:
        json.dump(ir, f, ensure_ascii=False, indent=2)
    print("IR ->", irpath)

    # 生成判据
    lines = [
        "# -*- coding: utf-8 -*-",
        '"""由 model/RoomBooking.sysml 机械生成的判据。请勿手改。"""',
        "",
        "class M(dict):",
        '    """允许 a.b 读取字典键，使模型表达式可逐字落到 Python。"""',
        "    def __getattr__(self, k):",
        "        try:",
        "            return self[k]",
        "        except KeyError:",
        "            raise AttributeError(k)",
        "",
        "",
        "ORACLES = {}",
        "",
    ]
    for rname, meta in ir["requirements"].items():
        c = ir["constraints"][meta["constraint"]]
        # 判据形参 = 需求调用实参 → 映射到约束定义形参的类型
        names = meta["args"]
        # 判据沿用约束定义自身的形参名，避免把同名字段（如 b1.room.id）误替换
        body_py = c["expr_python"]
        sig = [p["name"] for p in c["params"]]
        fn = "oracle_" + rname
        lines += [
            f"MODEL_ELEMENT_{rname} = {meta['model_element']!r}",
            f"CONSTRAINT_{rname} = {meta['constraint']!r}",
            "",
            f"def {fn}({', '.join(sig)}):",
            f'    """{rname} ← {meta["constraint"]}  [{meta["model_element"]}]"""',
            f"    return {body_py}",
            "",
            f"ORACLES[{meta['model_element']!r}] = {fn}",
            "",
        ]
    orpath = os.path.join(ROOT, "out", "oracles", "room_booking.py")
    os.makedirs(os.path.dirname(orpath), exist_ok=True)
    with open(orpath, "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(lines))
    print("判据 ->", orpath)

    print("\n=== 生成的判据 ===")
    for line in lines:
        if line.startswith("def ") or line.strip().startswith("return ") or "MODEL_ELEMENT_" in line:
            print("  " + line)


if __name__ == "__main__":
    main()
