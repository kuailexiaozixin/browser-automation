---
name: pingzhongdata全局变量族
summary: GET fund.eastmoney.com/pingzhongdata/{code}.js?v= 返回767KB纯JS(application/javascript)，含26全局变量——净值/重仓股stockCodes/收益率syl_1n/同类排名Data_rateInSimilarType/经理Data_currentFundManager/资产配置等
tags: [天天基金, pingzhongdata, 全局变量, 重仓股, 同类排名]
kind: reference
noteTypes: [reference]
---

来源：browser-automation 七件套真机实测，2026-12-16（本轮新增验证）；全网调研（akshare fund_em.py、C# Jint 解析、多个爬虫）。

## 站点事实

- 端点：`GET https://fund.eastmoney.com/pingzhongdata/<code>.js?v=<时间戳>` → 200、`application/javascript`、本轮 **767641 字节**（纯 JS 数据文件，非 JSON）。
- **26 个全局变量清单**（本轮正则 `var\s+(\w+)\s*=` 提取）：

| 组 | 变量 |
|---|---|
| 基本信息 | `ishb`、`fS_name`、`fS_code`、`fund_sourceRate`(原费率)、`fund_Rate`(现费率)、`fund_minsg`(最小申购) |
| 持仓 | `stockCodes`、`zqCodes`、`stockCodesNew`、`zqCodesNew`、`Data_fundSharesPositions`(份额) |
| 收益率 | `syl_1n`(近1年)、`syl_6y`(6月)、`syl_3y`(3月)、`syl_1y`(1月) |
| 走势 | `Data_netWorthTrend`、`Data_ACWorthTrend`、`Data_grandTotal`(累计收益) |
| 同类/评价 | `Data_rateInSimilarType`、`Data_rateInSimilarPersent`、`Data_fluctuationScale`、`Data_performanceEvaluation` |
| 结构/经理 | `Data_holderStructure`、`Data_assetAllocation`、`Data_currentFundManager`、`Data_buySedemption`、`swithSameType` |

- 数据含注释时间戳（本轮 `/*2026-12-16 10:27:54*/`），可判新鲜度。
- 解析：浏览器 `<script>` 加载后读 window 全局；Python 用 `py_mini_racer`/`execjs`/正则（akshare 用 MiniRacer）。`Data_ACWorthTrend` 是 `[[x,y]]` 数组套数组。

## 界面定位

端点直达，无 UI 依赖。

## 会话与凭据

访客可读，无需登录。

## 交互流程

1. `fetch(pingzhongdata端点)` 读文本 → 正则提变量名，或 `<script>` 注入后读全局。
2. 按需取：净值走 `Data_netWorthTrend`、重仓走 `stockCodesNew`、经理走 `Data_currentFundManager`、收益率走 `syl_*`。
3. 解析 JS 用脚本引擎（execjs/MiniRacer）或正则，勿当 JSON 直接 `JSON.parse`。

## 七件套取证

- 页面上下文 `fetch`（同源 fund.eastmoney.com）→ 200，读文本 `matchAll(/var\s+(\w+)\s*=/g)` 提变量名。
- 本轮 26 变量、767641 字节、head 含 `fS_name="华夏成长混合"`/`fund_Rate="0.15"`。

## 复核记录

- 2026-12-16：端点可用性 + 变量清单实测确认。valid。变量语义部分依调研（syl_*/Data_* 含义），字段名实测。
