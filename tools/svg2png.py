# -*- coding: utf-8 -*-
r"""把渲染出的 SVG 转成 PNG，并统一命名为论文可用名字。

用法：
    python tools\svg2png.py <svg目录> <输出目录> [模型名]
模型名可省略；给了就用它做文件名前缀（自动去掉下划线前缀）。
"""
import os
import sys
import glob

try:
    import cairosvg
except ImportError:
    print("[error] 缺少 cairosvg，请先运行: pip install cairosvg")
    sys.exit(1)

# 只保留有内容的视图
KEEP = ("TREE", "INTERCONNECTION")

MAIN_NAMES = {"TREE": "结构树（BDD）", "INTERCONNECTION": "内部块（IBD）"}
ELEM_NAMES = {"TREE": "结构", "INTERCONNECTION": "端口"}


def main():
    src = sys.argv[1] if len(sys.argv) > 1 else "."
    dst = sys.argv[2] if len(sys.argv) > 2 else "."
    model = sys.argv[3].lstrip("_") if len(sys.argv) > 3 else ""
    os.makedirs(dst, exist_ok=True)

    n = 0
    for f in sorted(glob.glob(os.path.join(src, "*.svg"))):
        stem = os.path.basename(f)[:-4]          # 去 .svg
        stem = stem.lstrip("_")                  # 去 Java 侧下划线前缀
        view = stem.split("_")[-1]
        if view not in KEEP:
            continue
        if os.path.getsize(f) < 3000:
            continue

        # stem 形如 RoomBooking_TREE 或 RoomBooking__BookingService_TREE
        rest = stem[: -(len(view) + 1)]          # 去掉 _VIEW
        if "__" in rest:
            owner = rest.split("__")[-1].strip("_")
            owner = owner.split("::")[-1]
            out = "图_%s_%s.png" % (owner, ELEM_NAMES[view])
        else:
            out = "图_%s_%s.png" % ((model or rest), MAIN_NAMES[view])

        path = os.path.join(dst, out)
        try:
            cairosvg.svg2png(url=f, write_to=path, scale=1.5, background_color="white")
            n += 1
            print("  ->", out)
        except Exception as e:
            print("  转换失败", os.path.basename(f), e)
    print("[png] 输出 %d 张 -> %s" % (n, dst))


if __name__ == "__main__":
    main()
