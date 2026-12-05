#!/usr/bin/env python3
"""check-coverage.py - 从清单与实际用例反推 UI 测试资产的覆盖度。

用途：回答" manifest 里声明的页面/元素/接口，实际有多少被用例覆盖"。
只读 manifest 与测试源码、只写覆盖度报告；纯静态文本匹配，不运行测试。
只用 Python 标准库。

用法：
  python scripts/run.py check-coverage --manifest <manifest.json> --tests-dir <目录> --out <coverage.json> [--pretty]
"""
import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any

# 关键检查项的信号词（用于从用例文本推断覆盖了哪些行为）
SIGNALS = {
    "validation": r"required|校验|validation|invalid|error|必填",
    "empty_state": r"empty|no data|暂无|空态|无数据",
    "pagination": r"pagination|分页|next page|上一页|下一页",
    "dialog": r"dialog|modal|drawer|弹窗|抽屉",
    "auth": r"401|403|permission|unauthorized|未登录|无权限",
    "api_error": r"fulfill|abort|500|network error|接口失败|请求失败",
    "navigation": r"toHaveURL|goto|click|跳转",
}
TEST_PATTERN = re.compile(r"\btest(?:\.(?:only|skip|fixme))?\s*\(")


def iter_specs(root: Path, tests_dir: str):
    base = root / tests_dir
    if not base.is_dir():
        return []
    return [p for p in base.rglob("*") if p.suffix.lower() in {".ts", ".js", ".tsx", ".jsx", ".py"}]


def normalize(v: str) -> str:
    return re.sub(r"[^a-z0-9\u4e00-\u9fff]+", "", (v or "").lower())


def level(covered: int, missing: int) -> str:
    if missing == 0 and covered > 0:
        return "full"
    if covered > 0:
        return "partial"
    return "missing"


def build_report(manifest: dict, spec_texts: dict) -> dict:
    pages = manifest.get("pages") or []
    combined_all = "\n".join(spec_texts.values())
    page_results = []
    for page in pages:
        route = page.get("route", "")
        pnorm = normalize(route)
        matched = [txt for path, txt in spec_texts.items() if pnorm and pnorm in normalize(txt)]
        txt = "\n".join(matched)
        # 期望项：清单里声明的按钮/链接/表单/表格/对话框
        expected = []
        ui = page.get("uiElements") or {}
        for label, key in [("button", "buttons"), ("link", "links"), ("dialog", "dialogs")]:
            for item in ui.get(key) or []:
                expected.append((label, item if isinstance(item, str) else str(item)))
        for form in ui.get("forms") or []:
            for field in form.get("fields") or []:
                expected.append(("field", field.get("name", "") if isinstance(field, dict) else str(field)))
        # 行为信号覆盖
        signals_covered = [k for k, pat in SIGNALS.items() if re.search(pat, txt, re.I)]
        covered = signals_covered
        missing = [k for k in SIGNALS if k not in signals_covered]
        page_results.append({
            "id": page.get("id", ""),
            "route": route,
            "matched_specs": len(matched),
            "expected_elements": len(expected),
            "behavior_signals_covered": covered,
            "behavior_signals_missing": missing,
            "level": level(len(covered), len(missing)),
        })
    # API 依赖覆盖
    api_results = []
    for api in manifest.get("apiDependencies") or manifest.get("apis") or []:
        path = api.get("path", "") if isinstance(api, dict) else str(api)
        api_results.append({
            "path": path,
            "covered": bool(path and normalize(path) in normalize(combined_all)),
        })
    total_tests = sum(len(TEST_PATTERN.findall(t)) for t in spec_texts.values())
    levels = [p["level"] for p in page_results] or ["missing"]
    score = round(100 * (levels.count("full") + 0.5 * levels.count("partial")) / len(levels))
    return {
        "ok": True,
        "summary": {
            "pages": len(page_results),
            "by_level": {lv: levels.count(lv) for lv in ("full", "partial", "smoke", "missing", "blocked") if levels.count(lv)},
            "test_cases_found": total_tests,
            "weighted_score": score,
        },
        "pages": page_results,
        "api_dependencies": api_results,
        "note": "覆盖度基于用例文本与清单的静态匹配，completeness 不为 true；未命中不等于未覆盖，须人工复核。",
    }


def main() -> int:
    ap = argparse.ArgumentParser(description="从清单与用例反推 UI 测试覆盖度")
    ap.add_argument("--manifest", required=True, help="ui-test-manifest.json 路径")
    ap.add_argument("--tests-dir", default="tests/e2e", help="用例目录（相对 --root）")
    ap.add_argument("--root", default=".", help="项目根目录")
    ap.add_argument("--out", required=True, help="覆盖度报告输出路径")
    ap.add_argument("--pretty", action="store_true", help="缩进输出 JSON")
    a = ap.parse_args()
    try:
        root = Path(a.root).resolve()
        manifest = json.loads(Path(a.manifest).read_text(encoding="utf-8", errors="replace"))
        specs = {p: p.read_text(encoding="utf-8", errors="replace") for p in iter_specs(root, a.tests_dir)}
        report = build_report(manifest, specs)
        Path(a.out).write_text(
            json.dumps(report, ensure_ascii=False, indent=2 if a.pretty else None),
            encoding="utf-8",
        )
        print(json.dumps({"ok": True, "out": a.out, "score": report["summary"]["weighted_score"]}, ensure_ascii=False))
        return 0
    except Exception as e:
        print(f"ERR {e}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
