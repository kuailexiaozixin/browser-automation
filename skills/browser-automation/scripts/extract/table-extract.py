#!/usr/bin/env python3
"""table-extract.py - 结构化表格/列表提取，输出规范化 JSON/CSV + coverage 元数据。

用途：把从页面读回的行数据（JSON 数组）规范化成 CSV/JSON，并显式报告覆盖度与缺口——
只处理"喂进来的已加载数据"，不滚动、不分页、不假设数据完整（completeness 永不默认 true）。
只使用 Python 标准库。

输入（--input，省略则读 stdin）：
  1) 行字典数组：[{"title":"A","price":"$10"}, {"title":"B","price":null}, ...]
  2) 包裹键：{"rows":[...]} / {"data":[...]} / {"items":[...]}
  3) CSV 文件（首行为表头）

输出（--out 前缀）：
  <out>.json   规范化行 + 顶层 coverage 元数据
  <out>.csv    CSV（列对齐，缺失值留空）
  <out>.meta.json  单独的可读元数据（来源/列名/行数/空值位置/覆盖度/hash）

关键纪律：coverage 用"每列非空计数/总行数"表示，缺失值位置逐列列出；
无法判断完整性的地方标 "unknown"，绝不输出"完整"的结论。

用法：
  python table-extract.py --input rows.json --out result
  playwright-cli -s=S eval "() => [...document.querySelectorAll('tr')].map(...)" | python table-extract.py --out result
  python table-extract.py --input rows.json --out result --columns title,price --format json
"""
import argparse
import csv
import hashlib
import io
import json
import sys
from datetime import datetime, timezone
from pathlib import Path


def _extract_result_block(raw):
    """若输入是 playwright-cli 之类工具的输出，抽取 ### Result 后的第一个 JSON 块。"""
    marker = "### Result"
    if marker not in raw:
        return raw
    seg = raw.split(marker, 1)[1].split("###", 1)[0].strip()
    # 截取第一个完整 JSON 值（数组或对象）
    start = min([i for i in (seg.find("["), seg.find("{")) if i >= 0] or [-1])
    if start < 0:
        return seg
    opener = seg[start]
    closer = "]" if opener == "[" else "}"
    depth, in_str, esc = 0, False, False
    for i in range(start, len(seg)):
        ch = seg[i]
        if in_str:
            if esc: esc = False
            elif ch == "\\": esc = True
            elif ch == '"': in_str = False
            continue
        if ch == '"': in_str = True
        elif ch == opener: depth += 1
        elif ch == closer:
            depth -= 1
            if depth == 0:
                return seg[start:i + 1]
    return seg[start:]


def load_rows(path):
    raw = sys.stdin.read() if not path else Path(path).read_text(encoding="utf-8")
    raw = raw.strip()
    if not raw:
        raise ValueError("输入为空")
    # 从工具输出中抽取 ### Result 块（若有），再尝试解析
    candidate = _extract_result_block(raw)
    try:
        data = json.loads(candidate)
        if isinstance(data, dict):
            data = data.get("rows", data.get("data", data.get("items", [])))
        if not isinstance(data, list):
            raise ValueError("JSON 顶层不是数组或无 rows/data/items")
        rows = []
        for item in data:
            if isinstance(item, dict):
                rows.append({str(k): ("" if v is None else v) for k, v in item.items()})
        return rows, "json"
    except json.JSONDecodeError:
        pass
    # 再试 CSV（用 candidate；表头缺失导致的 None 键/值规范为空串）
    reader = csv.DictReader(io.StringIO(candidate))
    rows = []
    for r in reader:
        rows.append({(str(k) if k is not None else ""): ("" if v is None else v) for k, v in r.items()})
    if not rows:
        raise ValueError("既非合法 JSON 也非可解析 CSV")
    return rows, "csv"


def extract(rows, columns=None, source="input"):
    if not rows:
        cols = list(columns or [])
    elif columns:
        cols = list(columns)
    else:
        # 保持首次出现顺序
        cols = []
        for r in rows:
            for k in r:
                if k not in cols:
                    cols.append(k)
    n = len(rows)
    per_col = {}
    for c in cols:
        present = [i for i, r in enumerate(rows) if str(r.get(c, "")).strip() != ""]
        missing = [i for i in range(n) if i not in set(present)]
        per_col[c] = {
            "nonempty": len(present),
            "total": n,
            "coverage": round(len(present) / n, 4) if n else 0.0,
            "missing_rows": missing,
        }
    normalized = [{c: r.get(c, "") for c in cols} for r in rows]
    payload = json.dumps(normalized, ensure_ascii=False, sort_keys=True).encode("utf-8")
    meta = {
        "source": source,
        "format_note": "只处理已加载的数据；未滚动/未分页，完整性未知",
        "generatedAt": datetime.now(timezone.utc).replace(tzinfo=None).isoformat() + "Z",
        "rows": n,
        "columns": cols,
        "perColumn": per_col,
        "completeness": "unknown",  # 永不默认 true
        "sha256": hashlib.sha256(payload).hexdigest(),
    }
    return normalized, meta


def main():
    ap = argparse.ArgumentParser(description="结构化表格提取 + coverage 元数据")
    ap.add_argument("--input", default=None, help="输入 JSON/CSV 文件；省略则读 stdin")
    ap.add_argument("--out", required=True, help="输出前缀（生成 .json/.csv/.meta.json）")
    ap.add_argument("--columns", default=None, help="逗号分隔的列名白名单")
    ap.add_argument("--format", choices=["json", "csv", "both"], default="both", help="输出格式，默认 both")
    ap.add_argument("--source", default="input", help="数据来源标注（如页面 URL 或说明）")
    args = ap.parse_args()
    try:
        rows, fmt = load_rows(args.input)
        cols = [c.strip() for c in args.columns.split(",") if c.strip()] if args.columns else None
        normalized, meta = extract(rows, cols, source=args.source)
        meta["inputFormat"] = fmt
        out = Path(args.out)
        out.parent.mkdir(parents=True, exist_ok=True)
        if args.format in ("json", "both"):
            Path(str(out) + ".json").write_text(
                json.dumps({"rows": normalized, "coverage": meta}, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        if args.format in ("csv", "both"):
            buf = io.StringIO()
            w = csv.DictWriter(buf, fieldnames=meta["columns"], extrasaction="ignore")
            w.writeheader()
            for r in normalized:
                w.writerow(r)
            Path(str(out) + ".csv").write_text(buf.getvalue(), encoding="utf-8")
        Path(str(out) + ".meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(json.dumps({"ok": True, "rows": meta["rows"], "columns": meta["columns"],
                          "completeness": meta["completeness"], "out": str(out)}, ensure_ascii=False))
    except Exception as e:
        print(f"ERR {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
