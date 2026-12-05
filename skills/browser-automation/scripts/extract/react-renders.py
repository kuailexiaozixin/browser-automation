# -*- coding: utf-8 -*-
"""react-renders.py —— React 重渲染分析 + Suspense 分类（官方通道版）。

源形态（PlayWright react_renders.py）：Python playwright 连接裸 CDP，载荷三段：
SUSPENSE_WALK（遍历 fiber 树分类 Suspense tag13/Offscreen tag22）、INSTALL_WATCH
（hook.inject 注入 onCommitFiberRoot 提交钩子采样重渲染热点）、读 __rr_counts。
本版只迁页内载荷，通道改为官方 playwright-cli run-code（--filename 落文件传参），
不自起浏览器、不用裸 CDP。窗口期由 --watch 给定，在页内等待（async sleep）。

已知限制（与源一致，如实标注）：
- 只有 dev 构建才暴露带真名的 hook 且 onCommitFiberRoot 只在 dev 生效；
  生产构建 Suspense 分类仍可跑（读 fiber 字段），重渲染计数收不到提交事件（空 + note）。
- 本机无真 React 进程，载荷逻辑经 mock fiber 页在 tidb3 验证（2026-12-05）：
  susp-real 回三边界（hidden/resolved/suspended）、introspect-root 读类组件 state、
  install-watch 后手动触发一次提交计数四组件各 +1。mock fixture 仅验证载荷逻辑，
  不冒充真 React 进程；--watch 字段以毫秒在页内等待，真实提交事件取决于目标页。
"""
import argparse
import base64
import json
import os
import subprocess
import sys
import tempfile
import time


def _cli(session, *args, timeout=180):
    cmd = ["cmd.exe", "/c", "npx", "-y", "@playwright/cli@latest", "-s=" + session] + list(args)
    try:
        p = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout,
                           encoding="utf-8", errors="replace")
        return p.returncode, (p.stdout or ""), (p.stderr or "")
    except Exception as e:
        return 127, "", repr(e)


def _parse_result_block(raw):
    """从 playwright-cli 回执中抽取第一个完整 JSON 值（对象/数组/字符串）。"""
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


def _run_payload(session, code):
    fd, path = tempfile.mkstemp(suffix=".js", prefix="react-renders-")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            f.write(code)
        return _cli(session, "run-code", "--filename", path)
    finally:
        try:
            os.remove(path)
        except OSError:
            pass


def _b64_wrap(inner_js):
    """把页内 JS 包成 base64 单行回执（与 page-markdown 同纪律，防折行截断）。

    必须是【返回】表达式：inner_js 以 IIFE 形 `(function(){...})()` 结尾时，
    直接 `() => { <IIFE> }` 的块体不 return，走空返回（Result ""）。本版用
    `const raw = await page.evaluate(() => (<IIFE>));` 的表达式体强制返回。
    tidb6 探针定因：旧块体形回执恒为空串 ``（React 两件工具共同失效根因）。
    """
    return (
        "async page => {\n"
        "  const raw = await page.evaluate(() => (" + inner_js + "));\n"
        "  const bytes = new TextEncoder().encode(typeof raw === 'string' ? raw : JSON.stringify(raw));\n"
        "  let bin = '';\n"
        "  for (let i = 0; i < bytes.length; i++) { bin += String.fromCharCode(bytes[i]); }\n"
        "  return btoa(bin);\n"
        "}"
    )


SUSPENSE_JS = """(function(){
  var hook = window.__REACT_DEVTOOLS_GLOBAL_HOOK__;
  if (!hook || !hook.renderers || hook.renderers.size === 0) return { react:false, suspense:[] };
  function nameOf(type){
    if (typeof type === 'function') return type.displayName || type.name || 'Anonymous';
    if (typeof type === 'string') return type;
    if (type && type.$$typeof) return (type.displayName || type.name) || 'Symbol';
    return 'Unknown';
  }
  function classify(tag, st){
    if (tag === 13) return st === null ? 'resolved' : 'suspended';
    if (tag === 22) return st === null ? 'visible' : 'hidden';
    return 'unknown';
  }
  var out = [];
  function walk(fiber, depth){
    if (!fiber || depth > 40) return;
    if (fiber.tag === 13 || fiber.tag === 22){
      out.push({ tag: fiber.tag, name: nameOf(fiber.type), status: classify(fiber.tag, fiber.memoizedState) });
    }
    if (fiber.child) walk(fiber.child, depth + 1);
    if (fiber.sibling) walk(fiber.sibling, depth + 1);
  }
  hook.renderers.forEach(function(renderer, rid){
    var rootSet;
    try { rootSet = hook.getFiberRoots ? hook.getFiberRoots(rid) : new Set(); }
    catch(e){ rootSet = new Set(); }
    rootSet.forEach(function(root){
      var f = root.current || (root.stateNode && root.stateNode.current) || root;
      walk(f, 0);
    });
  });
  return { react:true, suspense: out };
})()"""

