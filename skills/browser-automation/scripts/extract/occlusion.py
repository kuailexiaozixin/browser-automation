# -*- coding: utf-8 -*-
"""occlusion.py —— 遮挡探测（官方通道执行，不自起浏览器）。

原理：页内 elementFromPoint——取目标元素中心点，问浏览器该点最顶层是
谁；若不是目标本身（且目标不包含它），则目标被遮挡，并回遮挡物
{tag,id,cls,text}——这正是 browse「click/fill 遮挡报错点名遮挡物」在
官方通道缺失的信号（2026-12-05 实测：盖住 Add to cart 后官方 click
仍 rc=0、报错无遮挡物名）。本件补该信号：先探再点，遮挡时回
covered:true + 遮挡物描述，调用方据此换通道/先关遮挡层再重试。

载荷纪律：--filename 相对名 + async(page)=> + base64 单行回执（与
probe-occ.mjs 同形，官方通道全链 rc=0 已验：基线 covered=false →
盖住 covered=true(top=__occ_overlay) → 移除回 false）。

用法：
  python scripts/run.py occlusion --session <名> --selector "<CSS 选择器>"
选择器须为目标元素的 CSS 选择器（如 ".inventory_item button"）。
"""
import argparse
import base64
import json
import os
import subprocess
import sys
import tempfile

OCC_JS = """async (page) => { const o = await page.evaluate((s) => { const el = document.querySelector(s); if (!el) return { ok: false, error: 'target not found', sel: s }; const rect = el.getBoundingClientRect(); const cx = rect.left + rect.width / 2, cy = rect.top + rect.height / 2; const top = document.elementFromPoint(cx, cy); const desc = (e) => e ? { tag: e.tagName, id: e.id || null, cls: (typeof e.className === 'string' ? e.className : ((e.className && e.className.baseVal) || null)), text: ((e.innerText || '').trim().slice(0, 60) || null) } : null; const covered = !!(top && top !== el && !el.contains(top)); return { ok: true, sel: s, point: [Math.round(cx), Math.round(cy)], covered, top: desc(top), target: desc(el) }; }, __SEL__); return Buffer.from(JSON.stringify(o), 'utf8').toString('base64'); }"""


def _cli(args, cwd, session, timeout=180000):
    cmd = 'npx -y @playwright/cli@0.1.25 -s=%s %s' % (
        session,
        ' '.join('"%s"' % a.replace('"', '\\"') if any(c.isspace() for c in a) else str(a) for a in args))
    env = dict(os.environ)
    if 'PLAYWRIGHT_MCP_EXECUTABLE_PATH' not in env:
        # 无显式浏览器路径时不强制本机 Edge 绝对路径: 交回官方默认发现
        # (本机无默认浏览器二进制时显式报错, 见 detect 的浏览器候选面)。
        pass
    r = subprocess.run(['cmd.exe', '/c', cmd], cwd=cwd, capture_output=True,
                       text=True, encoding='utf-8', errors='replace', timeout=timeout, env=env)
    return r.returncode, (r.stdout or '') + (r.stderr or '')


def _parse_result(out):
    import re
    m = re.search(r'### Result\s*\n([\s\S]*?)(?:\n### |\nRunning|\nwith [a-z])', out)
    body = m.group(1).strip() if m else ''
    if not body:
        return None
    try:
        return json.loads(body)
    except Exception:
        return body


def _decode(v):
    if isinstance(v, str):
        try:
            return json.loads(base64.b64decode(v).decode('utf-8'))
        except Exception:
            return v
    return v


def main():
    ap = argparse.ArgumentParser(description='遮挡探测（elementFromPoint 中心点判定，官方通道）')
    ap.add_argument('--session', required=True, help='playwright-cli 会话名')
    ap.add_argument('--selector', required=True, help='目标元素 CSS 选择器')
    args = ap.parse_args()

    js = OCC_JS.replace('__SEL__', json.dumps(args.selector))
    cwd = os.getcwd()
    fd, fpath = tempfile.mkstemp(prefix='occ_', suffix='.js', dir=cwd)
    try:
        fname = os.path.basename(fpath)
        with os.fdopen(fd, 'w', encoding='utf-8') as f:
            f.write(js)
        rc, out = _cli(['run-code', '--filename', fname], cwd, args.session)
    finally:
        try:
            os.unlink(fpath)
        except OSError:
            pass
    v = _decode(_parse_result(out))
    if v is None:
        print(json.dumps({'ok': False, 'error': '回执缺失', 'rc': rc,
                          'raw_head': out[:400]}, ensure_ascii=False))
        sys.exit(2)
    if isinstance(v, dict):
        v['session'] = args.session
    print(json.dumps(v, ensure_ascii=False))
    sys.exit(0 if (isinstance(v, dict) and v.get('ok')) else 2)


if __name__ == '__main__':
    main()
