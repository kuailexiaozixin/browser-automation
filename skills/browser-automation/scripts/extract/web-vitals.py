# -*- coding: utf-8 -*-
"""web-vitals.py —— Web Vitals 五指标页内采集（官方通道版；载荷迁自 PlayWright web_vitals.py）。

源形态（PlayWright web_vitals.py）：Python playwright 经裸 CDP，用 add_init_script
在导航前注入纯 PerformanceObserver 载荷，导航后读 window.__wv 回执。
官方通道等价形态：playwright-cli 的 run-code 支持 page 回调，但 init script 的
注入时机（导航前）官方通道无对应命令，故本官方版只对「已打开的当前页」生效：
向当前页注入同一 INJECT 载荷后 sleep --wait 秒再读 __wv。浏览器已加载完成的页面
上 CLS/FID/INP 已发生的事件可能错过（observer 以 buffered:false 订阅后续事件），
LCP buffered 仍可补读、TTFB 取 navigation entry 可补读——文件头部明示这一边界，
不冒充导航前全程采集。

五指标：ttfb（navigation responseStart）、lcp（largest-contentful-paint 末项 startTime）、
cls（layout-shift 非 hadRecentInput 累加）、fid（首个 event 的 processingStart-startTime）、
inp（event 末项 duration）。
"""
import argparse
import json
import os
import subprocess
import sys
import tempfile
import time

INJECT_JS = r"""
(function(){
  try {
    globalThis.__wv = globalThis.__wv || {};
    var nav = performance.getEntriesByType('navigation')[0];
    window.__wv.ttfb = nav ? Math.round(nav.responseStart) : 0;
  } catch(e) { window.__wv.ttfb = 0; }
  try {
    new PerformanceObserver(function(list){
      var entries = list.getEntries();
      if (entries.length) window.__wv.lcp = Math.round(entries[entries.length-1].startTime);
    }).observe({type:'largest-contentful-paint', buffered:true});
  } catch(e) {}
  try {
    var clsVal = 0;
    new PerformanceObserver(function(list){
      for (var i=0;i<list.getEntries().length;i++){
        var en = list.getEntries()[i];
        if (!en.hadRecentInput) clsVal += en.value;
      }
      window.__wv.cls = Math.round(clsVal*1000)/1000;
    }).observe({type:'layout-shift', buffered:true});
  } catch(e) {}
  try {
    new PerformanceObserver(function(list){
      for (var i=0;i<list.getEntries().length;i++){
        var en2 = list.getEntries()[i];
        if (window.__wv.fid === undefined) window.__wv.fid = Math.round(en2.processingStart - en2.startTime);
        window.__wv.inp = Math.round(en2.duration);
      }
    }).observe({type:'event', durationThreshold:0, buffered:true});
  } catch(e) {}
  return true;
})()
""".strip()


def _cli(session, *args, timeout=180):
    cmd = ["cmd.exe", "/c", "npx", "-y", "@playwright/cli@latest", "-s=" + session] + list(args)
    try:
        p = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout,
                           encoding="utf-8", errors="replace")
        return p.returncode, (p.stdout or ""), (p.stderr or "")
    except Exception as e:
        return 127, "", repr(e)


def _parse_result_block(raw):
    """从 playwright-cli 回执中抽取第一个完整 JSON 值（对象/数组/字符串）。

    回执在 Result 之后还有 `### Ran Playwright code` 段，须以 bracket-aware
    方式截取第一个完整值——返回串会多行拼接进文本（react 版同款纪律）。
    """
    marker = "### Result"
    if marker not in raw:
        return raw
    seg = raw.split(marker, 1)[1].split("###", 1)[0].strip()
    start = min([i for i in (seg.find("["), seg.find("{"), seg.find('"')) if i >= 0] or [-1])
    if start < 0:
        return seg
    opener = seg[start]
    closer = {"[": "]", "{": "}", '"': '"'}.get(opener, "}")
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
            if opener == '"':
                if i == start:
                    in_str = True
                    continue
                return seg[start:i + 1]
            in_str = True
        elif ch == opener:
            depth += 1
        elif ch == closer:
            depth -= 1
            if depth == 0:
                return seg[start:i + 1]
    return seg[start:]


