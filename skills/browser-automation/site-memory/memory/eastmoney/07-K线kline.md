---
name: 东方财富 K线kline
summary: GET push2his/api/qt/stock/kline/get——klt周期(1/5/15/30/60分,101日102周103月)、fqt复权(0/1/2)、fields2 CSV列序f51..f61=日期开收高低量额振幅涨跌；仅push2his提供，本轮域不可达依调研
tags: [东方财富, eastmoney, kline, K线, push2his, fqt]
kind: reference
noteTypes: [reference]
---

来源：全网调研（eastmoney-cli API.md、Vibe-Research、Uni-CLI kline.js、AtomGit OpenCLI）；本轮 push2his 域不可达未实测。

## 站点事实

- 接口：`GET https://push2his.eastmoney.com/api/qt/stock/kline/get`。
- 参数：`secid`、`klt`（1/5/15/30/60分钟、101日、102周、103月）、`fqt`（0不复权/1前复权/2后复权）、`fields1=f1,f2,f3,...`、`fields2=f51,...,f61`、`beg=0`、`end=20500101`、`lmt=N`（调研内部 clamp 1-1000/500）。
- 响应 `data.klines[]` 为 **CSV 字符串数组**，列序由 fields2 控制。`fields2=f51,f52,f53,f54,f55,f56,f57,f58,f59,f60,f61` 对应：
  `date, open, close, high, low, volume(手), amount(元), amplitude(%), changePct(%), changeAmt, turnoverRate(%)`。
- **按 split(',') 顺序取列**，勿凭直觉假定开高低收顺序（调研明确坑）。
- K线**仅 push2his 提供**，push2delay 不提供；push2his 与 push2 同样 IP 级限流。
- 本轮 push2his 域 curl http=000，未实测。

## 界面定位

接口直达；无 DOM。

## 会话与凭据

匿名；UA + Referer。

## 交互流程

secid + klt + fqt → fields2 定列序 → 取 klines[] → split 按序解析 → lmt 控制根数（内部 clamp）。

## 七件套取证

调研为主；域恢复后 goto 端点核对 CSV 列序。

## 复核记录

2026-12-15/16：push2his 域不可达，K线配方依四源调研交叉印证，标 valid（调研）/ 本轮未实测。
