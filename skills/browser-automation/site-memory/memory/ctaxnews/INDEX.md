---
name: 中国税网案例库导航
summary: 中国税网 ctaxnews.com.cn 细节点案例库索引，22 篇正文按站点架构/检索接口/匹配域/分页/字段/正文标记/去重/数字报/付费墙/合规/取证方法组织
tags: [中国税网, ctaxnews, 中国税务报, 案例库, 索引]
kind: context
noteTypes: [context]
---

来源：browser-automation 七件套真机实测，2026-12-15（扩展通道 msedge，会话 ctxn），叠加全网调研（ctaxnews 官网关于我们/会员订阅说明、冷丁网数字报攻略）。

## 站点一句话

中国税网 `www.ctaxnews.com.cn` 是国家税务总局批准、中国税务报社主办的财税专业门户（2004 年开通），新闻资讯免费公开、全文检索走 `xy/Search.do`（方正 Founder 系），正文藏在 `<!--enpcontent-->` 注释标记间；姊妹站数字报 `www.ctaxnews.net.cn` 靠 `paper/pc/layout/YYYYMM/period.xml` 扫版面，前4版免费、后4版+往期需订阅。付费数据库（35万条）与 VIP 是明确边界。

## 文档导航（22 篇，按工作流取用）

| 文档 | 序 |
|---|---|
| [站点与双站架构](01-站点与双站架构.md) | 01 |
| [检索接口 Search.do](02-检索接口Search-do.md) | 02 |
| [检索参数体系](03-检索参数体系.md) | 03 |
| [匹配域 q-title-content](04-匹配域参数.md) | 04 |
| [分页与start](05-分页与start.md) | 05 |
| [响应字段全表](06-响应字段全表.md) | 06 |
| [foundNum计数](07-foundNum计数.md) | 07 |
| [enpcontent正文提取](08-enpcontent正文提取.md) | 08 |
| [文章URL形态](09-文章URL形态.md) | 09 |
| [一稿多发去重](10-一稿多发去重.md) | 10 |
| [首页栏目与导航](11-首页栏目与导航.md) | 11 |
| [Founder智能检索](12-Founder智能检索.md) | 12 |
| [数字报period.xml](13-数字报period-xml.md) | 13 |
| [数字报版面URL](14-数字报版面URL.md) | 14 |
| [cookie与匿名](15-cookie与匿名.md) | 15 |
| [编码与请求头](16-编码与请求头.md) | 16 |
| [付费墙与边界](17-付费墙与边界.md) | 17 |
| [索引起点与改版](18-索引起点与改版.md) | 18 |
| [robots与合规](19-robots与合规.md) | 19 |
| [失败诊断与墓碑](20-失败诊断与墓碑.md) | 20 |
| [七件套取证方法](21-七件套取证方法.md) | 21 |
| [工作流总览](22-工作流总览.md) | 22 |

## 取证口径

真机实测：扩展通道复用已登录 Edge（`attach --extension=msedge`），落盘 + base64 解码避展示噪声，postflight 收尾；本站无登录墙/验证码，检索与正文匿名可读。`Search.do` 是 JSON 接口（页面上下文 fetch 带 `X-Requested-With`），`period.xml` 是 XML 文档树。所有数字为实测快照，接口 `foundNum` 随时间增长属正常，以实时读数为准。

## 协同

- 法规权威文本复核走 [../flk/](../flk/INDEX.md)（国家法律法规数据库）。
- 税总政策原文走 [../chinatax/](../chinatax/INDEX.md)（国家税务总局政策法规库）；中国税网侧重写新闻/解读/实务。
