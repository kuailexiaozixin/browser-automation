#!/usr/bin/env python3
"""analyze-failures.py - 分析 Playwright JSON 测试报告的失败，归类原因并生成修复计划。

用途：测试跑完后，把失败用例按原因归类（元素/断言/超时/网络/权限/数据/其他），
每类给出建议，输出结构化的修复计划 JSON。只读报告文件、只写输出文件。
只用 Python 标准库，不安装任何东西。

用法：
  python scripts/run.py analyze-failures --report <results.json> --out <plan.json> [--rerun-command "<命令>"] [--pretty]
"""
import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any


def read_text(path: Path) -> str:
    return path.read_text(encoding="utf-8", errors="replace")


def first_line(value: str) -> str:
    for line in (value or "").splitlines():
        s = line.strip()
        if s:
            return s
    return ""


def error_message(result: dict, test: dict) -> str:
    err = result.get("error") or {}
    msg = err.get("message") or result.get("failureMessage") or ""
    if isinstance(msg, dict):
        msg = msg.get("message", "")
    if not msg:
        for c in (result.get("errors") or []):
            msg = c.get("message", "")
            if msg:
                break
    return first_line(str(msg)) or (test.get("title") or "")


# 归类规则：按错误信息里的关键信号匹配。顺序即优先级。
CATEGORIES = [
    ("timeout", ["timeout", "timed out", "超时", "exceeded"]),
    ("locator", ["locator", "strict mode", "no element", "element is not visible",
                 "waiting for", "resolve", "找不到", "未找到", "选择器"]),
    ("assertion", ["expect", "toBe", "toEqual", "assertion", "assert", "断言"]),
    ("navigation", ["net::", "err_", "navigation", "goto", "404", "500", "导航"]),
    ("permission", ["403", "401", "unauthorized", "forbidden", "permission", "未登录", "无权限"]),
    ("network", ["network", "requestfailed", "econnrefused", "fetch", "请求失败"]),
    ("data", ["undefined", "null", "no data", "empty", "数据", "空"]),
]

SUGGESTIONS = {
    "timeout": ["确认等待的是具体条件而非固定睡眠", "检查元素是否延迟渲染 / 被动画遮挡", "适当提高超时并检查慢网"],
    "locator": ["改用语义定位器（role/label/text/testid）", "快照重新取 ref，勿用陈旧引用", "用稳定标识而非脆弱 CSS 路径"],
    "assertion": ["断言应针对语义而非易变文案", "输入前读回事实再断言", "检查实际值与预期差异"],
    "navigation": ["确认 URL 与 baseURL 正确", "检查页面是否真的导航成功", "看请求列表定位失败资源"],
    "permission": ["确认登录态是否正确注入", "检查权限与角色前置", "敏感操作走显式确认"],
    "network": ["用请求列表/详情定位失败请求", "检查 mock 是否贴合真实契约", "区分慢网与离线降级路径"],
    "data": ["检查测试数据是否准备", "确认空态/加载态是否处理", "校验字段是否为可选"],
    "other": ["看 trace 与控制台定位", "按 flaky 分型排查", "最小复现后再改代码"],
}


def categorize(message: str, status: str) -> str:
    m = (message or "").lower()
    if status == "timedOut":
        return "timeout"
    for name, kws in CATEGORIES:
        if any(k.lower() in m for k in kws):
            return name
    return "other"


def walk_suites(suite: dict, parents: list, failures: list) -> None:
    for spec in suite.get("specs") or []:
        title = " › ".join(parents + [spec.get("title", "")])
        for test in spec.get("tests") or []:
            for result in test.get("results") or []:
                if result.get("status") == "passed":
                    continue
                msg = error_message(result, test)
                failures.append({
                    "title": title,
                    "project": test.get("projectName") or "",
                    "status": result.get("status", ""),
                    "message": msg,
                    "category": categorize(msg, result.get("status", "")),
                })
    for child in suite.get("suites") or []:
        walk_suites(child, parents + [child.get("title", "")], failures)


def build_plan(report: dict, rerun: str) -> dict:
    failures = []
    for s in report.get("suites") or []:
        walk_suites(s, [], failures)
    by_cat = {}
    for f in failures:
        by_cat.setdefault(f["category"], []).append(f)
    groups = []
    for cat, items in sorted(by_cat.items(), key=lambda x: -len(x[1])):
        groups.append({
            "category": cat,
            "count": len(items),
            "suggestions": SUGGESTIONS.get(cat, SUGGESTIONS["other"]),
            "failures": items[:20],  # 每类限量，避免计划文件过大
        })
    return {
        "ok": True,
        "summary": {
            "total_failures": len(failures),
            "categories": {c: len(v) for c, v in by_cat.items()},
        },
        "groups": groups,
        "rerun_command": rerun,
        "note": "归类基于错误信息的文本信号，仅作定位线索；结论须结合 trace 与最小复现确认。",
    }


def main() -> int:
    ap = argparse.ArgumentParser(description="分析 Playwright JSON 报告失败并生成修复计划")
    ap.add_argument("--report", required=True, help="Playwright JSON 报告路径")
    ap.add_argument("--out", required=True, help="修复计划输出路径")
    ap.add_argument("--rerun-command", default="npx playwright test", help="修复后重跑的命令（写入计划）")
    ap.add_argument("--pretty", action="store_true", help="缩进输出 JSON")
    a = ap.parse_args()
    try:
        report = json.loads(read_text(Path(a.report)))
        plan = build_plan(report, a.rerun_command)
        Path(a.out).write_text(
            json.dumps(plan, ensure_ascii=False, indent=2 if a.pretty else None),
            encoding="utf-8",
        )
        print(json.dumps({"ok": True, "out": a.out, "failures": plan["summary"]["total_failures"]}, ensure_ascii=False))
        return 0
    except Exception as e:
        print(f"ERR {e}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
