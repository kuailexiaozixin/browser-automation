#!/usr/bin/env python3
"""generate-manifest.py - 从前端源码静态扫描生成 UI 测试清单（manifest）骨架。

用途：与 `pw-scaffold --with-manifest` 的"空骨架"互补——本工具从真实源码里
抽取路由、标题、按钮、链接、表单字段、表格、对话框、API 调用线索，生成一份
**待人工核对**的清单。扫描结果是线索不是事实，字段值用占位、验证状态留待填写。
只用 Python 标准库，纯静态扫描。

用法：
  python scripts/run.py generate-manifest --root <项目根> --out <manifest.json> [--pretty]
"""
import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any

PAGE_EXT = {".tsx", ".jsx", ".vue", ".svelte"}
SKIP_DIR = {"node_modules", "dist", "build", ".git", "coverage", "test-results"}


def iter_pages(root: Path):
    for p in root.rglob("*"):
        if p.is_file() and p.suffix.lower() in PAGE_EXT and not any(d in SKIP_DIR for d in p.parts):
            yield p


def unique(vals):
    seen, out = set(), []
    for v in vals:
        if v and v not in seen:
            seen.add(v); out.append(v)
    return out


def title_of(text: str, fallback: str) -> str:
    for pat in [r"<title>([^<]+)</title>", r"[\"']title[\"']\s*[:=]\s*[\"']([^\"']+)[\"']", r"<h1[^>]*>([^<]+)</h1>"]:
        m = re.search(pat, text, re.I)
        if m:
            return m.group(1).strip()[:60]
    return fallback


def buttons(text: str):
    return unique(re.findall(r"<button[^>]*>\s*([^<]{1,40})\s*</button>", text, re.I))


def links(text: str):
    return unique([m for m in re.findall(r"(?:href|to)\s*[:=]\s*[\"']([^\"']+)[\"']", text, re.I)])


def fields(text: str):
    # 只在表单控件标签内抓字段，避免把按钮的 aria-label / 元素的 id 误当成字段
    out = []
    for m in re.finditer(r"<\s*(input|select|textarea)\b([^>]*?)>", text, re.I):
        tag, attrs = m.group(1).lower(), m.group(2) or ""
        nm = re.search(r"(?:name|id|placeholder|aria-label)\s*=\s*[\"']([^\"']+)[\"']", attrs, re.I)
        if not nm:
            continue
        n = nm.group(1)
        typ = "password" if re.search(r"type\s*=\s*[\"']password", attrs, re.I) else ("select" if tag == "select" else "text")
        out.append({"name": n, "type": typ, "required": bool(re.search(r"\brequired\b", attrs, re.I))})
    # 去重
    seen, uniq = set(), []
    for f in out:
        if f["name"] not in seen:
            seen.add(f["name"]); uniq.append(f)
    return uniq[:20]


def tables(text: str):
    if not re.search(r"<(?:Table|table)|columns\s*=", text, re.I):
        return []
    cols = unique(re.findall(r"(?:title|label|dataIndex)\s*:\s*[\"']([^\"']+)[\"']", text))
    return [{"name": "table", "columns": cols[:20]}]


def dialogs(text: str):
    return unique(re.findall(r"(?:Modal|Dialog|Drawer)[^>\n]*(?:title|header)\s*=\s*[\"']([^\"']+)[\"']", text))


def apis(text: str):
    return unique([f"{m.upper()} {p}" for m, p in re.findall(r"\b(get|post|put|patch|delete)\s*\(\s*[\"'`]([^\"'`]+)[\"'`]", text, re.I)])


def route_from(path: Path, rel: str) -> str:
    # 从 pages/xxx/index.tsx 或 xxx/Page.tsx 推断路由占位
    parts = [p for p in Path(rel).parts[:-1] if p not in ("pages", "src", "app")]
    return "/" + "/".join(parts) if parts else "/<待填>"


def build(root: Path) -> dict:
    pages = []
    for p in iter_pages(root):
        rel = p.relative_to(root).as_posix()
        text = p.read_text(encoding="utf-8", errors="replace")
        pages.append({
            "id": re.sub(r"[^a-z0-9]+", "-", rel.lower())[:60],
            "name": p.stem,
            "route": route_from(p, rel),
            "sourceFiles": [rel],
            "authRequired": None,  # 待人工核对
            "permissions": [],
            "uiElements": {
                "buttons": buttons(text),
                "links": links(text),
                "forms": [{"name": "form", "fields": fields(text)}] if fields(text) else [],
                "tables": tables(text),
                "dialogs": dialogs(text),
            },
            "apiDependencies": apis(text),
            "_titleHint": title_of(text, p.stem),
            "_verified": False,
        })
    return {
        "ok": True,
        "project": {"name": "<待填>", "frontendFramework": "<待填>", "backendFramework": None, "testFramework": "playwright"},
        "pages": pages,
        "note": "静态扫描结果为线索，非已验证事实；route/auth/permissions 等须人工核对后填入，未验证项保持占位。",
    }


def main() -> int:
    ap = argparse.ArgumentParser(description="从前端源码生成 UI 测试清单骨架")
    ap.add_argument("--root", default=".", help="项目根目录")
    ap.add_argument("--out", required=True, help="清单输出路径")
    ap.add_argument("--pretty", action="store_true", help="缩进输出 JSON")
    a = ap.parse_args()
    try:
        report = build(Path(a.root).resolve())
        Path(a.out).write_text(
            json.dumps(report, ensure_ascii=False, indent=2 if a.pretty else None),
            encoding="utf-8",
        )
        print(json.dumps({"ok": True, "out": a.out, "pages": len(report["pages"])}, ensure_ascii=False))
        return 0
    except Exception as e:
        print(f"ERR {e}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
