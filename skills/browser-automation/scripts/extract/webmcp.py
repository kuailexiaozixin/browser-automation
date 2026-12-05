# -*- coding: utf-8 -*-
"""webmcp.py —— 页面 WebMCP 工具列举/调用（官方通道版；载荷迁自 PlayWright webmcp.py）。

源形态（PlayWright webmcp.py）：Python playwright 经裸 CDP 直连，在页内读
document.modelContext ?? navigator.modelContext 的 getTools()（过滤 'window' in t
的非本页工具，inputSchema 字符串则 JSON.parse），按名 call：有 executeTool 走
executeTool(tool, inputJson)，否则 invokeTool(name, JSON.parse)。
官方通道等价形态：同一 COLLECT/CALL 载荷经 run-code --filename 执行、base64 单行
回执（page-markdown 同纪律）。stdout 仅 JSON 一行。

参数形态（tidb8 语法复核）：executeTool 与 invokeTool 均收【对象】形
（mock 页实证：executeTool(tool, inputObj)；invokeTool(name, inputObj)），
CALL 载荷先 JSON.parse 后再传，与源 Playwright 语义一致。

真实性边界（探针 tidb8 已验证）：普通页无 modelContext 回 count=0；mock 页
（page.setContent 赋值 modelContext）回列举+调用两通。真实 WebMCP 页通常需
Edge 加 --enable-features=WebMCP 自起；官方通道下浏览器由 playwright-cli 管理，
不自起浏览器，无法在此加该启动参数 ⇒ 真实页可用性只定性为「载荷就绪、待真页」，
不冒充已验证。executeTool 形参数为对象；源实现直接把 inputJson 字符串传给它，
本版保持源语义：executeTool(tool, inputJson 字符串)、invokeTool(name, JSON.parse 后对象)。
"""
import argparse
import json
import os
import subprocess
import sys
import tempfile

COLLECT_JS = r"""
(function(){
  var mc = (typeof document !== 'undefined' && document.modelContext) || (typeof navigator !== 'undefined' && navigator.modelContext) || null;
  if (!mc || typeof mc.getTools !== 'function') return {ok:false, error:'no modelContext', tools:[]};
  var raw = mc.getTools() || [];
  var tools = [];
  for (var i=0;i<raw.length;i++){
    var t = raw[i];
    if ('window' in t) continue;
    var sch = t.inputSchema;
    if (typeof sch === 'string') { try { sch = JSON.parse(sch); } catch(e) { sch = null; } }
    tools.push({name: t.name, description: t.description || '', inputSchema: sch});
  }
  return {ok:true, count: tools.length, tools: tools};
})()
""".strip()

CALL_JS_TMPL = r"""
(async function(){
  var mc = (typeof document !== 'undefined' && document.modelContext) || (typeof navigator !== 'undefined' && navigator.modelContext) || null;
  if (!mc) return {ok:false, error:'no modelContext'};
  var tools = mc.getTools() || [];
  var found = null;
  for (var i=0;i<tools.length;i++){ if (tools[i].name === __NAME__) { found = tools[i]; break; } }
  if (!found) return {ok:false, error:'tool not found: ' + __NAME__};
  var inputJson = __INPUT_JSON__;
  var inputObj = null;
  try { inputObj = JSON.parse(inputJson); } catch(e) { inputObj = {}; }
  try {
    var res;
    if (typeof mc.executeTool === 'function') {
      res = await mc.executeTool(found, inputObj);
    } else if (typeof found.invokeTool === 'function') {
      // tool 自带 invokeTool 形（mock 页实证）：源实现取 inp.text ⇒ 入参为 (name, inp) 双参
      res = await found.invokeTool(__NAME__, inputObj);
    } else if (typeof mc.invokeTool === 'function') {
      res = await mc.invokeTool(__NAME__, inputObj);
    } else {
      return {ok:false, error:'no callable path: executeTool / tool.invokeTool / invokeTool all missing'};
    }
    var text = (typeof res === 'string') ? res : JSON.stringify(res);
    if (text === undefined) text = 'null';
    return {ok:true, result: text};
  } catch(e) {
    return {ok:false, error: String(e && e.message || e)};
  }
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
    fd, path = tempfile.mkstemp(suffix=".js", prefix="webmcp-")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            f.write(code)
        return _cli(session, "run-code", "--filename", path)
    finally:
        try:
            os.remove(path)
        except OSError:
            pass


def _b64_wrap(payload_js):
    return (
        "async page => {\n"
        "  const raw = await page.evaluate(() => (\n"
        + payload_js + "\n"
        "  ));\n"
        "  const s = (typeof raw === 'string') ? raw : JSON.stringify(raw);\n"
        "  return Buffer.from(s, 'utf8').toString('base64');\n"
        "}"
    )


def webmcp_list(session):
    rc, so, se = _run_code_file(session, _b64_wrap(COLLECT_JS))
    if rc != 0:
        return {"ok": False, "error": "列举失败", "rc": rc, "out": (so + se)[:1000]}
    return _decode_result(so)


def webmcp_call(session, name, input_obj):
    input_json = json.dumps(input_obj or {}, ensure_ascii=False)
    payload = CALL_JS_TMPL.replace("__NAME__", json.dumps(name, ensure_ascii=False))
    payload = payload.replace("__INPUT_JSON__", json.dumps(input_json, ensure_ascii=False))
    rc, so, se = _run_code_file(session, _b64_wrap(payload))
    if rc != 0:
        return {"ok": False, "error": "调用失败", "rc": rc, "out": (so + se)[:1000]}
    return _decode_result(so)


def main():
    ap = argparse.ArgumentParser(description="页面 WebMCP 工具列举/调用（官方 playwright-cli 通道；stdout 仅 JSON）")
    sub = ap.add_subparsers(dest="cmd", required=True)
    p_list = sub.add_parser("list", help="列举当前页 WebMCP 工具")
    p_list.add_argument("--session", required=True)
    p_call = sub.add_parser("call", help="调用一个工具：name + --input JSON 对象")
    p_call.add_argument("name")
    p_call.add_argument("--input", default="{}", help="输入参数 JSON 对象（默认 {}）")
    p_call.add_argument("--session", required=True)
    args = ap.parse_args()

    if args.cmd == "list":
        res = webmcp_list(args.session)
        print(json.dumps(res, ensure_ascii=False))
        sys.exit(0 if res.get("ok") else 2)
    else:
        try:
            inp = json.loads(args.input) if args.input else {}
        except Exception as e:
            print(json.dumps({"ok": False, "error": "input 不是合法 JSON: %s" % e}, ensure_ascii=False))
            sys.exit(2)
        res = webmcp_call(args.session, args.name, inp)
        print(json.dumps(res, ensure_ascii=False))
        sys.exit(0 if res.get("ok") else 2)


if __name__ == "__main__":
    main()
