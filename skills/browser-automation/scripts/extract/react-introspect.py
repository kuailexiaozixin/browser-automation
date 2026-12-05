# -*- coding: utf-8 -*-
"""react-introspect.py —— React 深度内省（官方通道版）。

源形态（PlayWright react_introspect.py）：Python playwright 连接裸 CDP 页内遍历
__REACT_DEVTOOLS_GLOBAL_HOOK__ 的 renderers/fiber 树，输出组件名 + props + state + hooks
（深度限制/值截断/循环保护）。本版只迁页内 INTROSPECT 载荷，通道改为官方
playwright-cli run-code（--filename），回执走 base64 单行（防折行截断）。

已知限制（与源一致，如实标注）：生产压缩构建组件名混淆、仅 dev 最佳；元素定位仍优先
渲染后 DOM。本机无真 React 进程，载荷逻辑经 mock fiber 页在 tidb3 验证（2026-12-05）：
回 react=true、BookList 类组件 state.open=true、ButtonGrid props.count=3。
mock fixture 仅验证载荷逻辑，不冒充真 React 进程。
"""
import argparse
import base64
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


def _parse_result_block(raw):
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
        base64.b64decode(t, validate=True)
        return True
    except Exception:
        return False


def _decode_result(raw):
    block = _parse_result_block(raw)
    inner = json.loads(block)
    if isinstance(inner, str) and _looks_base64_result(inner):
        return json.loads(base64.b64decode(inner).decode("utf-8"))
    return inner


INTROSPECT_JS = """(function(){
  var hook = window.__REACT_DEVTOOLS_GLOBAL_HOOK__;
  if (!hook || !hook.renderers || hook.renderers.size === 0) return { react:false };
  function ser(v, depth){
    if (v === null || v === undefined) return null;
    var t = typeof v;
    if (t === 'string') return v.length > 200 ? v.slice(0,200) : v;
    if (t === 'number' || t === 'boolean') return v;
    if (t === 'function') return 'fn()';
    if (v instanceof Element || (v && v.nodeType === 1)) return '<'+(v.tagName||'el')+'>';
    if (t === 'object'){
      if (depth <= 0) return '[object]';
      if (Array.isArray(v)){
        if (v.length > 20) return '[array x'+v.length+']';
        return v.slice(0,20).map(function(x){ return ser(x, depth-1); });
      }
      var o = {}; var n = 0;
      for (var k in v){
        if (n++ > 30){ o['...'] = 'more'; break; }
        if (k.indexOf('__') === 0) continue;
        try { o[k] = ser(v[k], depth-1); } catch(e){ o[k] = '[unserializable]'; }
      }
      return o;
    }
    return String(v);
  }
  function hooksOf(state){
    var arr = []; var h = state; var i = 0;
    while (h && i < 30){
      arr.push({ index:i, memoizedState: ser(h.memoizedState, 2) });
      h = h.next; i++;
    }
    return arr;
  }
  function nameOf(type){
    if (typeof type === 'function') return type.displayName || type.name || 'Anonymous';
    if (typeof type === 'string') return type;
    if (type && type.$$typeof) return (type.displayName || type.name) || 'Symbol';
    return 'Unknown';
  }
  function walk(fiber, depth, maxDepth){
    if (!fiber || depth > maxDepth) return null;
    var type = fiber.type;
    var node = { name: nameOf(type), tag: fiber.tag };
    node.props = ser(fiber.memoizedProps, 2);
    var isClass = typeof type === 'function' && type.prototype && type.prototype.isReactComponent;
    if (isClass) node.state = ser(fiber.memoizedState, 2);
    else node.hooks = hooksOf(fiber.memoizedState);
    var kids = []; var child = fiber.child;
    while (child){ var c = walk(child, depth+1, maxDepth); if (c) kids.push(c); child = child.sibling; }
    node.children = kids;
    return node;
  }
  var out = { react:true, renderers:[] };
  hook.renderers.forEach(function(renderer, rid){
    var rootSet;
    try { rootSet = hook.getFiberRoots ? hook.getFiberRoots(rid) : new Set(); }
    catch(e){ rootSet = new Set(); }
    var trees = [];
    rootSet.forEach(function(root){
      var f = root.current || (root.stateNode && root.stateNode.current) || root;
      var t = walk(f, 0, 14);
      if (t) trees.push(t);
    });
    out.renderers.push({ id:rid, roots:trees });
  });
  return out;
})()"""


def _payload_code():
    """表达式体强制返回：`() => (<IIFE>)`；块体形 `() => { <IIFE> }` 不 return（回执恒空）。"""
    return (
        "async page => {\n"
        "  const raw = await page.evaluate(() => (" + INTROSPECT_JS + "));\n"
        "  const bytes = new TextEncoder().encode(typeof raw === 'string' ? raw : JSON.stringify(raw));\n"
        "  let bin = '';\n"
        "  for (let i = 0; i < bytes.length; i++) { bin += String.fromCharCode(bytes[i]); }\n"
        "  return btoa(bin);\n"
        "}"
    )


def cmd_introspect(args):
    if args.url and not args.current:
        rc, so, se = _cli(args.session, "open", args.url)
        if rc != 0:
            print(json.dumps({"ok": False, "error": "open 失败", "rc": rc, "out": (so + se)[:1000]}, ensure_ascii=False))
            return 2
    fd, path = tempfile.mkstemp(suffix=".js", prefix="react-introspect-")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            f.write(_payload_code())
        rc, so, se = _cli(args.session, "run-code", "--filename", path)
    finally:
        try:
            os.remove(path)
        except OSError:
            pass
    if rc != 0:
        print(json.dumps({"ok": False, "error": "内省载荷执行失败", "rc": rc, "out": (so + se)[:1500]}, ensure_ascii=False))
        return 2
    try:
        result = _decode_result(so)
    except Exception as e:
        print(json.dumps({"ok": False, "error": "回执解析失败", "err": str(e), "out": so[:1200]}, ensure_ascii=False))
        return 2
    if isinstance(result, dict):
        result.setdefault("ok", True)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    if args.out and isinstance(result, dict):
        with open(args.out, "w", encoding="utf-8") as f:
            json.dump(result, f, ensure_ascii=False, indent=2)
        try:
            os.chmod(args.out, 0o600)
        except OSError:
            pass
    return 0


def main():
    ap = argparse.ArgumentParser(description="React 深度内省（官方 playwright-cli 通道，dev 构建最佳）")
    ap.add_argument("url", nargs="?", help="目标 URL；省略且带 --current 时内省当前活动页")
    ap.add_argument("--current", action="store_true", help="内省当前活动标签页（不导航）")
    ap.add_argument("--session", required=True, help="playwright-cli 命名会话")
    ap.add_argument("--out", default=None, help="组件树 JSON 输出路径（600 权限）")
    args = ap.parse_args()
    sys.exit(cmd_introspect(args))


if __name__ == "__main__":
    main()
