#!/usr/bin/env python3
"""debug-capture.py — 把调试证据链（开始捕获→复现→停止→打包）编排成一条命令。

用途：落地 flaky-triage 的调试证据链流程。先启动 trace，再执行用户给出的
复现命令（一条 shell 命令），然后停止 trace，并把截图/控制台/网络日志与
trace 产物按步骤整理成一个证据报告目录。只用 Python 标准库；浏览器操作
通过调用七件套里的 playwright-cli 完成（不引入第三方依赖）。

前提：先用一个 playwright-cli 命名会话打开目标页：
  playwright-cli -s=<session> open "<url>" --config=<配置>
然后：
  python debug-capture.py --session <session> --repro "playwright-cli -s=<session> click '#cta'" --out ./debug-report

产物（<out>/）：
  steps.json            供 evidence-pack.py 使用的步骤描述
  console.txt           复现后的控制台
  network.txt           复现后的请求列表
  trace-manifest.md     本次捕获用到的 trace 产物清单
  evidence/             （由 evidence-pack.py 生成，若被调用）

注意：本工具不安装任何东西；trace 由 playwright-cli 的 tracing-start/stop 产生。
"""

import argparse
import json
import os
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path


def run(cmd, cwd=None, timeout=120):
    """执行 shell 命令，返回 (rc, out, err)。"""
    try:
        p = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout,
                           shell=True, cwd=cwd, encoding="utf-8", errors="replace")
        return p.returncode, p.stdout or "", p.stderr or ""
    except subprocess.TimeoutExpired as e:
        return 124, (e.stdout or "") if isinstance(e.stdout, str) else "", f"TIMEOUT after {timeout}s"
    except Exception as e:
        return 127, "", repr(e)


def main():
    ap = argparse.ArgumentParser(description="调试证据链编排：捕获→复现→停止→打包")
    ap.add_argument("--session", required=True, help="playwright-cli 命名会话")
    ap.add_argument("--repro", required=True, help="复现命令（一条 shell 命令）")
    ap.add_argument("--out", required=True, help="证据报告输出目录")
    ap.add_argument("--cwd", default=None, help="复现命令的工作目录（可选）")
    ap.add_argument("--pack", action="store_true", help="是否调用 evidence-pack.py 生成 evidence/")
    a = ap.parse_args()

    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    cli = lambda sub: f"playwright-cli -s={a.session} {sub}"

    steps = []
    meta = {"session": a.session, "startedAt": datetime.now(timezone.utc).isoformat()}

    # 1) 开始捕获（在复现之前）
    rc, so, se = run(cli("tracing-start"), cwd=a.cwd)
    trace_started = rc == 0
    steps.append({"n": 1, "desc": "开始 trace 捕获", "ok": trace_started,
                  "out": (so + se)[:500]})

    # 2) 复现
    rc, so, se = run(a.repro, cwd=a.cwd)
    repro_ok = rc == 0
    steps.append({"n": 2, "desc": "执行复现命令", "ok": repro_ok,
                  "cmd": a.repro, "rc": rc, "out": (so + se)[:1500]})

    # 3) 读回控制台与网络证据
    _, console_out, _ = run(cli("console"), cwd=a.cwd)
    _, network_out, _ = run(cli("requests"), cwd=a.cwd)
    (out / "console.txt").write_text(console_out, encoding="utf-8")
    (out / "network.txt").write_text(network_out, encoding="utf-8")

    # 4) 停止捕获
    trace_stop_lines = ""
    if trace_started:
        rc2, so2, se2 = run(cli("tracing-stop"), cwd=a.cwd)
        trace_stop_lines = so2 + se2
        steps.append({"n": 3, "desc": "停止 trace 捕获", "ok": rc2 == 0,
                      "out": trace_stop_lines[:800]})

    # 5) 生成 evidence-pack 需要的 steps.json（引用刚写下的证据文件）
    pack_files = [str(out / "console.txt"), str(out / "network.txt")]
    pack_steps = [
        {"n": 1, "desc": "开始 trace 捕获", "files": []},
        {"n": 2, "desc": "复现：" + a.repro, "files": pack_files},
        {"n": 3, "desc": "停止 trace 捕获", "files": []},
    ]
    steps_json = out / "steps.json"
    steps_json.write_text(json.dumps({"title": "调试证据链", "steps": pack_steps},
                                     ensure_ascii=False, indent=2), encoding="utf-8")

    (out / "trace-manifest.md").write_text(
        "# 调试证据链捕获\n\n"
        f"- 会话：{a.session}\n"
        f"- 复现命令：{a.repro}\n"
        f"- 开始捕获：{'成功' if trace_started else '失败'}\n"
        f"- 停止捕获输出：\n{trace_stop_lines or '(未启动或无输出)'}\n"
        f"- 控制台：console.txt\n- 网络：network.txt\n",
        encoding="utf-8")

    packed = False
    if a.pack:
        packer = Path(__file__).with_name("evidence-pack.py")
        if packer.is_file():
            _, po, pe = run(f'{sys.executable} "{packer}" "{steps_json}" --out "{out / "evidence"}"')
            packed = "ok" in (po + pe).lower() or (out / "evidence").is_dir()
        else:
            pe = "evidence-pack.py 不存在"
    else:
        pe = ""

    meta.update({"traceStarted": trace_started, "reproRc": (steps[1].get("rc") if len(steps) > 1 else None),
                 "packed": packed, "finishedAt": datetime.now(timezone.utc).isoformat()})
    (out / "capture.json").write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")

    print(json.dumps({"ok": trace_started and repro_ok, "out": str(out),
                      "steps": len(steps), "packed": packed,
                      "note": "证据已保存；trace 产物路径见 trace-manifest.md"}, ensure_ascii=False))


if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        print(f"ERR {e}", file=sys.stderr)
        sys.exit(1)
