# -*- coding: utf-8 -*-
"""if-changed.py —— 截图跳变检测（官方通道版；源 if_changed.py 的 PIL 像素差不可迁，改页内 DOM 签名）。

源形态（PlayWright if_changed.py）：Python playwright 连接裸 CDP + PIL 灰度小图均值差，
依赖 PIL（第三方）且自起/裸接浏览器，与本技能零依赖+官方通道纪律冲突，故不整迁。
页内 drawImage(documentElement) 在本机实测 TypeError（HTMLHtmlElement 不在
CanvasImageSource 类型表）——页面截图差分在页内做不了，改用可交互元素 DOM 签名：
标签/ id / rect / 文本 的串与前帧比对，变了才存截图帧（官方 screenshot 命令）。
签名只覆盖可交互元素面（与 annotate 同选择器面），非全像素差分——文档里明示此边界。
本脚本只做「单帧判定」：采一次签名、与窗口内前帧比对、判定是否存帧；轮询由调用方驱动。
"""
import argparse
import json
import os
import subprocess
import sys
import tempfile


def _cli(session, *args, timeout=180):
    cmd = ["cmd.exe", "/c", "npx", "-y", "@playwright/cli@latest", "-s=" + session] + list(args)
    try:
        p = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout,
                           encoding="utf-8", errors="replace")
        return p.returncode, (p.stdout or ""), (p.stderr or "")
    except Exception as e:
        return 127, "", repr(e)


SIG_PAYLOAD = """async page => {
  const r = await page.evaluate((sel) => {
    function sig() {
      var els = document.querySelectorAll(sel);
      var parts = [];
      for (var i = 0; i < els.length; i++) {
        var el = els[i]; var rect = el.getBoundingClientRect();
        parts.push(el.tagName + '|' + (el.id || '') + '|' + Math.round(rect.left) + ',' + Math.round(rect.top) + '|' + (el.innerText || el.value || '').slice(0, 20));
      }
      return parts.join(';');
    }
    var cur = sig();
    var prev = window.__jfSig;
    window.__jfSig = cur;
    if (!prev) return { first: true, changed: false, len: cur.length, n: cur ? cur.split(';').length : 0 };
    return { first: false, changed: cur !== prev, prevLen: prev.length, curLen: cur.length, n: cur ? cur.split(';').length : 0 };
  }, %SEL%);
  return r;
}"""


def _run_payload(session, code):
    fd, path = tempfile.mkstemp(suffix=".js", prefix="ifchanged-")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            f.write(code)
        return _cli(session, "run-code", "--filename", path)
    finally:
        try:
            os.remove(path)
        except OSError:
            pass


def _parse_result(raw):
    marker = "### Result"
    if marker not in raw:
        return None
    seg = raw.split(marker, 1)[1].split("###", 1)[0].strip()
    start = seg.find("{")
    if start < 0:
        return None
    depth, in_str, esc = 0, False, False
    for i in range(start, len(seg)):
        ch = seg[i]
        if in_str:
            if esc:
                esc = False
            elif ch == "\\":
                esc = True
            elif ch == '"':
                in_str = False
            continue
        if ch == '"':
            in_str = True
        elif ch == "{":
            depth += 1
        elif ch == "}":
            depth -= 1
            if depth == 0:
                try:
                    return json.loads(seg[start:i + 1])
                except Exception:
                    return None
    return None


def cmd_check(args):
    if args.url and not args.current:
        rc, so, se = _cli(args.session, "open", args.url)
        if rc != 0:
            print(json.dumps({"ok": False, "error": "open 失败", "rc": rc, "out": (so + se)[:1000]}, ensure_ascii=False))
            return 2
    code = SIG_PAYLOAD.replace("%SEL%", json.dumps(args.selector))
    rc, so, se = _run_payload(args.session, code)
    if rc != 0:
        print(json.dumps({"ok": False, "error": "签名采集失败", "rc": rc, "out": (so + se)[:1500]}, ensure_ascii=False))
        return 2
    res = _parse_result(so)
    if res is None:
        print(json.dumps({"ok": False, "error": "回执解析失败", "out": so[:1500]}, ensure_ascii=False))
        return 2
    changed = bool(res.get("changed") or res.get("first"))
    res.setdefault("changed", changed)
    saved = None
    if changed and args.save:
        rc2, so2, se2 = _cli(args.session, "screenshot")
        if rc2 == 0:
            import re
            m = re.search(r"\(([^)]+\.png)\)", so2)
            saved = m.group(1) if m else ""
        res["saved_frame"] = saved
    print(json.dumps({"ok": True, **res}, ensure_ascii=False))
    return 0


def main():
    ap = argparse.ArgumentParser(description="截图跳变单帧判定（官方通道；DOM 签名，非像素差分）")
    ap.add_argument("url", nargs="?", help="目标 URL；省略且带 --current 时判定当前活动页")
    ap.add_argument("--current", action="store_true", help="判定当前活动标签页（不导航）")
    ap.add_argument("--session", required=True, help="playwright-cli 命名会话")
    ap.add_argument("--selector", default="a,button,input,select,textarea,[role=button]",
                    help="签名覆盖的可交互元素选择器")
    ap.add_argument("--save", action="store_true", help="变化时用官方通道再存一张截图帧")
    args = ap.parse_args()
    sys.exit(cmd_check(args))


if __name__ == "__main__":
    main()
