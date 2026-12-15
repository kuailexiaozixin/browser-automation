---
name: 国家法律法规数据库案例库导航
summary: flk.npc.gov.cn 细节点案例库索引，22 篇正文按站点架构/检索接口/分页计数/分类树/时效性/详情结构/下载/新旧API/反爬/合规/取证方法组织
tags: [国家法律法规数据库, flk, npc, 案例库, 索引]
kind: context
noteTypes: [context]
---

来源：browser-automation 七件套真机实测，2026-12-15（扩展通道 msedge，会话 flk），叠加全网调研（cn-law-hub api_reference、china-law-obtain、law_crawler、law-datasets、nigo-skills china-law-search、mdnice 爬取实战）。

## 站点一句话

国家法律法规数据库 `flk.npc.gov.cn` 是全国人大官方法规库（宪法/法律/行政法规/监察法规/地方法规/司法解释，本轮首页计数合计约 1.7 万+），**匿名可读、无登录墙**；核心是 `POST /law-search/search/list` 检索 + `flfgDetails` 详情 + `download/pc` 签名下载，坑在"total 随分页变、分类只认叶节点、ossFile 路径不可直取"。它是法律/行政法规**权威复核源**（税总等站点取数后到这里核对原文）。

## 文档导航（22 篇，按工作流取用）

| 文档 | 序 |
|---|---|
| [flk 站点与API架构](01-站点与API架构.md) | 01 |
| [flk 检索接口 search/list](02-检索接口search-list.md) | 02 |
| [flk 检索参数体系](03-检索参数体系.md) | 03 |
| [flk total随分页变（计数陷阱）](04-total随分页变.md) | 04 |
| [flk 首页聚合 aggregateData](05-首页聚合aggregateData.md) | 05 |
| [flk 分类树 enumData（结构修正）](06-分类树enumData.md) | 06 |
| [flk 叶节点分类过滤](07-叶节点分类过滤.md) | 07 |
| [flk 标题高亮与精确复核](08-标题高亮与精确复核.md) | 08 |
| [flk 全量枚举工作流](09-全量枚举工作流.md) | 09 |
| [flk 时效性 sxx 编码](10-时效性sxx编码.md) | 10 |
| [flk 查询结果字段全表](11-查询结果字段全表.md) | 11 |
| [flk 详情接口 flfgDetails](12-详情接口flfgDetails.md) | 12 |
| [flk ossFile与格式版本](13-ossFile与格式版本.md) | 13 |
| [flk content章条结构](14-content章条结构.md) | 14 |
| [flk 签名下载 download-pc](15-签名下载download-pc.md) | 15 |
| [flk WAF反爬与cookie池](16-WAF反爬与cookie池.md) | 16 |
| [flk 批量下载与断点续跑](17-批量下载与断点续跑.md) | 17 |
| [flk 新旧API两代（api vs law-search）](18-新旧API两代.md) | 18 |
| [flk 页面路由与SPA结构](19-页面路由与SPA结构.md) | 19 |
| [flk 作为权威复核源](20-权威复核源角色.md) | 20 |
| [flk robots与合规边界](21-robots与合规边界.md) | 21 |
| [flk 七件套取证方法与失败墓碑](22-七件套取证方法与失败墓碑.md) | 22 |
