---
name: 东方财富 ulist批量行情
summary: GET push2/api/qt/ulist.np/get?secids=多secid逗号分隔&fields= 批量取价——返回data.diff[]（数组或对象），fltt=2必传；本轮域不可达依调研
tags: [东方财富, eastmoney, ulist, 批量行情, secids]
kind: reference
noteTypes: [reference]
---

来源：全网调研（eastmoney-cli API.md、a-stock-data-quant `_fetch_eastmoney`）；本轮 push2 域不可达未实测。

## 站点事实

- 接口：`GET https://push2.eastmoney.com/api/qt/ulist.np/get?secids=1.000001,0.300339&fields=<...>&fltt=2`。
- `secids` 多个 secid 逗号分隔；fields 常用 `f12,f14,f2,f3,f15,f16,f18,f6,f7,f10,f170`。
- 响应 `data.diff`：a-stock-data-quant 处理 `diff.values() if isinstance(diff, dict) else diff`——**diff 可能是字典（键为 secid）或数组**，须兼容两种形态。
- 通用 f 字段：`f12` 代码、`f14` 名、`f2` 最新价、`f3` 涨跌幅、`f15` 高、`f16` 低、`f18` 昨收、`f6` 成交额、`f7` 振幅、`f10` 量比（详见 06 篇）。
- `fltt=2` 必传，否则价格是整数放大值（见 20 篇）。
- 本轮 push2 域不可达，未实测。

## 界面定位

接口直达；无 DOM。

## 会话与凭据

匿名；`Accept: application/json` + Referer quote.eastmoney.com。

## 交互流程

代码列表 → 逐个拼 secid → 逗号连成 secids → fields 选通用字段 → fltt=2 → 解析 diff（兼容 dict/list）。

## 七件套取证

调研为主；域恢复后 goto 端点验证 diff 形态。

## 复核记录

2026-12-15/16：push2 域不可达，ulist 接口依多源调研，标 valid（调研）/ 本轮未实测。
