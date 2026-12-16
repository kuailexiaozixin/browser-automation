---
name: 东方财富 分时trends2
summary: GET push2/api/qt/stock/trends2/get?secid=&fields1=&fields2=f51,f53,f56,f58&ndays=1&iscr=0 取当日/多日分时；本轮push2域不可达依调研
tags: [东方财富, eastmoney, trends2, 分时, ndays]
kind: reference
noteTypes: [reference]
---

来源：全网调研（eastmoney-cli API.md 第 4 节）；本轮 push2 域不可达未实测。

## 站点事实

- 接口：`GET https://push2.eastmoney.com/api/qt/stock/trends2/get`。
- 参数：`secid`、`fields1=f1,f2,f3,f8`、`fields2=f51,f53,f56,f58`、`ndays=1`（天数）、`iscr=0`。
- fields2 常见列：`f51` 时间、`f53` 价、`f56` 成交量、`f58` 均价（调研示例；具体列随 fields2 而定）。
- 返回 `data.trends[]` 为 CSV 字符串数组（同类 K线的分格式）；`ndays` 控制取几天分时。
- 本轮 push2 域不可达，未实测。

## 界面定位

接口直达；无 DOM。

## 会话与凭据

匿名；UA + Referer。

## 交互流程

secid + ndays → fields2 定列 → 取 trends[] → split 解析时间/价/量 → ndays>1 时按日分组。

## 七件套取证

调研为主；域恢复后 goto 端点核对 trends 结构与列序。

## 复核记录

2026-12-15/16：push2 域不可达，trends2 配方依 eastmoney-cli 调研，标 valid（调研）/ 本轮未实测。