def _looks_base64_result(s):
    t = s.strip()
    if len(t) < 8 or len(t) % 4 != 0:
        return False
    try:
        import base64 as _b
        _b.b64decode(t, validate=True)
        return True
    except Exception:
        return False


def _decode_result(raw):
    block = _parse_result_block(raw)
    try:
        inner = json.loads(block)
    except Exception:
        return {"ok": False, "error": "回执不是 JSON", "raw": block[:500]}
    if isinstance(inner, str) and _looks_base64_result(inner):
        import base64 as _b
        try:
            return json.loads(_b.b64decode(inner).decode("utf-8"))
        except Exception:
            return {"ok": False, "error": "base64 回执解码失败", "raw": inner[:500]}
    return inner


def _run_code_file(session, code):
    fd, path = tempfile.mkstemp(suffix=".js", prefix="web-vitals-")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            f.write(code)
        return _cli(session, "run-code", "--filename", path)
    finally:
        try:
            os.remove(path)
        except OSError:
            pass


def _inject_payload():
    return (
        "async page => {\n"
        "  const raw = await page.evaluate(() => (\n"
        + INJECT_JS + "\n"
        "  ));\n"
        "  return raw;\n"
        "}"
    )


def _read_payload():
    code = (
        "async page => {\n"
        "  const raw = await page.evaluate(() => (window.__wv || {}));\n"
        "  const s = JSON.stringify(raw);\n"
        "  return Buffer.from(s, 'utf8').toString('base64');\n"
        "}"
    )
    return code


def cmd_measure(args):
    rc, so, se = _run_code_file(args.session, _inject_payload())
    if rc != 0:
        print(json.dumps({"ok": False, "error": "注入失败", "rc": rc, "out": (so + se)[:1000]}, ensure_ascii=False))
        return 2
    time.sleep(args.wait)
    rc, so, se = _run_code_file(args.session, _read_payload())
    if rc != 0:
        print(json.dumps({"ok": False, "error": "读取失败", "rc": rc, "out": (so + se)[:1000]}, ensure_ascii=False))
        return 2
    vals = _decode_result(so)

    def num(k):
        v = vals.get(k) if isinstance(vals, dict) else None
        return float(v) if isinstance(v, (int, float)) else 0.0

    report = {
        "ok": True,
        "ttfb_ms": int(num("ttfb")),
        "lcp_ms": int(num("lcp")),
        "cls": round(num("cls"), 3),
        "fid_ms": int(num("fid")),
        "inp_ms": int(num("inp")),
        "note": "已打开页注入采集（官方通道无导航前 init script）：CLS 等后续事件完整，历史事件靠 buffered 补读",
    }
    if args.out:
        with open(args.out, "w", encoding="utf-8") as f:
            json.dump(report, f, ensure_ascii=False, indent=2)
        try:
            os.chmod(args.out, 0o600)
        except OSError:
            pass
        print(json.dumps({"ok": True, "out": args.out, "report": report}, ensure_ascii=False))
    else:
        print(json.dumps(report, ensure_ascii=False))
    return 0


def main():
    ap = argparse.ArgumentParser(description=(
        "Web Vitals 五指标：对已打开页面注入 PerformanceObserver 采集 ttfb/lcp/cls/fid/inp"
        "（官方 playwright-cli 通道；边界：历史事件靠 buffered 补读、CLS 为注入后增量）"
    ))
    ap.add_argument("--session", required=True, help="playwright-cli 命名会话（当前页须已打开）")
    ap.add_argument("--wait", type=float, default=5.0, help="注入后等待秒数（默认 5，让后续事件发生）")
    ap.add_argument("--out", default=None, help="报告落盘路径（chmod 600，受本地 ACL/进程权限约束）")
    args = ap.parse_args()
    sys.exit(cmd_measure(args))


if __name__ == "__main__":
    main()
