---
name: CSDN 文章详情页 SSR 结构
summary: 文章页 /article/details/{id} 为 Vue SSR（首屏直出正文）；关键容器 #article_content、标题 h1.title-article、全局 articleId、canonical 均已实测定位
tags: [CSDN, 文章详情页, SSR, DOM结构, articleId, canonical]
kind: reference
noteTypes: [reference]
---

来源：browser-automation 七件套真机实测，2026-12-12，样本 `blogdevteam/article/details/172163178`（标题「让 AI 落地，用实战说话」—— 2026 CSDN 硬核技术实战征文）。

## 站点事实

- URL 形态：`https://blog.csdn.net/<username>/article/details/<articleId>`；`articleId` 为纯数字（样本 172163178）。另有旧形态 `article/details/<id>` 省略 username 也可跳转。导流型文章（正文含 GitCode 外链）见子库 `24-文章到GitCode联盟跳转链路.md`。
- 页面为 SSR（`<html data-server-rendered="true">`），首屏 HTML 已含正文，**无需先逆向接口即可读正文**（这是与"动态站必逆向"相反的实测结论）。
- 全局 JS 变量：`articleId` 为 number（样本 172163178）；`toolbarSearchExt` 为 string（见 06 篇）。`__INITIAL_STATE__`/`articleDetail`/`g_articleInfo` 等常见名本轮均 undefined（不要把其它站的全局变量套用到 CSDN）。**注意 `articleId` 与 `window.articleId` 可能不等**：2026-12-12 复盘样本 `gitblog_00353/article/details/157830452` 实测 `articleId=157830452` 而 `window.articleId=157830451`（差 1，疑为聚合/主文章 id）——取本文 id 用 URL 末段或 `articleId`，勿默认二者相同。

## 界面定位（实测选择器表）

| 语义 | CSS 选择器 | 实测 textLen | 实测 htmlLen | 说明 |
|---|---|---|---|---|
| 正文外层 | `#article_content` = `.article_content` | 2254 | 13613 | 二者同元素，正文主容器 |
| 正文内层 | `#content_views` | 2254 | 11818 | `#article_content` 的子容器，更纯净 |
| 内容盒 | `.blog-content-box` | 2380 | 21347 | 含正文 + 版权 + 相关 |
| 标题盒 | `.article-title-box` | 36 | 105 | — |
| 标题 | `h1.title-article` | 36 | 36 | 纯文本标题 |
| 信息栏 | `.article-info-box` | 88 | 7244 | 作者/时间/阅读数等 |
| 评论区 | `.comment-box` | 1067 | 4408 | 评论列表容器 |
| canonical | `link[rel=canonical]` | — | — | 值为该文章绝对 URL |

未命中（本轮 undefined/false，勿依赖）：`#article_info_user_name`、`.article-base-info`、`#article_info_articletype`、`#blog_userface`、`.user-info`、`.article-copyright`、`.upvote-btn`、`.collect-btn`、`#treeSkill`、`.article-tags`、`.tag-list`、`#articleReport`、`.article-content`（注意是 `article_content` 下划线，不是 `article-content` 连字符）。

## 会话与凭据

- 访客态即可读公开文章正文；登录态（本轮）额外可见会员标识、关注状态等，但正文读取不依赖登录。
- 已删/违规文章返回标题 "404"——读正文前先校验 `document.title` 不含 404、正文容器存在。

## 交互流程（正文读取工作流）

1. `goto` 文章 URL，等正文容器出现（SSR 首屏即有，必要时 `waitForTimeout` 600–1500ms）。
2. `eval`/`run-code` 读 `h1.title-article` 取标题、`#articleId` 取 ID。
3. 取正文优先 `#content_views`（更纯），退而 `#article_content`。
4. 校验 `document.title` 非 404、正文 textLen 合理，再返回。

## 七件套取证

- 探针脚本（本轮实测）：`run-code --filename` → `page.evaluate` 批量探 sels/globals，结果 `TextEncoder`→`btoa` 单行 base64 回执，约方解码。
- 关键断言（2026-12-12）：`#article_content` found=true textLen=2254；`h1.title-article` found=true；`articleId` typeof=number；`toolbarSearchExt` typeof=string；`#content_views` found=true。

## 协同

- 正文文本提取细节 → 04 篇；元信息/数字 → 05 篇；标签 → 06 篇。
- 404 判定属失败处置 → 23 篇。

## 复核记录

- 2026-12-12 首建：13 个选择器 + 11 个全局变量逐一实测，命中/未命中均已记录。

## 来源标注

- 判据：DOM 结构为实测，工具无关；选择器可能随改版漂移，读数前先探测。
- 命令：playwright-cli 实时帮助为准。
