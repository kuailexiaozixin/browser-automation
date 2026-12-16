---
name: 历史净值lsjz接口与-999墓碑
summary: GET api.fund.eastmoney.com/f10/lsjz?fundCode=&pageIndex=&pageSize=&startDate=&endDate= 返回Data.LSJZList/TotalCount，须Referer fundf10.eastmoney.com/jjjz_{code}.html；本轮自动化页面上下文fetch仍-999(Referer不符)，优先pingzhongdata/SSR
tags: [天天基金, lsjz, FSRQ, Referer, -999, 墓碑]
kind: reference
noteTypes: [reference]
---

来源：browser-automation 七件套真机实测，2026-12-16，早期精炼手册内容融入本库；全网调研（akshare fund_money_fund_info_em）。

## 站点事实

- 接口：`GET https://api.fund.eastmoney.com/f10/lsjz`，参数 `fundCode`（6位）/`pageIndex`（从1）/`pageSize`/`startDate`/`endDate`/`_`（时间戳）。
- 响应：`{Data:{LSJZList:[...]}, TotalCount, ErrCode, ErrMsg, PageSize, PageIndex, Expansion}`；行字段 `FSRQ`(日期)/`DWJZ`(单位净值)/`LJJZ`(累计净值)/`JZZZL`(日增长率) 等（货币基金则每万份收益/7日年化）。
- **必需请求头**（调研 akshare）：`Referer: https://fundf10.eastmoney.com/jjjz_<code>.html`、`Host: api.fund.eastmoney.com`、`User-Agent`。
- **本轮墓碑**：页面上下文 `fetch`（Referer 自动为 `fund.eastmoney.com/<code>.html`）→ HTTP 200 但 `{"Data":"","ErrCode":-999,"TotalCount":0,...}`；即 Referer 不符被拒。早期裸 `goto` 同样 -999。调研证实带正确 `fundf10` Referer 的 requests 调用可用——但浏览器自动化上下文难以伪造该 Referer，故**优先 pingzhongdata/SSR**。
- akshare 按 `TotalCount/pageSize` 算总页数逐页翻；pageSize 可给 10000/20000（调研）。

## 界面定位

接口直达，无 UI 依赖。

## 会话与凭据

访客态，关键是 Referer 头而非登录 cookie。不做伪造绕过。

## 交互流程

1. 优先路径：pingzhongdata/SSR 取全历史（一次到位，无 Referer 坑）。
2. 仅当必须走 lsjz 且能控制 Referer（如服务端 requests）时：带 `Referer: fundf10.eastmoney.com/jjjz_<code>.html` 调用，按 TotalCount 翻页。
3. 浏览器自动化遇 `ErrCode:-999` → 判定 Referer 不符，回退 SSR，不再尝试伪造。

## 七件套取证

- 本轮页面上下文 fetch：`status 200`、body `{"Data":"","ErrCode":-999,"TotalCount":0,"Expansion":null,"PageSize":0,"PageIndex":0}`——实锤墓碑。
- 字段 FSRQ/DWJZ/LJJZ/JZZZL 来自调研（akshare），本轮未取到数据（因 -999）。

## 复核记录

- 2026-12-16：-999 再次复现（页面上下文 fetch）。valid（墓碑成立）；lsjz 数据字段依调研标注，自动化走 SSR/pingzhongdata。
