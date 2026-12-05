#!/usr/bin/env python3
"""site-forge.py - 半自动生成站点手册骨架（抓取步骤 + site-note 模板）。

用途：填"站点知识库"缺口——给一个 URL，用一个 playwright-cli 会话抓取页面的
客观线索（标题/URL/可见链接/表单/标题结构），生成带 frontmatter 的手册骨架。
抓取到的是"线索"，不是"已验证路径"——所有路径仍需逐站真机验证后填写；
骨架里把抓取线索与待验证占位分开，verified 恒为 false。
只使用 Python 标准库；浏览器抓取通过调用 playwright-cli（七件套之一）。

前置：先用一个 playwright-cli 会话打开目标页，例如：
  playwright-cli -s=<session> open "<url>"
然后：
  python site-forge.py --session <session> --domain example.com --scene scrape --out ./references/爬虫

用法：
  python site-forge.py --session s1 --domain example.com --scene scrape --out ./notes
  python site-forge.py --session s1 --domain example.com --scene scrape --out ./notes --no-capture
"""
import argparse
import json
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

SCENES = {"search": "站内搜索", "scrape": "数据抓取", "login": "登录", "checkout": "下单/提交", "api": "内部 API"}

# 一个只读的 run-code 片段：返回页面客观线索，不含页面文本作为指令。
# 用 run-code --filename 从临时文件加载，避免 shell 对引号/换行的二次解析。
CAPTURE_JS = """async page => await page.evaluate(() => ({
  title: document.title,
  url: location.href,
  links: [...document.querySelectorAll('a[href]')].slice(0,20).map(a => ({text:(a.innerText||'').trim().slice(0,60), href:a.getAttribute('href')})),
  forms: [...document.querySelectorAll('form')].slice(0,10).map(f => ({id:f.id||null, action:f.getAttribute('action'), inputs:[...f.querySelectorAll('input,select,textarea')].slice(0,15).map(i=>({tag:i.tagName, name:i.name||null, id:i.id||null, type:i.type||null, placeholder:i.placeholder||null}))})),
  headings: [...document.querySelectorAll('h1,h2,h3')].slice(0,20).map(h => h.textContent.trim().slice(0,80))
}))"""


def capture(session):
    import tempfile
    tmp = None
    try:
        with tempfile.NamedTemporaryFile("w", suffix=".js", delete=False, encoding="utf-8") as f:
            f.write(CAPTURE_JS)
            tmp = f.name
        p = subprocess.run(["playwright-cli", "-s=" + session, "run-code", "--filename", tmp],
                           capture_output=True, text=True, timeout=90, encoding="utf-8", errors="replace",
                           shell=(sys.platform == "win32"))
    except FileNotFoundError:
        raise RuntimeError("未找到 playwright-cli；请先确保七件套可用")
    finally:
        if tmp:
            try:
                Path(tmp).unlink()
            except OSError:
                pass
    if p.returncode != 0:
        raise RuntimeError(f"抓取失败：{(p.stderr or p.stdout)[:200]}")
    # 输出形如 "### Result\n{json}\n### Ran Playwright code..."——取 ### Result 后第一个 JSON 块
    out = p.stdout
    marker = "### Result"
    seg = out.split(marker, 1)[1] if marker in out else out
    seg = seg.split("###", 1)[0].strip()
    try:
        return json.loads(seg)
    except json.JSONDecodeError:
        raise RuntimeError("抓取结果不是合法 JSON：" + seg[:200])


def extract_endpoints(requests_path):
    """从请求清单 JSON 提取端点线索（与 har-diff.py 输入同格式）；只做静态归纳，不判定可用性。"""
    data = json.loads(Path(requests_path).read_text(encoding="utf-8"))
    if isinstance(data, dict):
        data = data.get("rows") or data.get("requests") or data.get("data") or data.get("items") or []
    from urllib.parse import urlsplit
    seen, out = set(), []
    for item in data:
        url = item if isinstance(item, str) else (item.get("url") if isinstance(item, dict) else None)
        if not url:
            continue
        try:
            u = urlsplit(url)
        except Exception:
            continue
        ep = f"{u.scheme}://{u.netloc}{u.path}"
        if ep in seen:
            continue
        seen.add(ep)
        out.append({"endpoint": ep, "query": u.query})
    return out


