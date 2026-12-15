---
name: 税屋网编码与批量fetch陷阱
summary: 页面UTF-8编码无需转码；放行态goto可读但同页批量fetch（robots/搜索/标签/栏目/不存在路径）全部同回WAF挑战页——XHR不被放行cookie授权，须改用导航取数
tags: [税屋, shui5, UTF-8, fetch挑战, XHR, 批量取证, 陷阱]
kind: reference
noteTypes: [reference]
---

来源：browser-automation 七件套真机实测，2026-12-15。

## 站点事实

- **编码**：`document.characterSet='UTF-8'`、meta charset=utf-8——抓取无需 GBK 转码（修正老站刻板印象）。
- **核心陷阱（本轮实测）**：放行态下，在页面上下文 `run-code` 里对 5 个站内路径批量 `fetch`（robots.txt / POST /e/search/index.php / /e/tags/ /article/NianDuCaiShuiFaGui/ /不存在的文章）——**全部同回 WAF 挑战页**（renderData + aliyun_waf_aa，HTTP 200，arg1 各异、l2 对应 GET/POST），无一返回真实内容。
  - 而同一批路径逐个 `goto` 导航（带 acw cookie）可读（栏目页实测 257 链接）。
  - **结论**：税屋的放行 cookie 授权"页面导航"，不授权"同页 XHR 首次请求"；自动化须以 goto 导航为主，勿依赖页面内 fetch 接口。
- 这与 CSDN（部分接口 fetch 可用）不同，是税屋特有的强约束。

## 界面定位

- 挑战响应 head 含 `textarea#renderData` + `aliyun_waf_aa`；真实响应 head 含 `<title>` 与业务内容。

## 会话与凭据

- 放行 cookie 见 18 篇；fetch 触发挑战非凭据缺失，是请求类型问题。

## 交互流程

避坑工作流：1) 需要某页数据 → 一律 `goto <url>`（导航）而非 `fetch` → 2) 验放行（02 篇）→ 3) `eval` 从 DOM 取数 → 4) 若必须批量，逐 URL 串行 goto（控制频率），不用并发 fetch → 5) fetch 若返回 renderData，判受阻、改导航。

## 七件套取证

- 批量导航取证用 `run-code --filename` 内 `page.goto(url,{waitUntil:'domcontentloaded'})` 逐条 + `page.evaluate` 取数 + base64 落盘（见 23 篇）；单次用 `goto` 命令。

## 复核记录

- 2026-12-15：UTF-8 确认；5 路径批量 fetch 全触发挑战、goto 可读均实测——**这是本轮最重要的自动化纪律发现**。valid。
