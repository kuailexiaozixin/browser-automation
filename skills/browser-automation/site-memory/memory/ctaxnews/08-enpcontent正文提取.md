---
name: 中国税网 enpcontent正文提取
summary: 详情页正文无class容器，藏在HTML注释<!--enpcontent-->(.*?)<!--/enpcontent-->之间；本轮实测enpLen2383字、h1为标题、UTF-8；接口行enpcontent仅截断摘要
tags: [中国税网, ctaxnews, enpcontent, 正文提取, 注释标记]
kind: reference
noteTypes: [reference]
---

来源：browser-automation 七件套真机实测，2026-12-15，样本 `csll/2023-01/18/content_1015855.html`（从各国实践看增值税立法选择）；现有精炼手册。

## 站点事实

- **正文容器无 class**（`.content`/`.article`/`.detail` 实测计数 0），正文藏在 HTML 注释标记对之间：`<!--enpcontent-->` ... `<!--/enpcontent-->`。
- 本轮实测：正则 `/<!--enpcontent-->([\s\S]*?)<!--\/enpcontent-->/` 命中（`hasEnpcontent=true`），去标签后正文 2383 字，body 总 2467 字，`h1` = 标题。
- **两条取数路**：① 详情页整页 HTML 正则取注释块（全文）；② `Search.do` 行的 `enpcontent` 字段只是**截断摘要**（数百字），不能当全文。

## 界面定位

正文标记=注释对；标题=h1；无 class 回退。

## 会话与凭据

匿名可读。

## 交互流程

`goto` 详情页 → `document.documentElement.outerHTML` → 正则取 enpcontent 块 → 去标签。

## 七件套取证

`run-code` 页面 evaluate 取 outerHTML + 正则，base64 回执。

## 复核记录

2026-12-15：enpLen2383、h1标题、标记命中确认。valid。
