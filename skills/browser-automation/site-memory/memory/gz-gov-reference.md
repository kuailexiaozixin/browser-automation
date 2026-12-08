---
name: 广州市农业农村局要闻静态翻页
summary: 广三农区镇连线为静态分页（index_{i}.html 规律成立），ul.fylist>li 结构实测真值（20 条/页），访客直读可用
tags: [广州农业农村局, 政务公开, 静态翻页, fylist, 爬虫]
kind: reference
noteTypes: [reference]
---

来源：公众号文章《Python爬取农业农村局政务要闻》；2026-12-06 七件套实测核验。

## 站点事实

- 区镇连线栏目 `https://nyncj.gz.gov.cn/zw/zwyw/qzdt/index.html`（文章写 http，现 301 到 https）访客可达，标题「广州市农业农村局网站」。
- **静态翻页规律成立**（实测）：第 1 页 `index.html`、第 i 页 `index_{i}.html`（`index_2.html` 实测同样 `ul.fylist` 20 条）。
- 列表结构（实测真值）：`ul.fylist > li`，每条含 `a[target=_blank]`（标题文本 + 完整 href，无需补前缀）与 `span`（日期，实测样本 `2026-12-01`，首条「花都区：《AI阳台微花园惠民服务平台》获2026全民AI创作大赛优秀奖」）。
- 无需登录、无需伪装头（浏览器会话直读）；文章所称“不伪装 UA 返 403”属 requests 直连场景，浏览器会话不适用。

## 界面定位

| 元素 | 语义定位 | CSS | XPath | 作用域/count | 回退 |
|---|---|---|---|---|---|
| 新闻列表 | 要闻条目集合 | `ul.fylist`（实测在位） | `//ul[@class="fylist"]` | 主文档 / 20 li 每页 | 无列表即改版，停手报告 |
| 条目链接 | 新闻标题链接 | `li a[target=_blank]` | 未登记 | li 内 | href 已完整，无需拼接 |
| 发布时间 | 日期 span | `li span` | 未登记 | li 内 | 文本即日期 |

## 会话与凭据

- 无登录、无 cookie 依赖（访客直读）；无反爬挑战（本轮无验证）。

## 交互流程

- 循环 `goto index.html`（i=1）与 `index_{i}.html`（i≥2）→ 每页 `ul.fylist li` 计数（断言 20）→ 逐条取 a 文本/href + span 日期。
- 失败分诊：`fylist` 不存在 → 站点改版停手；404 → 翻到页尾（静态分页无总数接口，以 404 为终止信号）。

## 七件套取证

- `playwright-cli run-code` 双页实测（2026-12-06）：index.html 与 index_2.html 各 20 li，首条真值已录；未存截图/HAR。

## 复核记录 2026-12-06（首建）

- 文章主张核验：翻页规律、`fylist` 结构、a/span 字段、href 完整性全部 valid（实测真值）。
- 结论：valid（访客态静态翻页全流程）。
