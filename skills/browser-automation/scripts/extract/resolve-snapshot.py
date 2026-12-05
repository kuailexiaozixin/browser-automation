#!/usr/bin/env python3
"""resolve-snapshot.py - 把稳定 @eN 解析为 playwright-cli 的原生 eN 命令。

与 compact-snapshot.py 配合：compact-snapshot 以路径+role+可访问名生成稳定
@eN；本脚本在同一基线下把 @eN 映射回当前快照 YAML 里的原生 ref=eN，输出可
直接执行的 playwright-cli 命令形。

用法：
  python scripts/run.py resolve-snapshot <N> --from <snapshot.yaml>
  python scripts/run.py resolve-snapshot <N> --from <snapshot.yaml> --action click
  python scripts/run.py resolve-snapshot <N> --from <snapshot.yaml> --action fill --value <text>
"""
import argparse
import importlib.util
import pathlib
import sys

_HERE = pathlib.Path(__file__).resolve().parent
_spec = importlib.util.spec_from_file_location(
    "compact_snapshot", _HERE / "compact-snapshot.py")
cs = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(cs)


def main():
    ap = argparse.ArgumentParser(description="稳定 @eN -> playwright-cli eN 解析")
    ap.add_argument("ref", type=int, help="@eN 的数字部分（不带 @e 前缀）")
    ap.add_argument("--from", dest="yaml", required=True, help="当前快照 YAML 路径")
    ap.add_argument("--action", choices=["click", "fill"], default=None)
    ap.add_argument("--value", default="")
    args = ap.parse_args()

    b = cs.load_baseline()
    tree = cs.parse_yaml(pathlib.Path(args.yaml).read_text(encoding="utf-8"))
    out = []
    cs.walk(tree, "root", out, interactive=False)
    cur, _ = cs.assign(out, b)

    pw_ref = None
    for key, v in cur.items():
        if v["ref"] == args.ref:
            pw_ref = v["pw_ref"]
            break
    if pw_ref is None:
        raise SystemExit("基线中没有 @e%d（请先对同一快照运行 refine/delta）" % args.ref)

    if args.action == "click":
        print("playwright-cli click e%d   # @e%d" % (pw_ref, args.ref))
    elif args.action == "fill":
        print("playwright-cli fill e%d %r   # @e%d" % (pw_ref, args.value, args.ref))
    else:
        print("playwright-cli ... e%d   # @e%d 对应 playwright 原生 ref" % (pw_ref, args.ref))


if __name__ == "__main__":
    main()
