---
name: 东方财富 stock_get单股快照
summary: GET push2/api/qt/stock/get?secid=&fields= 取单股详情——专有字段f43最新/f44高/f45低/f46开/f57代码/f58名/f60昨收/f84总股本/f116总市值/f127行业；本轮域不可达依调研
tags: [东方财富, eastmoney, stock_get, 单股快照, 专有字段]
kind: reference
noteTypes: [reference]
---

来源：全网调研（eastmoney-cli API.md、Vibe-Research `eastmoney_stock_info`）；本轮 push2 域不可达未实测。

## 站点事实

- 接口：`GET https://push2.eastmoney.com/api/qt/stock/get?secid=<m.code>&fields=<...>&fltt=2&invt=2`。
- **stock/get 专有字段**（调研）：
  - `f43` 最新价、`f44` 最高、`f45` 最低、`f46` 今开、`f47` 成交量(手)、`f48` 成交额、`f50` 量比、`f51` 涨停价、`f52` 跌停价
  - `f57` 代码、`f58` 名称、`f60` 昨收、`f71` 均价、`f84` 总股本、`f85` 流通股本、`f92` 每股净资产
  - `f116` 总市值、`f117` 流通市值、`f127` 行业、`f162` PE(动)、`f167` 市净率、`f168` 换手率、`f169` 涨跌额、`f170` 涨跌幅、`f171` 振幅
  - 五档（仅实时集群）：卖5→1 `f31/f32`…`f39/f40`，买1→5 `f19/f20`…`f11/f12`（价/量对）
- Vibe-Research 基本面取数：fields=`f57,f58,f84,f85,f127,f116,f117,f189,f43`（f189 上市日期 YYYYMMDD）。
- **本轮**：push2 域 `ERR_EMPTY_RESPONSE`，未实测。

## 界面定位

接口直达；无 DOM。

## 会话与凭据

匿名；UA + Referer 建议带（防偶发拦）。

## 交互流程

拼 secid → 选 fields（专有字段集）→ fltt=2 → 取 `data.<f字段>` → 按词典折算（市值单位/股本单位见 20 篇）。

## 七件套取证

调研为主；域恢复后 `goto` 端点直读验证 f57/f58。

## 复核记录

2026-12-15/16：本轮 push2 域不可达（curl http=000），stock/get 字段集依三源调研交叉印证，标 valid（调研）/ 本轮未实测。
