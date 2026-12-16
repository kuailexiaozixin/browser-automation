---
name: 东方财富 北向资金kamtbs
summary: GET push2/api/qt/kamtbs.rtmin/get?fields1=&fields2=f51,f52,f54,f56&ut=b2884a... 取北向/南向分时净流入——data.n2s北向/data.s2n南向为字符串数组"HH:MM,累计,分钟,当日"(万元)，'-'表未开盘
tags: [东方财富, eastmoney, 北向资金, kamtbs, 南向]
kind: reference
noteTypes: [reference]
---

来源：全网调研（eastmoney-cli API.md 第 7 节）；本轮 push2 域不可达未实测。

## 站点事实

- 接口：`GET https://push2.eastmoney.com/api/qt/kamtbs.rtmin/get`。
- 参数：`fields1=f1,f2,f3,f4`、`fields2=f51,f52,f54,f56`、`ut=b2884a393a59ad64002292a3e90d46a5`（**专用 ut，与行情通用 ut 不同**）。
- 响应：`data.n2s`（北向）/ `data.s2n`（南向）为**字符串数组**，每项 `"HH:MM,累计净流入,分钟净流入,当日净流入"`，单位**万元**（÷10000 得亿元）。
- 未开盘/已收盘的分钟值为 `"-"`，解析时跳过/留 None。
- 本轮 push2 域不可达，未实测。

## 界面定位

接口直达；无 DOM。

## 会话与凭据

匿名；专用 ut 必带（错用通用 ut 可能返空）。

## 交互流程

带专用 ut → 取 n2s/s2n 字符串数组 → split(',') → 万元÷10000→亿元 → '-' 跳过 → 区分累计/分钟/当日三列。

## 七件套取证

调研为主；域恢复后 goto 端点核对字符串列序与单位。

## 复核记录

2026-12-15/16：push2 域不可达，北向资金配方依 eastmoney-cli 调研，标 valid（调研）/ 本轮未实测。
