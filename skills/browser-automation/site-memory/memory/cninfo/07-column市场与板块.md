---
name: 巨潮资讯 column市场与板块
summary: column按市场分szse深市/sse沪市/bj北交所/hke港股；板块另由plate或column细分；代码前缀6/9→sse其余→szse，BJ覆盖度弱可能0行
tags: [巨潮资讯, cninfo, column, 市场, 板块, 北交所]
kind: reference
noteTypes: [reference]
---

来源：browser-automation 七件套真机实测，2026-12-15（szse 实测）；全网调研（alwqx/sec CodeToColumn、baostock.NET）。

## 站点事实

- `column` 市场代码（调研 + 本轮）：
  - `szse` 深市（本轮默认，实测 21191 条）
  - `sse` 沪市
  - `bj` 北交所（覆盖度弱于沪深，可能返回 0 行，属预期）
  - `hke` 港股（不支持 category 过滤，只能用 searchkey）
- 判定规则（调研）：6/9 开头代码→`sse`，其余→`szse`，BJ→`bj`。
- 板块（早期手册）：主板 `p`、创业板 `gem`、科创板 `kcb`、北交所 `bj`——这些是另一套板块码，与 column 市场码不要混用。
- `columnId`（响应字段）是多段分类 `09020202||160203||250301||251302`，属公告自身分类，非请求 column。

## 界面定位

市场/板块对应页面导航；接口直达优先。

## 会话与凭据

匿名。

## 交互流程

按股票代码前缀定 column→北交所接受 0 行→港股用 searchkey 不用 category。

## 七件套取证

逐 column 对照 total；BJ 0 行不算失败。

## 复核记录

2026-12-15：szse 实测 21191；其它 column 依调研标注（未逐一实测，如实说明）。valid（szse）。
