---
name: 税屋网文章URL形态与hex前缀
summary: 文章URL为/article/<2位hex>/<id>.html（hex两位小写十六进制如76/d0/6e，id递增约196xxx为近期）；分页形态/article/<hex>/<id>$<页>.html但单页文章会重定向回原页
tags: [税屋, shui5, 文章URL, hex前缀, 分页, id]
kind: reference
noteTypes: [reference]
---

来源：browser-automation 七件套真机实测，2026-12-15。

## 站点事实

- 文章 URL 标准形态：`https://www.shui5.cn/article/<2位hex>/<数字id>.html`。
  - `hex` 为 2 位小写十六进制（实测 76/d0/6e/84/59/49/11/a3/15/c8/4b/cf/4f/9d），疑为 id 的某种哈希/分桶前缀（同一 id 前缀固定）。
  - `id` 为递增数字，近期文章约 196xxx（2026-12 的法规 id 196392-196465），早期文章 id 很小（如 1580/5268/70138）。
- **分页形态**：`/article/<hex>/<id>$<页码>.html`（`$` 符，如 `$2`/`$4`）。实测样本：`128202$4.html`（多页文章）、`会计基础工作规范 126244$2.html`。
- **注意**：单页文章带 `$2` 会**重定向回原页**（实测 `196392$2.html` → `196392.html`，title/正文不变、人气值增长）；只有真正多页文章 `$页码` 才有效。判断分页先看页面是否有分页链接。
- 文章 id 与前缀可从栏目列表 `a[href*="/article/"]` 直接取，不必猜。

## 界面定位

| 项 | 形态 | 说明 |
|---|---|---|
| 文章链接 | `/article/<hex>/<id>.html` | 列表页直接取 |
| 分页链接 | `.../<id>$<n>.html` | 多页文章才有 |
| 标签页 | `/e/tags/?tagname=<urlencoded>` | 见 12 篇 |

## 会话与凭据

- goto 文章 URL 放行可读；hex/id 构造需以列表实证为准，不臆造 id。

## 交互流程

文章 URL 使用工作流：1) 从栏目/首页取真实 href（含 hex+id）→ 2) goto → 3) 验放行与标题 → 4) 若需翻页，先看页面分页链接是否含 `$`，有则 goto `$n` 页 → 5) 逐页取正文（09 篇）。

## 七件套取证

- `eval "() => [...document.querySelectorAll('a[href*=\"/article/\"]')].map(a=>a.getAttribute('href')).filter(h=>/\.html/.test(h))"` 取链接（落盘解码）。

## 复核记录

- 2026-12-15：hex/id 规律、`$页码` 分页、单页文章重定向回原页均实测确认。valid。
