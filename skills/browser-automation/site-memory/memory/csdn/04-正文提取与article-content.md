---
name: CSDN 正文提取（article_content / content_views）
summary: CSDN 正文 SSR 直出，#content_views 为最纯正文容器（样本 innerText 2254 字、innerHTML 11818）；无需逆向接口即可读，图片/代码块需按 DOM 细分
tags: [CSDN, 正文提取, content_views, innerText, SSR, 图片, 代码块]
kind: reference
noteTypes: [reference]
---

来源：browser-automation 七件套真机实测，2026-12-12，样本文章 172163178。

## 站点事实

- **正文读取首选 `#content_views`**：它是 `#article_content`/`.article_content` 的内层容器，样本 `innerText` 长度 2254、`innerHTML` 长度 11818，比外层更纯净（外层 `.article_content` 的 innerHTML 13613，含更多包装）。
- `.blog-content-box`（innerHTML 21347）是更大的内容盒，含正文 + 版权声明 + 相关推荐，若只要正文不要用这一层。
- 正文 `innerText` 样本开头（实测）："一、活动介绍\n\nAI 热度不减，但真正把技术用起来的，始终是硬实力……"——文本含换行与段落结构，可直接作为 Markdown 化输入。
- 正文本质是 HTML（innerHTML 远大于 innerText），含 `<img>`/`<pre><code>`/`<p>` 等；纯文本取 `innerText`，保留结构取 `innerHTML` 再清洗。

## 界面定位

| 目标 | 定位 | 取法 |
|---|---|---|
| 纯正文文本 | `#content_views` | `innerText`（保留换行） |
| 结构化正文 | `#content_views` | `innerHTML` → 清洗为 Markdown |
| 图片 | `#content_views img` | 读 `src`/`data-src`（懒加载真假源） |
| 代码块 | `#content_views pre` / `code` | 读 language class + 文本 |
| 表格 | `#content_views table` | 逐行提取 |

## 会话与凭据

- 公开文章正文访客态可读；VIP/会员文章的正文可能被截断或需登录（见 19 篇），此时容器存在但内容不完整，须校验。

## 交互流程（正文提取工作流）

1. 确认非 404（title 校验，见 03 篇）。
2. `document.querySelector('#content_views').innerText` 取纯文本；需要结构时取 `.innerHTML`。
3. 图片：遍历 `#content_views img`，优先 `src`，空则取 `data-src`/`data-original`（懒加载）；注意 CSDN 图片域 `csdnimg.cn` 可能有防盗链（见 20 篇思路）。
4. 代码：遍历 `pre`，从 `code` 的 class（如 `language-python`）取语言，取 `innerText` 为代码体。
5. 校验 innerText 长度 > 阈值（如 200），过短视为正文未加载/VIP 截断。

## 七件套取证

- `eval "() => document.querySelector('#content_views').innerText.slice(0,300)"` 快速验正文。
- `run-code --filename` 取完整正文 + 图片/代码清单，长文本用 base64 单行回执（回执防截断纪律，见 22 篇）。

## 协同

- 容器结构总表 → 03 篇；图片防盗链 → 20 篇（download 域思路可迁移）；VIP 截断 → 19 篇。
- 编辑器 API 取 markdown 原文（更保真）→ 07 篇（但签名已失效，见 13 篇墓碑）。

## 复核记录

- 2026-12-12 首建：`#content_views` innerText 2254 / innerHTML 11818，`#article_content` 2254/13613，`.blog-content-box` 2380/21347 实测；正文样本确认 SSR 直出。

## 来源标注

- 判据：DOM 实测，工具无关；容器选择器随改版可能漂移，读数前先探测。
- 命令：playwright-cli 实时帮助为准。
