---
name: 巨潮资讯网案例库导航
summary: 巨潮资讯网 cninfo.com.cn 细节点案例库索引，22 篇正文按站点架构/检索接口/参数/字段/分类代码/orgId/市场列/分页/PDF下载/详情/股票列表/反爬/合规/取证方法组织
tags: [巨潮资讯, cninfo, 公告, 案例库, 索引]
kind: context
noteTypes: [context]
---

来源：browser-automation 七件套真机实测，2026-12-15（扩展通道 msedge，会话 cninfo），叠加全网调研（baostock.NET cninfo-pdf/CninfoSource、alwqx/sec cninfo.go、sukanka 博客、多个 GitHub 爬虫）。

## 站点一句话

巨潮资讯网 `www.cninfo.com.cn` 是中国证监会指定的上市公司信息披露平台，公告检索走 `POST /new/hisAnnouncement/query`（表单体、访客可读），PDF 走独立 CDN `static.cninfo.com.cn/{adjunctUrl}`（本轮攻克下载）；坑在 `stock` 须"代码,orgId"、orgId 从股票列表查、`seDate` 须成对、`category` 分类代码以 szsh 结尾。

## 文档导航（22 篇，按工作流取用）

| 文档 | 序 |
|---|---|
| [站点与接口族](01-站点与接口族.md) | 01 |
| [公告检索接口 query](02-公告检索接口query.md) | 02 |
| [检索参数体系](03-检索参数体系.md) | 03 |
| [响应字段全表](04-响应字段全表.md) | 04 |
| [category分类代码](05-category分类代码.md) | 05 |
| [orgId解析](06-orgId解析.md) | 06 |
| [column市场与板块](07-column市场与板块.md) | 07 |
| [seDate日期段](08-seDate日期段.md) | 08 |
| [分页与hasMore](09-分页与hasMore.md) | 09 |
| [PDF下载static域](10-PDF下载static域.md) | 10 |
| [PDF文件名与断点](11-PDF文件名与断点.md) | 11 |
| [详情页disclosure](12-详情页disclosure.md) | 12 |
| [股票列表接口](13-股票列表接口.md) | 13 |
| [公告ID与时间](14-公告ID与时间.md) | 14 |
| [公告标题高亮](15-公告标题高亮.md) | 15 |
| [失效与空附件](16-失效与空附件.md) | 16 |
| [港股与北交所](17-港股与北交所.md) | 17 |
| [请求头与编码](18-请求头与编码.md) | 18 |
| [cookie与匿名](19-cookie与匿名.md) | 19 |
| [robots与合规](20-robots与合规.md) | 20 |
| [失败诊断与墓碑](21-失败诊断与墓碑.md) | 21 |
| [七件套取证方法](22-七件套取证方法.md) | 22 |

## 取证口径

- 真机：扩展通道 `attach --extension=msedge`（避 cdp、复用已登录 Edge），`run-code --filename` + 页面内 `fetch` + base64 单行回执落盘解码。
- 查询域 `www.cninfo.com.cn`、PDF 域 `static.cninfo.com.cn` 分离；动态数字（total/条数）以实时为准，本库记录形态与口径不写死计数。
- 本站无登录墙、无强制反爬挑战；批量检索串行低频，不下载权限公告。