INSTALL_WATCH_JS = """(function(){
  var hook = window.__REACT_DEVTOOLS_GLOBAL_HOOK__;
  window.__rr_counts = window.__rr_counts || {};
  window.__rr_names = window.__rr_names || {};
  if (!hook || !hook.inject) return { supported:false };
  function key(f){
    if (f._debugID != null) return 'd' + f._debugID;
    var t = f.type;
    var nm = (t && (t.displayName || t.name)) || (typeof t === 'string' ? t : 'Sym');
    return nm + '#' + f.tag;
  }
  var visited;
  function walk(f){
    if (!f || visited.has(f)) return; visited.add(f);
    var k = key(f);
    window.__rr_counts[k] = (window.__rr_counts[k] || 0) + 1;
    var t = f.type; if (t && (t.displayName || t.name)) window.__rr_names[k] = t.displayName || t.name;
    if (f.child) walk(f.child); if (f.sibling) walk(f.sibling);
  }
  try {
    hook.inject({ onCommitFiberRoot: function(rid, root){
      visited = new Set();
      walk(root.current || (root.stateNode && root.stateNode.current) || root);
    }});
  } catch(e){ return { supported:false, error:String(e) }; }
  return { supported:true };
})()"""

READ_COUNTS_JS = """(function(){
  return [window.__rr_counts || {}, window.__rr_names || {}];
})()"""


def _payload_eval(js_expr):
    return _b64_wrap(js_expr)


def cmd_analyze(args):
    if args.url and not args.current:
        rc, so, se = _cli(args.session, "open", args.url)
        if rc != 0:
            print(json.dumps({"ok": False, "error": "open 失败", "rc": rc, "out": (so + se)[:1000]}, ensure_ascii=False))
            return 2

    # 1) Suspense 分类
    rc, so, se = _run_payload(args.session, _payload_eval(SUSPENSE_JS))
    if rc != 0:
        print(json.dumps({"ok": False, "error": "Suspense 遍历失败", "rc": rc, "out": (so + se)[:1500]}, ensure_ascii=False))
        return 2
    try:
        sus = _decode_result(so)
    except Exception as e:
        print(json.dumps({"ok": False, "error": "回执解析失败(Suspense)", "err": str(e), "out": so[:1200]}, ensure_ascii=False))
        return 2

    # 2) 安装重渲染采样钩子
    supported = False
    rc, so, se = _run_payload(args.session, _payload_eval(INSTALL_WATCH_JS))
    if rc == 0:
        try:
            inst = _decode_result(so)
            supported = bool(inst and inst.get("supported"))
        except Exception:
            supported = False

    # 3) 窗口内等待（页内 sleep，让真实提交事件进来；mock 页无事件则为零）
    if args.watch and args.watch > 0:
        wait_ms = int(args.watch * 1000)
        wait_code = (
            "async page => {\n"
            "  await page.evaluate(async (ms) => { await new Promise(r => setTimeout(r, ms)); }, %d);\n"
            "  return true;\n"
            "}"
        ) % wait_ms
        _run_payload(args.session, wait_code)

    # 4) 读计数
    renders = {}
    if supported:
        rc, so, se = _run_payload(args.session, _payload_eval(READ_COUNTS_JS))
        if rc == 0:
            try:
                raw = _decode_result(so)
                counts, names = (list(raw) + [{}, {}])[:2] if isinstance(raw, list) else ({}, {})
                for k, c in counts.items():
                    renders[k] = {"count": c, "name": names.get(k)}
                renders = dict(sorted(renders.items(), key=lambda kv: -kv[1]["count"]))
            except Exception:
                renders = {}

    report = {
        "ok": True,
        "react": bool(sus.get("react")) if isinstance(sus, dict) else False,
        "suspense": {
            "count": len(sus.get("suspense", [])) if isinstance(sus, dict) else 0,
            "items": sus.get("suspense", []) if isinstance(sus, dict) else [],
        },
        "renders": {
            "supported": supported,
            "window_sec": args.watch,
            "note": ("" if supported else
                     "dev 构建下 onCommitFiberRoot 未生效（生产压缩构建不暴露提交钩子），未采到重渲染；"
                     "用 dev 构建打开页面再测。"),
            "hotspots": renders,
        },
    }
    print(json.dumps(report, ensure_ascii=False, indent=2))
    if args.out:
        with open(args.out, "w", encoding="utf-8") as f:
            json.dump(report, f, ensure_ascii=False, indent=2)
        try:
            os.chmod(args.out, 0o600)
        except OSError:
            pass
    return 0


def main():
    ap = argparse.ArgumentParser(description="React 重渲染分析 + Suspense 分类（官方 playwright-cli 通道）")
    ap.add_argument("url", nargs="?", help="目标 URL；省略且带 --current 时分析当前活动页")
    ap.add_argument("--current", action="store_true", help="分析当前活动标签页（不导航）")
    ap.add_argument("--session", required=True, help="playwright-cli 命名会话")
    ap.add_argument("--watch", type=float, default=3, help="重渲染采样窗口秒数（默认 3）")
    ap.add_argument("--out", default=None, help="结果 JSON 输出路径（600 权限）")
    args = ap.parse_args()
    sys.exit(cmd_analyze(args))


if __name__ == "__main__":
    main()
