---
name: 东方财富 财务报表datacenter（本轮实测）
summary: GET datacenter-web/api/data/v1/get按reportName取报表——利润RPT_DMSK_FN_INCOME/资产负债RPT_DMSK_FN_BALANCE/现金流RPT_DMSK_FN_CASHFLOW，filter=(SECUCODE="600160.SH")；本轮实测pages=112、success:true、大写字字段
tags: [东方财富, eastmoney, 财务报表, datacenter, reportName]
kind: reference
noteTypes: [reference]
---

来源：早期精炼手册内容融入本库（早期实测）+ 本轮 2026-12-15 七件套实测（datacenter-web 域可用）。

## 站点事实

- 接口：`GET https://datacenter-web.eastmoney.com/api/data/v1/get`（**本轮可达**）。
- 参数：`reportName`（`RPT_DMSK_FN_INCOME` 利润表 / `RPT_DMSK_FN_BALANCE` 资产负债表 / `RPT_DMSK_FN_CASHFLOW` 现金流量表）/`columns=ALL`/`filter=(SECUCODE="600160.SH")`/`pageNumber`/`pageSize`/`sortColumns=REPORT_DATE&sortTypes=-1`。
- **本轮实测**（2026-12-15）：`RPT_DMSK_FN_INCOME` + `filter=(SECUCODE="600160.SH")` → `success:true/code:0`、`result.pages=112`（早期 56，索引增长）、`result.data[]` 大写字字段 `SECUCODE/SECURITY_CODE/SECURITY_NAME_ABBR=巨化股份/INDUSTRY_NAME/MARKET/REPORT_DATE` 等。
- **SECUCODE 格式**：6 位补零后 6 开头加 `.SH`、否则 `.SZ`（早期文章规则实测合理）。
- **文章瑕疵**：`report_types` 把「主要财务指标」与「利润表」都映射到 RPT_DMSK_FN_INCOME，至少一个误映射，勿照抄。
- **跨子域 CORS**：datacenter-web 与 data.eastmoney.com 跨子域，页面内 fetch 报 `Failed to fetch`，须 `goto` 端点直读（本轮用 goto 成功）。

## 界面定位

接口直达；静态入口 data.eastmoney.com 建上下文；报表结果 `result.data[]`。

## 会话与凭据

匿名；无需登录；`ut` 非必需（报表接口不带 ut 亦成功）。

## 交互流程

选 reportName → 拼 filter(SECUCODE) → goto 端点直读 → 断言 success/result.data[] → 按 REPORT_DATE 倒序取最新 → 按 pages 翻页。

## 七件套取证

`goto` 端点直读 JSON（本轮成功：pages112、data[] 真值）；早期复核 pages56。

## 复核记录

2026-12-15（本轮）：valid（success:true、pages=112、字段一致）；2026-12-06/10（早期融入）：三 reportName 独立 success、SECUCODE 规则成立。结论：valid（本轮实测）。
