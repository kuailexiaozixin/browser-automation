#!/usr/bin/env python3
"""run.py - 自带工具箱的统一入口。

用法：python scripts/run.py <工具名> [该工具的参数...]

存在的意义：工具脚本按职责分在 scripts/ 的多个子目录（core/cdp/extract/
evidence/scaffold/security），调用方只需记住"一个入口 + 工具名"，将来调整
物理目录结构不影响调用方。只做转发，不实现任何业务逻辑。

工具名与路径的映射在 TOOLS；node 脚本用 node 运行，Python 脚本用当前解释器运行。
"""
import os
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent

# 工具名 -> (相对 scripts/ 的路径, 运行器)
TOOLS = {
    "detect":          ("core/detect.py",           "python"),
    "cdp":             ("cdp/cdp.mjs",              "node"),
    "crypto-hook":     ("cdp/crypto-hook.mjs",      "node"),
    "daemon":          ("cdp/daemon.mjs",           "node"),
    "agent":           ("cdp/agent.mjs",            "node"),
    "postflight-cleanup": ("cdp/postflight-tabs-cleanup.mjs", "node"),
    "har-diff":        ("extract/har-diff.py",      "python"),
    "table-extract":   ("extract/table-extract.py", "python"),
    "crawler":         ("extract/crawler.py",       "python"),
    "compact-snapshot":("extract/compact-snapshot.py","python"),
    "resolve-snapshot":("extract/resolve-snapshot.py","python"),
    "page-markdown":   ("extract/page-markdown.py", "python"),
    "annotate":        ("extract/annotate.py",      "python"),
    "if-changed":      ("extract/if-changed.py",    "python"),
    "react-renders":   ("extract/react-renders.py", "python"),
    "react-introspect":("extract/react-introspect.py","python"),
    "human-move":      ("extract/human-move.py", "python"),
    "web-vitals":      ("extract/web-vitals.py", "python"),
    "webmcp":          ("extract/webmcp.py", "python"),
    "screenshot-diff": ("extract/screenshot-diff.py", "python"),
    "occlusion":       ("extract/occlusion.py", "python"),
    "evidence-pack":   ("evidence/evidence-pack.py","python"),
    "debug-capture":   ("evidence/debug-capture.py","python"),
    "pw-scaffold":     ("scaffold/pw-scaffold.py",  "python"),
    "site-note":       ("scaffold/site-note.py",    "python"),
    "site-forge":      ("scaffold/site-forge.py",   "python"),
    "with-server":     ("scaffold/with-server.py",  "python"),
    "approval-token":  ("security/approval-token.py","python"),
    "generate-manifest": ("audit/generate-manifest.py", "python"),
    "audit-selectors":   ("audit/audit-selectors.py",   "python"),
    "check-coverage":    ("audit/check-coverage.py",    "python"),
    "analyze-failures":  ("audit/analyze-failures.py",  "python"),
    "self-check":        ("audit/self-check.py",        "python"),
    "check-contracts":   ("audit/check_skill_contracts.py", "python"),
    # Windows 安全构建脚本（rollup + TypeScript 编译器 API, esbuild:false）；
    # install-extension 自动下载上游源码后把它注入 playwright-extension/build.mjs。
    "build-extension":   ("core/playwright-extension-build.mjs", "node"),
    # 自动下载 microsoft/playwright 官方扩展源码 + 本地构建 + 注册进 Edge 的备用脚本;
    # 无参直调默认走 -CheckOnly (只读自检, 离线安全, 由 main() 注入),
    # 需构建/注册时显式带参(如 -SkipBuild / -EdgeUserDataDir ...), 仅商店不可得时手工执行,
    # 不作默认路径。
    "install-extension": ("core/install-playwright-extension.ps1", "powershell"),

}


def main():
    argv = sys.argv[1:]
    if not argv or argv[0] in ("-h", "--help", "help"):
        print("用法: python scripts/run.py <工具名> [参数...]\n")
        print("可用工具:")
        for name in sorted(TOOLS):
            print(f"  {name}")
        print("\n用 python scripts/run.py <工具名> --help 查看该工具的参数。")
        return 0

    name, rest = argv[0], argv[1:]
    if name not in TOOLS:
        print(f"ERR 未知工具: {name}", file=sys.stderr)
        print("用 python scripts/run.py help 列出可用工具。", file=sys.stderr)
        return 2

    rel, runner = TOOLS[name]
    script = HERE / rel
    if not script.is_file():
        print(f"ERR 工具脚本缺失: {rel}", file=sys.stderr)
        return 3

    # install-extension：无参直调默认走 -CheckOnly（只读自检：dist 在不在 / Edge 定位 /
    # 注册态，不构建不注册不启 Edge 不杀进程），可离线安全跑；用户显式带参才走构建/注册路径。
    if name == "install-extension" and not rest:
        rest = ["-CheckOnly"]

    cmd = ([sys.executable, str(script)] if runner == "python"
           else ["node", str(script)] if runner == "node"
           else ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass",
                 "-File", str(script)]) + rest
    # 继承调用方的 cwd：让 --out / --file 等相对路径参数以用户当前目录为基准，
    # 符合直觉；脚本自身通过 Path(__file__) 定位，不依赖 cwd。
    return subprocess.call(cmd)


if __name__ == "__main__":
    sys.exit(main())
