---
name: 东方财富 公告接口np-anotice
summary: 公司公告走np-anotice-stock.eastmoney.com/api/security/ann（调研，返回JSON公告列表）；与np-listapi资讯、datacenter报表分立；本轮域未测
tags: [东方财富, eastmoney, 公告, np-anotice-stock]
kind: reference
noteTypes: [reference]
---

来源：全网调研（OpenCLI 东财域名矩阵、上游 news_scraper 的 ann_url）；本轮未测该域。

## 站点事实

- 公告接口（调研）：`https://np-anotice-stock.eastmoney.com/api/security/ann`——返回 JSON 公告列表（早期上游脚本注释："返回JSON格式的公告列表"）。
- 域名分工：公告用 `np-anotice-stock`（区别于快讯 `np-listapi`、报表 `datacenter-web`）；静态网页入口 quote/data。
- 本轮该域未测（本轮聚焦 datacenter-web 与 push2），配方依调研，标 valid（调研）/ 本轮未实测。

## 界面定位

接口直达；无 DOM 断言。

## 会话与凭据

匿名；PUBLIC（调研域名矩阵统一标注）。

## 交互流程

拼 ann 接口参数（调研需补，本库未展开）→ 取 JSON 公告列表 → 与巨潮（cninfo 子库）交叉核对公告原文。

## 七件套取证

调研为主；后续可在 quote 页上下文 goto 该端点核对参数结构。

## 复核记录

2026-12-15/16：本轮未测该域，依调研记录，标 valid（调研）/ 本轮未实测。公告权威源仍以巨潮/交易所为准（见 cninfo 子库）。
