#!/usr/bin/env python3
"""audit-selectors.py - 审计前端源码里的交互元素是否具备稳定可定位属性。

用途：稳定选择器（id / data-testid / aria-label / name / placeholder / 语义标签）
比脆弱的 CSS 结构路径更抗重构。本工具扫描前端源码中可交互元素，统计每个元素
是否带稳定属性，给出稳定性评分与改进建议。纯静态扫描，只读源码、只写报告。
只用 Python 标准库。

用法：
  python scripts/run.py audit-selectors --root <项目根> --out <audit.json> [--pretty]
"""
import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any

SRC_EXT = {".tsx", ".jsx", ".ts", ".js", ".vue", ".svelte", ".html"}
SKIP_DIR = {"node_modules", "dist", "build", ".git", "coverage", "test-results"}

# 稳定属性信号
STABLE_ATTR = re.compile(
    r"\b(?:id|data-testid|data-test|data-cy|aria-label|aria-labelledby|name|placeholder|title|href)\s*=",
    re.I,
)
# 可交互标签
INTERACTIVE = re.compile(
    r"<\s*(button|a|input|select|textarea)\b([^>]*)>",
    re.I,
)
# nth-child / 深层结构路径 = 脆弱信号
FRAGILE = re.compile(r"nth-child|nth-of-type|:nth|>\s*\w+\s*>\s*\w+", re.I)


def iter_source(root: Path):
    for p in root.rglob("*"):
        if not p.is_file() or p.suffix.lower() not in SRC_EXT:
            continue
        if any(d in SKIP_DIR for d in p.parts):
            continue
        yield p


def line_of(text: str, offset: int) -> int:
    return text.count("\n", 0, offset) + 1


def element_name(tag: str, attrs: str, index: int) -> str:
    m = re.search(r"(?:aria-label|placeholder|name|id|title)\s*=\s*['\"]([^'\"]+)['\"]", attrs, re.I)
    return (m.group(1) if m else f"{tag}#{index}")


def audit_file(root: Path, path: Path) -> dict:
    text = path.read_text(encoding="utf-8", errors="replace")
    elements = []
    for m in INTERACTIVE.finditer(text):
        tag = m.group(1).lower()
        attrs = m.group(2) or ""
        stable = bool(STABLE_ATTR.search(attrs))
        fragile = bool(FRAGILE.search(attrs))
        elements.append({
            "line": line_of(text, m.start()),
            "tag": tag,
            "name": element_name(tag, attrs, len(elements) + 1),
            "stable_attr": stable,
            "fragile_pattern": fragile,
        })
    stable = sum(1 for e in elements if e["stable_attr"])
    fragile = sum(1 for e in elements if e["fragile_pattern"])
    score = round(100 * stable / len(elements)) if elements else 100
    level = "good" if score >= 80 else ("fair" if score >= 50 else "poor")
    return {
        "file": str(path.relative_to(root)).replace("\\", "/"),
        "interactive_elements": len(elements),
        "with_stable_attr": stable,
        "fragile_patterns": fragile,
        "stability_score": score,
        "level": level,
        "elements": [e for e in elements if not e["stable_attr"]][:30],  # 只列需改进的
    }


def build_report(root: Path) -> dict:
    files = [audit_file(root, p) for p in iter_source(root)]
    files = [f for f in files if f["interactive_elements"] > 0]
    total = sum(f["interactive_elements"] for f in files)
    stable = sum(f["with_stable_attr"] for f in files)
    score = round(100 * stable / total) if total else 100
    return {
        "ok": True,
        "summary": {
            "files_scanned": len(files),
            "interactive_elements": total,
            "with_stable_attr": stable,
            "overall_stability_score": score,
        },
        "files": sorted(files, key=lambda f: f["stability_score"]),
        "note": "静态扫描仅统计可见属性，不能替代真机定位；未带稳定属性的元素建议补 data-testid / aria-label 或改用语义标签。",
    }


def main() -> int:
    ap = argparse.ArgumentParser(description="审计前端交互元素的选择器稳定性")
    ap.add_argument("--root", default=".", help="项目根目录")
    ap.add_argument("--out", required=True, help="审计报告输出路径")
    ap.add_argument("--pretty", action="store_true", help="缩进输出 JSON")
    a = ap.parse_args()
    try:
        root = Path(a.root).resolve()
        report = build_report(root)
        Path(a.out).write_text(
            json.dumps(report, ensure_ascii=False, indent=2 if a.pretty else None),
            encoding="utf-8",
        )
        print(json.dumps({"ok": True, "out": a.out, "score": report["summary"]["overall_stability_score"]}, ensure_ascii=False))
        return 0
    except Exception as e:
        print(f"ERR {e}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
