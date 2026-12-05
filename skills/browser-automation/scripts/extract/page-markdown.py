#!/usr/bin/env python3
"""page-markdown.py - 把已渲染页面读成 markdown（页内 DOM_TO_MD 载荷的官方通道执行器）。

本脚本【不】自起浏览器、【不】走裸 CDP。执行路径固定为官方 playwright-cli：
  1) 用 playwright-cli 命名会话打开目标 URL（或在已打开页面上直接运行）；
  2) 用 playwright-cli run-code 在页面上下文运行 DOM_TO_MD_JS 载荷；
  3) 解析回执中的 JSON 字符串，输出 markdown / 大纲，并打印统计行。

为什么不迁来源的 Python 壳：来源 read_markdown.py 依赖 Python playwright 库
+ 自起临时 Edge + 裸 CDP 连接，与本技能“优先官方通道、零第三方依赖”的纪律
冲突。真正可迁的只有浏览器内零依赖的 DOM_TO_MD_JS 转换器（{md, outline,
headings}），本脚本即其官方通道外壳。

用法：
  python scripts/run.py page-markdown <url> --session <name> [--outline] [--filter <kw>] [--out <md路径>]
  python scripts/run.py page-markdown --current --session <name> [--outline] [--filter <kw>]

前提：playwright-cli 可用（见 detect）；会话须已打开目标页或由本脚本打开。
--current 时不导航、不打扰当前活动标签页。
输出文件权限 600；stdout 末行输出 JSON 统计 {ok,url,source,chars,headings}。
"""
import argparse
import base64
import json
import os
import subprocess
import sys
import tempfile