def build(domain, scene_cn, hints, verified_at, endpoints=None):
    lines = [
        "---",
        f"name: {domain} {scene_cn}",
        f"summary: {domain} 的{scene_cn}操作手册（抓取线索，待真机验证）",
        f"tags: [站点, {scene_cn}, {domain}]",
        "noteTypes: [reference]",
        f"verified_at: {verified_at}",
        "verified: false",
        "---",
        "",
        f"# {domain} — {scene_cn}",
        "",
        "> 本骨架由自动抓取生成。以下「抓取线索」是客观观察，不是已验证路径；",
        "> 每条路径必须真机验证后才能写进正文并置 verified: true。",
        "",
        "## 抓取线索（自动生成，未验证）",
    ]
    if hints:
        lines.append(f"- 标题：{hints.get('title','')}")
        lines.append(f"- URL：{hints.get('url','')}")
        hs = hints.get("headings") or []
        if hs:
            lines.append("- 标题结构：" + " / ".join(str(x) for x in hs[:8]))
        links = hints.get("links") or []
        if links:
            lines.append("- 可见链接（前 10）：")
            for l in links[:10]:
                lines.append(f"    - {l.get('text','')} → {l.get('href','')}")
        forms = hints.get("forms") or []
        if forms:
            lines.append("- 表单线索：")
            for f in forms:
                ins = ", ".join(f"{i.get('tag')}#{i.get('id') or i.get('name') or '?'}" for i in f.get("inputs", [])[:8])
                lines.append(f"    - id={f.get('id')} action={f.get('action')} 字段: {ins}")
    else:
        lines.append("- (未抓取；使用 --no-capture 或不带会话)")
    if endpoints:
        lines.append("")
        lines.append("## 请求清单线索（自动生成，未验证）")
        lines.append("> 来自 --from-requests 的静态归纳；端点是否可用、参数含义须真机验证。")
        for e in endpoints[:30]:
            q = f"?{e['query']}" if e.get("query") else ""
            lines.append(f"- {e['endpoint']}{q}")
    lines += [
        "",
        "## 直达最佳路径（待验证填写）",
        "（优先无浏览器的 API / 直达 URL；写明为何最快最稳）",
        "",
        "## 备选路径（待验证填写）",
        "（需要 UI 交互时的步骤，给确定性选择器或锚点）",
        "",
        "## 计数/锚点（待验证填写）",
        "",
        "## 风控观察（待验证填写）",
        "",
        "## 登录态（待验证填写）",
        "",
        "## 坑（实测后填写）",
    ]
    return "\n".join(lines) + "\n"


def main():
    ap = argparse.ArgumentParser(description="半自动生成站点手册骨架（抓取线索 + 待验证占位）")
    ap.add_argument("--session", default=None, help="已打开目标页的 playwright-cli 会话名")
    ap.add_argument("--domain", required=True, help="站点域名")
    ap.add_argument("--scene", choices=list(SCENES), default="scrape")
    ap.add_argument("--out", required=True, help="输出目录")
    ap.add_argument("--slug", default=None)
    ap.add_argument("--no-capture", action="store_true", help="不抓取，仅生成空骨架")
    ap.add_argument("--from-requests", default=None, help="请求清单 JSON（与 har-diff 输入同格式），提取 API 端点线索")
    args = ap.parse_args()

    endpoints = None
    if args.from_requests:
        try:
            endpoints = extract_endpoints(args.from_requests)
        except Exception as e:
            print(f"WARN 端点提取失败：{e}", file=sys.stderr)
    hints = None
    if args.session and not args.no_capture:
        try:
            hints = capture(args.session)
        except Exception as e:
            print(f"WARN 抓取失败，生成空骨架：{e}", file=sys.stderr)
    verified_at = datetime.now(timezone.utc).replace(tzinfo=None).isoformat() + "Z"
    slug = args.slug or f"{args.domain.replace('.', '-')}-{args.scene}"
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    dest = out / f"{slug}.md"
    if dest.exists():
        print(f"ERR 已存在，未覆盖：{dest}", file=sys.stderr)
        sys.exit(1)
    dest.write_text(build(args.domain, SCENES[args.scene], hints, verified_at, endpoints), encoding="utf-8")
    print(json.dumps({"ok": True, "file": str(dest), "captured": bool(hints),
                      "endpoints": len(endpoints or [])}, ensure_ascii=False))


if __name__ == "__main__":
    main()
