#!/usr/bin/env python3
"""site-note.py - 生成统一格式的站点手册模板，用于逐站真机验证后记录。

用途：填"站点级知识库"缺口——每个高频站点逐站实跑验证后，用本工具生成
带 frontmatter 的模板笔记，再人工填入该站已验证的直达 URL / 选择器 / 计数锚点
/ 风控情况 / 无浏览器替代方案。只使用 Python 标准库。

模板刻意包含"验证日期/条件"字段，提醒填写者：站点手册的价值全在真机验证过，
未验证的路径不要写进来。

用法：
  python site-note.py example.com --scene search --out ./references/爬虫
  python site-note.py example.com --scene scrape --out ./notes --slug example-search
"""
import argparse
import sys
from datetime import datetime, timezone
from pathlib import Path

SCENES = {
    "search": ("站内搜索", "直达搜索 URL、筛选参数、结果计数锚点"),
    "scrape": ("数据抓取", "列表/详情抓取路径、分页、反爬观察"),
    "login": ("登录", "登录入口、验证码处理、登录态保持"),
    "checkout": ("下单/提交", "表单填写、确认步骤、提交后校验"),
    "api": ("内部 API", "端点识别、认证头、参数结构"),
}

TEMPLATE = """---
name: {name}
summary: {domain} 的{scene_cn}操作手册（真机验证）
tags: [站点, {scene_cn}, {domain}]
noteTypes: [reference]
verified_at: {verified_at}
verified: false
status: {status}
---

# {domain} — {scene_cn}

> 填写纪律：每条路径必须真机验证后再写入；未验证的不要留。
> 验证日期与条件写在正文首行。

验证条件：（示例：YYYY-MM-DD，已登录会话，未触发验证码）

## 直最佳路径
（优先无浏览器的 API / 直达 URL；写明为何最快最稳）

## 备选路径
（需要 UI 交互时的步骤，给确定性选择器或锚点）

## 计数字段/锚点
（页面上权威的总数、页码等锚点，如何读取）

## 风控观察
（是否触发验证码/限流，触发条件与规避）

## 登录态
（如何保持、cookie/localStorage 要点）

## 坑
（实测失败过的做法与原因）

## 取证状态（site-memory/_schema.md）
- `ok`：页面与正文均真实取到；`title_only`：仅拿到标题/卡片，正文未读到（只作线索，不得推导正文）；`empty_confirmed`：上游明确确认该条件下无结果（非「站内永无此内容」）。
- 本笔记状态：`{status}`
"""


def main():
    ap = argparse.ArgumentParser(description="生成站点手册模板笔记")
    ap.add_argument("domain", help="站点域名，如 example.com")
    ap.add_argument("--scene", choices=list(SCENES), default="search", help="场景，默认 search")
    ap.add_argument("--out", required=True, help="输出目录")
    ap.add_argument("--slug", default=None, help="文件名 slug，默认由域名+场景生成")
    ap.add_argument("--status", choices=["ok", "title_only", "empty_confirmed"],
                    default="title_only", help="取证状态（见 site-memory/_schema.md），默认 title_only")
    args = ap.parse_args()

    scene_cn, _ = SCENES[args.scene]
    slug = args.slug or f"{args.domain.replace('.', '-')}-{args.scene}"
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    dest = out / f"{slug}.md"
    if dest.exists():
        print(f"ERR 已存在，未覆盖：{dest}", file=sys.stderr)
        sys.exit(1)
    content = TEMPLATE.format(
        name=f"{args.domain} {scene_cn}",
        domain=args.domain,
        scene_cn=scene_cn,
        verified_at=datetime.now(timezone.utc).replace(tzinfo=None).isoformat() + "Z",
        status=args.status,
    )
    dest.write_text(content, encoding="utf-8")
    print(f"OK {dest}")


if __name__ == "__main__":
    main()
