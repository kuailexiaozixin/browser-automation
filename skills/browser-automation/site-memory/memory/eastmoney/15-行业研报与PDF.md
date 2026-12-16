---
name: 东方财富 行业研报与PDF直下
summary: 研报列表data.eastmoney.com/report/industry.jshtml SSR直出#industry_table(50行/页)→详情zw_industry.jshtml?infocode=→PDF链接div>span.to-link>a.pdf-link→pdf.dfcfw.com直下(早期实测200/%PDF/926720字节)；分页数713为时点值
tags: [东方财富, eastmoney, 研报, PDF, SSR]
kind: reference
noteTypes: [reference]
---

来源：早期精炼手册内容融入本库（2026-12-09 微信文章实测）；本轮 data.eastmoney.com 可达但研报页未重测。

## 站点事实

- 列表页 `https://data.eastmoney.com/report/industry.jshtml`（标题「行业研报」），SSR 直出 `#industry_table`，访客可用（`hyyb.html` 同构）。
- 列表结构：`#industry_table table tbody tr` 每页 **50 行**：`td[2]/a` 行业名、`td[5]/a` 报告名+详情链接（`/report/zw_industry.jshtml?infocode=AP…`）、`td[8]/a` 机构、`td[10]` 日期。
- 分页：`#gotopageindex` + pager（「1 2 3 … 713 下一页」）；分页数**时点值**（文章 1041/2025-03，实测 713/2026-12），以当前 pager 为准。
- 详情页 SSR h1=标题；PDF 选择器 `div > span.to-link > a.pdf-link`（count=1，比宽松 `a.pdf-link`=2 更稳），href=`https://pdf.dfcfw.com/pdf/H3_<infocode>_1.pdf?<ts>.pdf`。
- **PDF 直下**（早期修正文章断言）：匿名 `page.request` 带浏览器 UA → 200、`application/pdf`、926720 字节、`%PDF` 头；文章"被封只能存链接"断言**已失效**。低频直下。
- 全程 SSR 直读，无需 Selenium（文章用 Selenium 是其选型，非站点要求）。

## 界面定位

研报列表行 `#industry_table table tbody tr`（50）、详情链接 `td[5]/a`、PDF 链接 `div > span.to-link > a.pdf-link`、翻页 `#gotopageindex`/「下一页」。

## 会话与凭据

访客态可用，无需登录。

## 交互流程

goto 列表页 → 断言 50 行 → 每行取 td[2/5/8/10] → td[5]/a href 拼详情 → goto 详情 → 取 a.pdf-link href → 带 UA 低频下 PDF → 翻页至 pager 总页终止。

## 七件套取证

早期 playwright-cli 扩展通道 goto + page.evaluate + page.request 实测（未用 cdp）；本轮 data 域可达但研报页未重测，沿用早期 valid。

## 复核记录

2026-12-09（早期融入）：valid（列表/详情/PDF 直下全验，两处修正：页数1041→713、PDF封禁断言失效）；2026-12-15/16 本轮未重测该路。