DOM_TO_MD_JS = r"""
(function(){
  // opts via window.__PM_OPTS (outline/filter)
  var opts = window.__PM_OPTS || {};
  var filterKw = (opts.filter || '').toLowerCase();
  function inlineMd(node){
    var s = '';
    for (var i=0;i<node.childNodes.length;i++){
      var n = node.childNodes[i];
      var tag = (n.nodeName||'').toLowerCase();
      if (n.nodeType === 3){ s += n.nodeValue; }
      else if (n.nodeType !== 1){ continue; }
      else if (tag === 'br'){ s += '\n'; }
      else if (tag === 'strong' || tag === 'b'){ s += '**' + inlineMd(n) + '**'; }
      else if (tag === 'em' || tag === 'i'){ s += '*' + inlineMd(n) + '*'; }
      else if (tag === 'code'){ s += '`' + (n.textContent||'') + '`'; }
      else if (tag === 'a'){ s += '[' + inlineMd(n) + '](' + (n.getAttribute('href')||'') + ')'; }
      else if (tag === 'img'){ s += '![' + (n.getAttribute('alt')||'') + '](' + (n.getAttribute('src')||'') + ')'; }
      else { s += inlineMd(n); }
    }
    return s.replace(/\s+/g,' ');
  }
  var BLOCK_TAGS = {h1:1,h2:1,h3:1,h4:1,h5:1,h6:1,p:1,div:1,section:1,article:1,ul:1,ol:1,li:1,blockquote:1,pre:1,table:1,header:1,footer:1,nav:1,aside:1,figure:1,form:1,main:1};
  function hasBlockChild(node){
    for (var i=0;i<node.childNodes.length;i++){
      var c = node.childNodes[i];
      if (c.nodeType === 1 && BLOCK_TAGS[(c.nodeName||'').toLowerCase()]) return true;
    }
    return false;
  }
  function tableToMd(table){
    var rows = table.querySelectorAll('tr');
    var md = [];
    for (var r=0;r<rows.length;r++){
      var cells = rows[r].querySelectorAll('th,td');
      var arr = [];
      for (var c=0;c<cells.length;c++){ arr.push(inlineMd(cells[c]).trim().replace(/\|/g,'\\|')); }
      md.push('| ' + arr.join(' | ') + ' |');
      if (r === 0){ md.push('|' + arr.map(function(){return ' --- ';}).join('|') + '|'); }
    }
    return md.join('\n');
  }
  var lines = [];
  var headings = [];
  function walk(node){
    for (var i=0;i<node.childNodes.length;i++){
      var n = node.childNodes[i];
      var tag = (n.nodeName||'').toLowerCase();
      if (n.nodeType === 3){
        var t = n.nodeValue.replace(/\s+/g,' ').trim();
        if (t) lines.push({type:'text', text:t});
        continue;
      }
      if (n.nodeType !== 1) continue;
      if (tag === 'script' || tag === 'style' || tag === 'noscript' || tag === 'template' || tag === 'head' || tag === 'meta' || tag === 'link') continue;
      if (/^h[1-6]$/.test(tag)){
        var lvl = parseInt(tag[1],10);
        var t2 = inlineMd(n).trim();
        if (t2){ lines.push({type:'h', lvl:lvl, text:t2}); headings.push({lvl:lvl, text:t2}); }
      } else if (tag === 'pre'){
        lines.push({type:'code', text:(n.textContent||'').replace(/\s+$/,'')});
      } else if (tag === 'blockquote'){
        var inner = [];
        (function(){ var save = lines; lines = inner; walk(n); lines = save; })();
        inner.forEach(function(it){ if (it.type==='text') lines.push({type:'quote', text:it.text}); });
      } else if (tag === 'ul' || tag === 'ol'){
        var items = [];
        for (var j=0;j<n.children.length;j++){
          if (n.children[j].nodeName.toLowerCase()==='li') items.push(inlineMd(n.children[j]).trim());
        }
        lines.push({type:'list', ordered:(tag==='ol'), items:items});
      } else if (tag === 'table'){
        lines.push({type:'raw', text:tableToMd(n)});
      } else if (tag === 'img'){
        lines.push({type:'img', alt:(n.getAttribute('alt')||''), src:(n.getAttribute('src')||'')});
      } else if (hasBlockChild(n)) {
        walk(n);
      } else {
        var t = inlineMd(n).trim();
        if (t) lines.push({type:'text', text:t});
      }
    }
  }
  walk(document.body || document.documentElement);
  if (filterKw){
    var kept = [];
    for (var k=0;k<lines.length;k++){
      var it = lines[k];
      var hit = (it.type==='h') || (it.text && it.text.toLowerCase().indexOf(filterKw) >= 0);
      if (hit) kept.push(it);
    }
    lines = kept;
  }
  function render(lines){
    var md = [];
    var para = [];
    function flush(){ if (para.length){ md.push(para.join(' ').replace(/\s+/g,' ').trim()); para = []; } }
    for (var i=0;i<lines.length;i++){
      var it = lines[i];
      if (it.type === 'text'){ para.push(it.text); }
      else {
        flush();
        if (it.type === 'h'){ md.push(new Array(it.lvl+1).join('#') + ' ' + it.text); }
        else if (it.type === 'code'){ md.push('```\n' + it.text + '\n```'); }
        else if (it.type === 'quote'){ md.push('> ' + it.text); }
        else if (it.type === 'list'){ for (var q=0;q<it.items.length;q++){ md.push((it.ordered?(q+1)+'. ':'- ') + it.items[q]); } }
        else if (it.type === 'img'){ md.push('![' + it.alt + '](' + it.src + ')'); }
        else if (it.type === 'raw'){ md.push(it.text); }
      }
    }
    flush();
    return md.join('\n\n');
  }
  var outline = headings.map(function(h){ return new Array(h.lvl+1).join('  ') + '- ' + h.text; }).join('\n');
  var md = opts.outline ? outline : render(lines);
  return JSON.stringify({md: md, outline: outline, headings: headings});
})()
"""


def _cli(session, *args, timeout=120):
    cmd = ["npx", "-y", "@playwright/cli@latest", "-s=" + session] + list(args)
    # Windows 下裸 npx 会触发 spawn EINVAL，统一走 cmd.exe /c。
    cmd = ["cmd.exe", "/c"] + cmd
    try:
        p = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout,
                           encoding="utf-8", errors="replace")
        return p.returncode, (p.stdout or ""), (p.stderr or "")
    except Exception as e:
        return 127, "", repr(e)


def _parse_result_block(raw):
    """从 playwright-cli 回执中抽取第一个完整 JSON 值（字符串或对象）。"""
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
            if esc: esc = False
            elif ch == "\\": esc = True
            elif ch == '"': in_str = False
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
    """载荷回执为 base64 单行（无空白、长度为 4 的倍数、仅 A-Za-z0-9+/=）。"""
    t = s.strip()
    if len(t) < 8 or len(t) % 4 != 0:
        return False
    try:
        base64.b64decode(t, validate=True)
        return True
    except Exception:
        return False


