---
name: 巨潮资讯 orgId解析
summary: stock参数须"代码,orgId"，orgId从szse_stock.json的stockList[]取(code→orgId如000001→gssz0000001)；orgId缺失/错误返回全市场公告而非报错，须先查真实orgId
tags: [巨潮资讯, cninfo, orgId, stock, 股票列表]
kind: reference
noteTypes: [reference]
---

来源：browser-automation 七件套真机实测，2026-12-15；全网调研（baostock.NET 在线解析、alwqx/sec）。

## 站点事实

- `stock` 参数格式 `代码,orgId`（如 `600519,gssh0600519`）；**orgId 必填且必须正确**。
- **orgId 缺失/错误时巨潮不报错**，而是返回**全市场公告**（调研：港股约 210 万条）——必须先用真实 orgId 过滤，否则拿到错数据。
- **本轮实测 orgId 来源**：`GET https://www.cninfo.com.cn/new/data/szse_stock.json` → `stockList[]` 6273 条，每条 `{code,pinyin,category,orgId,zwjc}`，如 `000001→gssz0000001`（平安银行）。见 13 篇。
- 深市创业板/科创板部分 orgId 不符合 `gssz/gssh0{6位}` 拼接规则，须查在线列表（调研）。本轮 topSearch/query 返回 500（墓碑，21 篇），股票列表是可靠来源。

## 界面定位

orgId 为背景参数，页面不选；API 解析。

## 会话与凭据

匿名。

## 交互流程

代码→查股票列表得 orgId→拼 `stock=代码,orgId`→query。切勿用猜测 orgId。

## 七件套取证

fetch 股票列表建 code→orgId 映射，再用于 query。

## 复核记录

2026-12-15：股票列表 6273 条、首条 000001→gssz0000001 实测；topSearch 500。valid（股票列表为 orgId 源）。
