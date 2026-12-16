---
name: js_content正文提取
summary: 正文在<div id="js_content">（精确id定位）；坑：find('js_content')会先命中页面<script>得1.6MB JS垃圾，须用id=定位并以\s*<script为正文结束边界；图片data-src懒加载
tags: [微信, js_content, 正文提取, 脚本干扰, data-src]
kind: reference
noteTypes: [reference]
---

来源：全网调研（Larrtroffen/general-chinese-data-search mp.weixin.qq.com.md）；本轮 mp 页验证码未取到正文（如实标注）。

## 站点事实

- 正文容器：`div#js_content`（**精确 id**），文字在内部 `p/span/section`，图片为 `data-src` 懒加载（原始 `src` 是占位图）。
- **解析大坑**：用 BeautifulSoup `find('js_content')` 会先命中页面 `<script>` 标签（得到 1.6MB JS 垃圾）——必须 `find(id='js_content')` 或以 `id="js_content"` 定位，且正文以 `\s*<script` 为结束边界截断。
- 受限/错误页：正文空、`msg_title` 空（16 篇）。
- 现有案例的提取命令：`python scripts/run.py page-markdown <直链> --session <s> --filter js_content`（官方通道，DOM_TO_MD 对 `<p>` 全支持；`--filter` 留含关键词段、标题恒留）——但仅在真人已过验证的 mp 会话里可得正文（本轮自动化触发验证码，14 篇）。

## 界面定位

- `div#js_content`（不是 `find('js_content')`）。

## 会话与凭据

- 公开文章无需登录；验证码关见 14 篇。

## 交互流程

拿正文 → 优先 HTTP 客户端 + iPhone UA（15 篇）→ 解析 `id="js_content"` → 以 `<script` 截断 → 文字/图片 data-src 处理 → 空正文判失败（16 篇）。

## 七件套取证

page-markdown --filter js_content（过验证会话）或 curl HTML 解析；本轮验证码受阻如实记。

## 复核记录

2026-12-16：本轮自动化 mp 页验证码、正文空（14 篇）；js_content 提取法依调研。valid（机制）。
