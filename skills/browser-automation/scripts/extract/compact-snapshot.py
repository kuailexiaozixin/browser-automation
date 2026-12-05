#!/usr/bin/env python3
"""compact-snapshot.py - Playwright CLI 快照紧凑化与稳定引用（后处理器）。

本脚本不连接浏览器，只处理 playwright-cli 落盘的快照 YAML，产出：
  (1) 跨快照稳定的 @eN 紧凑引用（原生 ref=eN 每次重分配、不稳定）；
  (2) delta：只回传“新增/消失/文字变化”的节点，省 token。

用法：
  python scripts/run.py compact-snapshot refine <snapshot.yaml>
  python scripts/run.py compact-snapshot delta --before <b.yaml> --after <a.yaml>
  python scripts/run.py compact-snapshot refs <snapshot.yaml>

基线文件 .compact_snapshot_baseline.json 落当前工作目录，跨命令复用同一映射；
请在同一任务的工作区内使用，任务结束可删除该文件。仅依赖 Python 标准库。
"""
import argparse
import hashlib
import json
import pathlib
import re
import sys

BASELINE = pathlib.Path(".compact_snapshot_baseline.json")

INTERACTIVE_ROLES = {
    "button", "link", "textbox", "combobox", "checkbox", "radio",
    "searchbox", "menuitem", "tab", "slider", "spinbutton", "switch",
}


def parse_node(content):
    ref = None
    m = re.search(r"ref=e(\d+)", content)
    if m:
        ref = int(m.group(1))
    name = ""
    nm = re.search(r'"([^"]*)"', content)
    if nm:
        name = nm.group(1)
    role = re.split(r"[\s\[]", content, maxsplit=1)[0]
    text = ""
    if ":" in content:
        after = content.split(":", maxsplit=1)[1].strip()
        if after and not after.startswith("["):
            text = after
    if not name and text:
        name = text
    return {"role": role, "name": name, "ref": ref, "text": text, "children": []}


def parse_yaml(text):
    roots = []
    stack = []
    for raw in text.splitlines():
        if not raw.strip():
            continue
        if raw.strip().startswith("```"):
            continue
        indent = len(raw) - len(raw.lstrip(" "))
        content = raw.strip()
        if not content.startswith("- "):
            continue
        content = content[2:]
        node = parse_node(content)
        while stack and stack[-1][0] >= indent:
            stack.pop()
        if stack:
            stack[-1][1]["children"].append(node)
        else:
            roots.append(node)
        stack.append((indent, node))
    return roots


def load_baseline():
    if BASELINE.exists():
        try:
            return json.loads(BASELINE.read_text(encoding="utf-8"))
        except Exception:
            pass
    return {"map": {}, "tree": {}, "next": 1, "last_url": ""}


def save_baseline(b):
    BASELINE.write_text(json.dumps(b, ensure_ascii=False, indent=2), encoding="utf-8")


def walk(node, path, out, interactive):
    if isinstance(node, list):
        for n in node:
            walk(n, path, out, interactive)
        return
    role = node.get("role", "")
    name = node.get("name", "") or ""
    key = hashlib.md5(("%s|%s|%s" % (path, role, name)).encode("utf-8")).hexdigest()[:10]
    if (not interactive) or role in INTERACTIVE_ROLES:
        out.append((key, role, name, node.get("ref")))
    child_path = "%s/%s|%s" % (path, role, name)
    for ch in (node.get("children", []) or []):
        walk(ch, child_path, out, interactive)


def assign(out, b):
    cur = {}
    listing = []
    for key, role, name, pw_ref in out:
        if key in b["map"]:
            ref = b["map"][key]["ref"]
        else:
            ref = b["next"]
            b["map"][key] = {"ref": ref, "role": role, "name": name, "pw_ref": pw_ref}
            b["next"] += 1
        cur[key] = {"ref": ref, "role": role, "name": name, "pw_ref": pw_ref}
        listing.append((ref, role, name, pw_ref))
    return cur, listing


def diff(cur, prev):
    added, removed, changed = [], [], []
    for k, v in cur.items():
        if k not in prev:
            added.append((v["ref"], v["role"], v["name"]))
        elif v["name"] != prev[k]["name"]:
            changed.append((v["ref"], v["role"], v["name"], prev[k]["name"]))
    for k, v in prev.items():
        if k not in cur:
            removed.append((v["ref"], v["role"], v["name"]))
    return added, removed, changed


def cmd_refine(args):
    b = load_baseline()
    text = pathlib.Path(args.yaml).read_text(encoding="utf-8")
    tree = parse_yaml(text)
    out = []
    walk(tree, "root", out, interactive=False)
    cur, listing = assign(out, b)
    for ref, role, name, pw_ref in sorted(listing):
        tag = " [e%d]" % pw_ref if pw_ref is not None else ""
        print("@e%d [%s] %r%s" % (ref, role, name, tag))
    save_baseline(b)


def cmd_delta(args):
    b = load_baseline()
    tree_b = parse_yaml(pathlib.Path(args.before).read_text(encoding="utf-8"))
    out_b = []
    walk(tree_b, "root", out_b, interactive=False)
    cur_b, _ = assign(out_b, b)
    tree_a = parse_yaml(pathlib.Path(args.after).read_text(encoding="utf-8"))
    out_a = []
    walk(tree_a, "root", out_a, interactive=False)
    cur_a, _ = assign(out_a, b)
    added, removed, changed = diff(cur_a, cur_b)
    if not (added or removed or changed):
        print("# delta: 无变化")
    for ref, role, name in added:
        print("+ @e%d [%s] %r" % (ref, role, name))
    for ref, role, name, old in changed:
        print("~ @e%d [%s] %r (was %r)" % (ref, role, name, old))
    for ref, role, name in removed:
        print("- @e%d [%s] %r" % (ref, role, name))
    save_baseline(b)


def cmd_refs(args):
    b = load_baseline()
    tree = parse_yaml(pathlib.Path(args.yaml).read_text(encoding="utf-8"))
    out = []
    walk(tree, "root", out, interactive=False)
    cur, listing = assign(out, b)
    for ref, role, name, pw_ref in sorted(listing):
        if pw_ref is not None:
            print("@e%d -> playwright e%d   [%s] %r" % (ref, pw_ref, role, name))
    save_baseline(b)


def main():
    ap = argparse.ArgumentParser(description="紧凑快照 + 稳定 @eN + delta（playwright-cli 后处理器）")
    sub = ap.add_subparsers(dest="cmd", required=True)
    p_r = sub.add_parser("refine", help="把快照 YAML 转成稳定 @eN 清单")
    p_r.add_argument("yaml")
    p_r.set_defaults(func=cmd_refine)
    p_d = sub.add_parser("delta", help="只回传两次快照之间的变化")
    p_d.add_argument("--before", required=True)
    p_d.add_argument("--after", required=True)
    p_d.set_defaults(func=cmd_delta)
    p_f = sub.add_parser("refs", help="稳定 @eN -> playwright eN 映射")
    p_f.add_argument("yaml")
    p_f.set_defaults(func=cmd_refs)
    args = ap.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
