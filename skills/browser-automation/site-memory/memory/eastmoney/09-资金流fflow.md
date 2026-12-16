---
name: 东方财富 资金流fflow
summary: 个股资金流——分钟级push2/api/qt/stock/fflow/kline/get(klt=1)、日级push2his/fflow/daykline/get(lmt=N)，klines列=日期,主力,小单,中单,大单,超大单(净流入元)，缺值'-'留None勿写0
tags: [东方财富, eastmoney, 资金流, fflow, 主力净流入]
kind: reference
noteTypes: [reference]
---

来源：全网调研（Vibe-Research `eastmoney_fund_flow_minute`/`stock_fund_flow_120d`、eastmoney-cli API.md）；本轮 push2/push2his 域不可达未实测。

## 站点事实

- **分钟级（当日盘中）**：`GET push2.eastmoney.com/api/qt/stock/fflow/kline/get`，参数 `secid`、`klt=1`、`fields1=f1,f2,f3,f7`、`fields2=f51,f52,f53,f54,f55,f56,f57`；klines 列 `时间,主力净,小单净,中单净,大单净,超大单净`（元）。
- **日级（历史）**：`GET push2his.eastmoney.com/api/qt/stock/fflow/daykline/get`，参数 secid/fields1/fields2(`f51..f65`)/`lmt=120`；klines 列 `日期,主力,小单,中单,大单,超大单`（元）。
- **缺值处理**（Vibe-Research 审计经验）：源用 `-` 或空串表示当天无数 → **留 None，不写 0**（避免审计误判）。
- ETF 不覆盖（调研）；push2his 在部分网络不通（本机如此，本轮即验证）。
- clist 资金流周期字段：今日 `f62/f66/f72/f78/f84`、5日 `f164-f175`、10日 `f174-f185`（见 06/20 篇）。
- 本轮两域均不可达，未实测。

## 界面定位

接口直达；无 DOM。

## 会话与凭据

匿名；Origin/Referer=quote.eastmoney.com 建议带。

## 交互流程

选周期（分钟 klt=1 / 日 lmt）→ fields1/2 → 取 klines[] → split 按列解析 → '-'/空→None → 单位元（不换算，见20篇）。

## 七件套取证

调研为主；域恢复后 goto 端点核对 klines 列与缺值形态。

## 复核记录

2026-12-15/16：push2/push2his 不可达，资金流配方依调研，标 valid（调研）/ 本轮未实测。
