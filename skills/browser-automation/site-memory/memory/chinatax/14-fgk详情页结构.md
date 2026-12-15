---
name: 税务总局 fgk 详情页 DOM 结构
summary: 法规详情页SSR静态可读——.article(外层5038字)含.zs(注释/沿革54字)+.arc_cont(逐条正文4965字)，.zscont为日期行(50字)；UTF-8、无JS门禁
tags: [国家税务总局, chinatax, fgk, 详情页, arc_cont, zs, 正文结构]
kind: reference
noteTypes: [reference]
---

来源：browser-automation 七件套真机实测，2026-12-15，样本 `/zcfgk/c100009/c5237365/content.html`（中华人民共和国增值税法）。

## 站点事实

- 详情页为**静态 SSR**（调研"clean static page, no auth, no JS gating"），goto 后正文直接在 DOM。本轮实测（增值税法）：
  - `.article`（n=1，textLen 5038）— 最外层正文容器
  - `.zs`（n=1，54字）— 注释/沿革，样本「注释\n2024年12月25日…通过 自2026年1月1日起施行」
  - `.arc_cont`（n=1，4965字）— 逐条正文，样本「目　　录\n第一章　总　则\n第二章　税　率…」
  - `.zscont`（n=1，50字）— 本轮**有内容**（"2024年12月25日…施行"），现有主库记"仅容器不用"需精化为"是沿革/日期行，正文主体取 .arc_cont"
  - `h1`/`.title`/`.article-title`/`.TRS_Editor` 本轮未命中（标题在别处，见下）
- 标题从 `<title>` 或关联 API 的 title 取；正文主体取 `.arc_cont`（取最后处——主库记录多页时取最后一个）。
- 编码 UTF-8。

## 界面定位

| 元素 | CSS | 本轮实测 |
|---|---|---|
| 正文外层 | `.article` | 5038字 |
| 正文主体 | `.arc_cont` | 4965字，逐条 |
| 注释/沿革 | `.zs` / `.zscont` | 54/50字 |
| 标题 | `<title>`/API | h1未命中 |

## 会话与凭据

- 匿名可读；详情页无需登录（页眉"登录"链接仅功能入口）。

## 交互流程

详情页解析工作流：1) goto 命中 url → 2) 取 `.arc_cont` 正文（多节取最后）→ 3) 取 `.zs`/`.zscont` 沿革日期与效力互证（06 篇）→ 4) 标题从 title/API → 5) 正文更优路径是关联 API 的 contentHtml（10/15 篇）。

## 七件套取证

- `goto` + `eval "() => ({article:document.querySelector('.article')?.innerText.length, arc:document.querySelector('.arc_cont')?.innerText.length})"`。

## 复核记录

- 2026-12-15：.article/.zs/.arc_cont/.zscont 实测定位、h1未命中、静态可读均确认；精化 zscont 为"沿革行"。valid。
