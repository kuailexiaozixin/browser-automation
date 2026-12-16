---
name: 正文转Markdown
summary: js_content的HTML转结构化Markdown——标题层级/加粗/列表/表格/代码块(公众号逐行<code>片段须合并)/图片(data-src转本地)；正文在HTML注释<!--js_content-->内，脚本干扰须以id=定位
tags: [微信, Markdown, 正文结构化, 代码块, js_content]
kind: reference
noteTypes: [reference]
---

来源：browser-automation 七件套真机实测（js_content 结构化）+ 全网调研（wechat-article-for-ai、wechat-article-reader、wechat-article-down）。

## 站点事实

- 正文容器 `div#js_content`，内容在 `p/span/section` 内。解析大坑见 11 篇（`find('js_content')` 先命中 `<script>`）。
- 转 Markdown 要点（调研 + 实测）：
  - 标题层级用微信的 `section` 字号样式判 h1/h2/h3
  - 加粗 `<strong>`/斜体 `<em>` 常规映射
  - 表格 `<table>` → Markdown 表格
  - **代码块**：公众号的逐行 `<code>` 片段须合并为一个 fenced code block，并过滤 CSS 计数器垃圾；语言从 class 推断
  - 图片：`data-src` → 本地路径（26 篇）
  - 链接：`阅读原文` source_url
- 本轮实测文章代码块 0（图文型），但工具调研支持代码型文章。

## 界面定位

- `#js_content` 内遍历 DOM 节点转换，跳过 `<script>`/`<style>`。

## 会话与凭据

- L1 不需登录。

## 交互流程

读 js_content HTML → 遍历块级元素 → 按标签映射 Markdown → 代码块合并/图片本地化 → 输出 .md。

## 七件套取证

page.evaluate 取 js_content.innerHTML → base64 落盘 → 约方解析转 Markdown。

## 复核记录

2026-12-16：正文结构化方法汇编 + 实测 js_content 在位。valid。
