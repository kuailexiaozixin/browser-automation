---
name: 东方财富案例库导航
summary: 东方财富 eastmoney.com.cn 细节点案例库索引，28 篇正文按域名矩阵/行情接口/字段词典/财务报表/研报PDF/资讯/龙虎榜/股东/天天基金净值/反爬/合规/取证方法组织
tags: [东方财富, eastmoney, 案例库, 索引]
kind: context
noteTypes: [context]
---

来源：browser-automation 七件套真机实测，2026-12-15/16（扩展通道 msedge，会话 em），早期精炼手册内容融入本库；叠加全网调研（eastmoney-cli API.md、Vibe-Research data-access/eastmoney.py、AtomGit OpenCLI 东财站点记忆、多个 GitHub 爬虫）。

## 站点一句话

东方财富 `eastmoney.com.cn` 是中国头部财经门户+数据平台，把业务拆到**六大子域**（push2 行情 / push2his K线 / push2delay 降级 / push2ex 涨跌停 / datacenter-web 报表 / np-listapi 快讯），全部 `PUBLIC` 匿名 JSON 接口 + 公共 `ut` token；坑在 **push2 系列 IP 级 WAF 限流、fltt=2 必传、资金流单位混乱、字段 f 代号需词典**。它是 A 股行情/报表/研报/资讯的一站式取数源。

## 环境实况（本轮）

- 本轮 `datacenter-web` 域**实测可用**（报表/龙虎榜/股东），但 **`push2`/`push2his`/`push2delay`/`np-listapi` 域在网络层不可达**（`ERR_EMPTY_RESPONSE`/`ERR_CONNECTION_CLOSED`，curl 亦 http=000）——相关端点依据全网调研 + 早期实测记录，数字标注来源时点，不谎称本轮取得。

## 文档导航（28 篇，按工作流取用）

> 23-28 为**天天基金**（fund.eastmoney.com）子组，由原单列手册融入；其余为东财行情/数据域。

| 文档 | 文件 |
|---|---|
| 东方财富 域名矩阵与接口族 | [01-域名矩阵与接口族](01-域名矩阵与接口族.md) |
| 东方财富 secid格式与市场代号 | [02-secid格式与市场代号](02-secid格式与市场代号.md) |
| 东方财富 clist股票列表 | [03-clist股票列表](03-clist股票列表.md) |
| 东方财富 stock_get单股快照 | [04-stock-get单股快照](04-stock-get单股快照.md) |
| 东方财富 ulist批量行情 | [05-ulist批量行情](05-ulist批量行情.md) |
| 东方财富 字段词典f系列 | [06-字段词典f系列](06-字段词典f系列.md) |
| 东方财富 K线kline | [07-K线kline](07-K线kline.md) |
| 东方财富 分时trends2 | [08-分时trends2](08-分时trends2.md) |
| 东方财富 资金流fflow | [09-资金流fflow](09-资金流fflow.md) |
| 东方财富 北向资金kamtbs | [10-北向资金kamtbs](10-北向资金kamtbs.md) |
| 东方财富 板块与可转债ETF | [11-板块与可转债ETF](11-板块与可转债ETF.md) |
| 东方财富 财务报表datacenter（本轮实测） | [12-财务报表datacenter](12-财务报表datacenter.md) |
| 东方财富 龙虎榜（本轮实测） | [13-龙虎榜](13-龙虎榜.md) |
| 东方财富 十大股东F10（本轮实测） | [14-十大股东F10](14-十大股东F10.md) |
| 东方财富 行业研报与PDF直下 | [15-行业研报与PDF](15-行业研报与PDF.md) |
| 东方财富 资讯端点族（含失效墓碑） | [16-资讯端点族](16-资讯端点族.md) |
| 东方财富 公告接口np-anotice | [17-公告接口np-anotice](17-公告接口np-anotice.md) |
| 东方财富 IP级WAF与限流 | [18-IP级WAF与限流](18-IP级WAF与限流.md) |
| 东方财富 公共token与鉴权 | [19-公共token与鉴权](19-公共token与鉴权.md) |
| 东方财富 数据单位与精度陷阱 | [20-数据单位与精度陷阱](20-数据单位与精度陷阱.md) |
| 东方财富 失败诊断与墓碑 | [21-失败诊断与墓碑](21-失败诊断与墓碑.md) |
| 东方财富 七件套取证方法 | [22-七件套取证方法](22-七件套取证方法.md) |
| 天天基金 取数总览 | [23-天天基金取数总览](23-天天基金取数总览.md) |
| 天天基金 净值与累计净值 | [24-天天基金净值与累计净值](24-天天基金净值与累计净值.md) |
| 天天基金 pingzhongdata变量族 | [25-pingzhongdata全局变量族](25-pingzhongdata全局变量族.md) |
| 天天基金 lsjz与-999墓碑 | [26-历史净值lsjz与墓碑](26-历史净值lsjz与墓碑.md) |
| 天天基金 估值fundgz失效墓碑 | [27-估值接口fundgz失效墓碑](27-估值接口fundgz失效墓碑.md) |
| 天天基金 档案与其他端点 | [28-天天基金档案与其他端点](28-天天基金档案与其他端点.md) |
## 取证口径

扩展通道 `attach --extension=msedge`（避 cdp、不下载浏览器），绝对 URL fetch + `run-code --filename` + base64 单行回执落盘解码；单会话低频（≥150ms 间隔）。
