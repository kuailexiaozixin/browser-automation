#!/usr/bin/env python3
"""har-diff.py - 两份请求清单的 URL diff，找出参数位置与固定路径。

用途：在"录制流量→识别端点→提取结构→生成客户端→验证"流程中，
对同一流程的不同输入各录制一次，本工具对比两次的 URL，自动区分：
  - 固定路径：两次完全相同的部分
  - 参数位置：两次取值不同的 query / path segment
输入 JSON 接受三种形态（自动识别）：
  1) URL 字符串数组：["https://x/api?q=a", ...]
  2) 对象数组：[{"url":"https://x/api?q=a", "method":"GET"}, ...]
  3) 带包裹键：{"requests":[...]} 或 {"data":[...]}
只使用 Python 标准库。

用法：
  python har-diff.py A.json B.json
  python har-diff.py A.json B.json --format json
  python har-diff.py A.json B.json --ignore query__token,query__ts
"""
import argparse
import json
import sys
from urllib.parse import urlsplit, parse_qsl


def load_urls(path):
    with open(path, encoding="utf-8") as f:
        data = json.load(f)
    if isinstance(data, dict):
        data = data.get("requests", data.get("data", data.get("items", [])))
    urls = []
    for item in data:
        if isinstance(item, str):
            u = item
        elif isinstance(item, dict):
            u = item.get("url") or item.get("request", {}).get("url", "")
        else:
            continue
        if u:
            urls.append(u)
    return urls


def parse_url(u):
    p = urlsplit(u)
    q = dict(parse_qsl(p.query, keep_blank_values=True))
    segs = [s for s in p.path.split("/") if s]
    return {"scheme": p.scheme, "host": p.netloc, "segs": segs, "query": q}


def key_of(p):
    return (p["scheme"], p["host"], tuple(p["segs"]), tuple(sorted(p["query"].keys())))


def diff(a_urls, b_urls, ignore=None):
    ignore = set(ignore or [])
    a = [parse_url(u) for u in a_urls]
    b = [parse_url(u) for u in b_urls]
    a_by = {}
    b_by = {}
    for p in a:
        a_by.setdefault(key_of(p), []).append(p)
    for p in b:
        b_by.setdefault(key_of(p), []).append(p)

    common = set(a_by) & set(b_by)
    only_a = set(a_by) - set(b_by)
    only_b = set(b_by) - set(a_by)

    rows = []
    for k in sorted(common, key=lambda x: "/".join(x[2])):
        scheme, host, segs, qkeys = k
        pa = a_by[k][0]
        pb = b_by[k][0]
        params = []
        fixed = []
        for qk in qkeys:
            tag = f"query__{qk}"
            if tag in ignore:
                continue
            va, vb = pa["query"].get(qk), pb["query"].get(qk)
            (params if va != vb else fixed).append({"name": qk, "a": va, "b": vb})
        rows.append({
            "endpoint": f"{scheme}://{host}/" + "/".join(segs),
            "params": params,
            "fixed_query": fixed,
        })

    return {
        "common_endpoints": rows,
        "only_in_a": [f"{k[0]}://{k[1]}/" + "/".join(k[2]) for k in sorted(only_a, key=lambda x: str(x))],
        "only_in_b": [f"{k[0]}://{k[1]}/" + "/".join(k[2]) for k in sorted(only_b, key=lambda x: str(x))],
    }


def render_text(result):
    lines = []
    lines.append("== 可参数化端点（两次录制都有，query 值不同处即参数） ==")
    if not result["common_endpoints"]:
        lines.append("(无共同端点；请确认两次录制的是同一流程)")
    for row in result["common_endpoints"]:
        lines.append(f"  {row['endpoint']}")
        if row["params"]:
            for p in row["params"]:
                lines.append(f"    参数  {p['name']}: A={p['a']!r}  B={p['b']!r}")
        else:
            lines.append("    (无 query)")
        if row["fixed_query"]:
            fx = ", ".join(f"{p['name']}={p['a']!r}" for p in row["fixed_query"])
            lines.append(f"    固定  {fx}")
    lines.append("== 仅出现在 A ==")
    lines += ["    " + x for x in result["only_in_a"]] or ["    (无)"]
    lines.append("== 仅出现在 B ==")
    lines += ["    " + x for x in result["only_in_b"]] or ["    (无)"]
    return "\n".join(lines)


def main():
    ap = argparse.ArgumentParser(description="对比两份请求清单，diff 出 URL 参数与固定路径")
    ap.add_argument("a", help="第一次录制的请求 JSON")
    ap.add_argument("b", help="第二次录制的请求 JSON")
    ap.add_argument("--format", choices=["text", "json"], default="text")
    ap.add_argument("--ignore", default="", help="逗号分隔的忽略项，如 query__token,query__ts")
    args = ap.parse_args()
    ignore = [x.strip() for x in args.ignore.split(",") if x.strip()]
    try:
        result = diff(load_urls(args.a), load_urls(args.b), ignore)
    except Exception as e:
        print(f"ERR {e}", file=sys.stderr)
        sys.exit(1)
    if args.format == "json":
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        print(render_text(result))


if __name__ == "__main__":
    main()