def _write_payload_file(opts_json):
    """把 run-code 代码写成临时 .js 文件，走 --filename 传参。

    根因（tidb1 探针实测）：经 cmd.exe /c 命令行传参时，单引号密集的长载荷会被
    二次解析切碎，报假 SyntaxError: Unexpected token ')'（probe1-14 二分全假）。
    run-code --filename 从文件加载代码可绕开命令行解析（probe15 复测全绿）。

    回执形态（verify3/probe16 实测）：playwright-cli 对含换行的对象回执做 YAML 折行截断
    （`{"md":"Swag Labs\\n\\n...` 以省略号结尾），与返回类型无关；纯单行长字符串（5000 字符
    X 串）不截断。改用 base64 单行回执：页面内把 {md,outline,headings} JSON 编码成 base64
    单行字符串返回，Python 侧解码（UTF-8 安全：TextEncoder 编码字节）。
    """
    code = (
        "async page => {\n"
        "  await page.evaluate(() => { window.__PM_OPTS = " + opts_json + "; });\n"
        "  return await page.evaluate(() => {\n"
        "    var raw = (" + DOM_TO_MD_JS.strip() + ");\n"
        "    var bytes = new TextEncoder().encode(raw);\n"
        "    var bin = '';\n"
        "    for (var i = 0; i < bytes.length; i++) { bin += String.fromCharCode(bytes[i]); }\n"
        "    return btoa(bin);\n"
        "  });\n"
        "}"
    )
    with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", suffix=".js",
                                     prefix="page-markdown-", delete=False) as f:
        f.write(code)
        return f.name


def cmd_read(args):
    if not args.current and not args.url:
        print(json.dumps({"ok": False, "error": "需要 URL 或 --current"}, ensure_ascii=False))
        return 2
    if args.url and not args.current:
        rc, so, se = _cli(args.session, "open", args.url)
        if rc != 0:
            print(json.dumps({"ok": False, "error": "open 失败", "rc": rc, "out": (so + se)[:1000]}, ensure_ascii=False))
            return 2

    opts_json = json.dumps({"outline": bool(args.outline), "filter": args.filter or ""}, ensure_ascii=False)
    payload = _write_payload_file(opts_json)
    try:
        rc, so, se = _cli(args.session, "run-code", "--filename", payload, timeout=180)
    finally:
        try:
            os.remove(payload)
        except OSError:
            pass
    if rc != 0:
        print(json.dumps({"ok": False, "error": "run-code 失败", "rc": rc, "out": (so + se)[:1500]}, ensure_ascii=False))
        return 2

    block = _parse_result_block(so)
    try:
        inner = json.loads(block)
        if isinstance(inner, dict):
            result = inner
        elif isinstance(inner, str) and _looks_base64_result(inner):
            raw = base64.b64decode(inner).decode("utf-8")
            result = json.loads(raw)
        elif isinstance(inner, str):
            result = json.loads(inner)
        else:
            result = inner
    except Exception as e:
        print(json.dumps({"ok": False, "error": "回执解析失败", "detail": str(e), "block": block[:1000]}, ensure_ascii=False))
        return 2

    md = result.get("md", "")
    headings = result.get("headings", [])
    out = args.out
    if out:
        fd = os.open(out, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
        try:
            os.write(fd, md.encode("utf-8"))
        finally:
            os.close(fd)
        print(md)
    else:
        print(md)
    stats = {
        "ok": True,
        "url": args.url or "(current)",
        "source": "official-cli-run-code",
        "chars": len(md),
        "headings": len(headings),
    }
    print(json.dumps(stats, ensure_ascii=False))
    return 0


def main():
    ap = argparse.ArgumentParser(description="页面转 markdown（官方 playwright-cli 通道，DOM_TO_MD 载荷）")
    ap.add_argument("url", nargs="?", help="目标 URL；省略且带 --current 时读当前活动页")
    ap.add_argument("--current", action="store_true", help="读当前活动标签页（不导航）")
    ap.add_argument("--session", required=True, help="playwright-cli 命名会话")
    ap.add_argument("--outline", action="store_true", help="只输出标题大纲")
    ap.add_argument("--filter", default=None, help="只保留含关键词的段落（标题恒留）")
    ap.add_argument("--out", default=None, help="markdown 输出路径（600 权限）；stdout 仍打印全文")
    args = ap.parse_args()
    sys.exit(cmd_read(args))


if __name__ == "__main__":
    main()
