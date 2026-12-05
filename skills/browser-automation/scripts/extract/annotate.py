# -*- coding: utf-8 -*-
"""annotate.py —— 截图标注（官方通道版；页内覆盖层载荷迁自 PlayWright annotate.py）。

作用：在已打开页面上把可交互元素框出来编号并截图，附 labels.json。
通道：官方 playwright-cli run-code（--filename 落文件传参），不自起浏览器、不用裸 CDP。
回执坑（tidb1 探针实测）：回执为 JSON 数组（单行、无换行）时可完整回读；覆盖层
载荷与 page-markdown 同纪律——长代码一律写文件走 --filename，避免命令行二次解析。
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


def _parse_result_array(raw):
    marker = "### Result"
    if marker not in raw:
        return None
    seg = raw.split(marker, 1)[1].split("###", 1)[0].strip()
    start = seg.find("[")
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
        elif ch == "[":
            depth += 1
        elif ch == "]":
            depth -= 1
            if depth == 0:
                try:
                    return json.loads(seg[start:i + 1])
                except Exception:
                    return None
    return None


OVERLAY_PAYLOAD = """async page => {
  const sel = %SEL%;
  const labels = await page.evaluate((s) => {
    var old = document.getElementById('__annot'); if (old) old.remove();
    if (!document.body) return [];
    var els = [];
    try { els = Array.prototype.slice.call(document.querySelectorAll(s)); } catch (e) { return []; }
    var vw = window.innerWidth, vh = window.innerHeight;
    var ov = document.createElement('div'); ov.id = '__annot';
    ov.style.cssText = 'position:fixed;left:0;top:0;width:100%;height:100%;pointer-events:none;z-index:2147483647;';
    var labels = []; var n = 0;
    for (var i = 0; i < els.length; i++) {
      var el = els[i]; var r = el.getBoundingClientRect();
      if (r.width <= 0 || r.height <= 0) continue;
      if (r.right < 0 || r.bottom < 0 || r.left > vw || r.top > vh) continue;
      n++;
      var box = document.createElement('div');
      box.style.cssText = 'position:fixed;left:' + r.left + 'px;top:' + r.top + 'px;width:' + r.width + 'px;height:' + r.height + 'px;border:2px solid #ff3b30;box-sizing:border-box;';
      var tag = document.createElement('div');
      tag.style.cssText = 'position:fixed;left:' + r.left + 'px;top:' + Math.max(0, r.top - 14) + 'px;background:#ff3b30;color:#fff;font:11px sans-serif;padding:0 3px;border-radius:2px;';
      tag.textContent = String(n);
      ov.appendChild(box); ov.appendChild(tag);
      var txt = (el.innerText || el.value || el.getAttribute('aria-label') || '').replace(/\\s+/g, ' ').slice(0, 40);
      labels.push({ index: n, tag: el.tagName.toLowerCase(), id: el.id || '', name: el.getAttribute('name') || '', ariaLabel: el.getAttribute('aria-label') || '', text: txt, rect: { x: Math.round(r.left), y: Math.round(r.top), w: Math.round(r.width), h: Math.round(r.height) } });
    }
    document.body.appendChild(ov);
    return labels;
  }, sel);
  return labels;
}"""

REMOVE_PAYLOAD = """async page => {
  await page.evaluate(() => { var o = document.getElementById('__annot'); if (o) o.remove(); });
  return true;
}"""


def _run_payload(session, code):
    fd, path = tempfile.mkstemp(suffix=".js", prefix="annotate-")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            f.write(code)
        return _cli(session, "run-code", "--filename", path)
    finally:
        try:
            os.remove(path)
        except OSError:
            pass


def cmd_annotate(args):
    if args.url and not args.current:
        rc, so, se = _cli(args.session, "open", args.url)
        if rc != 0:
            print(json.dumps({"ok": False, "error": "open 失败", "rc": rc, "out": (so + se)[:1000]}, ensure_ascii=False))
            return 2
    code = OVERLAY_PAYLOAD.replace("%SEL%", json.dumps(args.selector))
    rc, so, se = _run_payload(args.session, code)
    if rc != 0:
        print(json.dumps({"ok": False, "error": "标注注入失败", "rc": rc, "out": (so + se)[:1500]}, ensure_ascii=False))
        return 2
    labels = _parse_result_array(so)
    if labels is None:
        print(json.dumps({"ok": False, "error": "回执解析失败", "out": so[:1500]}, ensure_ascii=False))
        return 2
    rc2, so2, se2 = _cli(args.session, "screenshot")
    if rc2 != 0:
        # 截图失败也要先清掉覆盖层，避免污染页面
        _run_payload(args.session, REMOVE_PAYLOAD)
        print(json.dumps({"ok": False, "error": "截图失败", "rc": rc2, "out": (so2 + se2)[:1000]}, ensure_ascii=False))
        return 2
    # 截图落盘在 .playwright-cli\page-*.png（会话 cwd）；把路径从回执里抠出来
    shot = ""
    import re
    m = re.search(r"\(([^)]+\.png)\)", so2)
    if m:
        shot = m.group(1)
    _run_payload(args.session, REMOVE_PAYLOAD)
    if args.labels:
        with open(args.labels, "w", encoding="utf-8") as f:
            json.dump(labels, f, ensure_ascii=False, indent=2)
        try:
            os.chmod(args.labels, 0o600)
        except OSError:
            pass
    print(json.dumps({"ok": True, "count": len(labels), "screenshot": shot, "labels": labels}, ensure_ascii=False))
    return 0


def main():
    ap = argparse.ArgumentParser(description="截图标注（官方 playwright-cli 通道，页内覆盖层）")
    ap.add_argument("url", nargs="?", help="目标 URL；省略且带 --current 时标注当前活动页")
    ap.add_argument("--current", action="store_true", help="标注当前活动标签页（不导航）")
    ap.add_argument("--session", required=True, help="playwright-cli 命名会话")
    ap.add_argument("--selector", default="a,button,input,select,textarea,[role=button],[onclick],summary,label",
                    help="要标注的元素选择器")
    ap.add_argument("--labels", default=None, help="标签 JSON 输出路径（600 权限）")
    ap.add_argument("--out", default=None, help="（兼容源接口）标注截图路径；官方通道截图在 .playwright-cli，此参数仅记录在回执")
    args = ap.parse_args()
    sys.exit(cmd_annotate(args))


if __name__ == "__main__":
    main()
