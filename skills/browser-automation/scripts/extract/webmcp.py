# -*- coding: utf-8 -*-
"""webmcp.py —— 页面 WebMCP 工具列举/调用（官方通道版；载荷迁自 PlayWright webmcp.py）。

源形态（PlayWright webmcp.py）：Python playwright 经裸 CDP 直连，在页内读
document.modelContext ?? navigator.modelContext 的 getTools()（过滤 'window' in t
的非本页工具，inputSchema 字符串则 JSON.parse），按名 call：有 executeTool 走
executeTool(tool, inputObj)，否则 invokeTool(name, inputObj)。
官方通道等价形态：同一 COLLECT/CALL 载荷经 run-code --filename 执行、base64 单行
回执（page-markdown 同纪律）。stdout 仅 JSON 一行。

参数形态（tidb8 语法复核）：executeTool 与 invokeTool 均收【对象】形
（mock 页实证：executeTool(tool, inputObj)；invokeTool(name, inputObj)），
CALL 载荷先 JSON.parse 后再传，与源 Playwright 语义一致。注：头注旧口径曾写
「executeTool 传字符串」——与现行代码（inputObj 对象）不符，以代码为准。

真实性边界（真页实测，headed Edge 158.0.4370.61，2026-12-06）：
- 原生面 = document.modelContext（原型 ModelContext），非 navigator.modelContext
  （后者在原生页不存在，mock 页给它赋值纯属自造物）。默认标志下原生面即在：
  example.com 上 'modelContext' in document === true，isSecureContext === true。
- 原生方法（原型）：registerTool(tool)->Promise、getTools()->Promise<Array<Tool>>、
  executeTool(toolInstance, inputObj)（arity 1，只认原生 Tool 实例，自造对象/名字串
  均抛 "parameter 1 is not of type 'Tool'"）、ontoolchange/ontoolactivated/ontoolcancel。
  getTools() 返回 Promise（非数组），须 await；解析后元素是 [object Tool]，
  原型属性 name/description/title/window/origin/inputSchema/annotations，
  execute 不是 Tool 自身方法（调用走 ModelContext.executeTool）。
  本页注册后 getTools 回 count=1（ping_tool，'window' in t === true ⇒ 本页工具过滤
  逻辑需注意：本页自有工具也带 window 属性，源形态的过滤会误杀——见下）。
- 已打通：registerTool 注册 → await getTools() 枚举 → executeTool(原生实例,{text})
  回 "pong:..." 且 execute 被真实调用（nativeCalls 记入参）。
- 官方通道下浏览器由 playwright-cli 管理，不自起，无法加 --enable-features=WebMCP
  ⇒ 本文件的官方通道载荷在托管浏览器上能否拿到原生面取决于托管浏览器标志；
  真页验证走自起 headed Edge 隔离探针（ba-staging/webmcp-live-probe*.py），
  结论以探针结果 json 为准，不冒充官方通道已验。
- 修正提醒：COLLECT 的 `'window' in t` 过滤源自对「非本页工具」的排除；真页实测
  本页 ping_tool 同样满足 'window' in t ⇒ 该过滤在原生通道会把本页工具一并过滤掉，
  count 回 0。用原生面列举时不要据此断言「页面未注册工具」，应改判据：
  以 await getTools() 的解析数组长度为准，window 属性只作来源标注、不作剔除条件。
"""
import argparse
import json
import os
import subprocess
import sys
import tempfile

COLLECT_JS = r"""
(async function(){
  var mc = (typeof document !== 'undefined' && document.modelContext) || (typeof navigator !== 'undefined' && navigator.modelContext) || null;
  if (!mc || typeof mc.getTools !== 'function') return {ok:false, error:'no modelContext', tools:[]};
  var raw = mc.getTools() || [];
  // 原生 getTools() 返回 Promise（非数组），须 await；'window' in t 对本页工具同样
  // 成立（真页实测），不得作剔除条件——只能作来源标注，剔除会误杀本页工具。
  var tools = raw;
  if (raw && typeof raw.then === 'function') tools = await raw;
  if (!tools || typeof tools.length !== 'number') tools = (tools && typeof tools === 'object') ? Object.values(tools) : [];
  var out = [];
  for (var i=0;i<tools.length;i++){
    var t = tools[i];
    if (!t || !t.name) continue;
    var sch = t.inputSchema;
    if (typeof sch === 'string') { try { sch = JSON.parse(sch); } catch(e) { sch = null; } }
    out.push({name: t.name, description: t.description || '', inputSchema: sch});
  }
  return {ok:true, count: out.length, tools: out};
})()
""".strip()

CALL_JS_TMPL = r"""
(async function(){
  var mc = (typeof document !== 'undefined' && document.modelContext) || (typeof navigator !== 'undefined' && navigator.modelContext) || null;
  if (!mc) return {ok:false, error:'no modelContext'};
  var tools = mc.getTools() || [];
  if (tools && typeof tools.then === 'function') tools = await tools;
  if (!tools || typeof tools.length !== 'number') tools = (tools && typeof tools === 'object') ? Object.values(tools) : [];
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
