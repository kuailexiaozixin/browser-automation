---
name: 国家税务总局案例库导航
summary: 国家税务总局 chinatax.gov.cn 细节点案例库索引，25 篇正文按检索接口/字段/分面/关联文档/法规库分类/详情页/减免税代码目录/边界/合规/取证方法组织
tags: [国家税务总局, chinatax, fgk, 案例库, 索引]
kind: context
noteTypes: [context]
---

来源：browser-automation 七件套真机实测，2026-12-15（扩展通道 msedge，会话 chinatax），叠加全网调研（browse.sh fgk skill、cn-law-hub tax_law_crawler、一言即诺政务抓取、腾讯云 WorkBuddy 税法知识库实战）。

## 站点一句话

国家税务总局政策法规库 `fgk.chinatax.gov.cn` + 检索/关联 API（`www.chinatax.gov.cn`）——**无 WAF/验证码/登录墙**，JSON API 匿名可读；核心是 search5 全文检索 + `queryManuscriptAssociation` 关联文档（法规/解读/问答/指引）+ `getFileListByCodeId` 分类清单。最大的坑：**分页 pageSize 给 50 实回 10、日期过滤参数失效、效力状态 xxgk_aging 须逐条核对**。

## 文档导航（按问题定位）

| 篇 | 主题 | 何时读 |
|---|---|---|
| 01 | [站点与双域架构](01-站点与双域架构.md) | 初识、判断 fgk/www 双域角色 |
| 02 | [search5检索接口](02-search5检索接口.md) | 全文/文号检索主接口 |
| 03 | [search5参数体系](03-search5参数体系.md) | 参数名/取值/分页陷阱 |
| 04 | [结果字段全表](04-结果字段全表.md) | 解析单条命中字段 |
| 05 | [标题高亮剥离](05-标题高亮剥离.md) | 处理 `<span>` 高亮 |
| 06 | [效力状态aging](06-效力状态aging.md) | 判断全文有效/废止/失效 |
| 07 | [文号检索](07-文号检索.md) | 用文号精确定位 |
| 08 | [分面统计](08-分面统计.md) | label/effectLevel/year/taxPolicy 直方图 |
| 09 | [label文档类型](09-label文档类型.md) | 11类label过滤 |
| 10 | [关联文档API](10-关联文档API.md) | queryManuscriptAssociation 核心机制 |
| 11 | [getFileListByCodeId](11-getFileListByCodeId.md) | 分类文件清单接口 |
| 12 | [channelId获取](12-channelId获取.md) | 从命中字段取 channelId |
| 13 | [栏目与channel码](13-栏目与channel码.md) | c100009法律等栏目映射 |
| 14 | [fgk详情页结构](14-fgk详情页结构.md) | .article/.arc_cont/.zs 正文 |
| 15 | [正文与附件](15-正文与附件.md) | contentHtml/resList/downloadAppendix |
| 16 | [分页与日期过滤陷阱](16-分页与日期过滤陷阱.md) | pageSize卡10/日期参数失效 |
| 17 | [统一接口证伪](17-统一接口证伪.md) | 省局siteCode经总局取数返空 |
| 18 | [cookie与登录探针](18-cookie与登录探针.md) | HttpOnly cookie/匿名检索 |
| 19 | [URL形态与双域迁移](19-URL形态与双域迁移.md) | /chinatax/ 与 /zcfgk/ 并存 |
| 20 | [robots与合规边界](20-robots与合规边界.md) | 官方法规以flk.npc.gov.cn为准 |
| 21 | [失败诊断与墓碑](21-失败诊断与墓碑.md) | 失效/受阻点汇总与替代 |
| 22 | [七件套取证方法](22-七件套取证方法.md) | 扩展通道/base64落盘解码工作流 |
| 23 | [减免税政策代码目录](23-减免税政策代码目录.md) | 公告2015-73/栏目页/xlsx直链 |
| 24 | [减免税xlsx结构与解析](24-减免税xlsx结构与解析.md) | 两sheet/第4行表头/代码规律 |
| 25 | [减免税数据应用与协同](25-减免税数据应用与协同.md) | 定级口径/效力分表/跨库复核 |

## 取证口径

- 国家税务总局案例**全部集中在本库**，不再单列根级站点手册；本篇即总览导航，细节点见下方 25 篇（含由 tax-preference 单列手册融入的减免税代码目录 23-25 篇）。
- 本库位于 `memory/chinatax/` 子目录：`scanManifest()` 递归召回（路径 `chinatax/xx.md`），根 INDEX 有目录级指针指向本 INDEX。
- 所有数字/字段/选择器均来自 2026-12-15 真机回执（落盘 + base64 解码）+ 全网调研交叉印证；调研来源在对应篇标注。
